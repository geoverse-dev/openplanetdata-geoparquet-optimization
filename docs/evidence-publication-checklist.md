# Evidence publication checklist

Apply this checklist before adding or publishing any evidence bundle.

## Provenance

- Record the objective, date, source project, immutable commit and dataset
  identity when available.
- Distinguish original evidence, sanitized copies, derived reports and
  transcriptions.
- Keep mutable branch names only as context; use immutable SHAs for
  reproducibility.

## Privacy and security

- Replace local usernames and absolute home paths with `<USER>` and
  `<USER_HOME>`.
- Inspect archive member names and textual content inside archives.
- Inspect extracted PDF text and document metadata.
- Inspect image metadata for author, location, comments and software paths.
- Reject credentials, authorization headers, private keys, tokens, private
  endpoints and environment dumps containing values.
- Environment variable names and redacted placeholders are acceptable; actual
  values are not.

## Repository hygiene

- Do not add generated Parquet/PBF datasets, RocksDB state, source checkouts,
  build trees, caches or duplicate extracted directories.
- Prefer compact raw result archives plus human-readable Markdown/CSV summaries.
- Preserve failures and limitations; do not publish only successful samples.
- Verify every ZIP with `unzip -t` and every repository file with
  `sha256sum -c SHA256SUMS`.
- Update `EVIDENCE.md`, the relevant research README and `CHANGELOG.md`.

## Licensing

- Repository-authored material uses Apache License 2.0.
- Third-party source, PDFs, screenshots, datasets and archived artifacts retain
  their own licenses and attribution requirements; repository inclusion does
  not relicense them.
