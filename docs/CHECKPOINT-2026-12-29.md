# Research checkpoint — 29 December 2026

This checkpoint closes the reporting and implementation stage for the evidence
collected through 28 December. It does not select a production layout.

The companion benchmark implementation is checkpointed at `f4b9875`
(`geoparquet-reader-engine-benchmark`); its offline suite passed 72 tests.

## What the evidence supports

- Parquetry benefits substantially from coalesced HTTP ranges and bounded
  parallelism in the benchmark transport. The original sequential adapter
  overstated the cost of layouts with many pages. These transport policies
  belong to the benchmark adapter; they are not changes to the published
  Parquetry engine.
- On Uruguay, smaller non-indexed layouts reduce full-feature traffic and
  latency for both DuckDB and Parquetry under the improved transport.
  PageIndex remains slower for Parquetry in the tested cases and provides no
  consistent benefit for DuckDB. RC7 and the pinned modified Parquetry build
  have effectively identical transfer behavior in this experiment.
- The global controlled matrix completed 252 jobs, with 9,894 validation
  comparisons matching. Coalesced Parquetry is strong for selective IDs;
  DuckDB is competitive for complete features. Cache benefits depend on
  workload and payload size. There is no universal reader winner.

## Evidence and limits

- [Global A5 report](../research/02-reader-benchmarks/reports/OpenPlanetData_OSM_Controlled_Matrix_20261227.md)
  and its linked sanitized tables describe a single pinned published planet.
- [Uruguay transport/cache evidence](../research/05-producer-phase-ii/results/transport-cache-matrix-20261224/README.md)
  compares 12 regional candidates under six transport/cache combinations.
- Both studies use controlled 30 ms / 500 Mbps localhost HTTP conditions.
  Cold reader caches are distinct from cold upstream storage or CDN caches.
- The global run used a dirty benchmark working tree. Committing the current
  implementation preserves a checkpoint; it cannot retrospectively prove
  that the run executed exactly that committed tree. Raw global run artifacts
  remain external; the repository contains derived tables and provenance.
- Explicit physical bbox filters are used across candidates. The experiments
  do not isolate automatic GeoParquet 1.1 covering discovery or prove that
  changing the metadata version alone improves performance.

## Next decision

Track B1/B2 scripts and protocols are prepared. Run the registered Uruguay
screen and independent Argentina validation (B3/B4), confirm acceptance
thresholds, then record the layout decision under ADR-006 before changing the
producer. No new producer optimization is adopted by this checkpoint.
