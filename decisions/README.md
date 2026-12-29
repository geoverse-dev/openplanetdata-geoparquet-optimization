# Engineering decisions

- ADR-001: Hilbert center ordering plus broad geometries last; retain logical schema.
- ADR-002: single global file, no derived publication datasets or geometry simplification.
- ADR-003: SINGLE_PASS default, STAGED explicit opt-in; preserve upstream tests and API contracts.
- ADR-004: close V6.4 with documented upstream CLI failure and WMTS retry; A3 deferred pending producer optimization.
- ADR-005: separate research record from producer, reader and cross-reader benchmark implementation repositories.
- ADR-006: Phase II remains entirely in this research repository until an
  explicit evidence-based layout decision exists. Only the selected minimal
  pipeline implementation may then enter an `openplanetdata-osm` feature
  branch. Reader-engine validation resumes only after the resulting planet is
  generated and published with a recorded object identity.

