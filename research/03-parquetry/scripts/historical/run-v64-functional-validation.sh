#!/usr/bin/env bash
set -euo pipefail

REPO="$HOME/dev/tileverse/parquetry"
OUT="$HOME/tmp/parquetry/v64-functional-$(date -u +%Y%m%dT%H%M%SZ)"
EXPECTED="896cd6f263f6ef75d12f0d74b369d762b45dfe5a"

export JAVA_HOME="$HOME/.sdkman/candidates/java/25.0.2-tem"
export PATH="$JAVA_HOME/bin:$PATH"

mkdir -p "$OUT"
cd "$REPO"

if [[ "$(git rev-parse HEAD)" != "$EXPECTED" ]]; then
  echo "ERROR: unexpected commit"
  exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: working tree is not clean"
  exit 1
fi

git rev-parse HEAD > "$OUT/commit.txt"
git submodule status --recursive > "$OUT/submodules.txt"

{
  date -u
  java -version
  free -h
  uptime
  df -h . /tmp
} > "$OUT/environment.txt" 2>&1

set +e

./mvnw -B -ntp \
  -Dgpg.skip=true \
  -Dmaven.javadoc.skip=true \
  -DskipTests=false \
  -Dmaven.test.skip=false \
  clean verify 2>&1 | tee "$OUT/maven.log"

RC=${PIPESTATUS[0]}

set -e

echo "$RC" > "$OUT/exit-code.txt"

find . -type f \
  \( -path '*/target/surefire-reports/TEST-*.xml' \
     -o -path '*/target/failsafe-reports/TEST-*.xml' \) \
  -exec cp --parents {} "$OUT/" \;

grep -E 'Tests run:|BUILD SUCCESS|BUILD FAILURE|Total time:' \
  "$OUT/maven.log" > "$OUT/test-summary.txt" || true

git status --short > "$OUT/git-status-after.txt"

cd "$OUT"
zip -q -r "$OUT.zip" .

echo
echo "Maven exit code: $RC"
echo "Results: $OUT.zip"

exit "$RC"
