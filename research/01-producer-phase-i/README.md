# Phase I — spatial layout optimization

Historical investigation, 11 December 2026 report, followed by upstream PR [#15](https://github.com/openplanetdata/openplanetdata-osm/pull/15). The report predates the merge. Provenance was verified on 22 December 2026: the PR head was `73219a73f01b5c95a60e10e609bff91c57472d20` and its upstream merge commit was `454e8281cc9c227dbbda559e1b240943316f2919`.

The development branch was `feature/geoparquet-spatial-optimization`. Its fork
currently resolves to `5fc8a710e126966230703c5d386528442a44c4f8`, so it must
not be used as a substitute for the immutable PR head when reproducing the
accepted proposal.

## Local evidence provenance

The external local evidence root identified as
`<LOCAL_EVIDENCE>/geoparquet-validation` contains the scripts, regional inputs,
generated layout candidates and raw measurements used to analyze the dataset and
prepare the optimization proposal. Only compact scripts, reports and tabular
results belong in this repository. Generated Parquet/PBF files, RocksDB state,
build output and duplicate extracted directories remain external.

## Results from the original report

| Metric | Baseline | Candidate | Reduction |
|---|---:|---:|---:|
| Argentina file MB | 1204.09 | 1086.09 | 9.8% |
| Argentina candidate bytes MB | 401.54 | 132.43 | 67.0% |
| Uruguay candidate bytes MB | 74.54 | 34.78 | 53.3% |
| Argentina row groups | 80 | 80 | 0% |

Hilbert ordering of bbox centers, broad geometries (>1 degree span) last; preserve schema, WKB, ZSTD6, Parquet v2 and target 122880 rows. Later production layout reportedly adds a 256 MB approximate row group limit. Reported planet size 205.8 → 186.7 GB; not a paired planet latency experiment.

Controlled Argentina HTTP tests: DuckDB bbox 1.719 → 0.372 s; Parquetry IDs 4.135 → 1.007 s (500 Mbps, 30 ms delay). Local DuckDB geometry operations regressed. See full report for all tables and caveats.

- [Full report in Markdown](reports/OpenPlanetData_GeoParquet_Optimization_Report_v1.0.md)
- [Sanitized derived PDF](reports/derived/OpenPlanetData_GeoParquet_Optimization_Report_v1.0.pdf)
- `scripts/`: extracted historical bundles, unmodified; version names retained even when internal filenames differ.
- `archives/`: original ZIPs. Delta installers are historical proposals, not instructions to reapply to current upstream.

Recovered compact evidence is now under `evidence/` and `results/`: the v0.3
archive, v8/v9 quick-run archives, Monaco and Uruguay reports, query tables,
row-group tables, large-geometry tables and the Uruguay-v3 ranking. Historical
v0.3 scripts are extracted under `scripts/geoparquet-validation-v0.3/` for
inspection. Large generated inputs remain external. Argentina raw result bundles
are still missing; do not label report transcriptions as raw evidence.

`scripts/geoparquet-optimization-validation/prepare-reuse-contributions.py`
preserves a recovered local preparation variant that reused completed ohsome
contributions. It is historical evidence, not maintained automation.

