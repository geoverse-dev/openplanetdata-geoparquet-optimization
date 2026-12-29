# Global reader benchmarks — external project

Canonical implementation and future runs remain in [geoparquet-reader-engine-benchmark](https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark), now merged to `main` by PR #4. This directory is a reference record, not a migration of the benchmark project. Original report PDFs, Markdown transcriptions and selected packaged runs are retained for historical context.

Snapshot 15 Dec 2026: 186,757,488,876 bytes. DuckDB 1.5.5 rows/Arrow, Parquetry and parquet-java. 48 matched trials, 36 validation comparisons matched. Median IDs 0.952/0.919/0.035/49.762 s respectively. Parquetry measured warm cache; not an equivalent cold-cache comparison. Larger DuckDB workload: 276 measured trials. Physical bbox overlap, not exact geometry intersection. No old-versus-new planet latency comparison.

See [four-reader report](reports/OpenPlanetData_Global_Planet_Read_Benchmark_v2.md), [follow-up](reports/OpenPlanetData_Planet_Read_Benchmark_Report.md), and `evidence/runs/` for the sanitized quick, features, thematic and four-configuration packages. These packages preserve manifests and trial tables; their repository hashes are publication-copy hashes. The executable harness remains external and canonical.

## 27–28 December 2026 OSM controlled profile matrix

A 252-job controlled matrix on the pinned 2026-12-27 `planet-latest` snapshot
(187,145,348,219 bytes, ETag `"9e70c356266ae26affcdd00b1ee7d3b9-5578"`)
compared DuckDB rows/Arrow, Parquetry with three transports and parquet-java
across three cache profiles and seven workloads, including new 500 m and 250 m
ground-square tile workloads. All 252 jobs completed with zero failures and
9,894/9,894 validation matches; 13 early cache-contaminated attempts were
archived and retried clean. The benchmark tree was dirty at run time (base
commit `de2ae82`), and the network was a controlled localhost 30 ms / 500 Mbps
proxy with a warm shared upstream cache. See the [A5 matrix report](reports/OpenPlanetData_OSM_Controlled_Matrix_20261227.md)
and derived tables under
`evidence/runs/openplanetdata-osm-controlled-matrix-20261227/`. Raw run
artifacts remain external; results are not pooled with earlier OSM or Overture
reports.

