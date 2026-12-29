#!/usr/bin/env python3
"""Run the pinned Parquetry OSM adapter against generated page candidates."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import random
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

from range_server import RangeServer
from window_config import load_windows

PARQUETRY_REF = "ffe7403e45c8df2f64ba283e9f1e7f37526d7c72"
WINDOWS = {
    "montevideo-small": (-56.20, -34.93, -56.14, -34.87),
    "montevideo-wide": (-56.35, -35.02, -55.98, -34.70),
    "salto": (-58.05, -31.45, -57.90, -31.30),
    "punta-del-este": (-55.05, -35.00, -54.90, -34.85),
    "durazno": (-56.08, -33.48, -55.93, -33.33),
    "regional": (-57.00, -34.90, -55.00, -33.50),
}
FIELDS = ["query", "repetition", "operation", "theme", "minx", "miny",
          "maxx", "maxy", "rows", "id_hash", "content_hash",
          "read_materialize_ms", "validation_ms", "total_ms",
          "physical_projection", "predicate", "http_requests",
          "network_bytes_transferred", "cache_hits", "cache_misses",
          "cache_bypass_calls", "cache_bypass_bytes",
          "transport_profile", "transport_coalesce_gap_bytes",
          "transport_coalesce_max_bytes", "transport_parallelism",
          "single_range_calls", "batch_range_calls", "logical_range_requests",
          "requested_bytes", "coalesced_requests", "overfetch_bytes"]


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(fraction * len(ordered)) - 1]


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--benchmark-repo", type=Path, required=True)
    parser.add_argument("--manifest-name", default="page-manifest.json")
    parser.add_argument("--candidate-dir", default="page-candidates")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=0)
    parser.add_argument("--delay-ms", type=float, default=30.0)
    parser.add_argument("--mbps", type=float, default=500.0)
    parser.add_argument("--java", type=Path,
                        default=Path.home() / ".sdkman/candidates/java/25.0.2-tem/bin/java")
    parser.add_argument("--reader-label", default="parquetry-ffe7403e45")
    parser.add_argument("--classpath-dir", type=Path)
    parser.add_argument("--parquetry-version")
    parser.add_argument("--transport", default="single-sequential")
    parser.add_argument("--coalesce-gap-bytes", type=int)
    parser.add_argument("--coalesce-max-bytes", type=int)
    parser.add_argument("--parallelism", type=int)
    parser.add_argument("--cache-mode", choices=("off", "on"), default="off")
    parser.add_argument("--cache-bytes", type=int, default=2 << 30)
    parser.add_argument("--cache-max-read-bytes", type=int, default=512 << 20)
    parser.add_argument("--windows", type=Path)
    args = parser.parse_args()
    if args.repeats < 1 or args.warmups < 0:
        parser.error("repeats must be >= 1 and warmups must be >= 0")
    windows = load_windows(args.windows) if args.windows else WINDOWS
    work, benchmark = args.work_dir.resolve(), args.benchmark_repo.resolve()
    sys.path.insert(0, str(benchmark / "python"))
    from osm_transport import resolve_transport_profile

    transport = resolve_transport_profile(
        args.transport,
        gap_bytes=args.coalesce_gap_bytes,
        max_bytes=args.coalesce_max_bytes,
        parallelism=args.parallelism,
    )
    cache_profile = {
        "mode": args.cache_mode,
        "cache_bytes": args.cache_bytes,
        "cache_max_read_bytes": args.cache_max_read_bytes,
    }
    manifest_path = work / args.manifest_name
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    benchmark_sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=benchmark, text=True
    ).strip()
    benchmark_dirty = bool(subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=benchmark, text=True
    ).strip())
    candidates = sorted(manifest["candidates"])
    if args.classpath_dir:
        build_dir = args.classpath_dir.resolve()
        actual_ref = args.parquetry_version or "unknown-release"
    else:
        build_dir = benchmark / "java/target"
        actual_ref = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=benchmark / "vendor/parquetry", text=True
        ).strip()
        if actual_ref != PARQUETRY_REF:
            raise RuntimeError(f"Parquetry must be {PARQUETRY_REF}, found {actual_ref}")
    classpath_file = build_dir / "classpath.txt"
    classes = build_dir / "classes"
    if not classpath_file.is_file() or not classes.is_dir():
        raise RuntimeError("Parquetry adapter is not built; run make osm-build in benchmark repo")
    classpath = f"{classes}:{classpath_file.read_text().strip()}"
    out = (args.out or work / "benchmarks" /
           (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-parquetry-pages")).resolve()
    out.mkdir(parents=True, exist_ok=False)
    workload = out / "workload.csv"
    with workload.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["name", "minx", "miny", "maxx", "maxy",
                         "region", "density", "scale", "theme"])
        for name, bounds in windows.items():
            writer.writerow([name, *bounds, "workload", "mixed", "phase2", ""])
    server = RangeServer(work / args.candidate_dir)
    server.delay_seconds = args.delay_ms / 1000.0
    server.bytes_per_second = args.mbps * 1_000_000 / 8.0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    jobs = [(candidate, operation) for candidate in candidates
            for operation in ("ids", "features")]
    random.Random(20261222).shuffle(jobs)
    trials: list[dict[str, object]] = []
    expected: dict[tuple[str, str, str], tuple[str, str, str]] = {}
    mismatches: list[dict[str, object]] = []
    try:
        for index, (candidate, operation) in enumerate(jobs, 1):
            server.next_send = 0.0
            url = (f"http://127.0.0.1:{server.server_port}/"
                   f"{candidate}.osm.parquet")
            command = [str(args.java), "-Xmx6g", "--enable-preview",
                       "--enable-native-access=ALL-UNNAMED", "-cp", classpath,
                       "dev.geoverse.bench.OsmParquetryBench", url, str(workload),
                       operation, str(args.repeats), str(args.warmups), args.cache_mode,
                       str(8 << 30), str(args.cache_bytes),
                       str(args.cache_max_read_bytes), transport.name,
                       str(transport.gap_bytes), str(transport.max_bytes),
                       str(transport.parallelism)]
            print(f"{index}/{len(jobs)}: {candidate} {operation}", flush=True)
            result = subprocess.run(command, cwd=benchmark, text=True,
                                    capture_output=True, check=True)
            parsed = list(csv.DictReader(io.StringIO(result.stdout), fieldnames=FIELDS))
            if len(parsed) != len(windows) * args.repeats:
                raise RuntimeError(f"unexpected Parquetry row count for {candidate}: {len(parsed)}")
            for row in parsed:
                key = (row["query"], operation, row["repetition"])
                value = (row["rows"], row["id_hash"], row["content_hash"])
                if key in expected and expected[key] != value:
                    mismatches.append({"candidate": candidate, "query": row["query"],
                                       "operation": operation,
                                       "repetition": row["repetition"],
                                       "expected": expected[key], "actual": value})
                else:
                    expected[key] = value
                trials.append({"candidate": candidate, "reader": args.reader_label,
                               "cache_mode": args.cache_mode,
                               "cache_profile": args.cache_mode, **row})
    finally:
        server.shutdown()
        server.server_close()
    write_csv(out / "trials.csv", trials)
    groups: dict[tuple[str, str], list[dict[str, object]]] = {}
    for row in trials:
        groups.setdefault((str(row["candidate"]), str(row["operation"])), []).append(row)
    summary: list[dict[str, object]] = []
    for (candidate, operation), rows in sorted(groups.items()):
        milliseconds = [float(row["total_ms"]) for row in rows]
        def mean(field):
            return statistics.mean(int(row[field]) for row in rows)
        summary.append({"candidate": candidate, "reader": args.reader_label,
                        "cache_mode": args.cache_mode,
                        "cache_profile": args.cache_mode,
                        "operation": operation,
                        "samples": len(rows),
                        "median_ms": statistics.median(milliseconds),
                        "p95_ms_descriptive": percentile(milliseconds, 0.95),
                        "mean_http_requests": mean("http_requests"),
                        "mean_network_bytes": mean("network_bytes_transferred"),
                        "mean_requested_bytes": mean("requested_bytes"),
                        "mean_overfetch_bytes": mean("overfetch_bytes"),
                        "mean_coalesced_requests": mean("coalesced_requests"),
                        "mean_logical_range_requests": mean("logical_range_requests"),
                        "mean_single_range_calls": mean("single_range_calls"),
                        "mean_batch_range_calls": mean("batch_range_calls"),
                        "mean_cache_hits": mean("cache_hits"),
                        "mean_cache_misses": mean("cache_misses"),
                        "mean_cache_bypass_calls": mean("cache_bypass_calls"),
                        "mean_cache_bypass_bytes": mean("cache_bypass_bytes"),
                        "transport_profile": transport.name,
                        "transport_coalesce_gap_bytes": transport.gap_bytes,
                        "transport_coalesce_max_bytes": transport.max_bytes,
                        "transport_parallelism": transport.parallelism})
    write_csv(out / "summary.csv", summary)
    report = {"schema_version": 1, "reader": args.reader_label,
              "benchmark_repo_sha": benchmark_sha,
              "benchmark_repo_dirty": benchmark_dirty,
              "source_manifest": args.manifest_name,
              "source_manifest_sha256": manifest_sha256,
              "parquetry_version": actual_ref,
              "cache_mode": args.cache_mode,
              "cache_profile": cache_profile,
              "transport_profile": transport.name,
              "transport": {"coalesce": transport.coalesce,
                            "gap_bytes": transport.gap_bytes,
                            "max_bytes": transport.max_bytes,
                            "parallelism": transport.parallelism},
              "session_protocol": "per-operation", "warmups": args.warmups,
              "delay_ms": args.delay_ms, "mbps": args.mbps,
              "repeats": args.repeats, "windows": windows,
              "windows_source": str(args.windows) if args.windows else "builtin-uruguay",
              "trials": len(trials), "mismatches": mismatches, "summary": summary}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n",
                                      encoding="utf-8")
    print(f"Results: {out}")
    if mismatches:
        raise SystemExit(f"{len(mismatches)} result mismatches")


if __name__ == "__main__":
    main()
