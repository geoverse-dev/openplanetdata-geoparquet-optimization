#!/usr/bin/env python3
"""Run the selected candidates through DuckDB and two isolated Parquetry builds."""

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


def resolve_comparison_pairs(manifest: dict[str, object],
                             rows: list[dict[str, object]]) -> list[dict[str, object]]:
    explicit = manifest.get("comparison_pairs")
    if isinstance(explicit, list) and explicit:
        return [dict(pair) for pair in explicit]
    names = {str(row["candidate"]) for row in rows}
    pairs: list[dict[str, object]] = []
    baseline = "uy-producer-baseline"
    if baseline in names:
        for name in sorted(names):
            if name == baseline:
                continue
            pairs.append({"label": f"{name}_vs_baseline", "baseline": baseline,
                          "variant": name, "interpretation": "variant vs baseline"})
    for name in sorted(item for item in names if item.endswith("-noindex")):
        indexed = name[:-len("-noindex")] + "-indexed"
        if indexed in names:
            pairs.append({"label": f"{name[:-len('-noindex')]}_indexed_vs_noindex",
                          "baseline": name, "variant": indexed,
                          "interpretation": "indexed vs noindex"})
    return pairs


def compute_comparisons(rows: list[dict[str, object]],
                        pairs: list[dict[str, object]]) -> list[dict[str, object]]:
    lookup = {
        (str(row["reader"]), str(row["operation"]), str(row["phase"]),
         str(row["candidate"])): row
        for row in rows
    }
    groups = sorted({
        (str(row["reader"]), str(row["operation"]), str(row["phase"]))
        for row in rows
    })
    comparisons: list[dict[str, object]] = []
    for reader, operation, phase in groups:
        for pair in pairs:
            base_key = (reader, operation, phase, str(pair["baseline"]))
            var_key = (reader, operation, phase, str(pair["variant"]))
            if base_key not in lookup or var_key not in lookup:
                continue
            base_ms = float(lookup[base_key]["median_ms"])
            var_ms = float(lookup[var_key]["median_ms"])
            if base_ms == 0:
                continue
            comparisons.append({
                "label": pair["label"], "reader": reader,
                "operation": operation, "phase": phase,
                "baseline_candidate": pair["baseline"],
                "variant_candidate": pair["variant"],
                "baseline_median_ms": base_ms,
                "variant_median_ms": var_ms,
                "variant_vs_baseline_ratio": var_ms / base_ms,
                "variant_vs_baseline_pct": (var_ms / base_ms - 1) * 100,
                "interpretation": pair.get("interpretation", ""),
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
    parser.add_argument("--warmups", type=int, default=0)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--transport", default="single-sequential")
    parser.add_argument("--coalesce-gap-bytes", type=int)
    parser.add_argument("--coalesce-max-bytes", type=int)
    parser.add_argument("--parallelism", type=int)
    parser.add_argument("--cache-mode", choices=("off", "on"), default="off")
    parser.add_argument("--cache-bytes", type=int, default=2 << 30)
    parser.add_argument("--cache-max-read-bytes", type=int, default=512 << 20)
    parser.add_argument("--delay-ms", type=float, default=30.0)
    parser.add_argument("--mbps", type=float, default=500.0)
    parser.add_argument("--windows", type=Path)
    args = parser.parse_args()
    if args.repeats < 1 or args.warmups < 0:
        parser.error("repeats must be >= 1 and warmups must be >= 0")

    work = args.work_dir.resolve()
    benchmark = args.benchmark_repo.resolve()
    manifest = json.loads((work / args.manifest_name).read_text(encoding="utf-8"))
    out = (args.out or work / "benchmarks" /
           (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-reader-matrix")).resolve()
    out.mkdir(parents=True, exist_ok=False)
    common = ["--work-dir", str(work), "--manifest-name", args.manifest_name,
              "--candidate-dir", args.candidate_dir, "--repeats", str(args.repeats),
              "--warmups", str(args.warmups),
              "--delay-ms", str(args.delay_ms), "--mbps", str(args.mbps)]
    if args.windows:
        common += ["--windows", str(args.windows.resolve())]
    parquetry_options = [
        "--transport", args.transport,
        "--cache-mode", args.cache_mode,
        "--cache-bytes", str(args.cache_bytes),
        "--cache-max-read-bytes", str(args.cache_max_read_bytes),
    ]
    if args.coalesce_gap_bytes is not None:
        parquetry_options += ["--coalesce-gap-bytes", str(args.coalesce_gap_bytes)]
    if args.coalesce_max_bytes is not None:
        parquetry_options += ["--coalesce-max-bytes", str(args.coalesce_max_bytes)]
    if args.parallelism is not None:
        parquetry_options += ["--parallelism", str(args.parallelism)]

    duckdb_out = out / "duckdb"
    modified_out = out / "parquetry-ffe7403e45"
    release_out = out / f"parquetry-{args.release_version}"
    run(["python3", str(phase / "scripts/benchmark_uruguay_candidates.py"),
         *common, "--cache-mode", args.cache_mode, "--out", str(duckdb_out)])
    run(["python3", str(phase / "scripts/benchmark_parquetry_pages.py"),
         *common, *parquetry_options, "--benchmark-repo", str(benchmark),
         "--reader-label", "parquetry-ffe7403e45", "--out", str(modified_out)])
    release_build = benchmark / "java" / f"target-parquetry-{args.release_version}"
    run(["python3", str(phase / "scripts/benchmark_parquetry_pages.py"),
         *common, *parquetry_options, "--benchmark-repo", str(benchmark),
         "--reader-label", f"parquetry-{args.release_version}",
         "--parquetry-version", args.release_version,
         "--classpath-dir", str(release_build), "--out", str(release_out)])

    combined_fields = [
        "reader", "candidate", "operation", "phase", "samples", "median_ms",
        "p95_ms_descriptive", "mean_http_requests", "mean_network_bytes",
        "mean_requested_bytes", "mean_overfetch_bytes",
        "mean_coalesced_requests", "mean_logical_range_requests",
        "mean_single_range_calls", "mean_batch_range_calls",
        "mean_cache_hits", "mean_cache_misses", "mean_cache_bypass_calls",
        "mean_cache_bypass_bytes",
        "transport_profile", "transport_coalesce_gap_bytes",
        "transport_coalesce_max_bytes", "transport_parallelism",
        "cache_mode", "cache_profile",
    ]
    def combined_row(values: dict[str, object]) -> dict[str, object]:
        return {field: values.get(field, "") for field in combined_fields}

    combined: list[dict[str, object]] = []
    for row in read_csv(duckdb_out / "summary.csv"):
        combined.append(combined_row({
            "reader": "duckdb", "candidate": row["candidate"],
            "operation": row["operation"], "phase": row["phase"],
            "samples": row["samples"],
            "median_ms": float(row["median_seconds"]) * 1000,
            "p95_ms_descriptive": float(row["p95_seconds_descriptive"]) * 1000,
            "mean_http_requests": row["mean_http_requests"],
            "mean_network_bytes": row["mean_http_bytes"],
            "transport_profile": row.get("transport_profile", "duckdb-httpfs"),
            "cache_mode": row.get("cache_mode", args.cache_mode),
            "cache_profile": row.get("cache_profile", args.cache_mode),
        }))
    for label, directory in (("parquetry-ffe7403e45", modified_out),
                             (f"parquetry-{args.release_version}", release_out)):
        for row in read_csv(directory / "summary.csv"):
            cache_mode = row.get("cache_mode", args.cache_mode)
            combined.append(combined_row({
                **row,
                "reader": label,
                "candidate": row["candidate"],
                "operation": row["operation"],
                "phase": f"cache-{cache_mode}",
                "samples": row["samples"],
                "median_ms": row["median_ms"],
                "p95_ms_descriptive": row["p95_ms_descriptive"],
                "cache_mode": cache_mode,
                "cache_profile": row.get("cache_profile", cache_mode),
            }))
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=combined_fields)
        writer.writeheader()
        writer.writerows(combined)
    pairs = resolve_comparison_pairs(manifest, combined)
    comparisons = compute_comparisons(combined, pairs)
    if comparisons:
        with (out / "comparison.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(comparisons[0]))
            writer.writeheader()
            writer.writerows(comparisons)
    duckdb_report = json.loads(
        (duckdb_out / "report.json").read_text(encoding="utf-8")
    )
    parquetry_report = json.loads(
        (modified_out / "report.json").read_text(encoding="utf-8")
    )
    release_report = json.loads(
        (release_out / "report.json").read_text(encoding="utf-8")
    )
    mismatches = {
        "duckdb": duckdb_report.get("mismatches", []),
        "parquetry_modified": parquetry_report.get("mismatches", []),
        "parquetry_release": release_report.get("mismatches", []),
    }
    report = {
        "schema_version": 2, "execution": "sequential",
        "reason": "avoid CPU/network contention between measured readers",
        "benchmark_repo_sha": parquetry_report.get("benchmark_repo_sha"),
        "benchmark_repo_dirty": parquetry_report.get("benchmark_repo_dirty"),
        "release_version": args.release_version, "repeats": args.repeats,
        "warmups": args.warmups, "delay_ms": args.delay_ms, "mbps": args.mbps,
        "windows_source": str(args.windows) if args.windows else "builtin-uruguay",
        "session_protocol": {
            "duckdb": duckdb_report.get("session_protocol"),
            "parquetry": parquetry_report.get("session_protocol"),
        },
        "manifest": args.manifest_name, "candidate_dir": args.candidate_dir,
        "source_manifest_sha256": parquetry_report.get("source_manifest_sha256"),
        "duckdb_version": duckdb_report.get("duckdb_version"),
        "parquetry_modified_version": parquetry_report.get("parquetry_version"),
        "parquetry_release_version": release_report.get("parquetry_version"),
        "cache_mode": args.cache_mode,
        "transport_profile": parquetry_report.get("transport_profile"),
        "transport": parquetry_report.get("transport"),
        "cache_profile": parquetry_report.get("cache_profile"),
        "cache_profiles": {
            "duckdb": duckdb_report.get("cache_profile"),
            "parquetry": parquetry_report.get("cache_profile"),
        },
        "results": {"duckdb": str(duckdb_out),
                    "parquetry_modified": str(modified_out),
                    "parquetry_release": str(release_out)},
        "mismatches": mismatches,
        "summary": combined, "comparisons": comparisons,
        "comparison_pairs": pairs,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Combined results: {out}")


if __name__ == "__main__":
    main()
