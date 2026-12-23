# Uruguay row-group screen — 2026-12-22

This is a new Phase II controlled experiment, not recovered historical
evidence. The generated GeoParquet files remain external under the run work
directory; this directory retains the sanitized manifest, aggregate summary and
raw trial table.

Input: OpenPlanetData Uruguay country GeoParquet, 136,915,175 bytes, ETag
`"f9d9fb8cec55ac0e0a2e703845ea7dc7-5"`, SHA-256
`71f0fe10dec18c1ec0e3a7b93a58a421de459ab8e5ca17227cf2d8df6b64e08f`.
All candidates passed full symmetric logical-record comparison, schema equality
and GeoParquet metadata equality. The benchmark produced 288 cold/warm
measurements with no result mismatch.

Controlled HTTP conditions were 30 ms response delay and 500 Mbps aggregate
throughput on localhost. Results therefore compare layouts under repeatable
conditions; they do not represent public Internet or planet-scale timings.

| Layout | Groups | File MiB | Cold features median s | Mean feature MiB transferred |
|---|---:|---:|---:|---:|
| baseline / 122,880 | 10 | 130.59 | 2.315 | 67.34 |
| 61,440 / 128 MB | 19 | 131.15 | 1.718 | 54.64 |
| 30,720 / 64 MB | 37 | 132.11 | 1.289 | 48.82 |
| 16,384 / 32 MB | 70 | 133.43 | 1.246 | 43.50 |

The 16,384-row candidate reduced aggregate cold feature median by about 46%
and mean transferred feature bytes by about 35% versus baseline, with about
2.2% file growth. It did not improve aggregate cold ID-only latency: smaller
groups lowered transferred ID bytes but increased request count. The 30,720-row
candidate is a less aggressive compromise. These are screening observations,
not a production decision; analysis by window and a page-size follow-up are
required before selecting a candidate.

The instrumented per-request trace (~1.1 MB) remains in the external run folder
and is not duplicated here. `trials.csv` is the retained compact raw trial set.

