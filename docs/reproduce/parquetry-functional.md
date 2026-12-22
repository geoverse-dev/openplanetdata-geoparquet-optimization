# Parquetry functional validation

The historical full-reactor command is recorded in `docs/reproducibility.md` and
the retained functional archives. V6.4 was not represented as fully green:
`ExtentFilterParityIT` also failed on the pinned upstream comparison. A future
rerun must preserve complete Maven logs, Surefire/Failsafe XML, resolved
dependencies and both candidate/upstream results. Never convert a known failure
or missing module into a pass by omission.
