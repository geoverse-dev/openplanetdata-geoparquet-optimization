#!/usr/bin/env python3
"""Compare candidate latency and HTTP traffic with controlled Range reads.

DuckDB uses one CLI session per (candidate, operation) and walks the same
window/repetition order as the Parquetry adapter benchmark, so cache-on and
cache-off policies are exercised over comparable sessions.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import subprocess
import threading
import time
from pathlib import Path

from range_server import RangeServer
from window_config import load_windows

WINDOWS = {
    "montevideo-small": (-56.20, -34.93, -56.14, -34.87),
    "montevideo-wide": (-56.35, -35.02, -55.98, -34.70),
    "salto": (-58.05, -31.45, -57.90, -31.30),
    "punta-del-este": (-55.05, -35.00, -54.90, -34.85),
    "durazno": (-56.08, -33.48, -55.93, -33.33),
    "regional": (-57.00, -34.90, -55.00, -33.50),
}
OPERATIONS = ("ids", "features")


def quote(value: str | Path) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def append_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        if new:
            writer.writeheader()
        writer.writerows(rows)


def query(url: str, window: tuple[float, float, float, float], operation: str) -> str:
    xmin, ymin, xmax, ymax = window
    overlap = (f"bbox.xmax >= {xmin} AND bbox.xmin <= {xmax} AND "
               f"bbox.ymax >= {ymin} AND bbox.ymin <= {ymax}")
    source = f"read_parquet({quote(url)})"
    if operation == "ids":
        return ("SELECT count(*), bit_xor(hash(osm_type,osm_id)) "
                f"FROM {source} WHERE {overlap}")
    return ("SELECT count(*), bit_xor(hash(osm_type,osm_id,tags,bbox,"
            f"ST_AsWKB(geometry))) FROM {source} WHERE {overlap}")


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(fraction * len(ordered)) - 1]


def cache_settings(mode: str) -> dict[str, str]:
    enabled = "true" if mode == "on" else "false"
    # Candidate files are immutable local snapshots pinned by manifest SHA-256.
    # Disabling external-cache validation lets the controlled local server
    # exercise cache-on without requiring validator headers; keep validation
    # enabled for cache-off so no cache path is active.
    validation = "NO_VALIDATION" if mode == "on" else "VALIDATE_ALL"
    return {
        "enable_external_file_cache": enabled,
        "enable_http_metadata_cache": enabled,
        "parquet_metadata_cache": enabled,
        "validate_external_file_cache": validation,
        "httpfs_connection_caching": "true",
    }


def setup_sql(cache_mode: str) -> str:
    settings = cache_settings(cache_mode)
    return (
        "LOAD spatial; LOAD httpfs; SET threads=4; SET memory_limit='4GB'; "
        f"SET enable_external_file_cache={settings['enable_external_file_cache']}; "
        f"SET enable_http_metadata_cache={settings['enable_http_metadata_cache']}; "
        f"SET parquet_metadata_cache={settings['parquet_metadata_cache']}; "
        f"SET validate_external_file_cache='{settings['validate_external_file_cache']}'; "
        f"SET httpfs_connection_caching={settings['httpfs_connection_caching']};"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--manifest-name", default="manifest.json")
    parser.add_argument("--candidate-dir", default="candidates")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=0)
    parser.add_argument("--cache-mode", choices=("off", "on"), default="off")
    parser.add_argument("--delay-ms", type=float, default=30.0)
    parser.add_argument("--mbps", type=float, default=500.0)
    parser.add_argument("--windows", type=Path)
    args = parser.parse_args()
    if args.repeats < 1 or args.warmups < 0:
        parser.error("repeats must be >= 1 and warmups must be >= 0")
    windows = load_windows(args.windows) if args.windows else WINDOWS
    work = args.work_dir.resolve()
    manifest_path = work / args.manifest_name
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    candidates = sorted(manifest["candidates"])
    files = work / args.candidate_dir
    binary = work / "tools" / "duckdb-v2.0.0" / "duckdb"
    duckdb_version = subprocess.check_output(
        [str(binary), "-csv", "-noheader", "-c", "SELECT version()"],
        text=True, stderr=subprocess.DEVNULL,
    ).strip()
    out = (args.out or work / "benchmarks" /
           time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())).resolve()
    out.mkdir(parents=True, exist_ok=False)
    subprocess.run([str(binary), "-c", "INSTALL spatial; INSTALL httpfs;"], check=True)
    server = RangeServer(files)
    server.delay_seconds = args.delay_ms / 1000.0
    server.bytes_per_second = args.mbps * 1_000_000 / 8.0
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    jobs = [(candidate, operation) for candidate in candidates
            for operation in OPERATIONS]
    random.Random(20261222).shuffle(jobs)
    trials: list[dict[str, object]] = []
    expected: dict[tuple[str, str], str] = {}
    mismatches: list[dict[str, object]] = []
    settings = cache_settings(args.cache_mode)
    phase_name = f"cache-{args.cache_mode}"
    setup = setup_sql(args.cache_mode)
    try:
        for index, (candidate, operation) in enumerate(jobs, 1):
            url = f"http://127.0.0.1:{server.server_port}/{candidate}.osm.parquet"
            server.next_send = 0.0
            process = subprocess.Popen([str(binary), "-csv", "-noheader", "-batch"],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, bufsize=1)
            try:
                process.stdin.write(setup + "\n")
                process.stdin.flush()
                for repetition in range(-args.warmups, args.repeats):
                    for label, window in windows.items():
                        sql = query(url, window, operation)
                        marker = server.mark()
                        sentinel = f"END_{index}_{repetition}_{label}"
                        server.next_send = 0.0
                        started = time.perf_counter()
                        process.stdin.write(f"{sql}; SELECT '{sentinel}';\n")
                        process.stdin.flush()
                        output: list[str] = []
                        while True:
                            line = process.stdout.readline()
                            if not line:
                                raise RuntimeError("DuckDB exited before the result marker")
                            if line.strip() == sentinel:
                                break
                            output.append(line.strip())
                        elapsed = time.perf_counter() - started
                        events = server.since(marker)
                        value = "\n".join(output)
                        if repetition < 0:
                            continue
                        key = (label, operation)
                        if key in expected and expected[key] != value:
                            mismatches.append({
                                "candidate": candidate, "window": label,
                                "operation": operation, "repetition": repetition,
                                "expected": expected[key], "actual": value,
                            })
                        else:
                            expected[key] = value
                        row = {
                            "candidate": candidate, "window": label,
                            "operation": operation, "repeat": repetition,
                            "phase": phase_name,
                            "wall_seconds": elapsed,
                            "http_requests": len(events),
                            "http_bytes": sum(int(event["bytes"]) for event in events),
                            "result": value,
                        }
                        trials.append(row)
                        append_csv(out / "trials.csv", [row])
                        append_csv(out / "http_requests.csv", [
                            {"candidate": candidate, "window": label,
                             "operation": operation, "repeat": repetition,
                             "phase": phase_name, **event} for event in events])
            finally:
                process.stdin.close()
                process.wait(timeout=30)
                process.stdout.close()
            print(f"{index}/{len(jobs)}: {candidate} {operation}", flush=True)
    finally:
        server.shutdown()
        server.server_close()
    groups: dict[tuple[str, str, str], list[dict[str, object]]] = {}
    for row in trials:
        key = (str(row["candidate"]), str(row["operation"]), str(row["phase"]))
        groups.setdefault(key, []).append(row)
    summary: list[dict[str, object]] = []
    for (candidate, operation, phase), rows in sorted(groups.items()):
        seconds = [float(row["wall_seconds"]) for row in rows]
        summary.append({
            "candidate": candidate, "operation": operation,
            "phase": phase, "samples": len(rows),
            "median_seconds": statistics.median(seconds),
            "p95_seconds_descriptive": percentile(seconds, 0.95),
            "mean_http_requests": statistics.mean(
                int(row["http_requests"]) for row in rows),
            "mean_http_bytes": statistics.mean(
                int(row["http_bytes"]) for row in rows),
            "cache_mode": args.cache_mode,
            "cache_profile": args.cache_mode,
            "transport_profile": "duckdb-httpfs",
        })
    append_csv(out / "summary.csv", summary)
    report = {
        "schema_version": 1, "source_manifest": args.manifest_name,
        "source_manifest_sha256": manifest_sha256,
        "duckdb_version": duckdb_version,
        "session_protocol": "paired-session", "warmups": args.warmups,
        "delay_ms": args.delay_ms, "mbps": args.mbps,
        "repeats": args.repeats, "windows": windows,
        "windows_source": str(args.windows) if args.windows else "builtin-uruguay",
        "cache_mode": args.cache_mode,
        "cache_profile": {
            "mode": args.cache_mode, "engine": "duckdb-httpfs",
            "settings": settings,
        },
        "transport_profile": "duckdb-httpfs",
        "trials": len(trials), "mismatches": mismatches, "summary": summary,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n",
                                      encoding="utf-8")
    print(f"Results: {out}")
    if mismatches:
        raise SystemExit(f"{len(mismatches)} result mismatches")


if __name__ == "__main__":
    main()
