## Why

The published cutoff prevents the retired module key from authorizing official artifacts. Reviewed v2-signed versions now need an explicit route to customers. Core publication also needs a reviewed path that does not use a long-lived PyPI upload token or the retired module signer.

## What Changes

- Retain the immutable historical inventory and admit only Project 0.41.34, Code Review 0.51.4, and Codebase 0.42.4 at their verified archive and installed-tree digests. Serve each added archive from the paired Modules review commit.
- Show the admitted releases in the official catalog and preserve explicit installation of historical versions. The existing official integrity checks still run before dependencies and during load.
- Replace Core publishing authority with protected main dispatch and PyPI Trusted Publishing. Keep each production write gated. The Modules PR owns the three archive files and its separate release workflow.

## Capabilities

- `v2-release-cutover`: A consumer admits reviewed v2 modules by exact digest. The producer uses explicit protected release gates.

## Impact

- Core marketplace discovery and publishing workflows change. No bundled module manifest or signing key changes.
- Keep historical rollback digests. Revert the Core admission to recover the earlier default catalog and policy, then reinstall the matching released module versions.
- Update the existing module security and release contributor guidance under separate headings.

## Source Tracking

- **GitHub Issue**: #816
- **Issue URL**: <https://github.com/nold-ai/specfact-cli/issues/816>
- **Repository**: nold-ai/specfact-cli
- **Last Synced Status**: Todo
- **Parent Feature**: #353
- **Blocked by**: nold-ai/specfact-cli-modules#534. The exact Modules candidate commit must be retained for promotion.
