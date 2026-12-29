#!/usr/bin/env python3
"""Rewrite sorted Uruguay staging files as indexed GeoParquet 1.1 candidates."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import time
from pathlib import Path

import pyarrow
import pyarrow.parquet as pq


def quote(value: Path | str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def duckdb(binary: Path, sql: str) -> str:
    result = subprocess.run([str(binary), "-noheader", "-csv", "-c", sql],
                            text=True, capture_output=True, check=True)
    return result.stdout.strip()


def geoparquet11_schema(source_schema: pyarrow.Schema) -> tuple[pyarrow.Schema, dict[str, object]]:
    metadata = dict(source_schema.metadata or {})
    if b"geo" not in metadata:
        raise RuntimeError("source has no GeoParquet metadata")
    geo = json.loads(metadata[b"geo"])
    primary = geo.get("primary_column")
    if primary != "geometry" or primary not in geo.get("columns", {}):
        raise RuntimeError("expected primary geometry column")
    geo["version"] = "1.1.0"
    geo["columns"][primary]["covering"] = {
        "bbox": {
            "xmin": ["bbox", "xmin"], "ymin": ["bbox", "ymin"],
            "xmax": ["bbox", "xmax"], "ymax": ["bbox", "ymax"],
        }
    }
    metadata[b"geo"] = json.dumps(geo, separators=(",", ":")).encode()
    return source_schema.with_metadata(metadata), geo


def write_candidate(source: Path, target: Path, row_group_rows: int,
                    page_bytes: int, max_rows_per_page: int,
                    write_page_index: bool) -> float:
    parquet = pq.ParquetFile(source)
    schema, _geo = geoparquet11_schema(parquet.schema_arrow)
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


def validate_indexes(path: Path, expected: bool) -> dict[str, object]:
    parquet = pq.ParquetFile(path)
    required_column_index = {"bbox.xmin", "bbox.ymin", "bbox.xmax", "bbox.ymax"}
    required_offset_index = required_column_index | {"geometry"}
    missing_column: list[str] = []
    missing_offset: list[str] = []
    column_index_chunks = 0
    offset_index_chunks = 0
    fully_indexed_chunks = 0
    chunks = 0
    for group_index in range(parquet.metadata.num_row_groups):
        group = parquet.metadata.row_group(group_index)
        for column_index in range(group.num_columns):
            column = group.column(column_index)
            chunks += 1
            if column.has_column_index:
                column_index_chunks += 1
            if column.has_offset_index:
                offset_index_chunks += 1
            if column.has_column_index and column.has_offset_index:
                fully_indexed_chunks += 1
            if column.path_in_schema in required_column_index and not column.has_column_index:
                missing_column.append(f"{group_index}:{column.path_in_schema}")
            if column.path_in_schema in required_offset_index and not column.has_offset_index:
                missing_offset.append(f"{group_index}:{column.path_in_schema}")
    if expected and (missing_column or missing_offset):
        raise RuntimeError(
            f"missing page indexes: column={missing_column[:5]} offset={missing_offset[:5]}"
        )
    if not expected and (column_index_chunks or offset_index_chunks):
        raise RuntimeError(
            "non-indexed control unexpectedly contains page indexes: "
            f"column={column_index_chunks} offset={offset_index_chunks}"
        )
    return {"row_groups": parquet.metadata.num_row_groups,
            "column_chunks": chunks,
            "column_index_chunks": column_index_chunks,
            "offset_index_chunks": offset_index_chunks,
            "fully_indexed_column_chunks": fully_indexed_chunks,
            "write_page_index_expected": expected,
            "required_bbox_column_indexes": "passed" if expected else "absent_as_expected",
            "required_bbox_geometry_offset_indexes": "passed" if expected else "absent_as_expected"}


def validate_geo(path: Path) -> dict[str, object]:
    metadata = pq.ParquetFile(path).schema_arrow.metadata or {}
    geo = json.loads(metadata.get(b"geo", b"{}"))
    expected = {"xmin": ["bbox", "xmin"], "ymin": ["bbox", "ymin"],
                "xmax": ["bbox", "xmax"], "ymax": ["bbox", "ymax"]}
    actual = geo.get("columns", {}).get("geometry", {}).get("covering", {}).get("bbox")
    if geo.get("version") != "1.1.0" or actual != expected:
        raise RuntimeError(f"invalid GeoParquet 1.1 covering metadata: {geo}")
    return {"version": geo["version"], "primary_column": geo.get("primary_column"),
            "geometry_encoding": geo["columns"]["geometry"].get("encoding"),
            "bbox_covering": actual, "status": "passed"}


def validate_logical(binary: Path, source: Path, target: Path) -> dict[str, object]:
    columns = "osm_type,osm_id,tags,bbox,ST_AsWKB(geometry) AS geometry"
    sql = f"""
INSTALL spatial; LOAD spatial;
WITH s AS (SELECT {columns} FROM read_parquet({quote(source.resolve())})),
     c AS (SELECT {columns} FROM read_parquet({quote(target.resolve())}))
SELECT (SELECT count(*) FROM s), (SELECT count(*) FROM c),
 (SELECT count(*) FROM (SELECT * FROM s EXCEPT ALL SELECT * FROM c)),
 (SELECT count(*) FROM (SELECT * FROM c EXCEPT ALL SELECT * FROM s));
"""
    values = [int(value) for value in duckdb(binary, sql).split(",")]
    if values[0] != values[1] or values[2:] != [0, 0]:
        raise RuntimeError(f"logical equivalence failed for {target}: {values}")
    return {"source_rows": values[0], "candidate_rows": values[1],
            "source_minus_candidate": values[2], "candidate_minus_source": values[3],
            "status": "passed"}


def main() -> None:
    phase = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--config", type=Path,
                        default=phase / "config" / "uruguay-gp11-indexed.csv")
    parser.add_argument("--staging-dir", default="gp11-staging")
    parser.add_argument("--output-dir", default="gp11-candidates")
    parser.add_argument("--manifest-name", default="gp11-manifest.json")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    binary = work / "tools" / "duckdb-v2.0.0" / "duckdb"
    rows = list(csv.DictReader(args.config.open(newline="", encoding="utf-8")))
    manifest: dict[str, object] = {
        "schema_version": 1, "format": "GeoParquet 1.1.0 indexed WKB",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "writer": {"name": "PyArrow", "version": pyarrow.__version__},
        "config": args.config.name, "candidates": {}}
    for row in rows:
        source = work / args.staging_dir / f"{row['source_candidate']}.osm.parquet"
        target = work / args.output_dir / f"{row['candidate']}.osm.parquet"
        if not source.is_file():
            raise RuntimeError(f"missing staging input: {source}")
        write_page_index = row.get("write_page_index", "true").strip().lower() == "true"
        elapsed = None
        if args.force or not target.is_file():
            elapsed = write_candidate(source, target, int(row["row_group_rows"]),
                                      int(row["data_page_size_bytes"]),
                                      int(row["max_rows_per_page"]), write_page_index)
        result = {"file": target.name, "settings": row, "bytes": target.stat().st_size,
                  "sha256": sha256(target), "generation_seconds": elapsed,
                  "geoparquet": validate_geo(target),
                  "page_indexes": validate_indexes(target, write_page_index),
                  "logical_validation": validate_logical(binary, source, target)}
        manifest["candidates"][row["candidate"]] = result
        print(json.dumps({"candidate": row["candidate"], "bytes": result["bytes"],
                          "geoparquet": result["geoparquet"]["version"],
                          **result["page_indexes"]}))
    path = work / args.manifest_name
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Manifest: {path}")


if __name__ == "__main__":
    main()
