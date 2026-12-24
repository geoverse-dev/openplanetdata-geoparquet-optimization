#!/usr/bin/env python3
"""Compare candidate latency and HTTP traffic with controlled Range reads."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import subprocess
import threading
import time
from pathlib import Path

from range_server import RangeServer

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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--manifest-name", default="manifest.json")
    parser.add_argument("--candidate-dir", default="candidates")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--delay-ms", type=float, default=30.0)
    parser.add_argument("--mbps", type=float, default=500.0)
    args = parser.parse_args()
    work = args.work_dir.resolve()
    manifest = json.loads((work / args.manifest_name).read_text(encoding="utf-8"))
    candidates = sorted(manifest["candidates"])
    files = work / args.candidate_dir
    binary = work / "tools" / "duckdb-v2.0.0" / "duckdb"
    out = (args.out or work / "benchmarks" /
           time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())).resolve()
    out.mkdir(parents=True, exist_ok=False)
    subprocess.run([str(binary), "-c", "INSTALL spatial; INSTALL httpfs;"], check=True)
    server = RangeServer(files)
    server.delay_seconds = args.delay_ms / 1000.0
    server.bytes_per_second = args.mbps * 1_000_000 / 8.0
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    jobs = [(candidate, label, operation, repeat)
            for candidate in candidates for label in WINDOWS
            for operation in OPERATIONS for repeat in range(args.repeats)]
    random.Random(20261222).shuffle(jobs)
    trials: list[dict[str, object]] = []
    expected: dict[tuple[str, str], str] = {}
    mismatches: list[dict[str, object]] = []
    setup = "LOAD spatial; LOAD httpfs; SET threads=4; SET memory_limit='4GB';"
    try:
        for index, (candidate, label, operation, repeat) in enumerate(jobs):
            url = f"http://127.0.0.1:{server.server_port}/{candidate}.osm.parquet"
            sql = query(url, WINDOWS[label], operation)
            process = subprocess.Popen([str(binary), "-csv", "-noheader", "-batch"],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, bufsize=1)
            try:
                process.stdin.write(setup + "\n")
                process.stdin.flush()
                for phase in ("cold", "warm"):
                    marker = server.mark()
                    sentinel = f"END_{index}_{phase}"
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
                    key = (label, operation)
                    if key in expected and expected[key] != value:
                        mismatches.append({"candidate": candidate, "window": label,
                                           "operation": operation, "phase": phase,
                                           "expected": expected[key], "actual": value})
                    else:
                        expected[key] = value
                    row = {"candidate": candidate, "window": label,
                           "operation": operation, "repeat": repeat, "phase": phase,
                           "wall_seconds": elapsed,
                           "http_requests": len(events),
                           "http_bytes": sum(int(event["bytes"]) for event in events),
                           "result": value}
                    trials.append(row)
                    append_csv(out / "trials.csv", [row])
                    append_csv(out / "http_requests.csv", [
                        {"candidate": candidate, "window": label,
                         "operation": operation, "repeat": repeat, "phase": phase,
                         **event} for event in events])
            finally:
                process.stdin.close()
                process.wait(timeout=30)
                process.stdout.close()
            if index % 12 == 0:
                print(f"{index + 1}/{len(jobs)}: {candidate} {label} {operation}", flush=True)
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
        summary.append({"candidate": candidate, "operation": operation,
                        "phase": phase, "samples": len(rows),
                        "median_seconds": statistics.median(seconds),
                        "p95_seconds_descriptive": percentile(seconds, 0.95),
                        "mean_http_requests": statistics.mean(
                            int(row["http_requests"]) for row in rows),
                        "mean_http_bytes": statistics.mean(
                            int(row["http_bytes"]) for row in rows)})
    append_csv(out / "summary.csv", summary)
    report = {"schema_version": 1, "source_manifest": args.manifest_name,
              "delay_ms": args.delay_ms, "mbps": args.mbps,
              "repeats": args.repeats, "windows": WINDOWS,
              "trials": len(trials), "mismatches": mismatches, "summary": summary}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n",
                                      encoding="utf-8")
    print(f"Results: {out}")
    if mismatches:
        raise SystemExit(f"{len(mismatches)} result mismatches")


if __name__ == "__main__":
    main()
