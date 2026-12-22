# Reproducibility

Pin commit, input snapshot/ETag, binary hashes, Java/DuckDB versions, hardware, cache state and query parameters. Preserve raw outputs and failures. Do not compare warm and cold configurations as equivalent. Do not run archived installers blindly.

Producer commands and v0.9 local fixes: see Phase I report page 9. Parquetry functional command: `./mvnw -B -ntp -Dgpg.skip=true -Dmaven.javadoc.skip=true -DskipTests=false -Dmaven.test.skip=false clean verify`. P4.1 targeted: `./mvnw -B -ntp -pl :par -am -Dit.test=ExtentFilterParityIT -Dsurefire.failIfNoSpecifiedTests=false -Dfailsafe.failIfNoSpecifiedTests=false -Dgpg.skip=true -Dmaven.javadoc.skip=true verify`. JMH build: `./mvnw -Pbenchmarks -pl :parquetry-benchmarks -am -DskipTests -Dgpg.skip=true -Dmaven.javadoc.skip=true package`. JMH JSON preserves actual parameters and JVM args; original shell wrappers not all recovered. Do not present reconstructed commands as original scripts.

Future run record: objective, hypothesis, date, exact commands, environment, dataset identity, baseline, results, raw evidence, limitations, decision. Verify checksums with `sha256sum -c SHA256SUMS` from repo root.

## Evidence sanitization

Before publication, replace local usernames and absolute home paths in text logs
and textual archive members with `<USER>` and `<USER_HOME>`. Do not alter measured
values, timestamps, versions or command arguments unrelated to local identity.
Rebuild affected archives, verify them with `unzip -t`, and regenerate both
`SHA256SUMS` and the hashes in `EVIDENCE.md`. Repository hashes identify these
sanitized copies; retain originals outside the public repository when needed.

