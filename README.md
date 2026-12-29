# OpenPlanetData GeoParquet Optimization

Research and engineering record for efficient remote access to planet-scale OpenStreetMap GeoParquet. Initial historical consolidation, December 2026.

The [29 December research checkpoint](docs/CHECKPOINT-2026-12-29.md) summarizes
the completed global benchmark and Uruguay experiments, their conclusions,
limitations and the remaining producer decision gate.

| Workstream | Status |
|---|---|
| [Phase I producer layout](research/01-producer-phase-i/README.md) | Implemented upstream (project record) |
| [External reader benchmark references](research/02-reader-benchmarks/README.md) | Historical reports |
| [Parquetry](research/03-parquetry/README.md) | V6.4 accepted with caveats |
| [GeoServer Cloud](research/04-geoserver-cloud/README.md) | WFS/WMS/WMTS validated with caveats |
| [Phase II](research/05-producer-phase-ii/README.md) | Uruguay row-group screen, transport-profile and combined transport/cache matrices completed; no production decision |

Original archives are preserved; extracted scripts and derived Markdown/CSV are explicitly distinguished. [Evidence inventory](EVIDENCE.md) lists provenance and missing items. [Decisions](decisions/README.md), [reproducibility](docs/reproducibility.md) and the [publication checklist](docs/evidence-publication-checklist.md) govern future additions. The separate reader benchmark repository remains canonical for its code and runs.

For a compact reconstruction of the work, see the [engineering history](docs/engineering-history.md), [source-version ledger](docs/source-versions.md), [experiment index](experiments/README.md), [dataset registry](datasets/README.md), and [reproducibility matrix](REPRODUCIBILITY_MATRIX.md). Reproduction guides describe historical procedures; they are not an instruction to rerun expensive planet-scale work automatically.

## How to navigate this repository

- Start with the workstream table above and open the corresponding `README.md`.
- Use `EVIDENCE.md` and the [recovery ledger](EVIDENCE_PROVENANCE.md) to locate source artifacts, verify provenance and identify
  material that is still external or missing.
- Use `SHA256SUMS` to verify the exact repository copy of every artifact.
- Use `decisions/README.md` for accepted engineering conclusions and `ROADMAP.md`
  for work that has not been performed yet.
- Treat files under `reports/original/` and `evidence/` as historical evidence;
  treat Markdown reports, CSV summaries and the Phase I PDF under `derived/` as
  derived material.

## Scope boundaries

This is a research record, not the canonical implementation repository. Producer
changes remain in `openplanetdata-osm`, reader benchmark code remains in
`geoparquet-reader-engine-benchmark`, and Parquetry implementation changes remain
in its source repository. This repository records what was proposed, executed,
measured, accepted, rejected or left pending, with enough provenance to audit the
claims without copying entire source trees or generated datasets.

## Evidence states

- **Original:** unchanged source material where publication is safe.
- **Sanitized:** content-preserving copy with local identity, paths or ephemeral
  telemetry removed; repository hashes identify this copy.
- **Derived:** transcription, summary, table or regenerated document produced
  from evidence; never presented as raw output.
- **External:** known local or upstream material not copied here.
- **Missing:** referenced historical material that has not been located and must
  not be reconstructed as if it were original.

The initial consolidation performed no implementation changes or new benchmark executions; later Phase II entries record their own controlled runs and code revisions. Historical evidence was sanitized to replace local user paths with neutral placeholders. Review third-party redistribution rights before public push. This repository is licensed under the [Apache License 2.0](LICENSE); third-party artifacts retain their own applicable terms.

