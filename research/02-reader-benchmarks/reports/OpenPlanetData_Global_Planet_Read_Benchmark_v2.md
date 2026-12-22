# OpenPlanetData Global Planet Read Benchmark v2

Text transcription of the [original PDF](original/OpenPlanetData_Global_Planet_Read_Benchmark_v2.pdf). Page layout retained in fenced blocks; historical report, not a new run.

## Page 1

```text
OPENPLANETDATA / TECHNICAL BENCHMARK / 16 DECEMBER 2026



 Global OSM planet
 Remote read benchmark
 Four reader configurations on a single 186.76 GB GeoParquet file.


 Executive summary
 The published global planet supports selective remote access without downloading the entire dataset.
 All four reader configurations successfully returned consistent results. DuckDB (row and Arrow APIs)
 and Parquetry demonstrated interactive response times under the tested conditions, opening
 opportunities for efficient on-demand geospatial applications. Apache parquet-java also completed the
 workload, but its tested configuration was substantially slower.


 1. Dataset and scope
 Property                             Value


 Input                                Full published OpenPlanetData OSM planet


 Size                                 186,757,488,876 bytes (186.76 GB)


 Layout                               Optimized spatial ordering, PR #15


 Previous planet size (reported)      205.8 GB; 9.3% size reduction


 Snapshot date                        15 December 2026, 05:07:48 UTC


 All results use the global file over HTTPS. No regional extracts or regional optimization experiments are included. The
 reported size reduction is not a measured old-versus-new latency improvement.


 2. Matched workload
 Three spatial windows (0.01 degrees) for identifier queries and one window for complete features. Each
 configuration ran one warmup followed by three measured repetitions per query. The matched workload
 contains 48 measured trials: 36 ID trials and 12 feature trials. Spatial selection uses physical bbox
 overlap, not exact geometry intersection.




OpenPlanetData OSM | Global planet read benchmark                                                                          1
```

## Page 2

```text
GLOBAL PLANET / FOUR-READER COMPARISON


 3. Measured read performance
 Reader                       IDs median            IDs min–max             Features median         Features min–max


 DuckDB rows                  0.952 s               0.910–1.244 s           1.405 s                 1.380–1.420 s


 DuckDB Arrow                 0.919 s               0.890–1.061 s           1.415 s                 1.413–1.513 s


 Parquetry                    0.035 s               0.024–0.093 s           0.313 s                 0.308–0.379 s


 Apache parquet-java          49.762 s              40.039–100.644 s        282.527 s               273.991–300.057 s


 Nine ID trials and three feature trials per reader. Elapsed times include result validation. Parquetry uses a warm custom
 HTTP range cache; these are configuration-level results, not isolated engine speed comparisons.


 4. Practical interpretation
 Reader                       Observed suitability and trade-offs


 DuckDB rows                  Interactive selective queries; convenient SQL and row-oriented consumption.


 DuckDB Arrow                 Interactive selective queries; columnar output suitable for downstream analytical processing.


 Parquetry                    Subsecond repeated access with a warm cache; promising for JVM-based interactive
                              services.


 Apache parquet-java          Correct remote access demonstrated; tested latency is not interactive. Equivalent cache and
                              I/O tuning remain to be evaluated.




 5. Correctness across readers
 All 48 measured trials completed. All 36 comparisons against the DuckDB reference matched row
 counts and identifier hashes, as well as feature content hashes where applicable. Complete features
 include osm_type, osm_id, geometry, bbox and tags.


 6. Cache and network evidence
 Parquetry recorded 756 cache hits for IDs and 297 for complete features, with zero measured HTTP
 requests or transferred bytes in the measured trials. Its configured cache was 4 GiB, with a 512 MiB
 maximum cacheable read. Initial cache population was excluded. Equivalent network counters were
 unavailable for the other configurations; zero traffic cannot be inferred for them.




OpenPlanetData OSM | Global planet read benchmark                                                                             2
```

## Page 3

```text
GLOBAL PLANET / EXTENDED WORKLOAD AND CONCLUSIONS


 7. Extended global-file workload
 A broader workload was executed using the two DuckDB APIs: 36 spatial windows across 12 locations
 and three window sizes, three complete-feature queries and seven thematic queries. These results
 supplement, rather than replace, the matched four-reader comparison.

 Operation                            Trials per API      DuckDB rows median             DuckDB Arrow median


 Spatial IDs                          108                 0.956 s                        0.961 s


 Complete features                    9                   1.389 s                        1.405 s


 Thematic queries                     21                  1.315 s                        1.312 s


 276 measured trials in total. Thematic queries include buildings, roads, railways, boundaries, forests,
 hospitals and schools.


 8. Reproducibility and limitations
 DuckDB 1.5.5 (four configured threads, 4 GB memory limit); Parquetry development commit
 ffe7403e45c8df2f64ba283e9f1e7f37526d7c72; Apache parquet-java 1.17.0. The benchmark working
 tree was dirty and snapshot dependencies are not fully pinned. The mutable planet URL was checked
 using a strong ETag If-Match probe.

 ETag: 73e25d0a3734ca638003768218ee1342-5566

 Next steps: matched cold/warm tests with equivalent cache budgets, HTTP request and byte counters,
 broader four-reader thematic and concurrent workloads, and an immutable previous planet snapshot for
 direct layout comparisons.


 9. Conclusion
 Both DuckDB and Parquetry are viable candidates for interactive access to the global OSM
 planet under the measured conditions. DuckDB offers approximately one-second selective queries
 and flexible SQL access; Parquetry offers subsecond repeated reads with a warm cache. These
 complementary approaches can enable more efficient on-demand consumption of global geospatial
 data, avoiding full-file downloads and reducing the need for pre-extracted datasets. All four
 configurations establish functional remote access and consistent results; Apache parquet-java requires
 further optimization before interactive use can be claimed.

 Sources: OpenPlanetData PR #15 · Benchmark repository. Evidence: quick-01, features-3x, thematic-3x and four-configs
 comparison archives.




OpenPlanetData OSM | Global planet read benchmark                                                                       3
```
