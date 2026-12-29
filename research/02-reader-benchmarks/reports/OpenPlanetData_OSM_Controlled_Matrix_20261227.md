# OpenPlanetData OSM controlled profile matrix — A5 evidence report

**Status:** Full 252-job matrix completed; derived report from one pinned
snapshot. **Run window:** 2026-12-27T18:42:04Z to 2026-12-28T04:52:08Z
(36,600.7 s, about 10 h 10 min).

This report records the A5 validation evidence for the controlled profile
matrix: per-window and per-workload p50/p95 latency, server requests and bytes,
overfetch, cache counters, and separated cold-first-pass, repeat-cache-off and
warm-repeat phases. It is derived from the single complete matrix directory
`opd-osm-matrix-full-20261227T184204Z`; no historical or partial-matrix rows are
pooled with it.

**Companion derived tables** (in
[`../evidence/runs/openplanetdata-osm-controlled-matrix-20261227/`](../evidence/runs/openplanetdata-osm-controlled-matrix-20261227/README.md)):

- [`summary.csv`](../evidence/runs/openplanetdata-osm-controlled-matrix-20261227/summary.csv) — 504 rows: one per job and phase.
- [`windows.csv`](../evidence/runs/openplanetdata-osm-controlled-matrix-20261227/windows.csv) — 6,984 rows: one per job phase and workload window.
- [`retries.csv`](../evidence/runs/openplanetdata-osm-controlled-matrix-20261227/retries.csv) — 13 discarded cache-contaminated attempts.

## 1. Dataset, source and execution conditions

| Item | Value |
|---|---|
| Dataset URL | `https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet` |
| Pinned snapshot | size `187,145,348,219` bytes; ETag `"9e70c356266ae26affcdd00b1ee7d3b9-5578"`; Last-Modified `Sun, 27 Dec 2026 04:29:09 GMT` |
| Snapshot assurance | Strong-ETag `If-Match` pre/post probes; one matrix-pinned snapshot passed to every job; all 252 run snapshots match |
| Benchmark repository | `geoparquet-reader-engine-benchmark`, commit `de2ae8272b18de80d6e60166ffe87a58dc897c5a`, working tree dirty (`repo_dirty=true`) |
| Readers | DuckDB 1.5.5 (rows and Arrow materialization), Parquetry `ffe7403e45c8df2f64ba283e9f1e7f37526d7c72`, parquet-java 1.17.0 |
| Runtime | Python 3.13.11; Linux 6.8.0-149-generic x86_64, glibc 2.35 |
| Matrix shape | 252 jobs = 7 workloads x 2 operations (`ids`, `features`) x 18 configuration arms |
| Execution | 3 independent jobs concurrently, independent controlled server/reader per job, disjoint CPU affinity sets; 4 threads; 4 GB memory limit; 0 warmups; 3 repeats; 1,800 s per-query timeout; 512 GiB cumulative client transfer budget per job |
| Controlled server | Localhost HTTP Range proxy per job; synthetic 30 ms latency / 500 Mbps; 64 GiB shared disk upstream block cache; clean-row cache fairness enforced, up to 2 warm retries |
| Total matrix client traffic | 844,056 server HTTP GET requests; 4,287,472,439,818 bytes requested and transferred across included measured trials (about 4.29 TB); zero origin requests in included measured rows |

**Provenance caveat:** the benchmark working tree was dirty at run time because
the A0-A5 implementation changes were not committed. The recorded commit
identifies the base revision, not the exact executed source tree.

**Status updated 29 December 2026:** the benchmark implementation has since
been committed and published on `main` through
[`4fe30c7`](https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark/commit/4fe30c7ff0d3fdb0436ff7a8288e0f1d59f6e131)
(PR #6); Spanish documentation was subsequently aligned in `7432cd7` (PR #7).
The implementation is no longer awaiting a commit. This later checkpoint does
not retrospectively identify the exact dirty source tree used during the run;
that historical provenance limitation remains. A new run would only be needed
if evidence produced from a clean, identified revision is required.

## 2. Workloads, profiles and matrix dimensions

| Workload | Windows | Coverage and purpose |
|---|---:|---|
| `smoke` | 3 | Bounded correctness/regression windows in Buenos Aires, Tandil and Patagonia. |
| `spatial` | 36 | 12 regions x 3 window widths; spatial-pruning and width comparison. |
| `thematic` | 7 | Tag themes (buildings, roads, schools, hospitals, railways, forests, administrative boundaries). |
| `jumps` | 6 | Distant-region jumps and return probe across Tandil, Buenos Aires, Zurich, Sydney and Tokyo. |
| `cache-probe` | 1 | Single Tandil location repeated to probe cache behavior. |
| `tiles-500` | 22 | 500 m ground-square tiles: 9 locations bbox-only plus 13 tag-filtered queries on the same bbox. |
| `tiles-250` | 22 | 250 m ground-square tiles: same 9 locations and 13 tag-filtered queries. |

The 18 configuration arms per workload/operation are: DuckDB rows, DuckDB
Arrow and parquet-java across 3 cache profiles each (9 jobs), plus Parquetry
across 3 cache profiles x 3 transport profiles (9 jobs). Cache profiles are:

- `cache-off` (`matched-profile`): explicit engine cache disabling; DuckDB
  disables external file, HTTP metadata and Parquet metadata caches and uses
  `VALIDATE_ALL`; Parquetry cache off.
- `cache-on` (`matched-profile`): explicit caches enabled; DuckDB enables
  external file, HTTP metadata and Parquet metadata caches with
  `NO_VALIDATION`; Parquetry bounded cache on (2 GiB cache, 512 MiB max cacheable
  read).
- `native-default` (`native-default` configuration-comparison arm): DuckDB
  receives no cache `SET` statements; Parquetry uses its adapter default bounded
  cache (recorded values 2 GiB / 512 MiB, same effective bounds as `cache-on`).

Parquetry transports are `single-sequential`, `coalesced` and
`coalesced-parallel-8`. DuckDB (rows and Arrow) uses fixed
`duckdb-httpfs-native`; parquet-java uses fixed `parquet-java-single-range`.
DuckDB Arrow is an additional materialization configuration, not a separate
engine. Parquet-java does not implement an engine cache in this matrix, so its
`cache-off`/`cache-on` arms differ only as labels/repeats (identical transfer
bytes and no warm speed-up).

**Phase and metric semantics:**

- `cold-first-pass` is repeat 0 with fresh reader/engine caches; the shared
  upstream server cache is warm, with zero origin fetches in measured phases.
  It is not a globally cold network/CDN test. With `cache-on` or
  `native-default`, caching can already help across windows within the first
  pass.
- `repeat-cache-off` holds the later repeats of cache-off jobs; cache remains
  disabled.
- `warm-repeat` holds the later repeats of cache-on/native-default jobs.
- Latencies are `total_ms` (read/materialize plus result validation). `p50` is
  the median over the samples in the row; `p95` is the descriptive percentile.
  Small-sample percentiles are descriptive only. Summary rows aggregate all
  measured trials of an operation across the workload's windows; per-window
  rows are in `windows.csv`.
- Server-requested/transferred bytes are authoritative controlled-server
  counters. `overfetch_bytes` is the engine/transport metric as recorded; it is
  distinct from read amplification relative to retained rows.

## 3. Execution integrity and correctness

| Check | Result |
|---|---|
| Completed jobs / planned jobs | 252 / 252 (`partial=false`) |
| Failures | 0 |
| Measured trial rows | 10,476 total: 3,492 cold-first-pass, 2,328 repeat-cache-off, 4,656 warm-repeat |
| Cross-run validation comparisons | 9,894; 9,894 matches, 0 mismatches |
| Row count, ID hash, content hash mismatches | 0 / 0 / 0 |
| Snapshot mismatches | 0; all runs match the pinned snapshot |
| Upstream-cache mismatches / unclean comparisons | 0 / 0; fairness `enforced` |
| Contaminated or unaccounted measured rows in final matrix | 0 / 0 |
| Contaminated attempts archived and retried | 13 attempts in `attempts/cache-contaminated/`; all retried to clean within the allowed 2 retries |
| Validation file | `matrix-validation.csv` (external to this repository copy) |

The 13 discarded attempts were early cache-off jobs (DuckDB and Parquetry) whose
measured rows saw origin misses before the shared upstream cache was fully
warmed. They were archived with their manifests and trial tables and retried
from fresh reader caches; only the final clean attempts contribute to this
report (see Appendix B).

## 4. Cold-first-pass results (cache-off, matched profile)

Fresh reader caches with explicit engine caches disabled. Values are per-job
median `total_ms` across all measured trials of that workload and operation
(ms); `-` is not applicable. DuckDB Arrow rows have separate timings but share
DuckDB's server byte and request counts.

**p50 latency, `ids` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 1511 | 2817 | 2431 | 1601 | 1963 | 2518 | 2200 |
| DuckDB Arrow | 1525 | 2003 | 2797 | 1624 | 1691 | 2258 | 2501 |
| Parquet-java | 2532 | 3869 | 4475 | 3717 | 2464 | 4881 | 4790 |
| Parquetry (single-sequential) | 1106 | 1700 | 3059 | 1661 | 1269 | 2866 | 2838 |
| Parquetry (coalesced) | 807 | 967 | 1518 | 973 | 914 | 1417 | 1400 |
| Parquetry (coalesced-parallel-8) | 815 | 857 | 1659 | 776 | 609 | 1309 | 1276 |

**p50 latency, `features` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 12648 | 21256 | 5215 | 16205 | 12340 | 6032 | 4220 |
| DuckDB Arrow | 12684 | 20757 | 5943 | 16256 | 11676 | 5542 | 4654 |
| Parquet-java | 22390 | 29744 | 26933 | 25163 | 22284 | 37546 | 37184 |
| Parquetry (single-sequential) | 15601 | 18097 | 18527 | 17440 | 15604 | 26057 | 26070 |
| Parquetry (coalesced) | 14933 | 17032 | 16954 | 16185 | 14527 | 23618 | 23516 |
| Parquetry (coalesced-parallel-8) | 14933 | 16934 | 16859 | 16096 | 14418 | 23489 | 23373 |

**Descriptive p95 latency, `ids` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 1660 | 9587 | 4697 | 2849 | 1963 | 3798 | 3446 |
| DuckDB Arrow | 1718 | 7990 | 5082 | 2869 | 1691 | 3460 | 3757 |
| Parquet-java | 3872 | 10412 | 10293 | 7782 | 2464 | 7534 | 7437 |
| Parquetry (single-sequential) | 1681 | 5591 | 7175 | 3477 | 1269 | 4989 | 4906 |
| Parquetry (coalesced) | 939 | 3279 | 3653 | 2234 | 914 | 2522 | 2435 |
| Parquetry (coalesced-parallel-8) | 822 | 3175 | 3441 | 1830 | 609 | 2354 | 2298 |

**Descriptive p95 latency, `features` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 13980 | 67669 | 22942 | 37289 | 12340 | 35650 | 34057 |
| DuckDB Arrow | 12745 | 57854 | 23883 | 35166 | 11676 | 34505 | 34819 |
| Parquet-java | 25166 | 69471 | 60507 | 53139 | 22284 | 54852 | 54831 |
| Parquetry (single-sequential) | 16901 | 42321 | 42371 | 37680 | 15604 | 38534 | 38486 |
| Parquetry (coalesced) | 15624 | 39344 | 38570 | 35426 | 14527 | 35546 | 35375 |
| Parquetry (coalesced-parallel-8) | 15781 | 38859 | 37946 | 35189 | 14418 | 35247 | 35080 |

**Cold-first-pass observations:**

- For `ids`, Parquetry `coalesced` and `coalesced-parallel-8` have the lowest
  per-workload medians (roughly 0.61-1.66 s across workloads), ahead of DuckDB
  rows/Arrow (1.51-2.82 s) and parquet-java (2.46-4.88 s). Parquetry
  `single-sequential` is slower than its coalesced variants because it issues
  many more HTTP requests.
- For `features`, DuckDB rows and Arrow complete smoke/thematic/tile queries in
  roughly 4.2-12.6 s and spatial/jumps queries in 16-21 s; Parquetry coalesced
  takes roughly 14.5-23.6 s; parquet-java takes roughly 22.3-37.5 s. Complete
  feature queries are dominated by window content and wide payloads, not just
  reader setup.
- Coalescing cuts HTTP requests by roughly 3-7x for `ids` and 4-4.5x for
  `features` versus Parquetry `single-sequential` (for example spatial IDs: 57
  vs 172 requests per query) without increasing bytes or overfetch.
  `coalesced-parallel-8` often improves
  latency slightly over `coalesced` on wide windows (for example tiles-500 IDs:
  1,309 vs 1,417 ms) while keeping the same request/byte totals in this matrix.

## 5. Warm behavior (cache-on)

Fresh engine caches on repeat 0; `warm-repeat` reports the two later measured
repeats. Warm and cold rows are not pooled.

**Warm-repeat p50 latency, `ids` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 350 | 410 | 504 | 371 | 354 | 476 | 468 |
| DuckDB Arrow | 177 | 207 | 506 | 378 | 350 | 466 | 225 |
| Parquet-java | 2044 | 3582 | 5006 | 3380 | 2234 | 4724 | 4649 |
| Parquetry (single-sequential) | 53 | 151 | 239 | 73 | 78 | 129 | 116 |
| Parquetry (coalesced) | 40 | 107 | 241 | 76 | 74 | 117 | 120 |
| Parquetry (coalesced-parallel-8) | 41 | 109 | 251 | 70 | 73 | 137 | 126 |

**Warm-repeat p50 latency, `features` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 1160 | 8469 | 1022 | 5877 | 1169 | 1344 | 1372 |
| DuckDB Arrow | 686 | 6638 | 895 | 6594 | 1217 | 1791 | 1068 |
| Parquet-java | 22124 | 26069 | 28922 | 25037 | 21733 | 41695 | 36938 |
| Parquetry (single-sequential) | 561 | 7376 | 10474 | 6096 | 348 | 9515 | 9540 |
| Parquetry (coalesced) | 424 | 6298 | 8588 | 5699 | 419 | 8558 | 10249 |
| Parquetry (coalesced-parallel-8) | 383 | 6996 | 8303 | 5575 | 354 | 8233 | 10174 |

**Warm-repeat descriptive p95 latency, `ids` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 366 | 2683 | 664 | 403 | 356 | 596 | 602 |
| DuckDB Arrow | 191 | 1771 | 664 | 406 | 354 | 603 | 309 |
| Parquet-java | 3567 | 10217 | 13329 | 6918 | 2265 | 7456 | 7407 |
| Parquetry (single-sequential) | 118 | 1587 | 776 | 148 | 104 | 341 | 282 |
| Parquetry (coalesced) | 102 | 1034 | 769 | 157 | 100 | 303 | 290 |
| Parquetry (coalesced-parallel-8) | 92 | 1060 | 803 | 132 | 92 | 314 | 289 |

**Warm-repeat descriptive p95 latency, `features` (ms)**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 2374 | 49728 | 1742 | 13624 | 1218 | 22869 | 18612 |
| DuckDB Arrow | 1513 | 41130 | 1835 | 13551 | 1233 | 20119 | 17242 |
| Parquet-java | 24019 | 61575 | 67222 | 52658 | 21905 | 59447 | 54332 |
| Parquetry (single-sequential) | 738 | 23663 | 17749 | 14482 | 384 | 17430 | 17164 |
| Parquetry (coalesced) | 576 | 20895 | 15389 | 12625 | 499 | 16074 | 15386 |
| Parquetry (coalesced-parallel-8) | 511 | 22495 | 16851 | 12167 | 374 | 15536 | 15299 |

**Cache-on cold-first-pass p50 latency, `ids` / `features` (ms)**

<details>
<summary>Show cold-first-pass cache-on tables</summary>

`ids`:

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 968 | 1154 | 2308 | 1491 | 1969 | 1126 | 1118 |
| DuckDB Arrow | 783 | 919 | 2298 | 1475 | 1979 | 1117 | 873 |
| Parquet-java | 2735 | 3768 | 6541 | 3753 | 2465 | 4779 | 5053 |
| Parquetry (single-sequential) | 1217 | 817 | 2710 | 1305 | 1072 | 889 | 868 |
| Parquetry (coalesced) | 774 | 509 | 1774 | 836 | 600 | 628 | 586 |
| Parquetry (coalesced-parallel-8) | 646 | 468 | 1662 | 669 | 608 | 601 | 552 |

`features`:

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 4120 | 9864 | 5619 | 11287 | 12357 | 994 | 721 |
| DuckDB Arrow | 3393 | 6645 | 5634 | 11116 | 12403 | 847 | 566 |
| Parquet-java | 22368 | 26447 | 29991 | 25270 | 22527 | 41391 | 37511 |
| Parquetry (single-sequential) | 2972 | 9364 | 17392 | 11849 | 15486 | 8681 | 10348 |
| Parquetry (coalesced) | 2143 | 7639 | 16656 | 10132 | 14556 | 12118 | 8850 |
| Parquetry (coalesced-parallel-8) | 2202 | 7977 | 16036 | 10064 | 14443 | 9718 | 10078 |

</details>

**Warm/cache observations:**

- With `cache-on` warm repeats, Parquetry finishes ID workloads in roughly
  40-251 ms median and DuckDB in roughly 177-506 ms; parquet-java remains at
  roughly 2.0-5.0 s because it re-fetches the same bytes each pass. Warm ID
  transfers are zero bytes for DuckDB and Parquetry, while parquet-java still
  transfers 22-104 MB per query.
- Complete-feature warm repeats still transfer data when the requested payload
  exceeds cache bounds: spatial/thematic/jumps/tile features transfer roughly
  200-500 MB per query for DuckDB and Parquetry, while smoke/cache-probe
  features fit and transfer zero bytes. Parquetry cache counters show hits and
  misses consistent with partial cache reuse (Section 6).
- Enabling caching changes the first pass as well: `cold-first-pass` under
  `cache-on` is not interchangeable with `cache-off` cold-first-pass (for
  example DuckDB features tiles-500 p50 is about 0.99 s vs 6.03 s). Keep the
  two arms separate.
- `native-default` DuckDB results (no explicit cache `SET` statements) and
  repeat-cache-off results are listed in Appendix A. For Parquetry,
  `native-default` resolves to the same 2 GiB / 512 MiB bounded cache as
  `cache-on`; its separate tables therefore describe the same effective cache
  configuration with a different label, not an independent cache arm.

## 6. Requests, bytes, overfetch and cache counters

Each cell below is **mean server-requested MB per query / mean HTTP GET requests
per query** for the summarized phase. Requested bytes equal transferred bytes in
all included rows; no transfer-budget abort occurred.

**Cold-first-pass, cache-off, `ids`**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 30.3 / 58 | 71.0 / 142 | 98.3 / 183 | 53.8 / 110 | 22.0 / 43 | 80.4 / 153 | 79.1 / 150 |
| DuckDB Arrow | 30.3 / 58 | 71.0 / 142 | 98.3 / 183 | 53.8 / 110 | 22.0 / 43 | 80.4 / 153 | 79.1 / 150 |
| Parquet-java | 30.8 / 30 | 71.3 / 63 | 103.5 / 38 | 54.2 / 51 | 22.3 / 24 | 92.2 / 35 | 90.8 / 35 |
| Parquetry (single-sequential) | 18.1 / 72 | 58.6 / 172 | 90.8 / 256 | 41.6 / 134 | 9.7 / 54 | 70.8 / 212 | 69.6 / 209 |
| Parquetry (coalesced) | 18.1 / 24 | 58.6 / 57 | 90.8 / 37 | 41.6 / 45 | 9.7 / 18 | 70.8 / 44 | 69.6 / 43 |
| Parquetry (coalesced-parallel-8) | 18.1 / 24 | 58.6 / 57 | 90.8 / 37 | 41.6 / 45 | 9.7 / 18 | 70.8 / 44 | 69.6 / 43 |

**Cold-first-pass, cache-off, `features`**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 642.8 / 66 | 1165.2 / 168 | 219.7 / 187 | 983.6 / 128 | 569.6 / 48 | 588.7 / 164 | 579.7 / 161 |
| DuckDB Arrow | 642.8 / 66 | 1165.2 / 168 | 219.7 / 187 | 983.6 / 128 | 569.6 / 48 | 588.7 / 164 | 579.7 / 161 |
| Parquet-java | 920.9 / 121 | 1381.4 / 188 | 1532.2 / 207 | 1204.0 / 162 | 883.1 / 116 | 1528.3 / 206 | 1506.5 / 203 |
| Parquetry (single-sequential) | 908.2 / 108 | 1368.8 / 258 | 1519.6 / 288 | 1191.4 / 201 | 870.5 / 81 | 1515.7 / 265 | 1493.9 / 260 |
| Parquetry (coalesced) | 908.2 / 24 | 1368.8 / 60 | 1519.6 / 69 | 1191.4 / 45 | 870.5 / 18 | 1515.7 / 63 | 1493.9 / 62 |
| Parquetry (coalesced-parallel-8) | 908.2 / 24 | 1368.8 / 60 | 1519.6 / 69 | 1191.4 / 45 | 870.5 / 18 | 1515.7 / 63 | 1493.9 / 62 |

**Warm-repeat, cache-on, `ids`**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 |
| DuckDB Arrow | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 |
| Parquet-java | 30.8 / 30 | 71.3 / 63 | 103.5 / 38 | 54.2 / 51 | 22.3 / 24 | 92.2 / 35 | 90.8 / 35 |
| Parquetry (single-sequential) | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 |
| Parquetry (coalesced) | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 |
| Parquetry (coalesced-parallel-8) | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 |

**Warm-repeat, cache-on, `features`**

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 0.0 / 0 | 429.5 / 84 | 0.0 / 0 | 265.5 / 56 | 0.0 / 0 | 225.8 / 53 | 222.7 / 55 |
| DuckDB Arrow | 0.0 / 0 | 405.2 / 85 | 0.0 / 0 | 272.1 / 50 | 0.0 / 0 | 229.7 / 60 | 202.9 / 53 |
| Parquet-java | 920.9 / 121 | 1381.4 / 188 | 1532.2 / 207 | 1204.0 / 162 | 883.1 / 116 | 1528.3 / 206 | 1506.5 / 203 |
| Parquetry (single-sequential) | 0.0 / 0 | 454.5 / 184 | 469.3 / 186 | 340.6 / 100 | 0.0 / 0 | 444.8 / 167 | 439.9 / 170 |
| Parquetry (coalesced) | 0.0 / 0 | 462.8 / 44 | 497.3 / 49 | 344.7 / 26 | 0.0 / 0 | 462.5 / 43 | 437.6 / 42 |
| Parquetry (coalesced-parallel-8) | 0.0 / 0 | 489.8 / 43 | 478.5 / 48 | 348.3 / 26 | 0.0 / 0 | 450.2 / 42 | 474.4 / 44 |

**Overfetch and cache counters:**

- Recorded `mean_overfetch_bytes` is 0 in 502 of 504 summary rows. The two
  nonzero values are tiny: 2,041 bytes/query in
  `146-parquetry-cache-on-coalesced-thematic-features` (warm-repeat) and 890
  bytes/query in
  `210-parquetry-native-default-coalesced-parallel-8-tiles-250-features`
  (warm-repeat). All server requested/transferred totals reconcile with
  per-row attribution for the controlled-server accounting.
- Parquetry exposes engine cache hits/misses. Under warm `cache-on` (summed over
  measured trials in the job; format `hits / misses`):

| Operation | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| ids | 432 / 0 | 12396 / 0 | 3584 / 0 | 1608 / 0 | 108 / 0 | 9336 / 0 | 9176 / 0 |
| features | 648 / 0 | 5721 / 12873 | 1410 / 2622 | 1111 / 1301 | 162 / 0 | 4184 / 7462 | 4193 / 7255 |

  Under cold-first-pass `cache-on`, first passes show cache misses as expected
  (for example, per-window counters for the first spatial features window
  `australia-rural-001` are 36 hits / 45 misses, and for `buenos-aires-500m`
  features are 0 hits / 171 misses), with reuse growing on later repeats.
- DuckDB and DuckDB Arrow do not expose per-query cache hit/miss counters in
  these columns; zero values for those readers are unavailable counters, not
  evidence of no cache. Their zero warm-repeat byte transfers for IDs show
  caching behavior at the server boundary. Parquet-java has no engine cache in
  this matrix and continues to transfer bytes on warm repeats.
- Cache bypass calls/bytes are zero for Parquetry in this matrix; the cacheable
  read limit is 512 MiB and larger complete-feature reads bypass or miss as
  recorded in the CSV.

## 7. Per-window reporting

[`windows.csv`](../evidence/runs/openplanetdata-osm-controlled-matrix-20261227/windows.csv)
contains all **6,984 job-phase-window rows** (18 configuration arms x 2
operations x 97 workload windows x 2 phase rows per arm), with per-window
`samples`, `median_ms`, `p50_ms`, `mean_ms`, `min_ms`, `max_ms`,
`p95_ms_descriptive`, server requests/bytes, overfetch and cache counters.
Cold-first-pass windows have one sample per window (`samples=1`, so p50 = p95 =
that trial); repeat-cache-off and warm-repeat windows have two samples per
window (`samples=2`).

Because tile-window geometry and local feature density vary widely, per-window
dispersion matters more than a single workload median. The tables below show
**median of per-window p50 [min-max] in ms** for the two tile workloads; every
individual window is in `windows.csv`.

**Cold-first-pass, cache-off, tile windows — `ids` (ms)**

| Configuration | tiles-500 | tiles-250 |
|---|---:|---:|
| DuckDB (rows) | 2518 [1222–3967] | 2200 [939–3523] |
| DuckDB Arrow | 2258 [938–3617] | 2501 [1186–3921] |
| Parquet-java | 4881 [1736–7668] | 4790 [1704–7485] |
| Parquetry (single-sequential) | 2866 [652–4996] | 2838 [651–4943] |
| Parquetry (coalesced) | 1417 [273–2527] | 1400 [268–2465] |
| Parquetry (coalesced-parallel-8) | 1309 [226–2355] | 1276 [220–2335] |

**Cold-first-pass, cache-off, tile windows — `features` (ms)**

| Configuration | tiles-500 | tiles-250 |
|---|---:|---:|
| DuckDB (rows) | 6032 [1425–41884] | 4220 [1113–36878] |
| DuckDB Arrow | 5542 [1200–35125] | 4654 [1423–36402] |
| Parquet-java | 37546 [21417–54954] | 37184 [21362–55136] |
| Parquetry (single-sequential) | 26057 [15035–38580] | 26070 [15180–38562] |
| Parquetry (coalesced) | 23618 [14323–35565] | 23516 [14326–35443] |
| Parquetry (coalesced-parallel-8) | 23489 [14215–35256] | 23373 [14222–35092] |

**Warm-repeat, cache-on, tile windows — `ids` (ms)**

| Configuration | tiles-500 | tiles-250 |
|---|---:|---:|
| DuckDB (rows) | 471 [345–602] | 467 [341–609] |
| DuckDB Arrow | 465 [341–606] | 225 [165–307] |
| Parquet-java | 4733 [1704–7424] | 4648 [1707–7444] |
| Parquetry (single-sequential) | 129 [25–347] | 116 [19–308] |
| Parquetry (coalesced) | 119 [20–321] | 121 [20–304] |
| Parquetry (coalesced-parallel-8) | 132 [20–372] | 125 [21–320] |

**Warm-repeat, cache-on, tile windows — `features` (ms)**

| Configuration | tiles-500 | tiles-250 |
|---|---:|---:|
| DuckDB (rows) | 1299 [485–21393] | 1366 [477–22341] |
| DuckDB Arrow | 2000 [475–24622] | 1082 [218–17126] |
| Parquet-java | 41468 [22808–59442] | 36966 [21266–54018] |
| Parquetry (single-sequential) | 9834 [343–20518] | 10746 [823–17181] |
| Parquetry (coalesced) | 8995 [697–17691] | 10106 [303–15385] |
| Parquetry (coalesced-parallel-8) | 8570 [482–17053] | 10202 [292–16025] |

Examples of window spread in cold cache-off `ids`: the 500 m IDs window p50
ranges from about 273 ms (Parquetry coalesced, Patagonia forests) to 7,668 ms
(parquet-java, Paris buildings); 250 m ranges from about 268 ms to 7,485 ms
(parquet-java, Tokyo). For features the spread is larger: about 1.1-1.2 s for
DuckDB rows/Arrow on sparse windows, up to 36.4-41.9 s on dense
Paris/Zurich/London windows, with parquet-java reaching about 55 s. Window
location and theme must therefore be paired when comparing configurations.

## 8. Limitations and interpretation

- **Run tree provenance:** dirty benchmark working tree at run time
  (`repo_dirty=true`); results are tied to the recorded working-tree state and
  commit `de2ae82`, not to a clean tagged revision.
- **Controlled synthetic network:** all readers share one localhost proxy with
  synthetic 30 ms latency / 500 Mbps per job; these are controlled configuration
  comparisons, not public-Internet latency claims.
- **Warm upstream cache:** clean matrix rows are measured with a warm shared
  upstream cache (zero origin requests/bytes/misses/waits in measured phases).
  `cold-first-pass` means fresh reader/engine caches, not a globally cold
  network path.
- **Configuration-level results:** timings compare complete reader/cache/
  transport configurations, not isolated Parquet decoders. DuckDB Arrow is a
  materialization variant of DuckDB.
- **Cache semantics differ by backend:** Parquet-java has no engine cache in
  this matrix; DuckDB per-query cache hit/miss counters are unavailable;
  Parquetry `cache-on` and `native-default` resolve to the same effective bounded
  cache. Do not infer zero cache activity from absent counters.
- **Small samples:** 3 measured repeats per query per job; p95 is descriptive
  and per-window cold rows have a single sample. Use `windows.csv` for window
  detail and treat percentiles as descriptive.
- **One snapshot:** the mutable `planet-latest` URL was pinned for this matrix
  only; results must not be combined with runs from any other snapshot.
  Historical Overture or earlier OSM results remain separate.
- **Scope gaps:** extended memory sampling, true concurrent reader execution
  and a version matrix are outside this matrix; threads (4) and memory limit
  (4 GB) are fixed. This report does not claim old-versus-new planet speedups or
  producer layout gains.
- **Derived evidence:** this Markdown report and the companion CSVs are derived
  summaries; raw per-run manifests, trials, logs, server metering and archived
  attempts remain in the external matrix run directory. The raw matrix
  validation file is not duplicated here.

## 9. Conclusions for A5 validation

For the single pinned snapshot and controlled 30 ms / 500 Mbps localhost
conditions:

1. The full 252-job matrix completed with zero failures and full cross-reader
   correctness (9,894/9,894 validation comparisons matched, no snapshot or
   cache-condition mismatches).
2. Cold cache-off Parquetry coalescing is the fastest configuration for
   selective `ids` reads, while DuckDB rows/Arrow are competitive on complete
   `features` and sometimes transfer fewer bytes; parquet-java is consistently
   slower without an engine cache.
3. Warm `cache-on` repeats show large gains for DuckDB and Parquetry on ID
   reads (zero transfer bytes); complete-feature payloads that exceed cache
   bounds still require network transfer, so cold/warm and cache-arm separation
   is mandatory.
4. The A5 reporting checks are covered: per-window rows (`windows.csv`),
   p50/p95, server requests/bytes, overfetch, cache counters, and separated
   cold/warm phases.

The implementation commit and publication are complete as of 29 December 2026
(`4fe30c7`, PR #6). The report and sanitized derived tables are also published
in the research repository. Archiving the complete sanitized raw matrix
artifacts with checksums remains separate from that completed source-code
checkpoint; raw artifacts remain external as described above. The exact dirty
run-tree fingerprint was not recorded retrospectively. No additional
full-matrix rerun is requested by this report; only consider one if a
clean-tree reproduction is required.

## Appendix A — Additional phase tables

### Repeat-cache-off p50 (`cache-off`, later repeats)

`ids` (ms):

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 997 | 2664 | 1848 | 1523 | 1241 | 2507 | 2177 |
| DuckDB Arrow | 994 | 2264 | 2171 | 1529 | 993 | 2212 | 2481 |
| Parquet-java | 2337 | 3566 | 3758 | 3403 | 2318 | 4707 | 4666 |
| Parquetry (single-sequential) | 678 | 1674 | 2320 | 1597 | 739 | 2836 | 2835 |
| Parquetry (coalesced) | 372 | 973 | 987 | 880 | 396 | 1416 | 1405 |
| Parquetry (coalesced-parallel-8) | 288 | 832 | 985 | 717 | 282 | 1302 | 1270 |

`features` (ms):

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 12677 | 21125 | 4565 | 16236 | 11557 | 6061 | 4249 |
| DuckDB Arrow | 12681 | 20234 | 4325 | 17862 | 11023 | 5546 | 4676 |
| Parquet-java | 22081 | 29439 | 25935 | 24783 | 21937 | 37381 | 37203 |
| Parquetry (single-sequential) | 15528 | 18052 | 18485 | 17373 | 15274 | 26025 | 26084 |
| Parquetry (coalesced) | 14878 | 17073 | 16914 | 16182 | 14374 | 23600 | 23501 |
| Parquetry (coalesced-parallel-8) | 15019 | 16886 | 16832 | 16109 | 14269 | 23488 | 23371 |

### Native-default p50 (`native-default` configuration arm)

Cold-first-pass `ids` (ms):

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 1130 | 1341 | 2126 | 1384 | 1686 | 1014 | 984 |
| DuckDB Arrow | 1132 | 1368 | 2458 | 1634 | 1705 | 1033 | 1281 |
| Parquet-java | 3353 | 4747 | 4547 | 4788 | 2463 | 4770 | 4813 |
| Parquetry (single-sequential) | 1098 | 689 | 2985 | 1416 | 1275 | 890 | 847 |
| Parquetry (coalesced) | 760 | 520 | 1790 | 847 | 742 | 606 | 613 |
| Parquetry (coalesced-parallel-8) | 586 | 496 | 1731 | 791 | 657 | 680 | 653 |

Cold-first-pass `features` (ms):

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 5401 | 12476 | 5159 | 10586 | 11805 | 758 | 672 |
| DuckDB Arrow | 4291 | 7897 | 5794 | 11248 | 11830 | 764 | 1135 |
| Parquet-java | 22463 | 26350 | 26735 | 27486 | 22546 | 41285 | 37450 |
| Parquetry (single-sequential) | 2781 | 8714 | 17691 | 12081 | 15763 | 9945 | 9817 |
| Parquetry (coalesced) | 2277 | 8435 | 16037 | 10105 | 14637 | 9121 | 8945 |
| Parquetry (coalesced-parallel-8) | 2070 | 7640 | 14591 | 10230 | 14462 | 7731 | 9086 |

Warm-repeat `ids` (ms):

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 510 | 598 | 400 | 313 | 284 | 345 | 350 |
| DuckDB Arrow | 509 | 598 | 684 | 530 | 285 | 359 | 642 |
| Parquet-java | 2886 | 4425 | 3765 | 4522 | 2472 | 4689 | 4646 |
| Parquetry (single-sequential) | 37 | 106 | 237 | 96 | 104 | 123 | 114 |
| Parquetry (coalesced) | 46 | 105 | 273 | 75 | 80 | 115 | 128 |
| Parquetry (coalesced-parallel-8) | 45 | 108 | 236 | 94 | 79 | 174 | 170 |

Warm-repeat `features` (ms):

| Configuration | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DuckDB (rows) | 1368 | 12670 | 602 | 4872 | 805 | 1201 | 944 |
| DuckDB Arrow | 1385 | 7444 | 1157 | 6061 | 909 | 1452 | 1579 |
| Parquet-java | 22232 | 26161 | 25956 | 26909 | 21779 | 41025 | 36865 |
| Parquetry (single-sequential) | 456 | 5170 | 9457 | 6344 | 487 | 8688 | 9902 |
| Parquetry (coalesced) | 565 | 7615 | 8356 | 5148 | 370 | 9507 | 10193 |
| Parquetry (coalesced-parallel-8) | 450 | 6442 | 8347 | 5884 | 378 | 8157 | 8246 |

### Parquetry cache hits/misses under cold-first-pass cache-on

Format: `hits / misses` summed over the job's measured trials.

| Operation | smoke | spatial | thematic | jumps | cache-probe | tiles-500 | tiles-250 |
|---|---:|---:|---:|---:|---:|---:|---:|
| ids | 78 / 138 | 4266 / 1932 | 472 / 1320 | 162 / 642 | 0 / 54 | 3092 / 1576 | 3036 / 1552 |
| features | 117 / 207 | 3287 / 6010 | 493 / 1523 | 235 / 971 | 0 / 81 | 1891 / 3932 | 2051 / 3673 |

## Appendix B — Archived cache-contaminated attempts

These 13 first attempts were discarded by matrix cache-fairness enforcement and
retried from fresh engine caches after the shared upstream cache was warm. They
are retained in the external matrix directory under
`attempts/cache-contaminated/<job>-attempt1/` and are not included in any
reported summary or validation comparison.

| Job | Workload / op | Contaminated / measured rows | Origin requests | Origin bytes | Archived attempt elapsed (s) |
|---|---|---:|---:|---:|---:|
| `001-duckdb-cache-off-native-smoke-ids` | smoke / ids | 3 / 9 | 77 | 111245428 | 50.1 |
| `002-duckdb-cache-off-native-smoke-features` | smoke / features | 3 / 9 | 349 | 731906048 | 191.2 |
| `003-duckdb-cache-off-native-spatial-ids` | spatial / ids | 27 / 108 | 850 | 1591023526 | 773.7 |
| `004-duckdb-cache-off-native-spatial-features` | spatial / features | 23 / 108 | 1485 | 3114270720 | 3369.9 |
| `005-duckdb-cache-off-native-thematic-ids` | thematic / ids | 3 / 21 | 21 | 27643704 | 72.9 |
| `006-duckdb-cache-off-native-thematic-features` | thematic / features | 3 / 21 | 155 | 325058560 | 185.5 |
| `008-duckdb-cache-off-native-jumps-features` | jumps / features | 1 / 18 | 229 | 480247808 | 392.9 |
| `011-duckdb-cache-off-native-tiles-500-ids` | tiles-500 / ids | 1 / 66 | 2 | 2121658 | 176.6 |
| `085-parquetry-cache-off-single-sequential-smoke-ids` | smoke / ids | 1 / 9 | 2 | 2105000 | 20.1 |
| `086-parquetry-cache-off-single-sequential-smoke-features` | smoke / features | 2 / 9 | 98 | 205520896 | 162.2 |
| `087-parquetry-cache-off-single-sequential-spatial-ids` | spatial / ids | 2 / 108 | 4 | 4207017 | 276.4 |
| `088-parquetry-cache-off-single-sequential-spatial-features` | spatial / features | 8 / 108 | 199 | 417333248 | 2689.2 |
| `092-parquetry-cache-off-single-sequential-jumps-features` | jumps / features | 1 / 18 | 10 | 20971520 | 389.4 |
