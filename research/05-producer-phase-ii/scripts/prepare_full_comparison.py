#!/usr/bin/env python3
"""Assemble and validate the producer baseline and final RG64/RP4096 candidates."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

import pyarrow.parquet as pq


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def quote(path: Path) -> str:
    return "'" + str(path).replace("'", "''") + "'"


def profile(path: Path) -> dict[str, object]:
    parquet = pq.ParquetFile(path)
    geo = json.loads((parquet.schema_arrow.metadata or {}).get(b"geo", b"{}"))
    column_indexes = offset_indexes = chunks = 0
    row_group_rows: list[int] = []
    for group_index in range(parquet.metadata.num_row_groups):
        group = parquet.metadata.row_group(group_index)
        row_group_rows.append(group.num_rows)
        for column_index in range(group.num_columns):
            column = group.column(column_index)
            chunks += 1
            column_indexes += int(column.has_column_index)
            offset_indexes += int(column.has_offset_index)
    return {"bytes": path.stat().st_size, "sha256": sha256(path),
            "rows": parquet.metadata.num_rows,
            "row_groups": parquet.metadata.num_row_groups,
            "row_group_rows_min": min(row_group_rows),
            "row_group_rows_max": max(row_group_rows),
            "created_by": parquet.metadata.created_by,
            "geoparquet_version": geo.get("version"),
            "bbox_covering": geo.get("columns", {}).get("geometry", {}).get("covering"),
            "column_chunks": chunks, "column_index_chunks": column_indexes,
            "offset_index_chunks": offset_indexes}


def logical_validation(binary: Path, paths: dict[str, Path]) -> dict[str, object]:
    columns = "osm_type,osm_id,tags,bbox,ST_AsWKB(geometry) AS geometry"
    baseline = paths["uy-producer-baseline"]
    results: dict[str, object] = {}
    for name, candidate in paths.items():
        if name == "uy-producer-baseline":
            continue
        sql = f"""
LOAD spatial;
WITH b AS (SELECT {columns} FROM read_parquet({quote(baseline)})),
     c AS (SELECT {columns} FROM read_parquet({quote(candidate)}))
SELECT (SELECT count(*) FROM b), (SELECT count(*) FROM c),
 (SELECT count(*) FROM (SELECT * FROM b EXCEPT ALL SELECT * FROM c)),
 (SELECT count(*) FROM (SELECT * FROM c EXCEPT ALL SELECT * FROM b));
"""
        output = subprocess.check_output(
            [str(binary), "-noheader", "-csv", "-c", sql], text=True).strip()
        values = [int(value) for value in output.split(",")]
        if values[0] != values[1] or values[2:] != [0, 0]:
            raise RuntimeError(f"logical mismatch for {name}: {values}")
        results[name] = {"baseline_rows": values[0], "candidate_rows": values[1],
                         "baseline_minus_candidate": values[2],
                         "candidate_minus_baseline": values[3], "status": "passed"}
    return results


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
    parser.add_argument("--paired-manifest", default="gp11-paired-manifest.json")
    parser.add_argument("--optimized-dir", default="gp11-paired-candidates")
    parser.add_argument("--optimized-noindex", default="uy-paired-rg64-rp4096-noindex")
    parser.add_argument("--optimized-indexed", default="uy-paired-rg64-rp4096-indexed")
    parser.add_argument("--output-dir", default="gp11-full-comparison-candidates")
    parser.add_argument("--manifest-name", default="gp11-full-comparison-manifest.json")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    baseline = work / "gp11-pipeline/uy-pipeline-sorted.osm.parquet"
    optimized_dir = work / args.optimized_dir
    paths = {
        "uy-producer-baseline": baseline,
        args.optimized_noindex: optimized_dir / f"{args.optimized_noindex}.osm.parquet",
        args.optimized_indexed: optimized_dir / f"{args.optimized_indexed}.osm.parquet",
    }
    for name, path in paths.items():
        if not path.is_file():
            raise RuntimeError(f"missing {name}: {path}")
    profiles = {name: profile(path) for name, path in paths.items()}
    if profiles["uy-producer-baseline"]["geoparquet_version"] != "1.0.0":
        raise RuntimeError("expected GeoParquet 1.0.0 producer baseline")
    for name in (args.optimized_noindex, args.optimized_indexed):
        if profiles[name]["geoparquet_version"] != "1.1.0" or not profiles[name]["bbox_covering"]:
            raise RuntimeError(f"expected GeoParquet 1.1 bbox covering for {name}")
    if profiles[args.optimized_noindex]["column_index_chunks"]:
        raise RuntimeError("noindex candidate contains column indexes")
    if not profiles[args.optimized_indexed]["column_index_chunks"]:
        raise RuntimeError("indexed candidate contains no column indexes")
    validation = logical_validation(work / "tools/duckdb-v2.0.0/duckdb", paths)
    output = work / args.output_dir
    candidates: dict[str, object] = {}
    for name, source in paths.items():
        target = output / f"{name}.osm.parquet"
        link(source, target)
        candidates[name] = {"file": target.name, "source": str(source.relative_to(work)),
                            "physical_profile": profiles[name],
                            "logical_validation": validation.get(name, {"status": "baseline"})}
    manifest = {
        "schema_version": 1,
        "purpose": "producer baseline vs complete RG64/RP4096 GeoParquet 1.1 candidates",
        "query_contract": "all readers use the same physical bbox columns",
        "interpretation": {
            "optimized_noindex_vs_baseline": "combined writer/layout/GeoParquet 1.1 effect",
            "optimized_indexed_vs_noindex": "isolated PageIndex effect",
        },
        "source_manifests": ["gp11-pipeline-manifest.json", args.paired_manifest],
        "candidates": candidates,
    }
    destination = work / args.manifest_name
    destination.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for name, data in candidates.items():
        p = data["physical_profile"]
        print(json.dumps({"candidate": name, "bytes": p["bytes"],
                          "geoparquet": p["geoparquet_version"],
                          "row_groups": p["row_groups"],
                          "column_indexes": p["column_index_chunks"]}))
    print(f"Manifest: {destination}")


if __name__ == "__main__":
    main()
