#!/usr/bin/env bash
set -euo pipefail

ROOT="$HOME/tmp/parquetry/performance-baseline-v63"
OUT="$ROOT/v64-confirm-$(date -u +%Y%m%dT%H%M%SZ)"

export JAVA_HOME="$HOME/.sdkman/candidates/java/25.0.2-tem"
export PATH="$JAVA_HOME/bin:$PATH"

mkdir -p "$OUT"

FLAGS=(
  --enable-preview
  --enable-native-access=ALL-UNNAMED
  --sun-misc-unsafe-memory-access=allow
  -Xms1g
  -Xmx4g
)

COMMON=(
  -p smoke=false
  -f 3
  -wi 5
  -i 5
  -w 2s
  -r 2s
  -t 1
  -foe true
  -prof gc
  -rf json
)

sha256sum "$ROOT/runners/upstream.jar" \
          "$ROOT/runners/v64.jar" > "$OUT/checksums.txt"

cp "$ROOT/v64-commit.txt" "$OUT/"

run_case() {
  local version="$1"
  local name="$2"
  local benchmark="$3"
  shift 3

  java "${FLAGS[@]}" \
    -jar "$ROOT/runners/$version.jar" \
    "$benchmark" "${COMMON[@]}" "$@" \
    -rff "$OUT/$name-$version.json" \
    2>&1 | tee "$OUT/$name-$version.log"
}

for version in upstream v64; do
  run_case "$version" shuffled SpatialPruningBenchmark \
    -p layout=SHUFFLED \
    -p geometrySize=SMALL
done

for version in v64 upstream; do
  run_case "$version" app-side JtsSpatialFilterBenchmark \
    -p mode=APP_SIDE_FILTER \
    -p layout=CLUSTERED \
    -p selectivity=HIGH \
    -p geometrySize=SMALL \
    -p output=WKB
done

cd "$OUT"
zip -q -r "$OUT.zip" .
echo "Results: $OUT.zip"
