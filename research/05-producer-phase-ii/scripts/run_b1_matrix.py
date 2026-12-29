#!/usr/bin/env python3
"""Run the pre-registered B1 cache-off primary and cache-on secondary matrices."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path


def run(command: list[str]) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, check=True)


def main() -> None:
    phase = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--benchmark-repo", type=Path, required=True)
    parser.add_argument("--release-version", default="1.0-RC7")
    parser.add_argument("--manifest-name", default="gp11-b1-manifest.json")
    parser.add_argument("--candidate-dir", default="gp11-b1-candidates")
    parser.add_argument("--protocol", type=Path,
                        default=phase / "config" / "b1-protocol.json")
    parser.add_argument("--repeats", type=int)
    parser.add_argument("--warmups", type=int)
    parser.add_argument("--delay-ms", type=float)
    parser.add_argument("--mbps", type=float)
    parser.add_argument("--windows", type=Path)
    parser.add_argument("--report-name", default="b1-report.json")
    parser.add_argument("--matrix-label", default="b1-matrix")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    primary = protocol["primary"]
    secondary = protocol["secondary"]
    work = args.work_dir.resolve()
    benchmark = args.benchmark_repo.resolve()
    manifest_path = work / args.manifest_name
    if not manifest_path.is_file():
        raise RuntimeError(
            f"missing {manifest_path}; run make uruguay-b1-prepare first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out = (args.out or work / "benchmarks" /
           (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" +
            args.matrix_label)).resolve()
    out.mkdir(parents=True, exist_ok=False)
    runs: list[dict[str, object]] = []
    resolved_settings: dict[str, dict[str, object]] = {}
    for label, section in (("cache-off", primary), ("cache-on", secondary)):
        repeats = (args.repeats if args.repeats is not None
                   else int(section.get("repeats", primary["repeats"])))
        warmups = (args.warmups if args.warmups is not None
                   else int(section.get("warmups", primary["warmups"])))
        delay_ms = (args.delay_ms if args.delay_ms is not None
                    else float(section.get("delay_ms", primary["delay_ms"])))
        mbps = (args.mbps if args.mbps is not None
                else float(section.get("mbps", primary["mbps"])))
        resolved_settings[label] = {
            "repeats": repeats, "warmups": warmups,
            "delay_ms": delay_ms, "mbps": mbps,
        }
        run_dir = out / label
        command = [
            "python3", str(phase / "scripts/benchmark_reader_matrix.py"),
            "--work-dir", str(work), "--benchmark-repo", str(benchmark),
            "--release-version", args.release_version,
            "--manifest-name", args.manifest_name,
            "--candidate-dir", args.candidate_dir,
            "--repeats", str(repeats), "--warmups", str(warmups),
            "--delay-ms", str(delay_ms), "--mbps", str(mbps),
            "--transport", str(section["transport_profile"]),
            "--cache-mode", str(section["cache_mode"]),
            "--out", str(run_dir),
        ]
        if args.windows:
            command += ["--windows", str(args.windows.resolve())]
        print(f"START {label} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
              flush=True)
        run(command)
        report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
        mismatch_counts = {
            reader: len(values)
            for reader, values in report.get("mismatches", {}).items()
        }
        if any(mismatch_counts.values()):
            raise RuntimeError(f"{label} has mismatches: {mismatch_counts}")
        runs.append({
            "label": label,
            "cache_mode": section["cache_mode"],
            "transport_profile": section["transport_profile"],
            "interpretation": section.get("interpretation"),
            "report": str(run_dir.relative_to(out) / "report.json"),
            "mismatches": mismatch_counts,
            "benchmark_repo_sha": report.get("benchmark_repo_sha"),
            "benchmark_repo_dirty": report.get("benchmark_repo_dirty"),
            "duckdb_version": report.get("duckdb_version"),
            "parquetry_modified_version": report.get("parquetry_modified_version"),
            "parquetry_release_version": report.get("parquetry_release_version"),
        })
    candidates = {}
    for name, entry in manifest.get("candidates", {}).items():
        profile = entry.get("physical_profile", {})
        candidates[name] = {
            "bytes": profile.get("bytes", entry.get("bytes")),
            "row_groups": profile.get("row_groups"),
            "row_group_rows_min": profile.get("row_group_rows_min"),
            "row_group_rows_max": profile.get("row_group_rows_max"),
            "geoparquet_version": profile.get("geoparquet_version"),
            "bbox_covering": bool(profile.get("bbox_covering")),
            "column_index_chunks": profile.get("column_index_chunks"),
            "offset_index_chunks": profile.get("offset_index_chunks"),
            "generation_seconds": entry.get("generation_seconds"),
            "sha256": profile.get("sha256", entry.get("sha256")),
            "settings": entry.get("settings"),
        }
    combined = {
        "schema_version": 1,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "protocol": str(args.protocol),
        "protocol_sha256": hashlib.sha256(
            args.protocol.read_bytes()).hexdigest(),
        "manifest": args.manifest_name,
        "manifest_sha256": hashlib.sha256(
            manifest_path.read_bytes()).hexdigest(),
        "resolved_settings": resolved_settings,
        "windows_source": (str(args.windows) if args.windows
                           else "builtin-uruguay"),
        "candidates": candidates,
        "runs": runs,
        "thresholds": protocol.get("validation"),
        "decision_status": "evidence only; no adoption decision was made",
    }
    (out / args.report_name).write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(f"Matrix results: {out} ({args.report_name})")


if __name__ == "__main__":
    main()
