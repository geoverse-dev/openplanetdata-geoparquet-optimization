#!/usr/bin/env python3
"""Run the paired candidates through DuckDB and two isolated Parquetry builds."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import time
from pathlib import Path


def run(command: list[str]) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, check=True)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def decision_comparisons(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    names = {str(row["candidate"]) for row in rows}
    baseline = "uy-producer-baseline"
    noindexes = sorted(name for name in names if name != baseline and name.endswith("-noindex"))
    indexes = sorted(name for name in names if name != baseline and name.endswith("-indexed"))
    if baseline not in names or len(noindexes) != 1 or len(indexes) != 1:
        return []
    noindex, indexed = noindexes[0], indexes[0]
    lookup = {(str(row["reader"]), str(row["operation"]), str(row["phase"]),
               str(row["candidate"])): row for row in rows}
    groups = sorted({(str(row["reader"]), str(row["operation"]), str(row["phase"]))
                     for row in rows})
    comparisons: list[dict[str, object]] = []
    for reader, operation, phase in groups:
        values = []
        for candidate in (baseline, noindex, indexed):
            row = lookup.get((reader, operation, phase, candidate))
            if row is None:
                break
            values.append(float(row["median_ms"]))
        if len(values) != 3:
            continue
        base_ms, noindex_ms, indexed_ms = values
        comparisons.append({
            "reader": reader, "operation": operation, "phase": phase,
            "baseline_median_ms": base_ms,
            "optimized_noindex_median_ms": noindex_ms,
            "optimized_noindex_vs_baseline_ratio": noindex_ms / base_ms,
            "optimized_noindex_vs_baseline_pct": (noindex_ms / base_ms - 1) * 100,
            "optimized_indexed_median_ms": indexed_ms,
            "indexed_vs_noindex_ratio": indexed_ms / noindex_ms,
            "indexed_vs_noindex_pct": (indexed_ms / noindex_ms - 1) * 100,
        })
    return comparisons


def main() -> None:
    phase = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--benchmark-repo", type=Path, required=True)
    parser.add_argument("--release-version", default="1.0-RC7")
    parser.add_argument("--manifest-name", default="gp11-paired-manifest.json")
    parser.add_argument("--candidate-dir", default="gp11-paired-candidates")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    work = args.work_dir.resolve()
    benchmark = args.benchmark_repo.resolve()
    out = (args.out or work / "benchmarks" /
           (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-reader-matrix")).resolve()
    out.mkdir(parents=True, exist_ok=False)
    common = ["--work-dir", str(work), "--manifest-name", args.manifest_name,
              "--candidate-dir", args.candidate_dir, "--repeats", str(args.repeats)]

    duckdb_out = out / "duckdb"
    modified_out = out / "parquetry-ffe7403e45"
    release_out = out / f"parquetry-{args.release_version}"
    run(["python3", str(phase / "scripts/benchmark_uruguay_candidates.py"),
         *common, "--out", str(duckdb_out)])
    run(["python3", str(phase / "scripts/benchmark_parquetry_pages.py"),
         *common, "--benchmark-repo", str(benchmark),
         "--reader-label", "parquetry-ffe7403e45", "--out", str(modified_out)])
    release_build = benchmark / "java" / f"target-parquetry-{args.release_version}"
    run(["python3", str(phase / "scripts/benchmark_parquetry_pages.py"),
         *common, "--benchmark-repo", str(benchmark),
         "--reader-label", f"parquetry-{args.release_version}",
         "--parquetry-version", args.release_version,
         "--classpath-dir", str(release_build), "--out", str(release_out)])

    combined: list[dict[str, object]] = []
    for row in read_csv(duckdb_out / "summary.csv"):
        combined.append({"reader": "duckdb", "candidate": row["candidate"],
                         "operation": row["operation"], "phase": row["phase"],
                         "samples": row["samples"],
                         "median_ms": float(row["median_seconds"]) * 1000,
                         "p95_ms_descriptive": float(row["p95_seconds_descriptive"]) * 1000,
                         "mean_http_requests": row["mean_http_requests"],
                         "mean_network_bytes": row["mean_http_bytes"]})
    for label, directory in (("parquetry-ffe7403e45", modified_out),
                             (f"parquetry-{args.release_version}", release_out)):
        for row in read_csv(directory / "summary.csv"):
            combined.append({"reader": label, "candidate": row["candidate"],
                             "operation": row["operation"], "phase": "cache-off",
                             "samples": row["samples"], "median_ms": row["median_ms"],
                             "p95_ms_descriptive": row["p95_ms_descriptive"],
                             "mean_http_requests": row["mean_http_requests"],
                             "mean_network_bytes": row["mean_network_bytes"]})
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(combined[0]))
        writer.writeheader()
        writer.writerows(combined)
    comparisons = decision_comparisons(combined)
    if comparisons:
        with (out / "comparison.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(comparisons[0]))
            writer.writeheader()
            writer.writerows(comparisons)
    report = {"schema_version": 1, "execution": "sequential",
              "reason": "avoid CPU/network contention between measured readers",
              "release_version": args.release_version, "repeats": args.repeats,
              "manifest": args.manifest_name, "candidate_dir": args.candidate_dir,
              "results": {"duckdb": str(duckdb_out),
                          "parquetry_modified": str(modified_out),
                          "parquetry_release": str(release_out)},
              "summary": combined, "comparisons": comparisons}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Combined results: {out}")


if __name__ == "__main__":
    main()
