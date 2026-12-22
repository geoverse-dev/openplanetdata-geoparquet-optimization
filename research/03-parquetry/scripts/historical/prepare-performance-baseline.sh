#!/usr/bin/env bash

set -euo pipefail

REPO="$HOME/dev/tileverse/parquetry"
ROOT="$HOME/tmp/parquetry/performance-baseline-v63"

UPSTREAM="a695f4bea6d9bb4102502e3420c3ac9675489217"
CURRENT="eec93b22e8698b20498bbfe46af8fe12aedf2658"

export JAVA_HOME="$HOME/.sdkman/candidates/java/25.0.2-tem"
export PATH="$JAVA_HOME/bin:$PATH"

mkdir -p "$ROOT"/{runners,logs,results}

cd "$REPO"

echo "=== Environment ==="

{
    date -u
    java -version
    uname -a
    lscpu
    free -h
    df -h "$ROOT"
} > "$ROOT/environment.txt" 2>&1

echo "=== Comparing benchmark sources ==="

git diff "$UPSTREAM" "$CURRENT" \
    -- internal/parquetry-benchmarks \
    > "$ROOT/benchmark-source.diff"

if [[ -s "$ROOT/benchmark-source.diff" ]]; then
    echo "ERROR: benchmark sources differ."
    echo "Review $ROOT/benchmark-source.diff"
    exit 1
fi

for VERSION in upstream v63; do

    if [[ "$VERSION" == upstream ]]; then
        SHA="$UPSTREAM"
    else
        SHA="$CURRENT"
    fi

    WT="$ROOT/$VERSION"

    echo "=== Preparing $VERSION: $SHA ==="

    if [[ ! -d "$WT" ]]; then
        git worktree add --detach "$WT" "$SHA"
    fi

    cd "$WT"

    test "$(git rev-parse HEAD)" = "$SHA"

    if [[ -n "$(git status --porcelain)" ]]; then
        echo "ERROR: worktree is not clean: $WT"
        exit 1
    fi

    echo "=== Building $VERSION ==="

    ./mvnw \
        -Pbenchmarks \
        -pl :parquetry-benchmarks \
        -am package \
        -DskipTests \
        -Dgpg.skip=true \
        -Dmaven.javadoc.skip=true \
        2>&1 | tee "$ROOT/logs/build-$VERSION.log"

    cp internal/parquetry-benchmarks/target/benchmarks.jar \
        "$ROOT/runners/$VERSION.jar"

    java \
        --enable-preview \
        --enable-native-access=ALL-UNNAMED \
        --sun-misc-unsafe-memory-access=allow \
        -jar "$ROOT/runners/$VERSION.jar" \
        -l > "$ROOT/logs/benchmarks-$VERSION.txt"

    git rev-parse HEAD > "$ROOT/logs/commit-$VERSION.txt"

done

cd "$ROOT"

echo "=== Comparing benchmark inventories ==="

diff -u \
    logs/benchmarks-upstream.txt \
    logs/benchmarks-v63.txt

sha256sum runners/*.jar > checksums.txt

ls -lh runners/

cat checksums.txt

zip -q -r preparation.zip \
    environment.txt \
    benchmark-source.diff \
    checksums.txt \
    logs

echo "=== Preparation completed ==="
echo "Evidence: $ROOT/preparation.zip"
