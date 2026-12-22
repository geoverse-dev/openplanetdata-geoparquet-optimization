# Parquetry reader improvements

Upstream `a695f4bea6d9bb4102502e3420c3ac9675489217`; V6.3 `eec93b22e8698b20498bbfe46af8fe12aedf2658`; V6.4 `896cd6f263f6ef75d12f0d74b369d762b45dfe5a`. Historical development fork, branch `feat/spatial-read-improvements`.

V1 implicit geometry; V2 speculative prefetch; V3 predicate-first late materialization; V4 external coverings; V5 staged predicates; V6 retained chunks, ordered concurrency, MAP predicates; V6.1 thread safety; V6.2–V6.2.2 restore probe order, page planning and learned indexes; V6.3 restore upstream contracts; V6.4 explicit SINGLE_PASS default / STAGED opt-in. Historical sequence from project record; original specs and audit archive retained.

## Local evidence provenance

The external local evidence root identified as `<LOCAL_EVIDENCE>/parquetry`
contains the scripts and run artifacts used to exercise Parquetry against the
OpenPlanetData OSM GeoParquet, plus the subsequent spatial-scale, geographic
jump, concurrency, profiling, functional and GeoServer Cloud validations.
Compact original archives and their run wrappers are evidence candidates;
source checkouts, Maven build trees and duplicate extracted directories are not.

P0 preparation, P1 V6.3 screening, P2 strategy screening, P3 V6.4 default screening, P3.1 confirmatory three-fork JMH, P4 reactor, P4.1 upstream parity. See results/ for recomputed tables and evidence/ for original archives. Confirmatory shuffled +0.48% time, -0.07% allocation; JTS app-side +3.25% time, +2.44% allocation. No material regression demonstrated in these two cases. Reactor exception reproduced upstream; not fully green. A3 deferred. No new tests or builds executed for this archive.

Recovered evidence also includes sanitized spatial-scale, geographic-jump,
warm-concurrency, CPU-profile, static-audit and earlier functional archives plus
historical wrappers under `scripts/historical/`. They are preserved for audit,
not endorsed as safe current automation. Exploratory service timings must not be
presented as controlled JMH results or production scalability certification.

