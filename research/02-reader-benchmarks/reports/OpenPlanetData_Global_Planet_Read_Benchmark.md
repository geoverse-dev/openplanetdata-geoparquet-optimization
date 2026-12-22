# OpenPlanetData Global Planet Read Benchmark

Text transcription of the [original PDF](original/OpenPlanetData_Global_Planet_Read_Benchmark.pdf). Page layout retained in fenced blocks; historical report, not a new run.

## Page 1

```text
OPENPLANETDATA / TECHNICAL FOLLOW-UP



 Global OSM planet
 Read benchmark
 16 December 2026 | Published GeoParquet snapshot

 Remote spatial and thematic query performance on the full 186.76 GB OpenPlanetData
 OSM planet file.

 Scope and dataset
 All measured results in this report use the full published planet file as their input. Spatial windows select
 records from that global file; no regional extracts or regional layout experiments are included. The file
 uses the optimized spatial layout introduced in OpenPlanetData PR #15.


 Snapshot property                                             Value


 Published file size                                                                               186,757,488,876 bytes


 Previous planet size (reported)                                                                                205.8 GB


 Planet size reduction (reported)                                                                                   9.3%


 Last modified (UTC)                                                                               15 Dec 2026, 05:07:48


 The size comparison is a production-layout observation, not a matched old-versus-new read benchmark. No
 previous-planet latency measurements are available in these runs.


 DuckDB global-file workload
 DuckDB 1.5.5, four configured threads, 4 GB memory limit; one warmup followed by three measured
 repetitions per query. Median total elapsed time includes validation.


 Operation                         Queries        Trials / reader         Rows API (ms)            Arrow (ms)


 Spatial IDs                                 36                     108                   955.5                     960.6


 Full features                                3                       9                  1,389.3                  1,404.6


 Thematic                                     7                      21                  1,314.6                  1,312.4


 Across 276 measured trials, row and Arrow materialization have similar median latency. The 36 spatial windows span 12
 locations and three sizes. Thematic queries cover buildings, roads, boundaries, railways, forests, hospitals and schools.




OpenPlanetData OSM | Global planet benchmark | December 2026                                                                 1
```

## Page 2

```text
Four reader configurations
 Matched queries against the same global file

 A smaller matched workload uses three 0.01-degree spatial windows for IDs and one window for
 complete features. Three measured repetitions follow one warmup. The sample is not a geographically
 representative four-engine workload.


 Reader                                IDs median (ms), n=9               Features median (ms), n=3


 DuckDB rows                                                     952.2                                    1,404.6


 DuckDB Arrow                                                    918.9                                    1,415.2


 Parquetry                                                        35.3                                     313.2


 Apache parquet-java                                           49,762.4                                 282,526.7


 Parquetry: development commit ffe7403e45c8df2f64ba283e9f1e7f37526d7c72. Apache parquet-java: 1.17.0.


 Cache and remote access
 Parquetry uses a custom HTTP RangeReader with a configured 4 GiB cache and 512 MiB maximum
 cacheable read. The measured ID trials record 756 cache hits and feature trials record 297 hits, with
 zero measured HTTP requests or transferred bytes. Initial cache population is excluded.

 The observed median ratios relative to DuckDB rows are approximately 27x for IDs and 4.5x for full
 features. These are configuration-level warm-access comparisons, not intrinsic engine speedups.
 Apache parquet-java lacks an equivalent measured cache configuration; its results must not be
 generalized to other integrations.

 Correctness
 All 48 measured trials completed. All 36 cross-reader comparisons against DuckDB matched row
 counts and identifier hashes, and feature content hashes where applicable. The feature projection
 includes osm_type, osm_id, geometry, bbox and tags. Spatial selection uses physical bbox overlap with
 finite/non-inverted bbox checks, not exact geometry intersection.

 Interpretation
 The optimized global file supports selective DuckDB queries in approximately one to two seconds for
 the tested workload. Parquetry demonstrates promising repeated-access performance with a warm
 cache. These measurements do not quantify the latency improvement relative to the previous planet
 layout.




OpenPlanetData OSM | Global planet benchmark | December 2026                                                        2
```

## Page 3

```text
Reproducibility and limitations
 Snapshot identity
 Dataset: OpenPlanetData planet-latest.osm.parquet

 ETag: "73e25d0a3734ca638003768218ee1342-5566"
 Manifest assurance: strong_etag_if_match_probe. The URL is mutable; verify the ETag before
 reproducing or comparing results.

 Code and evidence
 OpenPlanetData optimization PR #15
 GeoParquet reader engine benchmark repository

 Recorded benchmark SHA: 01a3a9f5ae2e4110fa6f4f742c776794faf994bf (dirty working tree). Local changes and
 resolved snapshot dependencies are not fully pinned by this SHA.

 Evidence: quick-01.tar.gz, features-3x.tar.gz, thematic-3x.tar.gz and openplanetdata-four-configs-comparison.zip. These
 contain trial CSVs, manifests, query plans and, for the matched workload, validation CSVs.


 Limitations and next steps
 • Measure matched queries against an immutable previous planet snapshot, if available, to quantify
 layout-related latency gains.

 • Separate cold and warm reads with equivalent cache budgets; measure HTTP bytes, request counts,
 cache population cost and row-group selection. DuckDB native HTTP traffic was not hard-metered.

 • Extend the matched four-reader workload to more global locations, larger windows, thematic filters,
 geographic jumps and concurrent requests.

 • Validate native Tileverse HTTP and GeoTools/GeoServer separately from the custom HTTP reader
 used here.

 Conclusion
 The published planet is demonstrably queryable remotely at interactive times for the tested DuckDB
 workload. Cached Parquetry results support further investigation of repeated-access use cases. A
 matched cold-cache planet comparison is required to quantify the full production improvement.




OpenPlanetData OSM | Global planet benchmark | December 2026                                                               3
```
