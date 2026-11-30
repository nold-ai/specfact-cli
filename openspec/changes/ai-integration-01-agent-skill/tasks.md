# Tasks: ai-integration-01-agent-skill

## Scope rescope — 2026-09-20

Remove the prerequisite on modules #434 for generic skill discovery/install/export. Validate against a bounded module-owned fixture and signed assets where used. Install optional preflight/checkpoint assets only once their own signed release exists. Keep safe writes, identity, collision handling, and inventory; this issue does not author assurance workflow content.

This owner-requested scope amendment takes precedence over conflicting default-workflow or dependency wording below. It changes planning only; runtime policy is unchanged. [Replacement policy](../requirements-09-minimal-evidence/proposal.md).

Implementation discipline: use focused regression/reproduction and current-run results. Any task requiring immutable hosted RED, frozen test authoring or approval receipts merely to implement this feature is superseded; tests of an explicitly selected optional seal feature remain in scope.

At the time of this rescope, the implementation tasks below were open.

## 1. Dedicated session, worktree, and readiness

- [x] 1.1 In a dedicated issue-linked session, create `feature/ai-integration-01-agent-skill` from current `origin/dev` in a new core worktree before any implementation edit.
- [x] 1.2 Refresh hierarchy metadata and verify #251 retains parent #372, complete labels/project/assignee, absence of a generic modules #434 prerequisite, and no concurrent `In Progress` owner.
- [x] 1.3 Verify the bounded module-owned descriptor/asset fixture and core module discovery/safe-write contracts against current repository reality.
- [x] 1.4 Check effective contributor governance at session start. The lean evidence task below applies after its governance migration or an explicit owner-authorized exception; otherwise follow current evidence requirements. Do not block this independent feature on the complete R09 runtime rollout.

## 2. Specification and failing-first evidence

- [x] 2.1 Finalize descriptor, discovery, trust, canonical `.agents/skills`, inventory, collision, update, and uninstall deltas without adding workflow content or adapters.
- [x] 2.2 Add tests mapped to all discovery/export/idempotency/drift/collision/uninstall scenarios.
- [x] 2.3 Run relevant regression tests before production edits, summarize meaningful failures briefly, and reference ordinary CI artifacts where available; no authored TDD ledger is required.

## 3. Minimal distribution implementation

- [x] 3.1 Implement module-owned skill discovery and integrity/compatibility validation.
- [x] 3.2 Implement canonical `.agents/skills` installation/export and inventory-backed update/uninstall.
- [x] 3.3 Verify fixture assets pass through unchanged, using signed assets where policy requires; add optional preflight/conformance assets only after their own signed publication; do not add validator, checkpoint, or workflow semantics to core.

## 4. Passing evidence and quality gates

- [x] 4.1 Re-run mapped tests and capture passing evidence after implementation.
- [ ] 4.2 Run required format, type, lint, contract, smart-test, test, and SpecFact code-review gates; resolve all findings.
- [x] 4.3 Run `openspec status --change ai-integration-01-agent-skill --json` and `openspec validate ai-integration-01-agent-skill --strict`.
- [x] 4.4 Document canonical export, conflicts, uninstall, and ownership limits using observed behavior.

## 5. Delivery and post-merge cleanup

- [ ] 5.1 Hand the exact installation/export contract to #253 and keep external adapter packaging downstream.
- [x] 5.2 Open the implementation PR to `dev` as the final pre-merge task, linking #251 and the verified descriptor/asset contract.
- [ ] 5.3 After merge, run `openspec archive ai-integration-01-agent-skill`, update ordering/wiki source state, and remove the dedicated worktree and merged branch.
