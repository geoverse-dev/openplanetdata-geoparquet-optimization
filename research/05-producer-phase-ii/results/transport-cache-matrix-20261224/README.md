# Uruguay Phase II combined transport/cache scope matrix — 2026-12-24

New controlled experiment, not recovered historical evidence. Generated
GeoParquet files, benchmark build trees and detailed run directories remain
external; this directory retains the sanitized manifest, report, aggregate
summary, paired comparisons and normalized trials.

The scope assembles 12 unique candidates (identical files deduplicated by
SHA-256 and retained as aliases) from the baseline, paired `rg32/rg64/rp4096`,
large-row-group `rg122880/rp4096` and page-size manifests:
`uy-producer-baseline`; paired `rg32/rp4096`, `rg64/rp4096` and
`rg122880/rp4096` noindex/indexed; and indexed page-size variants
`rg32/rp1024`, `rg32/rp2048`, `rg32/rp16384`, `rg64/rp2048` and
`rg64/rp30720`. All 12 candidates were run through DuckDB, pinned modified
Parquetry `ffe7403e45c8df2f64ba283e9f1e7f37526d7c72` and official Parquetry
`1.0-RC7`.

## Conditions and validation

- Localhost HTTP Range server, 30 ms delay, 500 Mbps aggregate rate; six
  Uruguay windows; 3 repeats; 0 warmups; one process/session per
  `(candidate, operation)`, repetitions outer and windows inner.
- Benchmark adapter revision `de2ae8272b18de80d6e60166ffe87a58dc897c5a`
  (`benchmark_repo_dirty: false`), DuckDB `v2.0.0`, Parquetry modified
  `ffe7403e45c8df2f64ba283e9f1e7f37526d7c72` and release `1.0-RC7`.
- Six sequential runs: `single-sequential`, `coalesced` and
  `coalesced-parallel-8`, each with cache `off` and `on`.
- Cache-off: Parquetry `CachingRangeReader` disabled; DuckDB
  `enable_external_file_cache`, `enable_http_metadata_cache` and
  `parquet_metadata_cache` all false, `validate_external_file_cache=VALIDATE_ALL`.
  Cache-on: Parquetry cache 2 GiB / 512 MiB maximum cacheable read; DuckDB all
  three caches true, `validate_external_file_cache=NO_VALIDATION` (candidate
  files are immutable local snapshots pinned by manifest SHA-256 and the local
  Range server emits no validator headers), `httpfs_connection_caching=true`.
- Zero result mismatches in all 6 runs and all 3 readers; result hashes are
  consistent across runs and both Parquetry builds (144 hash keys); all 2,592
  DuckDB-vs-Parquetry row-count comparisons match. Modified Parquetry and
  `1.0-RC7` have identical wire/accounting counters; median absolute latency
  difference is 0.6% (tails up to 11% on cache-on ID medians of ~250 ms, within
  run noise), so no build advantage is claimed.
- These are controlled localhost measurements, not public-Internet or
  planet-scale timings.

## Cache-off transport and layout

Aggregate counters below are means across the 12 candidates of each candidate's
median/counter (per-trial means over the six windows and three repeats).

| Profile | Operation | Median ms | HTTP req | Wire MB | Requested MB | Overfetch MB | Logical ranges | Coalesced req | Cache hits | Cache misses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single-sequential | features | 3410 | 201.5 | 43.64 | 43.64 | 0.00 | 201.5 | 0.0 | 0 | 0 |
| coalesced | features | 1170 | 33.5 | 43.77 | 43.64 | 0.12 | 201.5 | 30.6 | 0 | 0 |
| coalesced-parallel-8 | features | 982 | 33.5 | 43.77 | 43.64 | 0.12 | 201.5 | 30.6 | 0 | 0 |
| single-sequential | ids | 3598 | 210.9 | 11.63 | 11.63 | 0.00 | 210.9 | 0.0 | 0 | 0 |
| coalesced | ids | 917 | 48.3 | 12.28 | 11.63 | 0.65 | 210.9 | 47.9 | 0 | 0 |
| coalesced-parallel-8 | ids | 649 | 48.3 | 12.28 | 11.63 | 0.65 | 210.9 | 47.9 | 0 | 0 |

Coalescing cuts HTTP requests about 6.0x for features and 4.4x for ids at a
small mean overfetch cost (0.12 MB features, 0.65 MB ids, 5.3% of ids wire
bytes); bounded parallelism lowers latency another 15–30% without changing wire
traffic. DuckDB is insensitive to these Parquetry profiles (about 636–713 ms /
42–45 MB features and 294–295 ms / 13.0 MB ids).

Best- and representative-candidate comparison under
`coalesced-parallel-8` cache-off (`1.0-RC7` medians; MB is mean per-trial wire
bytes across the six windows):

| Candidate | Parq feats ms | Parq feats MB | Parq IDs ms | Parq IDs MB | DuckDB feats ms | DuckDB IDs ms |
|---|---:|---:|---:|---:|---:|---:|
| `uy-producer-baseline` | 953 | 55.12 | 286 | 12.75 | 908 | 297 |
| `uy-paired-rg32-rp4096-noindex` | 628 | 35.67 | 282 | 10.21 | 608 | 254 |
| `uy-paired-rg32-rp4096-indexed` | 1068 | 35.82 | 1009 | 10.38 | 609 | 249 |
| `uy-paired-rg64-rp4096-noindex` | 695 | 42.04 | 282 | 12.82 | 643 | 296 |
| `uy-paired-rg64-rp4096-indexed` | 987 | 40.91 | 810 | 12.82 | 643 | 298 |
| `uy-optimized-rg122880-rp4096-noindex` | 1071 | 63.91 | 299 | 15.54 | 1018 | 376 |
| `uy-optimized-rg122880-rp4096-indexed` | 1215 | 61.48 | 585 | 15.46 | 1012 | 377 |
| `uy-pipeline-gp11-rg32-rp1024` | 1051 | 35.64 | 1073 | 9.98 | 617 | 269 |
| `uy-pipeline-gp11-rg32-rp2048` | 1060 | 35.77 | 1026 | 10.13 | 608 | 271 |
| `uy-pipeline-gp11-rg32-rp16384` | 1073 | 36.30 | 724 | 11.07 | 610 | 261 |
| `uy-pipeline-gp11-rg64-rp2048` | 987 | 41.15 | 809 | 12.64 | 645 | 297 |
| `uy-pipeline-gp11-rg64-rp30720` | 997 | 41.40 | 606 | 13.60 | 631 | 300 |

With improved transport, Parquetry is competitive with DuckDB: best features
628 ms vs 608 ms (~3%), and Parquetry is at or below DuckDB on IDs for several
non-indexed candidates (baseline 286 vs 297; rg64-noindex 282 vs 296;
rg122880-noindex 299 vs 376). The legacy 23 December 2026 sequential results
remain evidence for the old transport only and are not evidence of intrinsic
Parquetry slowness.

### Paired layout, PageIndex and page-size comparisons (cache-off)

Values are change in median latency versus the control; Parquetry `1.0-RC7`
columns are coalesced / `coalesced-parallel-8`, DuckDB columns are coalesced /
`coalesced-parallel-8` (its HTTP does not use these profiles).

| Comparison (variant vs control) | Parq feats | Parq ids | DuckDB feats | DuckDB ids |
|---|---:|---:|---:|---:|
| `rg64/rp4096-noindex` vs baseline | −27.8% / −27.0% | +5.6% / −1.7% | −29.3% / −29.1% | +0.3% / −0.2% |
| `rg32/rp4096-noindex` vs baseline | −38.5% / −34.1% | +25.3% / −1.6% | −33.1% / −33.0% | −13.3% / −14.4% |
| `rg122880/rp4096-noindex` vs baseline | +15.1% / +12.5% | +29.7% / +4.3% | +11.8% / +12.2% | +27.4% / +26.6% |
| `rg32` vs `rg64` noindex | −14.8% / −9.7% | +18.7% / +0.1% | −5.4% / −5.4% | −13.5% / −14.2% |
| PageIndex at `rg64/rp4096` | +66.6% / +41.9% | +209.9% / +187.9% | −0.2% / −0.1% | +0.2% / +0.4% |
| PageIndex at `rg32/rp4096` | +129.1% / +70.0% | +259.4% / +258.1% | −0.4% / +0.2% | −0.7% / −2.1% |
| PageIndex at `rg122880/rp4096` | +8.5% / +13.4% | +64.5% / +96.0% | +0.2% / −0.6% | −0.1% / +0.2% |
| page size `rg32/rp1024` vs `rp4096` | +2.5% / −1.6% | +7.3% / +6.3% | +1.4% / +1.3% | +3.2% / +8.0% |
| page size `rg32/rp2048` vs `rp4096` | +2.1% / −0.7% | +3.3% / +1.7% | +0.6% / −0.2% | −1.8% / +9.1% |
| page size `rg32/rp16384` vs `rp4096` | −25.7% / +0.5% | −43.6% / −28.2% | +0.7% / +0.1% | +6.4% / +4.8% |
| page size `rg64/rp2048` vs `rp4096` | +4.7% / +0.0% | +6.0% / −0.2% | +1.1% / +0.3% | −0.1% / −0.0% |
| page size `rg64/rp30720` vs `rp4096` | −17.7% / +1.0% | −38.0% / −25.3% | −1.1% / −1.8% | +0.3% / +0.8% |

PageIndex is neutral for DuckDB and sharply worsens Parquetry cache-off
latency across every row-group size. The wire-byte change is small (within ~4%) while
request counts roughly double: e.g. `rg64/rp4096` features 15.2 -> 35.2 HTTP
requests (108 -> 201 logical ranges), ids 23.6 -> 50.2 (113 -> 233); `rg32`
features 21.0 -> 56.0 (178 -> 337), ids 39.7 -> 82.7 (158 -> 347); `rg122880`
features 14.5 -> 19.2, ids 17.8 -> 28.3. The penalty scales with row-group count
(fewer groups in `rg122880` reduce it) and is consistent with many small
column/offset-index range reads whose metadata overhead is not offset by page
pruning for these windows. Larger pages (`rp16384`, `rp30720`) reduce
Parquetry's index overhead versus `rp4096` on IDs, but no indexed or page-size
variant beats its noindex control (e.g. `rg32/rp16384` parallel-8 724 ms ids
vs 282 ms `rg32-noindex`; 1073 vs 628 ms features). `rg32/rp4096-noindex` and
`rg64/rp4096-noindex` are the strongest cache-off layouts overall;
`rg122880` has the largest wire and latency cost.

## Cache-on repeated-query case

Cache-on is a separate repeated/interactive case, not mixed with cache-off
layout conclusions. The first pass (repeat 0) populates the cache; the next two
repeats are warm hits with near-zero HTTP traffic. Per-trial means in
`summary.csv` therefore average one cold pass and two warm passes (roughly
one-third of cold-pass bytes). The table below splits the response times
explicitly: per candidate, cold (repeat 0), warm (repeats 1–2) and pooled
(all repeats) medians are computed across the six windows; the table then
reports the median across the 12 candidate medians and the min–max range
across candidates. These are medians of candidate medians, not medians over
pooled raw trials.

| Profile | Operation | Cold first pass ms (candidate range) | Warm repeats ms (candidate range) | Pooled all-trials ms (candidate range) | Mean wire MB/trial |
|---|---|---:|---:|---:|---:|
| single-sequential | features | 2513 (1246–3526) | 246 (220–300) | 1272 (659–1365) | 6.44 |
| coalesced | features | 1251 (943–1611) | 241 (223–285) | 591 (361–630) | 6.46 |
| coalesced-parallel-8 | features | 1119 (943–1324) | 231 (215–275) | 465 (354–536) | 6.46 |
| single-sequential | ids | 1898 (355–4505) | 48.8 (42–354) | 287 (249–511) | 2.43 |
| coalesced | ids | 654 (309–1506) | 50.4 (40–238) | 258 (143–283) | 2.60 |
| coalesced-parallel-8 | ids | 491 (298–905) | 44.8 (39–107) | 214 (117–252) | 2.60 |

Parquetry cache-on aggregate counters (mean per trial across candidates):
features 171.5 cache hits, 30.0 misses and 0 bypass calls/bytes; IDs 166.4 hits,
44.6 misses and 0 bypass. Total logical ranges equal hits plus misses
(201.5/210.9, matching cache-off). Bypass is zero because all reader I/O went
through `CachingRangeReader` in this setup; bypass handling was not exercised.
Wire traffic falls to roughly 6–7 MB per feature read and 2.4–2.6 MB per ID
read on the pooled metric (i.e. cold-pass traffic is amortized over three
repeats). Warm response times are dominated by CPU/decode work and are nearly
insensitive to transport profile; the transport profile mainly improves the
first cold pass.

`1.0-RC7` `coalesced-parallel-8` cache-on per-candidate response times
(medians across the six windows; cold vs warm repeats):

| Candidate | feats cold ms | feats warm ms | ids cold ms | ids warm ms |
|---|---:|---:|---:|---:|
| `uy-producer-baseline` | 1123 | 269 | 298 | 50 |
| `uy-paired-rg32-rp4096-noindex` | 943 | 216 | 376 | 107 |
| `uy-paired-rg32-rp4096-indexed` | 1288 | 217 | 857 | 39 |
| `uy-paired-rg64-rp4096-noindex` | 960 | 232 | 362 | 107 |
| `uy-paired-rg64-rp4096-indexed` | 1090 | 227 | 621 | 43 |
| `uy-optimized-rg122880-rp4096-noindex` | 1113 | 275 | 364 | 107 |
| `uy-optimized-rg122880-rp4096-indexed` | 1172 | 262 | 412 | 45 |
| `uy-pipeline-gp11-rg32-rp1024` | 1308 | 230 | 873 | 44 |
| `uy-pipeline-gp11-rg32-rp2048` | 1301 | 234 | 905 | 41 |
| `uy-pipeline-gp11-rg32-rp16384` | 1324 | 215 | 548 | 44 |
| `uy-pipeline-gp11-rg64-rp2048` | 1115 | 254 | 659 | 44 |
| `uy-pipeline-gp11-rg64-rp30720` | 1099 | 230 | 434 | 46 |

Warm feature medians cluster around 215–275 ms; warm ID medians are ~39–50 ms
for indexed/baseline candidates versus ~107 ms for non-indexed candidates,
while cold ID passes are faster for baseline/non-indexed layouts. Pooled
all-trials medians in `summary.csv` therefore favor baseline IDs while
separate cold/warm medians show a more nuanced layout effect; cache-on is not
used for layout adoption.

DuckDB cache-on has no hit/miss counters; wire traffic remains the observable.
Across the 12 candidate medians in each profile, its pooled median is about
63–65 ms features and 9.1–9.3 ms IDs (mean of candidate medians 82.7–83.6 ms
features and 9.6–10.0 ms IDs) with ~7.3–7.4 MB/trial features and ~1.88 MB/trial
IDs, versus ~712 ms / ~44.8 MB and ~294 ms / ~13.0 MB in cache-off. Caveat: on all
70-row-group `rg32` candidates, DuckDB warm repeats still re-fetched 3.78 MB
(one request) for `durazno`, `punta-del-este` and `salto`, adding ~70–80 ms
to those warm queries and distorting cache-on layout ratios (e.g.
`rg32-noindex` vs baseline +93% features); DuckDB cache-on rankings are
therefore treated as cache-behaviour evidence, not pure layout evidence.

## Boundary and evidence files

- `manifest.json`: sanitized scope and run metadata, candidate profiles,
  aliases, comparison pairs and cache/transport settings.
- `report.json`: sanitized per-run reports with summary rows, comparisons,
  mismatch counts and validation counts.
- `summary.csv`: aggregate rows across all six profile/cache runs and three
  readers.
- `comparison.csv`: paired comparisons for every run/reader/operation.
- `trials.csv`: normalized 7,776-row trial table with result hashes and
  wire/request/coalescing/cache counters where available.

No generated GeoParquet file, build tree or local absolute output path is
retained. The 23 December 2026 legacy reader matrix and the earlier 24 December
transport-profile matrix remain separate evidence for their own protocols and
were not overwritten or relabelled. No producer pipeline, PageIndex, page-size
or row-group decision follows from this experiment; no ADR-006 decision was
made.
