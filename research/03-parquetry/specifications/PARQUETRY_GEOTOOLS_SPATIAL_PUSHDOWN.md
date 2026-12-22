# Parquetry / GeoServer Cloud — spatial pushdown fix and development handoff

## Instructions to the VS Code coding agent

This is a multi-repository workspace containing Parquetry, GeoTools, GeoServer, GeoServer Cloud and related projects. Locate the existing local checkouts; do not clone repositories, switch branches, update dependencies or discard local changes automatically.

**Current task: make the minimal fix in `parquetry-geotools` for implicit default geometry resolution, compile the affected module and stop.** The developer will drive deployment and HTTP validation interactively. Do not run broad audits, full test suites, benchmarks, Docker builds, deployments or unrelated refactoring. Do not commit or push. Do not fix the remote-object consistency issue in this task.

## 1. Objective and environment

The longer-term goal is interactive OSM cartography directly from a remote planet-scale GeoParquet file using GeoServer Cloud WMS/WFS (and eventually MVT) with GeoWebCache, without importing the planet into PostGIS or downloading the entire file.

- Parquetry repository: https://github.com/tileverse-io/parquetry
- Reference development commit inspected: `ffe7403e45c8df2f64ba283e9f1e7f37526d7c72`.
- Deployed artifacts reported as Parquetry 1.0-SNAPSHOT, Tileverse 2.2-SNAPSHOT, GeoTools 36.0-SNAPSHOT, GeoServer Cloud 3.1.0-SNAPSHOT, Java 25. Exact deployed commit IDs are not independently established; check local HEAD and existing build configuration before editing.
- Benchmark repository: https://github.com/geoverse-dev/geoparquet-reader-engine-benchmark
- Public dataset: https://download.openplanetdata.com/osm/planet/geoparquet/v1/planet-latest.osm.parquet
- Dataset approximately 187 GB, 1.53 billion rows; Hilbert spatial ordering and bbox covering columns. Optimization merged upstream: https://github.com/openplanetdata/openplanetdata-osm/pull/15
- GeoServer Cloud gateway: `http://localhost:9090/geoserver/cloud/`.
- WFS service: `http://localhost:9090/geoserver/cloud/test/wfs`.
- WFS container: `gscloud_datadir-wfs-1`; WMS: `gscloud_datadir-wms-1`; GWC: `gscloud_datadir-gwc-1`.
- Workspace `test`, layer `test:planet-latest.osm`, EPSG:4326, geometry attribute `geometry`, attributes `osm_type`, `osm_id`, `tags`, `geometry`. No permanent layer filter. FID currently based on osm_id; OSM identity is actually the pair (osm_type, osm_id).

## 2. Observed defect

All WFS tests use version 1.0.0, MAXFEATURES=10, the same Tandil window (-59.135,-37.325,-59.125,-37.315), and GML output.

| Request | Wall time | Result |
|---|---:|---|
| Standard WFS BBOX (Dec 16) | 277.32 s | 10 features |
| ECQL BBOX with explicit geometry | 4.82 s | 10 features |
| Standard WFS BBOX repeated after ECQL | ~246 s | 10 features |
| OGC XML BBOX without PropertyName (Dec 17, after WFS restart) | 252.938145 s | 10 features, 4977 bytes |
| OGC XML BBOX with PropertyName geometry, same running WFS | 7.707877 s | 10 features, 229418 bytes |

The last pair differs only by adding `<ogc:PropertyName>geometry</ogc:PropertyName>` inside the BBOX. The explicit form is 32.8x faster. The repeated standard BBOX remained slow even after the fast ECQL query, so cache warming alone is unlikely to explain the difference. These are not controlled cold-cache benchmarks.

Earlier debug-log summaries reported approximately 476 range reads / 3.21 GB for standard BBOX, 5 / 46.69 MB for ECQL, and 474 / 3.20 GB for the standard retest. Treat these as previously reported diagnostics, not independently revalidated measurements. Standard requests appeared to read progressively from the beginning of the file. Thread dumps previously showed GeoTools FilteringFeatureReader and Parquetry DatasetFeatureReader / BatchPipeline / RowGroupPrefetcher. These observations suggest missing pushdown, not a proven deadlock.

The XML implicit response IDs were 1465323735, 1465323748, 1465323761, 1465323778, 1465323782, 1465323786, 1465323800, 1465323802, 1465323824, 1465323825. The explicit response IDs were 13295520, 275053009, 1465323735, 1465323748, 1465323761, 1465323778, 1465323782, 1465323786, 1465323800, 1465323802. Eight overlap. Different limited unordered results are not proof of incorrect filtering, nor proof of semantic equivalence. The large response may contain complex geometries. Full result equivalence remains to be verified later.

## 3. Exact code location and proposed change

Repository: `parquetry`.

File: `integrations/parquetry-geotools/src/main/java/io/tileverse/parquetry/geotools/data/FilterToPredicate.java`.

Reference source: https://github.com/tileverse-io/parquetry/blob/ffe7403e45c8df2f64ba283e9f1e7f37526d7c72/integrations/parquetry-geotools/src/main/java/io/tileverse/parquetry/geotools/data/FilterToPredicate.java

The inspected implementation contains:

```java
private Optional<Predicate> bbox(org.geotools.api.filter.spatial.BBOX f) {
    Optional<ColumnPath> geom = geometryColumn(f.getExpression1());
    if (geom.isEmpty()) {
        return Optional.empty();
    }
    BoundingBox bounds = f.getBounds();
    requireNativeCrs(bounds.getCoordinateReferenceSystem());
    Bbox box = Bbox.of2d(bounds.getMinX(), bounds.getMinY(), bounds.getMaxX(), bounds.getMaxY());
    return Optional.of(new Predicate.Spatial.BboxIntersects(geom.get(), box));
}

private Optional<ColumnPath> geometryColumn(Expression e) {
    return property(e).filter(AttributeMapping::geometry).map(AttributeMapping::path);
}

private Optional<AttributeMapping> property(Expression e) {
    if (e instanceof PropertyName name) {
        return Optional.ofNullable(attributesByName.get(name.getPropertyName()));
    }
    return Optional.empty();
}
```

`translate()` falls back to `new Result(Predicate.ALWAYS_TRUE, filter)` when leaf translation returns empty. Thus a PropertyName representing the default geometry with an empty name cannot be resolved by the exact-name lookup, and the filter can become entirely residual. This is the leading source-level hypothesis, not yet confirmed by inspecting the actual runtime filter object or running a regression test.

### Implementation requirements

1. Inspect only the local versions of `FilterToPredicate`, `FeatureTypeMapper` (especially `Mapping` and `AttributeMapping`), the feature source constructing the translator, and relevant existing tests. Confirm that the defect is still present; if already fixed, report and stop rather than duplicate a fix.
2. Determine how the actual feature type's default geometry descriptor is selected and represented in the mapping. Use that authoritative descriptor or an existing primary/default geometry mapping. Do not select the first geometry attribute arbitrarily. If the translator lacks the information, pass the default geometry name/mapping from its existing construction site, or extend the mapping minimally using the same feature type construction logic.
3. Change `geometryColumn(Expression)` to recognize the GeoTools implicit default geometry reference (normally a `PropertyName` whose name is empty; verify local GeoTools representation). Resolve it to the actual default geometry's physical ColumnPath. Handle null only if supported by the local GeoTools contract. Preserve explicit property resolution and existing fallback for unknown or non-geometry properties. If no default geometry exists, keep the residual fallback.
4. Keep the fix scoped to spatial geometry resolution. Do not globally reinterpret empty property names in scalar/nested attribute filters. Preserve existing CRS validation and spatial predicate/residual semantics. Do not change row-group pruning, limit handling, cache or HTTP code.
5. Expected behavior: explicit `geometry` and implicit default geometry produce the same `Predicate.Spatial.BboxIntersects` for the same native bounds and the same residual handling. Other spatial operators sharing `geometryColumn` may benefit; do not change their semantics.

Illustrative pseudocode (adapt to actual local types, not a blind patch):

```java
private Optional<ColumnPath> geometryColumn(Expression e) {
    if (e instanceof PropertyName p && isImplicitDefaultGeometry(p)) {
        return defaultGeometryMapping
                .filter(AttributeMapping::geometry)
                .map(AttributeMapping::path);
    }
    return property(e).filter(AttributeMapping::geometry).map(AttributeMapping::path);
}
```

`defaultGeometryMapping` and `isImplicitDefaultGeometry` above are illustrative, not existing API names. If local code differs materially or the hypothesis is contradicted, stop and explain before expanding scope.

### Regression coverage and build budget

Add a small focused regression test to the existing translator tests if straightforward: construct BBOX filters programmatically with the actual GeoTools FilterFactory API using `ff.property("")` and `ff.property("geometry")`; compare pushed predicates and residuals. Include a multiple-geometry case if an existing fixture makes this easy, and preserve unknown-property fallback. Do not use ECQL `BBOX('',...)`: it is a string literal and was rejected by GeoTools before reaching Parquetry.

Do not launch a test suite or benchmarks automatically. Compile only the affected module using the existing workspace Maven wrapper/configuration. Inspect the reactor path first. A possible command from Parquetry root is:

```bash
./mvnw -pl integrations/parquetry-geotools -am -DskipTests -Dgpg.skip=true -Dmaven.javadoc.skip=true compile
```

Adjust module selector to actual local POM if necessary. Prefer the smallest build supported by existing installed dependencies. Do not use `-Dmaven.test.skip=true` blindly: prior reactor builds had missing test-JAR dependencies with that option. If compilation requires broader dependency installation, report the blocker and ask before a costly build. Do not claim tests passed if they were not run. No GeoServer Cloud rebuild or deployment in this task.

## 4. Manual HTTP validation — developer will run later

After the developer installs the patched artifact and rebuilds/redeploys the relevant service, use these commands. Do not execute them automatically as part of this task.

```bash
BASE='http://localhost:9090/geoserver/cloud/test/wfs'
BBOX='-59.135,-37.325,-59.125,-37.315'
COMMON=(--data-urlencode 'SERVICE=WFS' --data-urlencode 'VERSION=1.0.0' --data-urlencode 'REQUEST=GetFeature' --data-urlencode 'TYPENAME=test:planet-latest.osm' --data-urlencode 'MAXFEATURES=10')
FMT='HTTP: %{http_code}\nTime: %{time_total}s\nSize: %{size_download}\n'

# A: standard WFS BBOX
curl -sS --max-time 300 -G "$BASE" "${COMMON[@]}" \
  --data-urlencode "BBOX=$BBOX" -o /tmp/tandil-bbox.gml -w "$FMT"

# B: explicit ECQL BBOX
curl -sS --max-time 300 -G "$BASE" "${COMMON[@]}" \
  --data-urlencode "CQL_FILTER=BBOX(geometry,$BBOX)" \
  -o /tmp/tandil-cql.gml -w "$FMT"

# C/D: XML BBOX, implicit vs explicit geometry
for mode in default explicit; do
  property=''
  if [ "$mode" = explicit ]; then
    property='<ogc:PropertyName>geometry</ogc:PropertyName>'
  fi
  filter="<ogc:Filter xmlns:ogc=\"http://www.opengis.net/ogc\" xmlns:gml=\"http://www.opengis.net/gml\"><ogc:BBOX>${property}<gml:Box srsName=\"EPSG:4326\"><gml:coordinates>-59.135,-37.325 -59.125,-37.315</gml:coordinates></gml:Box></ogc:BBOX></ogc:Filter>"
  curl -sS --max-time 300 -G "$BASE" "${COMMON[@]}" \
    --data-urlencode "FILTER=$filter" \
    -o "/tmp/tandil-xml-$mode.gml" -w "$FMT"
done

for f in /tmp/tandil-bbox.gml /tmp/tandil-cql.gml /tmp/tandil-xml-{default,explicit}.gml; do
  echo "=== $f ==="
  grep -o '<gml:featureMember>' "$f" | wc -l
  grep -o 'fid="[^"]*"' "$f"
  grep -o 'ServiceExceptionReport' "$f" | head -1
done
```

HTTP 200 alone is insufficient: GeoServer may return an XML ServiceExceptionReport with HTTP 200. Compare feature counts, timing, range traffic and exceptions. For correctness later compare complete unordered sets of `(osm_type, osm_id)` and geometry/filter semantics on a bounded window, without MAXFEATURES truncation (or with a verified non-truncating limit). Do not assume equal limited results are required without ordering. Test cold/warm cases separately on a stable object version.

Existing debug settings for WFS:

```yaml
LOGGING_LEVEL_IO_TILEVERSE_PARQUETRY: DEBUG
LOGGING_LEVEL_IO_TILEVERSE: DEBUG
```

Capture logs around each request using `docker logs --since ... --until ... gscloud_datadir-wfs-1`. Avoid mixing concurrent request traffic. Later test WMS 1.1.1 with EPSG:4326, same BBOX, WIDTH=512, HEIGHT=512, FORMAT=image/png, LAYERS=test:planet-latest.osm, STYLES=, using the workspace WMS endpoint. Validate actual image content and timing before enabling GWC. GWC tile caching and metatiling are follow-up work, not part of this fix.

## 5. Separate known issue: remote object version consistency — DO NOT FIX NOW

The planet URL is mutable. On Dec 15 the observed HEAD returned length 186757488876 and ETag `"73e25d0a3734ca638003768218ee1342-5566"`. On Dec 17 it returned length 186823502707, ETag `"2b28b725f87e3dfec8bd7cef3f64d6f1-5568"`, Last-Modified `Thu, 17 Dec 2026 05:24:06 GMT`.

Before restarting WFS on Dec 17, the implicit XML BBOX returned an exception after 6.06 s:

```
Failed to read dictionary page header for column tags.key_value.value:
Unknown CompactType code: 14 (field=PageHeader)
```

An earlier similar error involved `osm_id` and code 13. Restarting WFS restored valid reads. This suggests stale metadata/offsets or cached ranges across object replacement, but does not establish which component is responsible. Future investigation should consider reader lifetime, version-aware cache keys, ETag/If-Match on range reads, and safe refresh or fail-fast behavior. Do not mix this with the spatial fix. For manual validation, check the HEAD ETag before and after tests; restart WFS if the object has changed and stale-state errors appear. Restart is a diagnostic workaround, not a production solution.

## 6. Stop condition and handoff

After the minimal edit and targeted compilation, stop and report:

- Local repository HEAD and exact files changed.
- Whether the suspected empty/default property resolution defect was confirmed by source inspection, and any remaining uncertainty.
- How the actual default geometry mapping is resolved and why explicit/unknown properties remain safe.
- Regression test added (if any), whether executed or not.
- Exact compile command and outcome; any blocker.
- What artifact/build step the developer needs next to deploy the fix.

Do not proceed to deployment, benchmarks, additional fixes or commits until the developer explicitly requests them. The developer will continue the conversation from this context in VS Code.
