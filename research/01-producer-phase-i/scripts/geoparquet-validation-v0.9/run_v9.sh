#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${FILES:?}" "${QUERIES:?}" "${OUT:?}"
mvn -q -f java/pom.xml -DskipTests package
python3 benchmark_v9.py
