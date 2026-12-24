#!/usr/bin/env python3
"""Download the OpenPlanetData Uruguay subset and build Phase II candidates."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

DEFAULT_URL = ("https://download.openplanetdata.com/osm/countries/UY/"
               "geoparquet/v1/UY-latest.osm.parquet")
DUCKDB_VERSION = "v2.0.0"
ORDER_BY = """CASE WHEN greatest(bbox.xmax-bbox.xmin, bbox.ymax-bbox.ymin) > 1 THEN 1 ELSE 0 END,
ST_Hilbert((bbox.xmin+bbox.xmax)/2.0, (bbox.ymin+bbox.ymax)/2.0,
  ST_Extent(ST_MakeEnvelope(-180, -90, 180, 90))) NULLS LAST,
osm_type, osm_id"""


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(map(str, command)), flush=True)
    return subprocess.run(command, text=True, check=True, **kwargs)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def quote(value: Path | str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def probe(url: str) -> dict[str, object]:
    request = urllib.request.Request(url, headers={
        "Range": "bytes=0-0", "User-Agent": "opd-phase2-layout/1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        match = re.search(r"/(\d+)$", response.headers.get("Content-Range", ""))
        if response.status != 206 or not match:
            raise RuntimeError("source does not provide a valid HTTP Range response")
        return {
            "url": url,
            "bytes": int(match.group(1)),
            "etag": response.headers.get("ETag"),
            "last_modified": response.headers.get("Last-Modified"),
            "accept_ranges": response.headers.get("Accept-Ranges"),
        }


def download(url: str, target: Path, expected_bytes: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and target.stat().st_size == expected_bytes:
        print(f"Using existing source: {target}")
        return
    partial = target.with_suffix(target.suffix + ".part")
    run(["curl", "--fail", "--location", "--retry", "3", "--continue-at",
         "-", "--output", str(partial), url])
    if partial.stat().st_size != expected_bytes:
        raise RuntimeError(f"downloaded {partial.stat().st_size} bytes, expected {expected_bytes}")
    partial.replace(target)


def ensure_duckdb(work: Path) -> Path:
    binary = work / "tools" / "duckdb-v2.0.0" / "duckdb"
    if binary.is_file():
        return binary
    arches = {"x86_64": "linux-amd64", "aarch64": "linux-arm64"}
    machine = platform.machine()
    if machine not in arches:
        raise RuntimeError(f"unsupported architecture: {machine}")
    binary.parent.mkdir(parents=True, exist_ok=True)
    archive = binary.parent / "duckdb.tar.gz"
    url = (f"https://github.com/duckdb/duckdb/releases/download/{DUCKDB_VERSION}/"
           f"duckdb-cli-{arches[machine]}.tar.gz")
    run(["curl", "--fail", "--location", "--retry", "3", "-o", str(archive), url])
    with tarfile.open(archive, "r:gz") as bundle:
        if bundle.getnames() != ["duckdb"]:
            raise RuntimeError(f"unexpected DuckDB archive members: {bundle.getnames()}")
        bundle.extractall(binary.parent, filter="data")
    archive.unlink()
    binary.chmod(0o755)
    return binary


def duckdb(binary: Path, sql: str, capture: bool = False) -> str:
    result = run([str(binary), "-noheader", "-csv", "-c", sql],
                 capture_output=capture)
    return result.stdout.strip() if capture else ""


def read_config(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    required = {"candidate", "row_group_rows", "row_group_bytes", "data_page_size_bytes"}
    if not rows or set(rows[0]) != required:
        raise RuntimeError(f"invalid candidate config: {path}")
    return rows


def build(binary: Path, source: Path, target: Path, row: dict[str, str],
          work: Path, memory: str, threads: int) -> float:
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    spill = work / "spill" / row["candidate"]
    spill.mkdir(parents=True, exist_ok=True)
    sql = f"""
INSTALL spatial; LOAD spatial;
SET memory_limit={quote(memory)}; SET threads={threads};
SET temp_directory={quote(spill.resolve())}; SET preserve_insertion_order=false;
COPY (SELECT osm_type, osm_id, tags, bbox, geometry
      FROM read_parquet({quote(source.resolve())}) ORDER BY {ORDER_BY})
TO {quote(temporary.resolve())} (FORMAT PARQUET, CODEC 'zstd',
  COMPRESSION_LEVEL 6, PARQUET_VERSION v2,
  ROW_GROUP_SIZE {int(row['row_group_rows'])},
  ROW_GROUP_SIZE_BYTES {quote(row['row_group_bytes'])},
  DATA_PAGE_SIZE_LIMIT {int(row['data_page_size_bytes'])});
"""
    started = time.monotonic()
    duckdb(binary, sql)
    elapsed = time.monotonic() - started
    temporary.replace(target)
    shutil.rmtree(spill, ignore_errors=True)
    return elapsed


def validate(binary: Path, source: Path, candidate: Path) -> dict[str, object]:
    columns = "osm_type,osm_id,tags,bbox,ST_AsWKB(geometry) AS geometry"
    sql = f"""
INSTALL spatial; LOAD spatial;
WITH s AS (SELECT {columns} FROM read_parquet({quote(source.resolve())})),
     c AS (SELECT {columns} FROM read_parquet({quote(candidate.resolve())}))
SELECT (SELECT count(*) FROM s), (SELECT count(*) FROM c),
 (SELECT count(*) FROM (SELECT * FROM s EXCEPT ALL SELECT * FROM c)),
 (SELECT count(*) FROM (SELECT * FROM c EXCEPT ALL SELECT * FROM s));
"""
    values = [int(value) for value in duckdb(binary, sql, True).split(",")]
    if values[0] != values[1] or values[2:] != [0, 0]:
        raise RuntimeError(f"logical equivalence failed for {candidate}: {values}")
    source_schema = duckdb(
        binary, f"DESCRIBE SELECT * FROM read_parquet({quote(source.resolve())});", True)
    candidate_schema = duckdb(
        binary, f"DESCRIBE SELECT * FROM read_parquet({quote(candidate.resolve())});", True)
    if source_schema != candidate_schema:
        raise RuntimeError(f"schema mismatch for {candidate}")
    metadata_sql = ("SELECT decode(value) FROM parquet_kv_metadata({}) "
                    "WHERE key='geo';")
    source_geo = duckdb(binary, metadata_sql.format(quote(source.resolve())), True)
    candidate_geo = duckdb(binary, metadata_sql.format(quote(candidate.resolve())), True)
    if not source_geo or source_geo != candidate_geo:
        raise RuntimeError(f"GeoParquet metadata mismatch for {candidate}")
    return {"source_rows": values[0], "candidate_rows": values[1],
            "source_minus_candidate": values[2], "candidate_minus_source": values[3],
            "schema_equal": True, "geo_metadata_equal": True,
            "geo_metadata_sha256": hashlib.sha256(source_geo.encode()).hexdigest(),
            "status": "passed"}


def physical_summary(binary: Path, path: Path) -> dict[str, object]:
    sql = f"""SELECT count(DISTINCT row_group_id), sum(total_compressed_size),
max(row_group_num_rows), max(row_group_bytes)
FROM parquet_metadata({quote(path.resolve())});"""
    values = duckdb(binary, sql, True).split(",")
    return {"row_groups": int(values[0]),
            "column_chunks_compressed_bytes": int(values[1]),
            "max_row_group_rows": int(values[2]),
            "max_row_group_bytes": int(values[3])}


def main() -> None:
    phase_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path,
                        default=Path("/tmp/opd-geoparquet-phase2-uy"))
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--config", type=Path,
                        default=phase_dir / "config" / "uruguay-row-groups.csv")
    parser.add_argument("--manifest-name", default="manifest.json")
    parser.add_argument("--candidate-dir", default="candidates")
    parser.add_argument("--memory", default="8GB")
    parser.add_argument("--threads", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    identity = probe(args.url)
    source = work / "source" / "UY-latest.osm.parquet"
    download(args.url, source, int(identity["bytes"]))
    identity.update({"sha256": sha256(source), "local_name": source.name})
    binary = ensure_duckdb(work)
    manifest: dict[str, object] = {
        "schema_version": 1,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": identity,
        "duckdb": {"requested": DUCKDB_VERSION,
                   "reported": duckdb(binary, "SELECT version();", True)},
        "config": args.config.name, "memory": args.memory, "threads": args.threads,
        "candidates": {}}
    for row in read_config(args.config):
        name = row["candidate"]
        target = work / args.candidate_dir / f"{name}.osm.parquet"
        elapsed = None
        if args.force or not target.is_file():
            elapsed = build(binary, source, target, row, work, args.memory, args.threads)
        else:
            print(f"Using existing candidate: {target}")
        result = {"settings": row, "file": target.name,
                  "bytes": target.stat().st_size, "sha256": sha256(target),
                  "generation_seconds": elapsed,
                  "validation": validate(binary, source, target),
                  "physical": physical_summary(binary, target)}
        manifest["candidates"][name] = result
        (work / "manifest.partial.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"candidate": name, **result["physical"]}))
    manifest_path = work / args.manifest_name
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (work / "manifest.partial.json").unlink(missing_ok=True)
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        if error.stdout:
            print(error.stdout, file=sys.stderr)
        if error.stderr:
            print(error.stderr, file=sys.stderr)
        raise
