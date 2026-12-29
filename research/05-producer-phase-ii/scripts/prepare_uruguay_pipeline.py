#!/usr/bin/env python3
"""Run the pinned OpenPlanetData OSM producer logic on a country PBF."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import re
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

PBF_URL_TEMPLATE = (
    "https://download.openplanetdata.com/osm/countries/{country}/pbf/v1/"
    "{country}-latest.osm.pbf"
)
DUCKDB_VERSION = "v2.0.0"


def pbf_url(country: str) -> str:
    return PBF_URL_TEMPLATE.format(country=country.upper())


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(map(str, command)), flush=True)
    return subprocess.run(command, text=True, check=True, **kwargs)


def quote(value: Path | str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def probe(url: str) -> dict[str, object]:
    request = urllib.request.Request(url, headers={
        "Range": "bytes=0-0", "User-Agent": "opd-phase2-pipeline/1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        match = re.search(r"/(\d+)$", response.headers.get("Content-Range", ""))
        if response.status != 206 or not match:
            raise RuntimeError("PBF source does not provide HTTP Range")
        return {"url": url, "bytes": int(match.group(1)),
                "etag": response.headers.get("ETag"),
                "last_modified": response.headers.get("Last-Modified")}


def download(url: str, target: Path, expected: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and target.stat().st_size == expected:
        return
    partial = target.with_suffix(target.suffix + ".part")
    run(["curl", "--fail", "--location", "--retry", "3", "--continue-at", "-",
         "--output", str(partial), url])
    if partial.stat().st_size != expected:
        raise RuntimeError(f"PBF has {partial.stat().st_size} bytes, expected {expected}")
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


def producer_definition(repo: Path) -> dict[str, object]:
    dag_path = repo / "workflows/planet_geoparquet_dag.py"
    dag = dag_path.read_text(encoding="utf-8")
    version_match = re.search(r'OHSOME_PLANET_VERSION\s*=\s*["\']([^"\']+)', dag)
    select_match = re.search(
        r"COPY\s*\(\s*(SELECT\s+osm_type::ENUM.*?WHERE status = 'latest')\s+ORDER BY",
        dag, re.S)
    if not version_match or not select_match:
        raise RuntimeError("cannot extract the pinned producer definition")
    spec = importlib.util.spec_from_file_location(
        "producer_layout", repo / "workflows/utils/geoparquet_layout.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo,
                                     text=True).strip()
    return {"commit": commit, "ohsome_planet": version_match.group(1),
            "select": select_match.group(1), "spatial_order": module.SPATIAL_ORDER,
            "row_group_rows": module.ROW_GROUP_SIZE,
            "row_group_bytes": module.ROW_GROUP_SIZE_BYTES}


def build_contributions(work: Path, pbf: Path, version: str, heap: str,
                        country: str) -> Path:
    output = work / "ohsome-output"
    contributions = output / "contributions"
    marker = output / ".phase2-complete"
    if marker.is_file() and contributions.is_dir():
        return contributions
    output.mkdir(parents=True, exist_ok=True)
    shell = r"""set -euo pipefail
apt-get update -qq && apt-get install -y -qq git >/dev/null 2>&1
SRC=/work/ohsome-source
if [ ! -d "$SRC/.git" ]; then
  git clone --depth 1 --branch "$VERSION" --recurse-submodules \
    https://github.com/GIScience/ohsome-planet.git "$SRC"
fi
cd "$SRC"
./mvnw -q clean package -DskipTests
java -Xms512m -Xmx"$HEAP" -XX:+UseCompactObjectHeaders \
  -jar ohsome-planet-cli/target/ohsome-planet.jar \
  contributions --pbf /work/source/{COUNTRY}-latest.osm.pbf --data /work/ohsome-output
touch /work/ohsome-output/.phase2-complete
"""
    shell = shell.replace("{COUNTRY}", country.upper())
    run(["docker", "run", "--rm", "-v", f"{work}:/work",
         "-e", f"VERSION={version}", "-e", f"HEAP={heap}",
         "eclipse-temurin:25-jdk", "bash", "-c", shell])
    if not marker.is_file() or not contributions.is_dir():
        raise RuntimeError("ohsome contribution build did not complete")
    return contributions


def build_sorted_staging(binary: Path, work: Path, contributions: Path,
                         producer: dict[str, object], staging_dir: Path,
                         staging_file: str) -> tuple[Path, float]:
    target = work / staging_dir / staging_file
    if target.is_file():
        return target, 0.0
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    select = str(producer["select"]).replace(
        "'{OHSOME_DIR}/contributions/*.parquet'",
        quote(contributions / "*.parquet"))
    if "{OHSOME_DIR}" in select:
        raise RuntimeError("unresolved producer contribution path")
    spill = work / "spill" / "gp11-pipeline"
    spill.mkdir(parents=True, exist_ok=True)
    sql = f"""
INSTALL spatial; LOAD spatial;
SET memory_limit='8GB'; SET threads=4; SET preserve_insertion_order=false;
SET temp_directory={quote(spill)};
COPY ({select} ORDER BY {producer['spatial_order']}) TO {quote(temporary)}
(FORMAT PARQUET, CODEC 'zstd', COMPRESSION_LEVEL 6, PARQUET_VERSION v2,
 ROW_GROUP_SIZE {int(producer['row_group_rows'])},
 ROW_GROUP_SIZE_BYTES {quote(str(producer['row_group_bytes']))});
"""
    started = time.monotonic()
    run([str(binary), "-c", sql])
    elapsed = time.monotonic() - started
    temporary.replace(target)
    return target, elapsed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--producer-repo", type=Path, required=True)
    parser.add_argument("--url")
    parser.add_argument("--country", default="UY")
    parser.add_argument("--java-heap", default="8g")
    parser.add_argument("--staging-dir", default="gp11-pipeline")
    parser.add_argument("--staging-file", default="uy-pipeline-sorted.osm.parquet")
    parser.add_argument("--manifest-name", default="gp11-pipeline-manifest.json")
    args = parser.parse_args()
    work, repo = args.work_dir.resolve(), args.producer_repo.resolve()
    country = args.country.upper()
    url = args.url or pbf_url(country)
    identity = probe(url)
    pbf = work / "source" / f"{country}-latest.osm.pbf"
    download(url, pbf, int(identity["bytes"]))
    identity["sha256"] = sha256(pbf)
    producer = producer_definition(repo)
    contributions = build_contributions(
        work, pbf, str(producer["ohsome_planet"]), args.java_heap, country)
    binary = ensure_duckdb(work)
    staging, elapsed = build_sorted_staging(
        binary, work, contributions, producer,
        Path(args.staging_dir), args.staging_file)
    manifest = {"schema_version": 1, "input": identity,
                "producer": {key: value for key, value in producer.items()
                             if key != "select"},
                "logical_projection_source": "workflows/planet_geoparquet_dag.py",
                "staging": {"file": staging.name, "bytes": staging.stat().st_size,
                            "sha256": sha256(staging),
                            "generation_seconds": elapsed}}
    path = work / args.manifest_name
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Manifest: {path}")


if __name__ == "__main__":
    main()
