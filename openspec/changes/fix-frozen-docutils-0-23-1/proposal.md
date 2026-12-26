# Change: Update frozen docutils to 0.23.1

## Why

The frozen development and CI dependency graph resolves docutils 0.23 through
Twine and readme-renderer. The local frozen audit cleared the two docutils
findings on 0.23.1. The installed license scanner reports mixed metadata and
requires an exact-version dev-only classification for the reviewed wheel.

## What Changes

- Refresh `uv.lock` and `requirements/ci/locked.txt` for docutils 0.23.1 only.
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
  owns separate filelock work on the same frozen paths. Serialize work on those
  files and report inherited filelock findings separately.
