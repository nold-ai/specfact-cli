# Change: Give installed users the async policy migration command

## Why

When a project supplies unsupported custom legacy async rules, the installed Core checker returns structured failure and directs users to a Hatch task defined in the Core source repository. External projects need a command available through their installed Core Python environment.

## What Changes

- ADD an explicit installed built-in async-checks command to the custom-policy migration diagnostic.
- Preserve the invalid-policy result, its JSON diagnostics and findings, and the original source and policy bytes.
- Bind one focused verification case to this behavior. The broader scanner retirement evidence remains in `retire-core-semgrep`.

## Capabilities

### New Capabilities

- `core-async-migration-guidance` records only the installed recovery command for a rejected custom async policy. Its archive does not depend on the broader scanner retirement archive.

## Impact

- Affected code is the migration message for a readable unsupported custom policy in `src/specfact_cli/analyzers/async_checks.py`.
- The installed analyzer interface, dependencies, other diagnostics, and Codebase integration remain unchanged. The command operates offline.
- Review existing CLI help and documentation for the supported entry point. The runtime diagnostic is the documented recovery surface for this correction.

## Source Tracking

- **GitHub Issue:** #797
- **Issue URL:** <https://github.com/nold-ai/specfact-cli/issues/797>
- **Repository:** nold-ai/specfact-cli
- **Last Synced Status:** Todo
