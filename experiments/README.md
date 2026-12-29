# Experiment index

This index links claims to retained evidence without treating unlike experiments
as one benchmark.

| ID | Scope | Dataset snapshot | Principal evidence | Status |
|---|---|---|---|---|
| P1-regional | Producer layout exploration | Monaco/Uruguay/Argentina extracts | `research/01-producer-phase-i/results/`, reports and archives | Completed; Argentina raw bundle incomplete |
| R1-global | Four reader configurations | 186,757,488,876-byte planet, ETag `73e25…-5566` | `research/02-reader-benchmarks/evidence/runs/` | Completed historical runs |
| PY-v64 | Parquetry V6.4 performance/functional review | Synthetic/JMH plus remote planet | `research/03-parquetry/evidence/` | Accepted with documented caveats |
| GSC-v64 | GeoServer Cloud WFS/WMS/WMTS | 186,885,240,700-byte planet, ETag `ae9af…-5570` | `research/04-geoserver-cloud/evidence/` | Completed; initial WMTS 400 unresolved |
| P2-UY-RG | Producer Phase II | Uruguay 2026-12-22 snapshot and four generated candidates | `research/05-producer-phase-ii/results/uruguay-row-groups-20261222/` | Completed screening; no production decision |
| P2-UY-TRANSPORT | Parquetry transport/cache profiles on Phase II candidates | Uruguay 2026-12-22 snapshot and three paired candidates | `research/05-producer-phase-ii/results/transport-matrix-20261224/` | Completed profile matrix; no production decision |
| P2-UY-TRANSPORT-CACHE | Combined transport/cache profile matrix with 12 deduplicated Phase II candidates | Uruguay 2026-12-22 snapshot and derived candidates | `research/05-producer-phase-ii/results/transport-cache-matrix-20261224/` | Completed cache-off/on matrix; no production decision |
| A5-OSM-MATRIX | OSM controlled profile matrix | 2026-12-27 planet snapshot, 187,145,348,219 bytes, ETag `9e70c356…-5578` | `research/02-reader-benchmarks/evidence/runs/openplanetdata-osm-controlled-matrix-20261227/` | Completed 252 jobs; benchmark working tree dirty; not pooled with historical runs |

Machine-readable metadata is in [index.json](index.json). Exact revisions are in
[source versions](../docs/source-versions.md); limitations and reproduction
status are in the [matrix](../REPRODUCIBILITY_MATRIX.md).
