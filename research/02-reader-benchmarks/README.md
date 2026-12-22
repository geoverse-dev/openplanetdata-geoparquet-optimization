# Global reader benchmarks — external project

Canonical implementation and future runs remain in [geoparquet-reader-engine-benchmark](https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark), branch `feat/openplanetdata-osm-benchmark`. This directory is a reference record, not a migration of the benchmark project. Original report PDFs and Markdown transcriptions are retained for historical context.

Snapshot 15 Dec 2026: 186,757,488,876 bytes. DuckDB 1.5.5 rows/Arrow, Parquetry and parquet-java. 48 matched trials, 36 validation comparisons matched. Median IDs 0.952/0.919/0.035/49.762 s respectively. Parquetry measured warm cache; not an equivalent cold-cache comparison. Larger DuckDB workload: 276 measured trials. Physical bbox overlap, not exact geometry intersection. No old-versus-new planet latency comparison.

See [four-reader report](reports/OpenPlanetData_Global_Planet_Read_Benchmark_v2.md) and [follow-up](reports/OpenPlanetData_Planet_Read_Benchmark_Report.md). Raw external benchmark runs are intentionally not copied here.

