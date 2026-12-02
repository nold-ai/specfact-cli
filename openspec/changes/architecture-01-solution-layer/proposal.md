# Change: Architecture Boundary Validation Inputs

## Why

Architecture context is valuable to SpecFact when it helps validate code reality:
boundary violations, missing ADR evidence, stale component ownership, and
contracts that no longer match the intended design. SpecFact should not compete
with planning or architecture-generation tools.

This change narrows the old solution-layer proposal to architecture-boundary
records and source-linked evidence associations.

## Ownership Alignment (2026-06-06)

- Repository assignment: `split/rescope`
- Core-owned scope retained here: architecture input schema, optional namespace ownership,
  and source/evidence associations.
- Bundle-owned follow-up required: runtime delivery belongs to the canonical
  grouped module command model.
- Target modules-repo follow-up issue: [#164](https://github.com/nold-ai/specfact-cli-modules/issues/164)
- Implementation MUST NOT ship architecture generation as the product path.

## What Changes

- **NEW**: Import approved boundaries, component ownership and ADR references
  from existing artifacts as optional context with exact source identity.
- **NEW**: Preserve explicit evidence associations and report missing associations
  as missing evidence. Structural readiness does not confer design-quality approval.
- **EXTEND**: Store optional context using the existing `ProjectBundle` schema
  extension mechanism. Existing bundles stay valid without migration.
- **DOWNSTREAM**: Architecture generation remains outside this change. Import
  Linter outcome integration follows input delivery and one complete usage cycle.
  Modules [#164](https://github.com/nold-ai/specfact-cli-modules/issues/164) owns
  runtime delivery under the separate grouped module boundary.

## Capabilities

### New Capabilities

- `solution-architecture`: Optional approved architecture records and their evidence associations.

### Modified Capabilities

- `data-models`: ProjectBundle extended with an optional architecture-boundary
  namespace.

---

## Source Tracking

<!-- source_repo: nold-ai/specfact-cli -->
- **GitHub Issue**: #240
- **Issue URL**: <https://github.com/nold-ai/specfact-cli/issues/240>
- **Paired Modules Runtime Issue**: nold-ai/specfact-cli-modules#164
- **Paired Modules Scope**: architecture runtime delivery
- **Last Synced Status**: proposed
- **Sanitized**: false
