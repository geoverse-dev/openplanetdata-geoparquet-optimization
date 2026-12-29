# Uruguay Phase II transport/cache matrix — 2026-12-24

New controlled experiment, not recovered historical evidence. Generated
GeoParquet files and run directories remain external; this directory retains the
sanitized manifest, report, aggregate summary and normalized trial table.

Input candidates are the three `gp11-full-comparison-manifest.json` files
examined in the 23 December 2026 reader matrix: the DuckDB-written baseline
(122,880-row groups, GeoParquet 1.0, no PageIndex) and the paired
`rg64/rp4096` GeoParquet 1.1 noindex/indexed candidates. All runs matched the
expected logical result hashes (`mismatches: []`); the normalized Parquetry
trials also have identical result hashes across all four profiles.

Conditions: localhost HTTP Range server, 30 ms delay, 500 Mbps aggregate rate,
three repetitions of six Uruguay windows, sequential execution of readers.
Benchmark adapter revision `de2ae8272b18de80d6e60166ffe87a58dc897c5a`
(`benchmark_repo_dirty: false`). Parquetry builds: pinned
`ffe7403e45c8df2f64ba283e9f1e7f37526d7c72` and release `1.0-RC7`. Cache
bounds for cache-on: 2 GiB cache and 512 MiB maximum cacheable read. These are
controlled localhost measurements, not public-Internet or planet-scale timings.

## Cache-off transport profiles

Parquetry `1.0-RC7` medians and mean counters per query window; wire MB is
`network_bytes_transferred`, logical ranges are `logical_range_requests`,
coalesced requests are merged groups containing more than one range, and
overfetch is gap bytes inside merged spans. Both Parquetry builds behaved
within noise of each other; the pinned build's table is in `report.json`.

| Profile | Candidate | Operation | Median ms | HTTP req | Wire MB | Logical ranges | Coalesced req | Overfetch MB |
|---|---|---|---:|---:|---:|---:|---:|---:|
| single-sequential | baseline | features | 1421 | 46.5 | 55.12 | 46.5 | 0.0 | 0.00 |
| single-sequential | baseline | ids | 565 | 31.0 | 12.75 | 31.0 | 0.0 | 0.00 |
| single-sequential | rg64-noindex | features | 1526 | 108.0 | 42.04 | 108.0 | 0.0 | 0.00 |
| single-sequential | rg64-noindex | ids | 1135 | 112.7 | 12.11 | 112.7 | 0.0 | 0.00 |
| single-sequential | rg64-indexed | features | 3697 | 201.0 | 40.75 | 201.0 | 0.0 | 0.00 |
| single-sequential | rg64-indexed | ids | 4365 | 232.7 | 11.74 | 232.7 | 0.0 | 0.00 |
| coalesced | baseline | features | 1030 | 13.5 | 55.12 | 46.5 | 6.2 | 0.00 |
| coalesced | baseline | ids | 343 | 10.3 | 12.75 | 31.0 | 10.3 | 0.00 |
| coalesced | rg64-noindex | features | 740 | 15.2 | 42.04 | 108.0 | 12.0 | 0.00 |
| coalesced | rg64-noindex | ids | 362 | 23.6 | 12.82 | 112.7 | 23.6 | 0.71 |
| coalesced | rg64-indexed | features | 1254 | 35.2 | 40.91 | 201.0 | 32.2 | 0.16 |
| coalesced | rg64-indexed | ids | 1128 | 50.2 | 12.82 | 232.7 | 50.2 | 1.07 |
| coalesced-parallel-8 | baseline | features | 970 | 13.5 | 55.12 | 46.5 | 6.2 | 0.00 |
| coalesced-parallel-8 | baseline | ids | 286 | 10.3 | 12.75 | 31.0 | 10.3 | 0.00 |
| coalesced-parallel-8 | rg64-noindex | features | 700 | 15.2 | 42.04 | 108.0 | 12.0 | 0.00 |
| coalesced-parallel-8 | rg64-noindex | ids | 282 | 23.6 | 12.82 | 112.7 | 23.6 | 0.71 |
| coalesced-parallel-8 | rg64-indexed | features | 987 | 35.2 | 40.91 | 201.0 | 32.2 | 0.16 |
| coalesced-parallel-8 | rg64-indexed | ids | 814 | 50.2 | 12.82 | 232.7 | 50.2 | 1.07 |

Key paired comparisons for `1.0-RC7` (`optimized noindex` vs baseline and
`indexed` vs `noindex`):

| Profile | Operation | Noindex vs baseline | Indexed vs noindex | Median ms baseline / noindex / indexed |
|---|---|---:|---:|---|
| single-sequential | features | +7.4% | +142.3% | 1421 / 1526 / 3697 |
| single-sequential | ids | +100.9% | +284.7% | 565 / 1135 / 4365 |
| coalesced | features | -28.1% | +69.4% | 1030 / 740 / 1254 |
| coalesced | ids | +5.6% | +211.9% | 343 / 362 / 1128 |
| coalesced-parallel-8 | features | -27.9% | +41.1% | 970 / 700 / 987 |
| coalesced-parallel-8 | ids | -1.6% | +188.7% | 286 / 282 / 814 |

Coalescing cuts HTTP requests substantially, especially for the many small
column-chunk ranges of the indexed candidate (features 201.0 -> 35.2; IDs
232.7 -> 50.2), at the cost of at most 1.07 MB mean gap overfetch. The added
parallelism lowers latency without changing wire traffic. The large
single-sequential PageIndex penalty is therefore mostly transport-induced;
under the coalesced/parallel profiles the indexed candidate remains slower than
its noindex control, so this run does not support adopting PageIndex.

DuckDB layout comparisons stayed qualitatively similar across profiles (features
noindex faster than baseline; indexed near noindex; IDs near baseline) but
absolute cold baseline latency varied between runs (1651–2326 ms), so small
cross-run percentage differences should not be over-interpreted.

## Cache-on repeated-query case

`coalesced-parallel-8` with the adapter cache enabled is a separate
interactive/repeated-query case and is not mixed with the cache-off layout
comparison. Mean per-query counters:

| Candidate | Operation | Median ms | HTTP req | Wire MB | Logical ranges | Cache hits | Cache misses |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline | features | 482 | 1.5 | 6.72 | 5.0 | 41.5 | 5.0 |
| baseline | ids | 113 | 1.1 | 1.49 | 3.3 | 27.7 | 3.3 |
| rg64-noindex | features | 397 | 2.3 | 6.57 | 16.0 | 92.0 | 16.0 |
| rg64-noindex | ids | 179 | 9.0 | 3.51 | 35.0 | 77.7 | 35.0 |
| rg64-indexed | features | 470 | 5.3 | 6.31 | 29.7 | 171.3 | 29.7 |
| rg64-indexed | ids | 243 | 11.9 | 2.77 | 47.7 | 185.0 | 47.7 |

Cache-on reduces wire bytes to roughly 6–7 MB for feature reads and 1.5–3.5 MB
for ID reads in this repeated-window workload. Its layout ranking differs
(baseline wins ID medians; noindex wins feature medians), reinforcing that it
must remain a separate scenario rather than evidence against the cache-off
layout conclusions.

## Evidence files and boundaries

- `manifest.json`: source candidate manifest, profiles, benchmark revision.
- `report.json`: sanitized per-run reports with all summary rows and paired
  comparisons for DuckDB and both Parquetry builds.
- `summary.csv`: aggregate rows across all four profiles and readers.
- `trials.csv`: normalized per-trial table including result hashes and new
  transport/accounting counters where available.

No generated GeoParquet file, build tree or local absolute output path is
retained. Legacy 23 December 2026 results remain separate evidence for the old
sequential transport and were not overwritten or relabelled. No producer
pipeline or dependency change follows from this experiment.
