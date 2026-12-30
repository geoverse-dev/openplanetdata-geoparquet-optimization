# Parquetry reader improvements

## Recovered V6.3 stabilization audit — 29 December 2026

[`evidence/parquetry-v6.3-regression-audit.zip`](evidence/parquetry-v6.3-regression-audit.zip)
is the recovered, sanitized local regression archive previously listed as
missing. It retains 3,249 files, including `V6.3_REPORT.md`, `REVISIONS.txt`,
`TEST_TOTALS.txt`, source patches/new source, and upstream/candidate test logs.
Its report records 9,529 candidate reactor tests with zero failures/errors and
32 skipped. Those are historical reported results; no tests were rerun during
recovery. The upstream archived reactor has different module coverage, so
affected-module comparisons in the report are the appropriate comparison.

The archive identifies the candidate as an uncommitted patch at audit time on
`90ae32476840270caa31f009c40b97ec5d3dd4a7`, with upstream
`a695f4bea6d9bb4102502e3420c3ac9675489217`. Do not relabel it as evidence from
the later committed V6.3 revision without verifying tree equivalence.
The separate V6.3 integrated archive remains missing.

Local user/home paths and user locale properties were neutralized, ZIP metadata
normalized and internal SHA-256 checksums regenerated. All report XMLs remain
parseable. The existing V6.2.2 audit copy already preserves the earlier local
archive and was not replaced. Originals remain external pending local cleanup.
See [`scripts/sanitize_audit_archive.py`](scripts/sanitize_audit_archive.py)
for the reproducible sanitization procedure; provide local identities using
`--identity` and keep original archives outside Git.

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

