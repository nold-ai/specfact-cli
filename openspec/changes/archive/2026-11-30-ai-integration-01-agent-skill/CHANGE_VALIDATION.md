# Change Validation: ai-integration-01-agent-skill

## Status

The owner approved the corrected scope. Implementation and verification are tracked in [PR #814](https://github.com/nold-ai/specfact-cli/pull/814).

## Rescope Decision

- #251 retains Feature parent #372.
- Scope is limited to shared discovery, integrity verification, installation, update, uninstall, and canonical `.agents/skills` export of module-owned skills.
- The signed modules #434 identity owns preflight and implementation-check workflow content; #253 owns generated instructions; preflight-04 owns external adapter packages.

## Implementation boundary

The approved planning snapshot defines six requirements. The implementation uses
the approved design's scope and ownership rules.

- Project and user exports use `.agents/skills/<skill-id>/` relative to the project or the user's home.
- Skill IDs and asset paths are validated before writes. The selected root contains the inventory and all managed paths.
- Update and uninstall stop on drift in inventory-owned files. Unrecorded assets remain in place.
- Signed release approval still applies to the optional preflight and checkpoint workflows.

The mapped and supplemental tests are described in [TDD_EVIDENCE.md](TDD_EVIDENCE.md).

## Dependency Review

- Parent Feature: core [#372](https://github.com/nold-ai/specfact-cli/issues/372).
- Generic discovery/install/export has no native #434 blocker. Optional checkpoint/conformance assets from [#434](https://github.com/nold-ai/specfact-cli-modules/issues/434) are integrated only after their signed publication.
- Native downstream verified: core [#253](https://github.com/nold-ai/specfact-cli/issues/253).
- GitHub readback verified the retained User Story parent #372, project `SpecFact CLI` / `Todo`, assignee `djm81`, and the required labels.

## Scope amendment validation on 2026-11-30

- Strict validation on `origin/dev` at `489949c2` exited 1 because the
  scope amendment was outside the requirements section and would be dropped
  during archival.
- Strict validation passed after moving the existing scope into the spec.
  Generic discovery, installation, and export can proceed independently.
  Optional preflight and checkpoint assets require their own signed publication.
- A disposable archive promoted the purpose and all six requirements with their
  scenarios. Strict validation of the resulting canonical spec passed.
- GitHub confirmed #251 is open and Todo, with parent #372, the expected labels
  and assignee, and no open blockers or linked implementation PR. It blocks #253.

## Historical validation on 2026-08-25

- `openspec status --change ai-integration-01-agent-skill --json`: PASS on 2026-08-25; all required proposal artifacts reported complete.
- `openspec validate ai-integration-01-agent-skill --strict`: PASS on 2026-08-25.
- Markdown lint limited to changed planning Markdown: PASS on 2026-08-25.
- Staged schema-v2 Requirements planning evidence: PASS on 2026-08-25 with inspection-only cases and no test selectors or execution claims.

## Decision

The dispatcher claimed #251 with owner approval. Final review and merge remain separate from scope approval.
