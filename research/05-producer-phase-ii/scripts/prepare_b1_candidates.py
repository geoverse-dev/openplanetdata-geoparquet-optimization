#!/usr/bin/env python3
"""Prepare the pre-registered B1 candidate set changing one layout axis at a time."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path

import pyarrow
import pyarrow.parquet as pq

from prepare_full_comparison import logical_validation, profile

ORDER_BY = """CASE WHEN greatest(bbox.xmax-bbox.xmin, bbox.ymax-bbox.ymin) > 1 THEN 1 ELSE 0 END,
ST_Hilbert((bbox.xmin+bbox.xmax)/2.0, (bbox.ymin+bbox.ymax)/2.0,
ST_Extent(ST_MakeEnvelope(-180, -90, 180, 90))) NULLS LAST,
osm_type, osm_id"""


def quote(value: Path | str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def link(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink() or target.exists():
        if target.resolve() == source.resolve():
            return
        target.unlink()
    target.symlink_to(os.path.relpath(source, target.parent))


def write_duckdb_candidate(binary: Path, source: Path, target: Path,
                           row: dict[str, str], work: Path,
                           memory: str, threads: int,
                           spatial_order: str) -> float:
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    spill = work / "spill" / row["candidate"]
    spill.mkdir(parents=True, exist_ok=True)
    page_clause = ""
    if row.get("data_page_size_bytes", "").strip():
        page_clause = f",\n  DATA_PAGE_SIZE_LIMIT {int(row['data_page_size_bytes'])}"
    sql = f"""
INSTALL spatial; LOAD spatial;
SET memory_limit={quote(memory)}; SET threads={threads};
SET temp_directory={quote(spill.resolve())}; SET preserve_insertion_order=false;
COPY (SELECT osm_type, osm_id, tags, bbox, geometry
      FROM read_parquet({quote(source.resolve())}) ORDER BY {spatial_order})
TO {quote(temporary.resolve())} (FORMAT PARQUET, CODEC 'zstd',
  COMPRESSION_LEVEL 6, PARQUET_VERSION v2,
  ROW_GROUP_SIZE {int(row['row_group_rows'])},
  ROW_GROUP_SIZE_BYTES {quote(row['row_group_bytes'])}{page_clause});
"""
    started = time.monotonic()
    subprocess.run([str(binary), "-c", sql], check=True)
    elapsed = time.monotonic() - started
    temporary.replace(target)
    shutil.rmtree(spill, ignore_errors=True)
    return elapsed


def pyarrow_schema(source_schema: pyarrow.Schema, version: str,
                   bbox_covering: bool) -> pyarrow.Schema:
    metadata = dict(source_schema.metadata or {})
    if b"geo" not in metadata:
        raise RuntimeError("source has no GeoParquet metadata")
    geo = json.loads(metadata[b"geo"])
    primary = geo.get("primary_column")
    if primary != "geometry" or primary not in geo.get("columns", {}):
        raise RuntimeError("expected primary geometry column")
    geo["version"] = version
    if bbox_covering:
        geo["columns"][primary]["covering"] = {
            "bbox": {
                "xmin": ["bbox", "xmin"], "ymin": ["bbox", "ymin"],
                "xmax": ["bbox", "xmax"], "ymax": ["bbox", "ymax"],
            }
        }
    else:
        geo["columns"][primary].pop("covering", None)
    metadata[b"geo"] = json.dumps(geo, separators=(",", ":")).encode()
    return source_schema.with_metadata(metadata)


def write_pyarrow_candidate(source: Path, target: Path, row: dict[str, str]) -> float:
    parquet = pq.ParquetFile(source)
    version = row["geoparquet_version"].strip()
    covering = row["bbox_covering"].strip().lower() == "true"
    write_page_index = row.get("write_page_index", "false").strip().lower() == "true"
    schema = pyarrow_schema(parquet.schema_arrow, version, covering)
    row_group_rows = int(row["row_group_rows"])
    page_bytes = int(row["data_page_size_bytes"])
    max_rows_per_page = int(row["max_rows_per_page"])
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    started = time.monotonic()
    try:
        with pq.ParquetWriter(
            temporary, schema,
            version="2.6", data_page_version="2.0",
            compression="zstd", compression_level=6,
            use_dictionary=True, write_statistics=True,
            write_page_index=write_page_index, write_page_checksum=True,
            data_page_size=page_bytes,
            max_rows_per_page=max_rows_per_page,
            write_batch_size=min(2048, max_rows_per_page),
            store_schema=True,
        ) as writer:
            for batch in parquet.iter_batches(batch_size=row_group_rows):
                writer.write_batch(batch, row_group_size=row_group_rows)
        temporary.replace(target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return time.monotonic() - started


def validate_metadata(path: Path, row: dict[str, str]) -> dict[str, object]:
    parquet = pq.ParquetFile(path)
    geo = json.loads((parquet.schema_arrow.metadata or {}).get(b"geo", b"{}"))
    expected_version = row["geoparquet_version"].strip()
    expected_covering = row["bbox_covering"].strip().lower() == "true"
    actual_covering = bool(geo.get("columns", {}).get("geometry", {}).get("covering"))
    if geo.get("version") != expected_version:
        raise RuntimeError(
            f"{row['candidate']}: GeoParquet version {geo.get('version')} != {expected_version}")
    if actual_covering != expected_covering:
        raise RuntimeError(
            f"{row['candidate']}: bbox covering {actual_covering} != {expected_covering}")
    expected_index = row.get("write_page_index", "false").strip().lower() == "true"
    column_index_chunks = offset_index_chunks = 0
    for group_index in range(parquet.metadata.num_row_groups):
        group = parquet.metadata.row_group(group_index)
        for column_index in range(group.num_columns):
            column = group.column(column_index)
            column_index_chunks += int(column.has_column_index)
            offset_index_chunks += int(column.has_offset_index)
    if expected_index and not column_index_chunks:
        raise RuntimeError(f"{row['candidate']}: expected PageIndex")
    if not expected_index and (column_index_chunks or offset_index_chunks):
        raise RuntimeError(f"{row['candidate']}: unexpected PageIndex in noindex control")
    return {"geoparquet_version": geo.get("version"),
            "bbox_covering": actual_covering,
            "write_page_index_expected": expected_index,
            "column_index_chunks": column_index_chunks,
            "offset_index_chunks": offset_index_chunks}


def main() -> None:
    phase = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--config", type=Path,
                        default=phase / "config" / "uruguay-b1-candidates.csv")
    parser.add_argument("--staging-dir", default="gp11-pipeline")
    parser.add_argument("--staging-file", default="uy-pipeline-sorted.osm.parquet")
    parser.add_argument("--output-dir", default="gp11-b1-candidates")
    parser.add_argument("--manifest-name", default="gp11-b1-manifest.json")
    parser.add_argument("--pipeline-manifest", default="gp11-pipeline-manifest.json")
    parser.add_argument("--memory", default="8GB")
    parser.add_argument("--threads", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    source = work / args.staging_dir / args.staging_file
    if not source.is_file():
        raise RuntimeError(f"missing sorted staging input: {source}")
    binary = work / "tools" / "duckdb-v2.0.0" / "duckdb"
    pipeline_manifest_path = work / args.pipeline_manifest
    if not pipeline_manifest_path.is_file():
        raise RuntimeError(f"missing pipeline manifest: {pipeline_manifest_path}")
    pipeline_manifest = json.loads(pipeline_manifest_path.read_text(encoding="utf-8"))
    producer = pipeline_manifest.get("producer", {})
    spatial_order = producer.get("spatial_order") or ORDER_BY
    rows = list(csv.DictReader(args.config.open(newline="", encoding="utf-8")))
    names = [row["candidate"] for row in rows]
    if len(names) != len(set(names)):
        raise RuntimeError("duplicate candidate name in config")
    out_dir = work / args.output_dir
    baseline_link = out_dir / "uy-producer-baseline.osm.parquet"
    link(source, baseline_link)
    baseline_profile = profile(source)
    baseline_paths = {"uy-producer-baseline": baseline_link}
    entries: dict[str, dict[str, object]] = {
        "uy-producer-baseline": {
            "file": baseline_link.name,
            "source": str(source.relative_to(work)),
            "physical_profile": baseline_profile,
            "logical_validation": {"status": "baseline"},
            "generation_seconds": 0.0,
        }
    }
    for row in rows:
        target = out_dir / f"{row['candidate']}.osm.parquet"
        if args.force or not target.is_file():
            if row["writer"] == "duckdb":
                elapsed = write_duckdb_candidate(
                    binary, source, target, row, work, args.memory, args.threads,
                    spatial_order)
            elif row["writer"] == "pyarrow":
                elapsed = write_pyarrow_candidate(source, target, row)
            else:
                raise RuntimeError(f"unknown writer: {row['writer']}")
        else:
            elapsed = None
        metadata = validate_metadata(target, row)
        entries[row["candidate"]] = {
            "file": target.name,
            "settings": row,
            "writer": row["writer"],
            "bytes": target.stat().st_size,
            "sha256": sha256(target),
            "generation_seconds": elapsed,
            "page_indexes": metadata,
            "physical_profile": profile(target),
        }
        baseline_paths[row["candidate"]] = target
        print(json.dumps({"candidate": row["candidate"],
                          "bytes": entries[row["candidate"]]["bytes"],
                          "row_groups": entries[row["candidate"]]["physical_profile"]["row_groups"],
                          "geoparquet": metadata["geoparquet_version"],
                          "covering": metadata["bbox_covering"]}), flush=True)
    validation = logical_validation(binary, baseline_paths)
    for name, result in validation.items():
        entries[name]["logical_validation"] = result
    pairs = [
        {"label": "gp10_rg128_vs_baseline",
         "baseline": "uy-producer-baseline",
         "variant": "uy-b1-gp10-rg128",
         "interpretation": "row-group cap 128MB/61440 vs producer baseline, same DuckDB GP1.0 writer"},
        {"label": "gp10_rg64_vs_baseline",
         "baseline": "uy-producer-baseline",
         "variant": "uy-b1-gp10-rg64",
         "interpretation": "row-group cap 64MB/30720 vs producer baseline, same DuckDB GP1.0 writer"},
        {"label": "gp11_rg64_rp4096_noindex_vs_baseline",
         "baseline": "uy-producer-baseline",
         "variant": "uy-b1-gp11-rg64-rp4096-noindex",
         "interpretation": "combined GP1.1 bbox covering, row-group and page-cap change vs baseline; no PageIndex"},
        {"label": "gp11_rg64_rp4096_noindex_vs_gp10_rg64",
         "baseline": "uy-b1-gp10-rg64",
         "variant": "uy-b1-gp11-rg64-rp4096-noindex",
         "interpretation": "GP1.1 covering/PyArrow writer/page cap vs GP1.0 DuckDB writer at 30720-row groups"},
        {"label": "gp11_rg64_rp16384_noindex_vs_rp4096",
         "baseline": "uy-b1-gp11-rg64-rp4096-noindex",
         "variant": "uy-b1-gp11-rg64-rp16384-noindex",
         "interpretation": "noindex page-size variant rp16384 vs rp4096 at rg64"},
        {"label": "gp11_rg64_rp30720_noindex_vs_rp4096",
         "baseline": "uy-b1-gp11-rg64-rp4096-noindex",
         "variant": "uy-b1-gp11-rg64-rp30720-noindex",
         "interpretation": "noindex page-size variant rp30720 vs rp4096 at rg64"},
    ]
    manifest = {
        "schema_version": 1,
        "purpose": "pre-registered B1 candidate set isolating row groups, GeoParquet covering/version and page size without PageIndex",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "config": args.config.name,
        "writer": {"pyarrow": pyarrow.__version__,
                   "duckdb_requested": "v2.0.0"},
        "pipeline_manifest": {
            "file": args.pipeline_manifest,
            "sha256": sha256(pipeline_manifest_path),
            "producer_commit": producer.get("commit"),
            "producer_spatial_order": spatial_order,
            "producer_row_group_rows": producer.get("row_group_rows"),
            "producer_row_group_bytes": producer.get("row_group_bytes"),
        },
        "query_contract": "all readers use the same physical bbox columns",
        "excluded_axes": ["PageIndex (known negative for Parquetry, neutral DuckDB)",
                          "large-geometry threshold", "compression/schema"],
        "validation_binary": str(binary.relative_to(work)),
        "candidates": entries,
        "comparison_pairs": pairs,
    }
    destination = work / args.manifest_name
    destination.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Manifest: {destination} ({len(entries)} candidates)")


if __name__ == "__main__":
    main()
