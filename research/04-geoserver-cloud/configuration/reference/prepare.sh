#!/usr/bin/env bash
set -euo pipefail

parquetry_repo=${1:?Parquetry repository path is required}
runtime_dir=${2:?Runtime directory is required}
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
compose_dir=$(cd "$script_dir/.." && pwd)
artifacts_dir="$runtime_dir/artifacts"
datadir="$runtime_dir/datadir"

declare -A jars=(
  [parquetry-catalog]="$parquetry_repo/parquetry-catalog/target/parquetry-catalog-1.0-SNAPSHOT.jar"
  [parquetry-core]="$parquetry_repo/parquetry-core/target/parquetry-core-1.0-SNAPSHOT.jar"
  [parquetry-format]="$parquetry_repo/parquetry-format/target/parquetry-format-1.0-SNAPSHOT.jar"
  [parquetry-geotools]="$parquetry_repo/integrations/parquetry-geotools/target/parquetry-geotools-1.0-SNAPSHOT.jar"
)

mkdir -p "$artifacts_dir"
for name in "${!jars[@]}"; do
  source_jar=${jars[$name]}
  if [[ ! -f "$source_jar" ]]; then
    echo "Missing $source_jar; run 'make parquetry-build' first." >&2
    exit 1
  fi
  staged_jar="$artifacts_dir/$name.jar"
  if [[ ! -f "$staged_jar" ]] || ! cmp -s "$source_jar" "$staged_jar"; then
    install -m 0664 "$source_jar" "$staged_jar"
  fi
done
sha256sum "$artifacts_dir"/*.jar > "$artifacts_dir/SHA256SUMS"

if [[ ! -f "$compose_dir/catalog-datadir/global.xml" ]]; then
  mkdir -p "$compose_dir/catalog-datadir"
  tar -xzf "$compose_dir/catalog-datadir.tgz" -C "$compose_dir/catalog-datadir"
fi

mkdir -p "$datadir"
cp -a "$compose_dir/catalog-datadir/." "$datadir/"
cp -a "$script_dir/catalog-overlay/." "$datadir/"

# The Parquetry profile reserves 15% of the 6 GiB heap for JAI, leaving room
# for the 2 GiB Tileverse cache, rendering, metatiles and JVM overhead.
sed -i -E 's#<memoryCapacity>[^<]+</memoryCapacity>#<memoryCapacity>0.15</memoryCapacity>#' "$datadir/global.xml"

echo "Prepared Parquetry artifacts and catalog in $runtime_dir"
