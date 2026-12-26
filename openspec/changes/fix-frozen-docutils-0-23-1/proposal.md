# Change: Update frozen docutils and filelock

## Why

The frozen development and CI dependency graph resolves docutils 0.23 through
Twine and readme-renderer. The local frozen audit cleared the two docutils
findings on 0.23.1. The installed license scanner reports mixed metadata and
requires an exact-version dev-only classification for the reviewed wheel.

The same frozen audit also rejects filelock 4.2.1. This change carries the
reviewed filelock 4.3.3 lock and export selection from PR #830.

## What Changes

- Refresh `uv.lock` and `requirements/ci/locked.txt` for docutils 0.23.1 and
  filelock 4.3.3, preserving every other frozen dependency.
- Propose one exact dev-only entry in `scripts/license_allowlist.yaml`, with
  rationale tied to the reviewed wheel and its installed file inventory.
- Verify which docutils artifact the trusted frozen CI install used. Keep the
  source archive outside the wheel review and preserve the existing gates.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `dep-license-gate`: Bind the docutils 0.23.1 classification to the exact
  reviewed wheel selected by frozen development and CI installs.

## Impact

- The package remains in development and CI tooling. Runtime, module manifests,
  Code Review tools, and runtime-smoke dependencies are outside this change.
- The existing docutils 0.23 license record stays intact. The proposal requires
  independent approval through the normal PR process.
- There is no user-facing behavior or documentation change. Roll back the two
  generated files and the new classification together if the change is reverted.
- References [Core #747](https://github.com/nold-ai/specfact-cli/issues/747)
  without closing it. [Core #830](https://github.com/nold-ai/specfact-cli/pull/830)
  is the filelock precedent and source of the reviewed lock and export hunks.
  Serialize ownership of the shared inputs. Re-establish approval, RED, and final
  evidence on this PR for the expanded scope.
