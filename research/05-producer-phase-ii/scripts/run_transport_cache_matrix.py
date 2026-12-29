#!/usr/bin/env python3
"""Run cache-off/on and transport-profile reader matrices sequentially."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import time
from pathlib import Path

DEFAULT_PROFILES = ("single-sequential", "coalesced", "coalesced-parallel-8")
DEFAULT_CACHE_MODES = ("off", "on")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--benchmark-repo", type=Path, required=True)
    parser.add_argument("--release-version", default="1.0-RC7")
    parser.add_argument("--manifest-name", default="gp11-transport-cache-scope-manifest.json")
    parser.add_argument("--candidate-dir", default="gp11-transport-cache-scope-candidates")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=0)
    parser.add_argument("--cache-bytes", type=int, default=2 << 30)
    parser.add_argument("--cache-max-read-bytes", type=int, default=512 << 20)
    parser.add_argument("--profiles", default=",".join(DEFAULT_PROFILES))
    parser.add_argument("--cache-modes", default=",".join(DEFAULT_CACHE_MODES))
    parser.add_argument("--delay-ms", type=float, default=30.0)
    parser.add_argument("--mbps", type=float, default=500.0)
    parser.add_argument("--windows", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    phase = Path(__file__).resolve().parent.parent
    work = args.work_dir.resolve()
    benchmark = args.benchmark_repo.resolve()
    profiles = [item.strip() for item in args.profiles.split(",") if item.strip()]
    modes = [item.strip() for item in args.cache_modes.split(",") if item.strip()]
    for mode in modes:
        if mode not in ("off", "on"):
            parser.error(f"invalid cache mode: {mode}")
    base = (args.out or work / "benchmarks" /
            (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) +
             "-transport-cache-matrix")).resolve()
    base.mkdir(parents=True, exist_ok=False)
    runs: list[dict[str, object]] = []
    combined_summary: list[dict[str, object]] = []
    summary_fields: list[str] | None = None
    for profile in profiles:
        for mode in modes:
            label = f"{profile}-cache-{mode}"
            run_dir = base / label
            command = [
                "python3", str(phase / "scripts/benchmark_reader_matrix.py"),
                "--work-dir", str(work), "--benchmark-repo", str(benchmark),
                "--release-version", args.release_version,
                "--manifest-name", args.manifest_name,
                "--candidate-dir", args.candidate_dir,
                "--repeats", str(args.repeats), "--warmups", str(args.warmups),
                "--transport", profile, "--cache-mode", mode,
                "--cache-bytes", str(args.cache_bytes),
                "--cache-max-read-bytes", str(args.cache_max_read_bytes),
                "--delay-ms", str(args.delay_ms), "--mbps", str(args.mbps),
                *(["--windows", str(args.windows.resolve())] if args.windows else []),
                "--out", str(run_dir),
            ]
            print(f"START {label} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
                  flush=True)
            subprocess.run(command, check=True)
            report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
            runs.append({
                "run_label": label,
                "run_dir": label,
                "transport_profile": report.get("transport_profile"),
                "transport": report.get("transport"),
                "cache_mode": report.get("cache_mode"),
                "cache_profiles": report.get("cache_profiles"),
                "benchmark_repo_sha": report.get("benchmark_repo_sha"),
                "benchmark_repo_dirty": report.get("benchmark_repo_dirty"),
                "repeats": report.get("repeats"),
                "warmups": report.get("warmups"),
                "session_protocol": report.get("session_protocol"),
                "mismatches": {
                    key: len(value)
                    for key, value in report.get("mismatches", {}).items()
                },
            })
            summary_path = run_dir / "summary.csv"
            with summary_path.open(newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                fields = list(reader.fieldnames or [])
                if summary_fields is None:
                    summary_fields = ["run_label", *fields]
                for row in reader:
                    full = {"run_label": label, **row}
                    combined_summary.append({field: full.get(field, "")
                                             for field in summary_fields})
            print(f"DONE  {label} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
                  flush=True)
    if summary_fields is not None:
        with (base / "matrix-summary.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=summary_fields)
            writer.writeheader()
            writer.writerows(combined_summary)
    matrix_report = {
        "schema_version": 1,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "manifest": args.manifest_name,
        "candidate_dir": args.candidate_dir,
        "repeats": args.repeats,
        "warmups": args.warmups,
        "profiles": profiles,
        "cache_modes": modes,
        "runs": runs,
    }
    (base / "matrix-report.json").write_text(
        json.dumps(matrix_report, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Matrix complete: {base}", flush=True)


if __name__ == "__main__":
    main()
