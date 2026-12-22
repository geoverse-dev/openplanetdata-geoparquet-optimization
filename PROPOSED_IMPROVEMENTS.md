# Proposed improvements

Every item in this document has status **NOT IMPLEMENTED — Future work**.

| Proposal | Current evidence/problem | Potential benefit | Repository / dependencies | Risk / priority |
|---|---|---|---|---|
| Immutable planet snapshot references | `planet-latest` is mutable; ETags identify observed objects but do not preserve them | Stronger historical comparability | Producer/publication infrastructure | Storage and lifecycle cost; high |
| Complete-run detection | Historical packages do not all prove expected reader × query × repetition cardinality | Prevent partial runs being summarized | Benchmark | Backward compatibility; high |
| Immutable reader profiles | Historical runs depended on dirty trees, SNAPSHOTs and environment defaults | Reproducible configuration identity | Benchmark/dependency publishing | Maintenance burden; high |
| Automated historical comparison | Compatibility is currently reviewed manually | Faster qualified comparisons | Benchmark/reporting | Easy to compare incompatible runs; medium |
| Report completeness diagnostics | Some archives lack reports or metrics | Explicit missing/unavailable fields | Benchmark/reporting | Must not represent unavailable as zero; medium |
| Stronger dependency locking | SNAPSHOT resolution is not immutable | Rebuild confidence | Parquetry/Tileverse/GeoServer Cloud | Cross-project coordination; high |
| Equivalent cache/I/O metrics | Backends expose different layers and semantics | Fairer systems comparison | All readers | May be impossible without invasive instrumentation; medium |
| Memory and concurrency completion | OSM orchestrator documents incomplete extended modes | Better operational characterization | Benchmark | Requires new implementation and controlled hardware; medium |
| A3 selective WKB page acquisition | Large geometry chunks dominate some cold reads | Reduced geometry traffic | Parquetry; producer indexes/page layout | Complexity and upstream contract risk; deferred |
| Phase II producer layouts | Current 256 MB cap can still create costly cold geometry acquisition | Lower remote read amplification | OpenPlanetData producer | Dataset generation cost; high research priority |
| Automated reproducibility audit | Evidence relationships and checksums are maintained manually | Detect drift and broken provenance | Research repository | Must remain non-invasive; low |

