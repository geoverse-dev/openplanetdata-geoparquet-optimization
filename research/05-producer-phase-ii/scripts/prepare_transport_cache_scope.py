#!/usr/bin/env python3
"""Assemble the paired, large-row-group and page-size candidates for profiling."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from prepare_full_comparison import profile

SOURCES = [
    ("gp11-paired-manifest.json", "gp11-paired-candidates"),
    ("gp11-full-comparison-manifest.json", "gp11-full-comparison-candidates"),
    ("gp11-large-rg-comparison-manifest.json", "gp11-large-rg-comparison-candidates"),
    ("gp11-pipeline-indexed-manifest.json", "gp11-pipeline-candidates"),
]


def link(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink() or target.exists():
        if target.resolve() == source.resolve():
            return
        target.unlink()
    target.symlink_to(os.path.relpath(source, target.parent))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--output-dir", default="gp11-transport-cache-scope-candidates")
    parser.add_argument("--manifest-name", default="gp11-transport-cache-scope-manifest.json")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    out_dir = work / args.output_dir
    candidates: dict[str, dict[str, object]] = {}
    canonical_for_source: dict[tuple[str, str], str] = {}
    seen: dict[str, str] = {}
    for manifest_name, candidate_dir in SOURCES:
        manifest_path = work / manifest_name
        if not manifest_path.is_file():
            raise RuntimeError(f"missing source manifest: {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for name, entry in sorted(manifest["candidates"].items()):
            source = work / candidate_dir / entry.get("file", f"{name}.osm.parquet")
            if not source.exists():
                raise RuntimeError(f"missing source candidate {name}: {source}")
            physical = profile(source.resolve())
            digest = str(physical["sha256"])
            if digest in seen:
                canonical = seen[digest]
                candidates[canonical]["aliases"].append({
                    "source_manifest": manifest_name,
                    "source_candidate": name,
                })
                canonical_for_source[(manifest_name, name)] = canonical
                continue
            seen[digest] = name
            canonical_for_source[(manifest_name, name)] = name
            target = out_dir / f"{name}.osm.parquet"
            link(source.resolve(), target)
            record: dict[str, object] = {
                "file": target.name,
                "source": str(source.resolve().relative_to(work)),
                "source_manifest": manifest_name,
                "source_candidate": name,
                "aliases": [],
                "physical_profile": physical,
            }
            for key in ("settings", "geoparquet", "page_indexes", "logical_validation"):
                if key in entry:
                    record[key] = entry[key]
            if "physical_profile" in entry:
                record["source_physical_profile"] = entry["physical_profile"]
            candidates[name] = record
    expected = {
        "uy-producer-baseline",
        "uy-paired-rg32-rp4096-noindex",
        "uy-paired-rg32-rp4096-indexed",
        "uy-paired-rg64-rp4096-noindex",
        "uy-paired-rg64-rp4096-indexed",
        "uy-optimized-rg122880-rp4096-noindex",
        "uy-optimized-rg122880-rp4096-indexed",
        "uy-pipeline-gp11-rg32-rp1024",
        "uy-pipeline-gp11-rg32-rp2048",
        "uy-pipeline-gp11-rg32-rp16384",
        "uy-pipeline-gp11-rg64-rp2048",
        "uy-pipeline-gp11-rg64-rp30720",
    }
    missing = expected - set(candidates)
    if missing:
        raise RuntimeError(f"scope missing canonical candidates: {sorted(missing)}")
    pairs = [
        {"label": "full_noindex_vs_baseline",
         "baseline": "uy-producer-baseline",
         "variant": "uy-paired-rg64-rp4096-noindex",
         "interpretation": "combined writer/layout/GeoParquet 1.1 bbox-covering effect at rg64/rp4096"},
        {"label": "full_page_index",
         "baseline": "uy-paired-rg64-rp4096-noindex",
         "variant": "uy-paired-rg64-rp4096-indexed",
         "interpretation": "isolated PageIndex effect at rg64/rp4096"},
        {"label": "large_rg_noindex_vs_baseline",
         "baseline": "uy-producer-baseline",
         "variant": "uy-optimized-rg122880-rp4096-noindex",
         "interpretation": "combined layout/GeoParquet 1.1 effect at producer row-group size"},
        {"label": "large_rg_page_index",
         "baseline": "uy-optimized-rg122880-rp4096-noindex",
         "variant": "uy-optimized-rg122880-rp4096-indexed",
         "interpretation": "isolated PageIndex effect at rg122880/rp4096"},
        {"label": "rg32_noindex_vs_baseline",
         "baseline": "uy-producer-baseline",
         "variant": "uy-paired-rg32-rp4096-noindex",
         "interpretation": "combined layout/GeoParquet 1.1 effect at rg32/rp4096"},
        {"label": "rg32_page_index",
         "baseline": "uy-paired-rg32-rp4096-noindex",
         "variant": "uy-paired-rg32-rp4096-indexed",
         "interpretation": "isolated PageIndex effect at rg32/rp4096"},
        {"label": "rg32_vs_rg64_noindex",
         "baseline": "uy-paired-rg64-rp4096-noindex",
         "variant": "uy-paired-rg32-rp4096-noindex",
         "interpretation": "row-group-size effect without PageIndex"},
        {"label": "rg32_vs_rg64_indexed",
         "baseline": "uy-paired-rg64-rp4096-indexed",
         "variant": "uy-paired-rg32-rp4096-indexed",
         "interpretation": "row-group-size effect with PageIndex (page-size candidates are indexed)"},
        {"label": "page_size_rg32_rp1024_vs_rp4096",
         "baseline": "uy-paired-rg32-rp4096-indexed",
         "variant": "uy-pipeline-gp11-rg32-rp1024",
         "interpretation": "page-size effect in indexed rg32 files"},
        {"label": "page_size_rg32_rp2048_vs_rp4096",
         "baseline": "uy-paired-rg32-rp4096-indexed",
         "variant": "uy-pipeline-gp11-rg32-rp2048",
         "interpretation": "page-size effect in indexed rg32 files"},
        {"label": "page_size_rg32_rp16384_vs_rp4096",
         "baseline": "uy-paired-rg32-rp4096-indexed",
         "variant": "uy-pipeline-gp11-rg32-rp16384",
         "interpretation": "page-size effect in indexed rg32 files"},
        {"label": "page_size_rg64_rp2048_vs_rp4096",
         "baseline": "uy-paired-rg64-rp4096-indexed",
         "variant": "uy-pipeline-gp11-rg64-rp2048",
         "interpretation": "page-size effect in indexed rg64 files"},
        {"label": "page_size_rg64_rp30720_vs_rp4096",
         "baseline": "uy-paired-rg64-rp4096-indexed",
         "variant": "uy-pipeline-gp11-rg64-rp30720",
         "interpretation": "page-size effect in indexed rg64 files"},
    ]
    for pair in pairs:
        for key in ("baseline", "variant"):
            if pair[key] not in candidates:
                raise RuntimeError(f"comparison references unknown candidate {pair[key]}")
    manifest = {
        "schema_version": 1,
        "purpose": "combined paired, large-row-group and page-size candidate scope for transport/cache and PageIndex profiling",
        "query_contract": "all readers use the same physical bbox columns",
        "source_manifests": [item[0] for item in SOURCES],
        "interpretation": {
            "cache_profiles": "cache-off/on are explicit; DuckDB toggles external file, HTTP metadata and Parquet metadata caches",
            "page_size_scope": "available page-size variants are indexed; PageIndex isolation comes from paired noindex/indexed controls",
        },
        "candidates": candidates,
        "comparison_pairs": pairs,
        "source_aliases": [
            {"source_manifest": key[0], "source_candidate": key[1], "canonical": value}
            for key, value in sorted(canonical_for_source.items())
        ],
    }
    destination = work / args.manifest_name
    destination.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for name, data in sorted(candidates.items()):
        physical = data["physical_profile"]
        print(json.dumps({
            "candidate": name, "bytes": physical["bytes"],
            "sha256": str(physical["sha256"])[:12],
            "row_groups": physical["row_groups"],
            "geoparquet": physical["geoparquet_version"],
            "column_indexes": physical["column_index_chunks"],
            "aliases": [a["source_candidate"] for a in data["aliases"]],
        }))
    print(f"Manifest: {destination} ({len(candidates)} unique candidates)")


if __name__ == "__main__":
    main()
