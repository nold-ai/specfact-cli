# Change: Update frozen filelock to 4.3.3

## Why

The frozen Core CI graph selects filelock 4.2.1, and its security audit reports GHSA-cx2x-xp53-fq3w. The published filelock 4.3.3 release supports the existing dependency constraints and supported Python versions.

## What Changes

- Select official filelock 4.3.3 and its published hashes in `uv.lock` and `requirements/ci/locked.txt`.
- Update the existing exact-version regression case and map it to the new scenario. Preserve the assertions for registry origin, uniqueness, and wheel and source artifact hashes.

## Capabilities

### Modified Capabilities

- `dep-license-gate`: Bind the compatible fixed release to the authoritative frozen inputs.

## Impact

- Affects the frozen development and CI dependency graph. Public CLI, API, package metadata, and user documentation have no behavioral change.
- Existing dependency-trust, license, frozen audit, and hosted checks apply. If the candidate fails a required check, retain the previous protected base and investigate the failed check before advancing.

## Source Tracking

- **GitHub Issue**: #747 (dependency-maintenance umbrella)
- **Issue URL**: <https://github.com/nold-ai/specfact-cli/issues/747>
- **Repository**: nold-ai/specfact-cli
- **Last Synced Status**: Open
- [Advisory](https://github.com/advisories/GHSA-cx2x-xp53-fq3w) and [downstream audit evidence](https://github.com/nold-ai/specfact-cli/pull/829)
