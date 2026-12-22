# OpenPlanetData GeoParquet Optimization Report v1.0

Text transcription of the [sanitized derived PDF](derived/OpenPlanetData_GeoParquet_Optimization_Report_v1.0.pdf). Page layout retained in fenced blocks; historical report, not a new run.

## Page 1

```text
Optimizing the spatial layout of OpenPlanetData
 OSM GeoParquet
 Technical investigation and implementation report | Version 1.0 | 11 December 2026 | José Macchi |
 Contribution to OpenPlanetData OSM


 Executive summary
 The proposed change replaces lexicographic bounding-box ordering with Hilbert ordering of bounding-box
 centers, separating geometries whose bounding-box width or height exceeds one degree into a final partition
 of the sort order. It retains 122,880 rows per row group, ZSTD level 6, Parquet v2 and the existing logical
 schema.

   Metric                                             Baseline   Proposed       Reduction

   Argentina file (MB)                                1204.09    1086.09        9.8%

   Argentina candidate bytes (MB)                     401.54     132.43         67.0%

   Uruguay candidate bytes (MB)                       74.54      34.78          53.3%

   Argentina row groups                               80         80             0%


 The regional experiments demonstrate lower physical read amplification in two independent readers.
 DuckDB and Parquetry both transfer substantially fewer bytes over HTTP Range. Parquetry improves all 144
 paired query timings in the recorded quick run. DuckDB has a local elapsed-time regression for
 geometry-heavy operations, despite reduced CPU and memory usage. These are regional results, not a
 measured planet-scale speedup.


 Contribution status
 The author reports commit and push to feature/geoparquet-spatial-optimization in the fork. The staged
 change comprised three files, 23 insertions and six deletions. Upstream review, full DAG execution and
 planet-scale validation remain outstanding.


 Reading guide
 Sections 1–3: motivation, method and Uruguay experiments. Sections 4–6: Argentina, DuckDB and
 Parquetry. Sections 7–9: implementation, reproducibility and limitations. Appendix: source evidence and
 acceptance criteria.




OpenPlanetData OSM | Technical investigation | v1.0                                                            1
```

## Page 2

```text
1 Problem and design constraints
 OpenPlanetData publishes a planet-wide OSM GeoParquet snapshot intended for selective spatial access.
 A bounding-box predicate can reject row groups using the min/max statistics of the four nested bbox
 columns before decoding geometry or attributes. Ordering by xmin, ymin, xmax, ymax gives longitude
 priority; geographically distant objects at similar longitudes may share a row group, making latitude statistics
 broad and pruning ineffective.

 The original investigation reported 12,287 planet row groups, a median longitude span of approximately
 0.011 degrees and median latitude span of 124.59 degrees. A Tandil example reportedly retained 134
 groups, roughly 16.5 million candidate records. These historical diagnostic figures are retained as motivation
 only: the original planet footer artifact is not available in this report evidence set.


 Why Hilbert alone is insufficient
 A space-filling curve maps a two-dimensional location into a sortable scalar. Nearby centers tend to cluster,
 but a large geometry can have a center near small features while its bbox extends far beyond their local
 neighborhood. A single such record can expand the row-group envelope and make that group a candidate
 for many unrelated queries. Separating broad geometries reduces this contamination without changing
 membership or geometry.


 Scope and invariants
 No changes to OSM identifiers, tags, bbox values, geometry bytes, relation repair logic, latest-status filtering,
 output paths or publication semantics are intended. The physical row order changes, and consumers must
 not assume a stable previous order. No GeoParquet covering metadata changes are proposed. The
 large-object threshold is angular, not a physical distance; its effect varies with latitude.


 Production context
 The planet DAG builds ohsome-planet 1.3.1 in a Java 25 container and exports latest contributions through
 DuckDB Spatial. The inspected upstream workflow pins DuckDB v2.0.0, uses a 65 GB DuckDB memory limit
 and a 100 GiB container limit. Regional exports use a bbox prefilter and exact ST_Intersects against the
 boundary. The local experiments used DuckDB 1.4.4, not the upstream-pinned version.




OpenPlanetData OSM | Technical investigation | v1.0                                                                  2
```

## Page 3

```text
2 Experimental method
 Regional inputs were generated from Geofabrik OSM PBF extracts through the same ohsome-planet
 contribution workflow. The preparation script extracts the production SELECT projection and latest filter from
 the checkout, retaining the relation geometry handling. A common intermediate Parquet input is then
 exported into competing physical layouts. This avoids downloading the entire planet and isolates layout from
 logical content.


 Metrics and integrity
 For a query rectangle Q, a row group is a candidate when its maximum xmax is at least Q.xmin, minimum
 xmin is at most Q.xmax, maximum ymax is at least Q.ymin, and minimum ymin is at most Q.ymax.
 Candidate bytes sum compressed sizes of all column chunks in retained groups. This is a structural proxy,
 not a prediction of actual HTTP bytes: projection, page pruning, reader buffering and range coalescing affect
 transfer.

 Regional variants were checked with EXCEPT ALL in both directions using WKB geometry representation,
 row counts, GeoParquet metadata equality and presence of bbox statistics. Runtime query checks compare
 counts and order-independent hashes or checksums. Checksums are not cryptographic proofs, and the
 Parquetry projection does not include tags.


 Experiment progression
   Version             Purpose                                                Evidence

   0.1–0.2             Initial Hilbert comparison; regional PBF preparation   Monaco smoke test; Uruguay
                                                                              counterexample

   0.3                 12 layouts / 105 queries                               Uruguay report(1).json

   0.4                 65 layouts / 105 queries                               Uruguay report(2).json and
                                                                              ranking.csv

   0.5                 5 layouts / 550 queries                                Argentina report(3).json

   0.6                 Local and HTTP DuckDB, five layouts                    740 trials; report(4).json

   0.7                 Cold/warm, artificial latency, three layouts           666 trials; report(5).json

   0.8                 Two finalists, bandwidth pacing and profiling          444 trials; results-v8-quick.zip

   0.9                 Independent Java reader, Parquetry                     144 sessions; results-v9-quick-03.zip


 The Monaco smoke test was reported as 10,830 rows in one group, with about 3% file-size reduction. A
 single group cannot demonstrate spatial pruning. Its original standalone report is no longer present; the
 available report.json is the Uruguay comparison.




OpenPlanetData OSM | Technical investigation | v1.0                                                                   3
```

## Page 4

```text
3 Uruguay: failure, refinement and selection
 The first multi-group experiment exposed a counterexample to the initial hypothesis. Pure Hilbert reduced file
 size but made the Montevideo query retain more groups and more compressed data.

   Metric                                               Lexicographic              Pure Hilbert

   Rows                                                 1111286                    1111286

   Row groups                                           10                         10

   Montevideo candidate groups                          6                          9

   Candidate compressed MB                              75.19                      106.33

   File MB                                              129.16                     120.51


 Candidate bytes increased by 41.4% despite a 6.7% smaller file. This motivated large-geometry segregation
 rather than adopting Hilbert unconditionally. v0.3 compared baseline, Hilbert, Morton and Hilbert with large
 geometries last, at three row-group sizes. The best mean candidate result was 17.48 MB versus 74.55 MB
 for the original baseline (76.6% reduction).

 v0.4 expanded the search to 65 configurations, including baseline and Hilbert, large-last variants and size
 classes, thresholds of 0.1, 0.25, 0.5, 1 and 2 degrees, and target group sizes from 15,360 to 245,760. There
 were 100 grid queries and five named queries. All 65 variants passed the recorded integrity checks.

   Layout / target rows              Mean MB          P95 MB            File MB   Groups          Footer B

   Base / 122880                     74.54            119.67            129.16    10              9003

   H1 / 15360                        13.36            20.24             123.41    68              56541

   H1 / 30720                        16.99            29.62             121.94    37              31340

   H1 / 61440                        24.91            44.16             121.02    19              16654

   H1 / 122880                       34.78            59.44             120.41    10              9013


 The smallest groups maximize pruning but increase footer size and column chunks. The one-degree
 threshold was carried forward as a practical candidate, not a universal optimum. The 122,880-row
 configuration retained the original group count and reduced mean candidate bytes by 53.3%.




OpenPlanetData OSM | Technical investigation | v1.0                                                               4
```

## Page 5

```text
4 Argentina: larger-scale structural validation
 The Argentina extract contains 9,762,615 latest records. Five variants were evaluated across 110 query
 centers and five full bbox widths (0.01, 0.1, 0.5, 2 and 5 degrees), yielding 2,750 layout/query evaluations.
 Centers include Buenos Aires, Tandil, Córdoba, Rosario, Mendoza, Bariloche, Salta, Río Gallegos and rural
 Pampas and Patagonia. Grid sampling is not a national polygon mask or a production traffic distribution.

   Layout / rows                       File MB        Mean MB           P95 MB    Groups            Footer B

   Base / 122880                       1204.09        401.54            761.92    80                74647

   H1 / 15360                          1113.20        93.58             173.30    596               513588

   H1 / 30720                          1099.42        102.48            186.20    318               279033

   H1 / 61440                          1091.49        114.83            205.26    159               143313

   H1 / 122880                         1086.09        132.43            236.50    80                74013




 Scale sensitivity
   Full bbox width            Baseline mean MB                 Proposed mean MB         Reduction

   0.01                       333.39                           106.07                   68.2%

   0.1                        340.33                           107.17                   68.5%

   0.5                        362.06                           112.13                   69.0%

   2                          436.46                           136.59                   68.7%

   5                          558.39                           211.70                   62.1%


 At 122,880 rows, median row-group bbox span changes from 4.02 x 16.19 degrees to 2.57 x 1.78 degrees.
 File size falls by 9.8%, mean candidate bytes by 67.0%, and p95 candidate bytes by 69.0%. Footer size
 remains approximately 74 KB. The measured export time changes from 5.61 to 5.77 seconds (+2.8%); this is
 one regional run and excludes the upstream contribution-generation stage.

 All five variants report integrity passed, zero missing bbox statistics and equal GeoParquet metadata. The
 recorded geometry extent exceeds Argentina because the input contains broad objects; the report does not
 establish the cause of every outlying geometry. The final choice favors fewer HTTP requests and stable
 metadata over the maximum structural pruning of smaller groups.




OpenPlanetData OSM | Technical investigation | v1.0                                                              5
```

## Page 6

```text
5 DuckDB: actual reads and network sensitivity
 DuckDB 1.4.4 was used for local NVMe and localhost HTTP Range tests. The quick workload uses nine
 rectangles: Buenos Aires, Tandil and rural Patagonia at 0.01, 0.5 and 5 degrees. Operations include
 metadata, bbox count, exact geometry intersection, feature checksum including tags/bbox/WKB, and
 highway-tag filtering. v0.6 evaluated five layouts; v0.7 added cold/warm sessions and delay; v0.8 focused on
 the two finalists with aggregate payload pacing at 500 Mbps and 0 or 30 ms per-request delay.


 HTTP cold, 500 Mbps + 30 ms
   Operation                  Base s             H1 s    Time reduction     Mean MB base / H1

   bbox                       1.719              0.372   78.3%              89.71 / 27.95

   intersects                 6.162              2.689   56.4%              409.08 / 158.38

   features                   6.653              3.004   54.8%              445.14 / 168.39

   highway                    3.168              1.043   67.1%              243.53 / 98.84




 Local cold, NVMe
   Operation                  Base s             H1 s    Time reduction     Mean HTTP MB

   bbox                       0.022              0.010   56.7%              0.00 / 0.00

   intersects                 0.165              0.210   -27.1%             0.00 / 0.00

   features                   0.162              0.225   -38.6%             0.00 / 0.00

   highway                    0.098              0.055   44.2%              0.00 / 0.00


 The v0.8 run recorded 444 trials and no mismatches across 36 integrity keys. The optimized layout reduces
 HTTP payload by roughly 59–69% across the four spatial operations. For feature queries, mean requests fall
 from 166.8 to 66.2. The v0.6 comparison showed that smaller groups can reduce payload further while
 increasing request count and elapsed time; 122,880 is therefore a balanced choice.

 Local geometry-heavy queries are slower in elapsed time. Profiling shows lower CPU and buffer use, but
 does not establish the cause of the latency regression. Reduced parallelism is a hypothesis, not a
 demonstrated mechanism. Cold means the first query in a new process/session, not an evicted OS cache;
 warm is a repeat within the same session.




OpenPlanetData OSM | Technical investigation | v1.0                                                             6
```

## Page 7

```text
6 Parquetry: independent reader validation
 Parquetry was tested using the local 1.0-SNAPSHOT build associated with checkout
 ffe7403e45c8df2f64ba283e9f1e7f37526d7c72, Java 25 and Maven 3.9.12. The harness uses
 ParquetSource.read with physical bbox predicates and two projections: OSM type/id, and type/id plus
 geometry and bbox. A custom Java RangeReader supplies local positional reads or HTTP Range. It does
 not exercise the native Tileverse HTTP storage provider or GeoServer end-to-end.

 The run contains 144 JVM sessions, 144 opens and 288 cold/warm queries. All 18 integrity keys match; the
 optimized file is faster in all 144 paired read comparisons. The following medians are computed from the
 archived trials.csv, excluding open time.

   Mode Mbps/ms                        Projection          Base s               H1 s            Reduction

   local 0/0                           ids                 0.581                0.431           25.8%

   local 0/0                           geometry            0.990                0.622           37.2%

   http 0/0                            ids                 0.667                0.493           26.1%

   http 0/0                            geometry            1.205                0.836           30.6%

   http 500/0                          ids                 2.262                0.651           71.2%

   http 500/0                          geometry            9.098                3.205           64.8%

   http 500/30                         ids                 4.135                1.007           75.6%

   http 500/30                         geometry            10.803               3.823           64.6%




 HTTP payload and request count, cold, 500 Mbps + 30 ms
   Projection              Base MB                H1 MB             Reduction           Requests base / H1

   ids                     108.46                 30.84             71.6%               205.3 / 68.7

   geometry                516.56                 173.16            66.5%               239.6 / 80.1


 Opening metadata requires three HTTP requests for either layout; footer size is effectively unchanged.
 Warm geometry medians at 500 Mbps + 30 ms are approximately 10.94 s versus 3.80 s. The warm run still
 transfers data, so the improvement does not depend on a configured HTTP cache. Parquetry JVM memory
 was not measured.




OpenPlanetData OSM | Technical investigation | v1.0                                                          7
```

## Page 8

```text
7 Implementation and integration
 The final patch introduces a shared helper and applies the same physical ordering to planet and regional
 exports. The SQL below is the actual helper expression from the v1.0 archive, with the threshold expanded.
 Null Hilbert keys sort last; OSM type and ID break ties.

 ORDER BY
   CASE WHEN greatest(bbox.xmax-bbox.xmin,
                      bbox.ymax-bbox.ymin) > 1
        THEN 1 ELSE 0 END,
   ST_Hilbert(
     ST_Point((bbox.xmin+bbox.xmax)/2.0,
              (bbox.ymin+bbox.ymax)/2.0),
     ST_Extent(ST_MakeEnvelope(-180,-90,180,90))
   ) NULLS LAST, osm_type, osm_id

 FORMAT PARQUET, CODEC 'zstd',
 COMPRESSION_LEVEL 6, PARQUET_VERSION v2,
 ROW_GROUP_SIZE 122880


   File                                               Change

   workflows/planet_geoparquet_dag.py                 Import helper, replace ORDER BY, explicit row group size,
                                                      preserve_insertion_order=true.

   workflows/utils/osm_subsets.py                     Import helper, explicitly sort regional outputs, set row group size,
                                                      update documentation.

   workflows/utils/geoparquet_layout.py               Shared threshold, global Hilbert bounds and row group size.


 The global bounds make keys comparable across extracts. The threshold is strict (>1 degree); geometries
 exactly one degree wide or high remain in the ordinary partition. The final group boundary may contain both
 ordinary and large objects: this is a sort partition, not a separate physical file or guaranteed row-group
 boundary.

 The explicit regional sort adds work compared with inheriting the planet order. Its runtime and spill costs
 have not been measured in the actual regional DAG. The shared helper import and SQL interpolation must
 be verified in the deployed Airflow environment.




OpenPlanetData OSM | Technical investigation | v1.0                                                                          8
```

## Page 9

```text
8 Reproduction protocol
 Use the archived validation bundles, a patched OpenPlanetData checkout, Docker, Python/PyArrow,
 DuckDB CLI with Spatial and Java/Maven for Parquetry. Preserve input PBF hashes, exact source commits,
 dependency versions and output hashes in future runs. The historical PBF download URLs use latest
 snapshots, so rerunning them today may produce different records.


 Generate Argentina variants (v0.5)
 REPO="<WORKSPACE>/openplanetdata-osm" \
 DUCKDB=/usr/local/bin/duckdb WORK=/path/data-ar \
 OUT=/path/results-ar-v5 MEMORY=48GB JAVA_HEAP=32g \
 THREADS=8 bash run_v5.sh

 Copy the baseline and Hilbert large-last 122880 Parquet files to NVMe for read benchmarks. Retain the v0.5
 report.json as the query definition source. The original machine had 125 GiB RAM; generation used an
 external HDD and reads used local NVMe.


 DuckDB v0.8 quick run
 FILES=/path/argentina QUERIES=/path/report.json \
 OUT=/path/results-v8 DUCKDB=/usr/local/bin/duckdb \
 MEMORY=48GB THREADS=8 MODE=quick REPEATS=1 \
 RATES=500 DELAYS=0,30 bash run_v8.sh



 Parquetry v0.9 quick run
 FILES=/path/argentina QUERIES=/path/report.json \
 OUT=/path/results-v9 bash run_v9.sh

 The original v0.9 ZIP requires the following local fixes before execution: install Parquetry dependencies and
 catalog modules with -DskipTests (not -Dmaven.test.skip=true); remove the unused tileverse-storage-s3
 dependency from java/pom.xml; replace getFloat(p) with getDouble(p) and Float.floatToIntBits with
 Double.doubleToLongBits in LayoutBench.java. The archived Java predicate uses FloatVal query bounds;
 these are rounded to float precision, so cross-engine boundary equivalence is not established. Both
 Parquetry layouts use identical predicates.




OpenPlanetData OSM | Technical investigation | v1.0                                                              9
```

## Page 10

```text
9 Limitations and upstream acceptance
 The evidence supports proposing the physical layout change, not asserting a production-wide guarantee.
 The planet-scale external sort may require different spill space, memory and wall time; the 12-hour workflow
 budget must be checked. The upstream DuckDB version differs from the benchmark version. The regional
 extract workflow is not the same as extracting regional subsets from the full planet.

 Network tests use localhost HTTP Range and application-level aggregate payload pacing, not real TCP
 latency or Cloudflare R2. Logged bytes are response payload, not wire traffic; phase attribution may race
 with request completion. The quick runs have one repetition per scenario, and the sampled locations are not
 representative of every global workload. No confidence intervals are claimed. Local DuckDB geometry
 latency regresses; Parquetry memory and native storage integration are unmeasured.

 The local Parquetry Maven artifacts showed older timestamps for some core/catalog jars even after
 installation. The checkout hash is known, but a clean rebuild and artifact hashes are required to establish
 exact binary provenance. The original planet diagnostic and Monaco smoke-test artifacts are not included in
 the available evidence.


 Recommended acceptance gates
   Gate                        Required verification

   Correctness                 Compare complete record multisets, schema, geometry encoding and metadata; verify
                               unique OSM type/id.

   Integration                 Run planet and regional SQL with pinned DuckDB; verify Airflow imports and output
                               ordering.

   Resources                   Measure peak RAM, temporary disk, wall time and output size at planet scale; confirm
                               workflow budget.

   Remote access               Repeat representative queries against actual R2 using DuckDB and native
                               Parquetry/GeoServer storage.

   Repeatability               Pin PBF and dependency hashes; repeat randomized runs and report dispersion.

   Rollout                     Publish a staging artifact, compare against current output, retain rollback path before
                               replacing latest.


 Recommendation: submit the small patch with this report as supporting evidence and request upstream
 staging validation. Keep covering metadata, schema changes and further reader optimizations outside this
 PR.




OpenPlanetData OSM | Technical investigation | v1.0                                                                      10
```

## Page 11

```text
A Evidence inventory and interpretation
   Artifact                                           Role

   report.json                                        Uruguay initial baseline vs pure Hilbert

   report(1).json                                     Uruguay 12-layout sweep

   report(2).json; ranking.csv                        Uruguay 65-layout sweep

   report(3).json                                     Argentina five-layout sweep and query definitions

   report(4).json; report(5).json                     DuckDB v0.6 and v0.7 summaries

   results-v8-quick.zip                               DuckDB trials, HTTP requests, operator profiles and integrity

   results-v9-quick-03.zip                            Parquetry trials, HTTP requests and integrity

   geoparquet-validation-v0.3–v0.9.zip                Experiment scripts and methodology

   openplanetdata-osm-delta-v1.0.zip                  Final implementation helper and installer


 The numeric tables in this report were recomputed from the available JSON/CSV artifacts. Historical context,
 environment details and commit/push status come from the development discussion. No independent
 full-planet execution or remote repository verification was performed for this report. The evidence archives
 are not embedded in the PDF; distribute them alongside the report for independent reproduction.


 Project references
 OpenPlanetData OSM: https://github.com/openplanetdata/openplanetdata-osm

 ohsome-planet: https://github.com/GIScience/ohsome-planet

 Parquetry: https://github.com/tileverse-io/parquetry

 Geofabrik extracts: https://download.geofabrik.de/

 DuckDB: https://duckdb.org/ | GeoParquet: https://geoparquet.org/


 Conclusion
 The contribution is not simply the use of a Hilbert curve. The decisive result is the combination of spatial
 clustering, segregation of broad geometries and preservation of the original row-group scale. The negative
 Uruguay result and the request-count tradeoff explain why this particular configuration was selected. Two
 independent readers confirm substantially reduced remote read amplification in the regional workloads
 tested.




OpenPlanetData OSM | Technical investigation | v1.0                                                                   11
```
