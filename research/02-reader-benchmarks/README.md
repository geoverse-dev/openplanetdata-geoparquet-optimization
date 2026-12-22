# Global reader benchmarks — external project

Canonical implementation and future runs remain in [geoparquet-reader-engine-benchmark](https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark), now merged to `main` by PR #4. This directory is a reference record, not a migration of the benchmark project. Original report PDFs, Markdown transcriptions and selected packaged runs are retained for historical context.

Snapshot 15 Dec 2026: 186,757,488,876 bytes. DuckDB 1.5.5 rows/Arrow, Parquetry and parquet-java. 48 matched trials, 36 validation comparisons matched. Median IDs 0.952/0.919/0.035/49.762 s respectively. Parquetry measured warm cache; not an equivalent cold-cache comparison. Larger DuckDB workload: 276 measured trials. Physical bbox overlap, not exact geometry intersection. No old-versus-new planet latency comparison.

See [four-reader report](reports/OpenPlanetData_Global_Planet_Read_Benchmark_v2.md), [follow-up](reports/OpenPlanetData_Planet_Read_Benchmark_Report.md), and `evidence/runs/` for the sanitized quick, features, thematic and four-configuration packages. These packages preserve manifests and trial tables; their repository hashes are publication-copy hashes. The executable harness remains external and canonical.

