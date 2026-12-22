# Historical reproduction guides

These guides describe what an informed rerun would require. They do not execute
anything and do not promise identical latency against a mutable remote object.

- [Producer Phase I](producer-phase-i.md)
- [Global reader benchmark](global-reader-benchmark.md)
- [Parquetry JMH](parquetry-jmh.md)
- [Parquetry functional validation](parquetry-functional.md)
- [GeoServer Cloud](geoserver-cloud.md)
- [Historical reports](historical-reports.md)

Before any rerun, pin source revisions and dependency artifacts, capture the
dataset size/ETag, record hardware/network/cache state, and use a new output
directory. Never download the full planet merely to run the remote benchmark.
