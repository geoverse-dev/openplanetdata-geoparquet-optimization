#!/usr/bin/env bash
set -euo pipefail

project=${1:?Compose project is required}
runtime_dir=${2:?Runtime directory is required}
mode=${3:-full}
artifact_dir="$runtime_dir/artifacts"

declare -A deployed_names=(
  [parquetry-catalog]=parquetry-catalog-1.0-RC7.jar
  [parquetry-core]=parquetry-core-1.0-RC7.jar
  [parquetry-format]=parquetry-format-1.0-RC7.jar
  [parquetry-geotools]=parquetry-geotools-1.0-RC7.jar
)

for service in wfs wms gwc; do
  container="${project}-${service}-1"
  running=$(docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null || true)
  if [[ "$running" != true ]]; then
    if [[ "$mode" == --checksums-only ]]; then
      echo "$container is not running; skipping deployed checksums"
      continue
    fi
    echo "$container is not running" >&2
    exit 1
  fi
  health=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$container")
  [[ "$health" == healthy ]] || { echo "$container health is $health" >&2; exit 1; }

  for artifact in "${!deployed_names[@]}"; do
    expected=$(sha256sum "$artifact_dir/$artifact.jar" | awk '{print $1}')
    actual=$(docker exec "$container" sha256sum "/opt/app/bin/BOOT-INF/lib/${deployed_names[$artifact]}" | awk '{print $1}')
    [[ "$actual" == "$expected" ]] || { echo "$container $artifact checksum mismatch" >&2; exit 1; }
  done
  env_dump=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$container")
  grep -q '^JAVA_OPTS=.*-Xmx6g' <<<"$env_dump"
  grep -q '^IO_TILEVERSE_CACHE_DATA_MAXSIZE=2GiB$' <<<"$env_dump"
  grep -q '^IO_TILEVERSE_CACHE_DATA_MAXREADSIZE=256MiB$' <<<"$env_dump"
  grep -q '^LOGGING_LEVEL_IO_TILEVERSE_PARQUETRY=DEBUG$' <<<"$env_dump"
  grep -q '^LOGGING_LEVEL_IO_TILEVERSE=DEBUG$' <<<"$env_dump"
  [[ $(docker inspect -f '{{.HostConfig.NanoCpus}}' "$container") == 2000000000 ]] || exit 1
  echo "$container: healthy; Parquetry checksums match"
done

if [[ "$mode" != --checksums-only ]]; then
  [[ $(docker inspect -f '{{.HostConfig.Memory}}' "${project}-wfs-1") == 8589934592 ]] || exit 1
  [[ $(docker inspect -f '{{.HostConfig.Memory}}' "${project}-wms-1") == 8589934592 ]] || exit 1
  [[ $(docker inspect -f '{{.HostConfig.Memory}}' "${project}-gwc-1") == 8589934592 ]] || exit 1
  grep -q '<memoryCapacity>0.15</memoryCapacity>' "$runtime_dir/datadir/global.xml"
  grep -q '<string>osm-benchmark</string>' "$runtime_dir/datadir/gwc-layers/LayerInfo-01MA017A5AHKAS93398KF8KZWB.xml"
  grep -q 'spatial-coverings' "$runtime_dir/datadir/workspaces/test/planet-latest.osm/datastore.xml"
  grep -q '<entry key="read-strategy">staged</entry>' \
    "$runtime_dir/datadir/workspaces/test/planet-latest.osm/datastore.xml"
  echo "Runtime configuration: 2 CPUs, 8 GiB containers, 6 GiB heap, JAI 0.15, staged read, covering/style/GWC present"
fi
