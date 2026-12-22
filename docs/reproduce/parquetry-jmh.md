# Parquetry JMH

Use the pinned upstream, V6.3 and V6.4 revisions from the source ledger. The
historical wrappers under `research/03-parquetry/scripts/historical/` preserve
the command shape and archived JSON preserves actual parameters/JVM arguments.
Rebuild in isolated clean worktrees with immutable dependency artifacts and the
same Java version. Preserve all forks/warmups/iterations and report individual
samples as well as summaries. Do not mix exploratory WFS latency with JMH output.
