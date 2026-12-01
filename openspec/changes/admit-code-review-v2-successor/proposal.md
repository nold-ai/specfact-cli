## Why

The Core catalog currently defaults to the first replacement-signed Code Review release. Customers need the reviewed successor containing the native review changes, with the same archive and installed-tree verification and historical rollback.

## What Changes

- Add one official Code Review version from the immutable, verified Modules artifact commit and make it the default Code Review version.
- Retain the prior Code Review entries and the exact Project and Codebase admissions.
- Verify the successor with the replacement key and rehearse upgrade and rollback using installed Core wheels and exact published historical archives.

## Capabilities

- `code-review-v2-admission`: Promote a replacement-signed Code Review release by exact identity and preserve rollback.

## Impact

The packaged admission changes with the repository-required Core patch release to `0.56.2`. Reverting the inventory change restores the prior Code Review default. Release workflows, publication settings, and public keys retain their existing policy.

## Source Tracking

- **GitHub Issue**: #820
- **Issue URL**: <https://github.com/nold-ai/specfact-cli/issues/820>
- **Repository**: nold-ai/specfact-cli
- **Last Synced Status**: Todo
- **Parent Feature**: #353
- **Blocked by**: nold-ai/specfact-cli-modules#534. Core admission requires the exact signed Modules artifact.
