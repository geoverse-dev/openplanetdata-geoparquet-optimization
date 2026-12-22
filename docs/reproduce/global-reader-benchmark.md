# Global reader benchmark

The maintained harness is in
[`geoparquet-reader-engine-benchmark`](https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark).
Run its offline tests/build first, then choose a unique `RUN_DIR` and one of its
explicit OSM Make targets. Pin Parquetry and Java dependencies, retain the
printed plan/manifest, and compare only runs with the same snapshot validator,
workload, operation, repeats, warmups and cache profile. DuckDB native HTTP byte
use is not hard-metered. Parquetry, parquet-java and DuckDB results compare full
configurations, not isolated decoder implementations.
