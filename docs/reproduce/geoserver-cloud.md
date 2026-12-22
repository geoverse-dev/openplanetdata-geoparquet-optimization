# GeoServer Cloud validation

`research/04-geoserver-cloud/configuration/reference/` is a sanitized historical
configuration excerpt, not a turn-key deployment. Reproduction requires the
pinned Parquetry/Tileverse artifacts, GeoServer Cloud checkout, dataset identity,
catalog overlay, service limits and cache settings documented in the workstream
README. Keep secrets and the runtime data directory outside version control.
Run WFS, WMS and WMTS independently before combined tests; record capabilities,
HTTP status, cache headers and service logs. The initial combined WMTS 400 cause
is unknown and must not be retroactively assigned.
