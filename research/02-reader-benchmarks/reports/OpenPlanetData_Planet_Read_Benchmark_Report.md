# OpenPlanetData Planet Read Benchmark Report

Text transcription of the [original PDF](original/OpenPlanetData_Planet_Read_Benchmark_Report.pdf). Page layout retained in fenced blocks; historical report, not a new run.

## Page 1

```text
OPENPLANETDATA / TECHNICAL FOLLOW-UP



 OSM planet GeoParquet
 Read performance after spatial
 optimization
 José Macchi | 16 December 2026 | Version 1.0


 Executive summary
 The optimized planet snapshot is now accessible over public HTTPS. This follow-up combines the
 earlier controlled regional layout experiments with new measurements against the published planet
 file. It separates the demonstrated layout improvement from the performance of different reader
 configurations.

 Evidence                                       Previous layout           Optimized layout          Change

 Argentina file size                            1,204.09 MB               1,086.09 MB               −9.8%

 Argentina mean candidate bytes                 401.54 MB                 132.43 MB                 −67.0%

 DuckDB remote bbox latency¹                    1.719 s                   0.372 s                   −78.3%

 Parquetry remote ID latency¹                   4.135 s                   1.007 s                   −75.6%


 ¹ Controlled regional HTTP tests, 500 Mbps payload pacing and 30 ms request delay. Not a direct old-versus-new planet
 timing comparison.

 Published planet: 186,757,488,876 bytes (186.76 GB), last modified 15 December 2026, 05:07:48
 UTC. DuckDB typically returns spatial ID queries in about one second; a cached Parquetry
 configuration returns the small-query subset in tens of milliseconds. All 36 cross-reader validation
 comparisons matched.

 Interpretation: the layout improves selective remote reads in controlled experiments. The planet
 results demonstrate practical access to the new file, but do not establish a planet-scale speedup
 against the former file. Cached and uncached reader configurations are not equivalent.




OpenPlanetData OSM | Read benchmark follow-up | December 2026                                                            1
```

## Page 2

```text
1. Controlled layout comparison
 The layout replaces lexicographic bbox ordering with Hilbert ordering of bbox centers and places
 geometries spanning more than one degree in either axis last. The regional tests retain 122,880
 target rows per row group, ZSTD level 6 and the logical schema. Argentina contains 9,762,615
 records; both layouts have 80 row groups.

 Candidate bytes are compressed column-chunk sizes of retained row groups, not measured network
 transfer. The regional report records equal logical content and GeoParquet metadata.

 DuckDB 1.4.4 / HTTP cold               Baseline s        Optimized s       Reduction           Mean MB old / new

 Bbox                                   1.719             0.372             78.3%               89.71 / 27.95

 Exact intersection                     6.162             2.689             56.4%               409.08 / 158.38

 Features                               6.653             3.004             54.8%               445.14 / 168.39

 Highway filter                         3.168             1.043             67.1%               243.53 / 98.84



 Parquetry / HTTP 500 Mbps + 30 ms                    Baseline             Optimized               Reduction

 IDs median latency                                   4.135 s              1.007 s                 75.6%

 Geometry median latency                              10.803 s             3.823 s                 64.6%

 IDs mean cold payload                                108.46 MB            30.84 MB                71.6%

 Geometry mean cold payload                           516.56 MB            173.16 MB               66.5%


 Parquetry uses a custom HTTP RangeReader; its regional geometry projection includes ID, geometry
 and bbox, not tags. The recorded 144 paired timings all favor the optimized layout. DuckDB local
 NVMe geometry-heavy queries instead regress in elapsed time (intersection +27.1%, features
 +38.6%); the improvement is not universal.

 Source: OpenPlanetData GeoParquet Optimization Report v1.0, sections 4–6 (11 December 2026).




OpenPlanetData OSM | Read benchmark follow-up | December 2026                                                       2
```

## Page 3

```text
2. Published planet: DuckDB workload
 The 15 December runs use DuckDB 1.5.5 with four configured threads and a 4 GB memory limit,
 three measured repetitions and one warmup. The spatial workload covers 36 rectangles; feature and
 thematic workloads cover three and seven queries respectively. Timings below are median total
 milliseconds, including validation.

 Operation                   Queries            Trials per reader         DuckDB rows               DuckDB Arrow

 IDs                         36                 108                       955.5                     960.6

 Features                    3                  9                         1,389.3                   1,404.6

 Thematic                    7                  21                        1,314.6                   1,312.4


 Across these 276 measured trials, row and Arrow materialization have similar median latency. The
 feature projection includes osm_type, osm_id, geometry, bbox and tags. Spatial predicates use
 physical bbox overlap with finite/non-inverted bbox checks, not exact geometry intersection.

 Thematic query                                          Rows             DuckDB ms                 Arrow ms

 buenos-buildings                                        11483            1,254                     1,244

 buenos-secondary                                        649              1,357                     1,302

 london-boundaries                                       41               1,917                     1,910

 paris-railways                                          3054             1,632                     1,588

 patagonia-forests                                       0                988                       987

 sydney-hospitals                                        8                1,004                     981

 zurich-schools                                          116              1,315                     1,340


 Native DuckDB HTTP traffic was not hard-metered. These runs cannot establish actual transfer volume or cold-cache latency.




OpenPlanetData OSM | Read benchmark follow-up | December 2026                                                                 3
```

## Page 4

```text
3. Four reader configurations
 A smaller matched workload compares DuckDB rows, DuckDB Arrow, Parquetry development
 commit ffe7403e45c8df2f64ba283e9f1e7f37526d7c72 and Apache parquet-java 1.17.0. IDs cover
 Tandil, Buenos Aires and rural Patagonia (0.01-degree boxes); complete features cover Tandil only.
 Three measured repetitions follow one warmup.

 Reader                                      IDs median ms (n=9)                    Features median ms (n=3)

 duckdb                                      952.2                                  1,404.6

 duckdb-arrow                                918.9                                  1,415.2

 parquetry                                   35.3                                   313.2

 parquet-java                                49,762.4                               282,526.7



 ID query                         Rows        DuckDB ms         Arrow ms           Parquetry ms        Parquet-java ms

 buenos-aires-small               6264        952.2             927.8              77.0                97,057.4

 patagonia-rural-small            34          961.3             904.7              25.0                43,285.3

 tandil-small                     982         925.9             938.5              35.3                49,762.4


 Parquetry records 756 cache hits across ID trials and 297 across feature trials, with zero measured
 HTTP requests, transferred bytes, cache misses or bypasses. Its configured cache is 4 GiB, with a
 512 MiB maximum cacheable read. The measured timings therefore describe warm-cache access;
 initial population cost is excluded.

 The observed median ratio relative to DuckDB rows is about 27x for IDs and 4.5x for features. These
 are configuration-level ratios, not intrinsic reader speedups. Apache parquet-java does not have an
 equivalent measured cache configuration; its slow results should not be generalized to other
 integrations.

 All 48 measured trials completed; 36 comparisons against DuckDB matched row counts and identifier hashes, and feature
 content hashes where applicable.




OpenPlanetData OSM | Read benchmark follow-up | December 2026                                                            4
```

## Page 5

```text
4. Reproducibility and next steps
 Snapshot identity
 https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet
 ETag: "73e25d0a3734ca638003768218ee1342-5566"
 Manifest assurance: strong_etag_if_match_probe. The URL is mutable; future runs should verify the
 ETag before comparing results.

 Code and evidence
 OpenPlanetData optimization PR #15
 Reader benchmark repository
 Recorded repository SHA: 01a3a9f5ae2e4110fa6f4f742c776794faf994bf (dirty working tree). Exact
 local modifications and resolved snapshot dependencies are not fully pinned by this SHA.

 Evidence archives: OpenPlanetData_GeoParquet_Optimization_Report_v1.0.pdf; quick-01.tar.gz;
 features-3x.tar.gz; thematic-3x.tar.gz; openplanetdata-four-configs-comparison.zip (trial CSVs,
 manifests, plans and validation CSVs).

 Recommended follow-up

 • Measure the same query workload against an immutable previous planet snapshot, if available, to
 quantify actual planet-scale layout gains.

 • Measure cold and warm reads separately with equivalent cache budgets; record network bytes,
 requests, cache population cost and row-group selection.

 • Extend the matched workload to larger boxes, thematic filters, geographic jumps and concurrent
 requests.

 • Validate native Tileverse HTTP and GeoTools/GeoServer separately from the custom HTTP reader
 used here.

 Conclusion. Controlled regional evidence supports the physical layout change, and the published
 planet is demonstrably queryable at interactive times for the tested DuckDB workload. The cached
 Parquetry results show promising repeated-access performance. A matched cold-cache planet
 comparison remains necessary to quantify the full production improvement.




OpenPlanetData OSM | Read benchmark follow-up | December 2026                                        5
```
