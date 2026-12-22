# GeoServer Cloud integration — final V6.4

19 Dec 2026, single remote planet file 186885240700 bytes, ETag `"ae9afe046605af577bdd47397f1ef292-5570"`. Layer `test:planet-latest.osm`, style `test:osm-benchmark`, EPSG:4326, STAGED, external covering geometry → bbox.xmin/ymin/xmax/ymax. Per service 2 CPUs, 8 GiB container, 6 GiB heap, DATA cache 2 GiB, max cacheable read 256 MiB, JAI .15, DEBUG. GWC 4×4 metatiling, persistent volume, no automatic expiry. Configuration reported by deployment agent; runtime files archived.

Combined run: 8 WFS + 8 WMS HTTP 200, 7 WMTS HTTP 400. Isolated retry after GetCapabilities: 7 WMTS HTTP 200, median HIT 8.621 ms. Cause of initial 400 unconfirmed. First requests in sequential workload are not all independently cold. See [combined results](results/parquetry-validation-20261219T175757Z.md) and [isolated results](results/parquetry-validation-20261219T180643Z.md).

Original script in scripts/; run from local environment only. `TILE_OFFSET=4 bash validate-parquetry.sh`. Isolated retry historically used `sed '/^for i in 1 2; do /d' validate-parquetry.sh > validate-gwc-only.sh` then `TILE_OFFSET=4 bash -x ./validate-gwc-only.sh`. Trace preserved. Local GeoServer Cloud repo `compose/parquetry/README.md` and make targets parquetry-up/down/rebuild/status/checksums remain canonical deployment documentation.

Limitations: cold reads tens of seconds, geographic jumps costly, no global-scale rendering validation, no production concurrency certification, daily snapshot invalidation unresolved, numeric osm_id alone not compound OSM identity. Screenshot filenames are historical labels, not independent evidence of final revision.

Additional sanitized validation archives and the recorded GWC capabilities are
under `evidence/`. `configuration/reference/` contains only the relevant tracked
Compose/build/overlay references recovered from the historical integration
checkout. It excludes the data directory, security state and secrets and is not
a standalone deployable distribution.

