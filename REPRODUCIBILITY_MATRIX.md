# Reproducibility matrix

| Workstream | Inputs identified | Code revision | Raw evidence | Environment | Re-run status |
|---|---|---|---|---|---|
| Producer Phase I | Regional inputs external; parameters documented | PR head and merge pinned | Monaco/Uruguay compact results; Argentina raw missing | Partial | Partial reproduction only |
| Global readers | URL, size, ETag, workload hashes retained | Historical dirty baseline plus merged implementation recorded | Selected packaged runs retained | Versions mostly recorded | Re-runnable with a new snapshot; historical timing not exactly reproducible |
| Parquetry V6.4 | Bench params and planet references retained | Upstream/V6.3/V6.4 pinned | JMH, audit, functional and exploratory archives | JVM/dependencies partial | Targeted reconstruction possible; SNAPSHOT graph mutable |
| GeoServer Cloud | Planet identity and service configuration retained | Local dirty integration checkout recorded | WFS/WMS/WMTS archives retained | Compose/overlay reference retained | Historical deployment not bit-for-bit reproducible |
| Producer Phase II | Uruguay 2026-12-22 snapshot identity and paired candidates retained | Research scripts; benchmark transport adapter `de2ae82` | Row-group screen, transport-profile and combined transport/cache matrices; generated files external | Controlled localhost 30 ms / 500 Mbps; DuckDB 2.0.0; Parquetry `ffe7403` / `1.0-RC7` | Re-runnable after regenerating candidates; no production pipeline, PageIndex or page-size decision |

“Partial” is intentional: absence is recorded rather than converted into an
inferred value. See the phase guides under `docs/reproduce/`.
