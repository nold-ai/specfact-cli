# OpenSpec Change Order

This document is the **single source of truth for active work** in this
repository. It lists what is in flight, what is paused, and the order in which
active changes should be implemented.

## CLI startup and installed module integrity hotfix

[Core #808](https://github.com/nold-ai/specfact-cli/issues/808) tracks
Typer startup compatibility. [Core #809](https://github.com/nold-ai/specfact-cli/issues/809)
tracks inactive module cache verification. The
[core hotfix](changes/fix-typer-startup/proposal.md) contains both deltas for one
release verification run. Modules #523 owns the separate Spec-Kit preset work.

## Permanent Semgrep retirement (2026-11-21)

[Core #797](https://github.com/nold-ai/specfact-cli/issues/797) and [retire-core-semgrep](changes/retire-core-semgrep/proposal.md) own core scan and independent CI migration. Core #769 remains ordinary local report adoption. Temporary recovery in #780 and #796 remains separate. Coordinate the trusted-local module cutover and installation matrix through modules #514, #515, #516 and #523.

## Module dependency constraints (2026-11-22)

[Core #798](https://github.com/nold-ai/specfact-cli/issues/798) follows [core #797](https://github.com/nold-ai/specfact-cli/issues/797) and unblocks the six-launcher runtime acceptance in [modules PR #524](https://github.com/nold-ai/specfact-cli-modules/pull/524).

## High-priority trusted local Code Review reset (2026-10-16)

Planned only. The approved ordinary local sequence is
[modules #513](https://github.com/nold-ai/specfact-cli-modules/issues/513) (`code-review-17-project-runtime-bootstrap`)
-> [modules #514](https://github.com/nold-ai/specfact-cli-modules/issues/514) (`code-review-18-project-standards-and-checks`)
-> [modules #515](https://github.com/nold-ai/specfact-cli-modules/issues/515) (`code-review-19-local-report-and-cutover`)
-> [core #769](https://github.com/nold-ai/specfact-cli/issues/769) ([`code-review-local-report-adoption`](changes/code-review-local-report-adoption/proposal.md))
-> [modules #516](https://github.com/nold-ai/specfact-cli-modules/issues/516) (`code-review-20-external-installation-acceptance`).
Core #769 has only modules #515 as its direct blocker and blocks only modules #516.

This reset removes capsule infrastructure from ordinary trusted-local scope and plans report schema 2.0.
It makes no shipped-support claim. Older capsule/runtime references below remain historical or separate protected work, not current local reset acceptance.
Core protected #680 remains separate and cannot be satisfied by local schema 2.0. C15 core #679 and modules #417 retain owners, status, and acceptance.
Optional preflight, architecture, and Requirements addons may consume later without blanket blocker edges.
Independent security modules #511 and core #719/#718 and existing signing gates remain independent.

## Authorized #747 dependency stack (2026-10-10)

### Dev-first 0.55.11 security completion (2026-10-25)

The owner requires the missing reviewed security updates to enter a PR to
`dev` before the main release. The additive
[`security-dependencies-0-55-11-dev`](changes/security-dependencies-0-55-11-dev/proposal.md)
change tracks this follow-up under issue #780. Preserve the delivered #784
change, original evidence and current dev runtime/three-audit protections.
PR #785 remains an incomplete draft release prefix. Native bootstrap and
CI-only signatures must be resolved through their legitimate gates. No merge
or publication is authorized.

### Official dependency hotfix and temporary MCP exception (2026-10-21)

[PR #782 / issue #780](changes/isolate-semgrep-security-runtime/proposal.md) retains
certifi 2026.10.19 and core 0.55.11. The owner rejected the Semgrep fork and
requested its removal. Use official packages only. Latest official Semgrep still
pins MCP 1.29.0; the owner authorized one exact, expiring advisory exception
through 2026-11-04 while upstream remains blocked. Keep every strict audit and
required CI check, independent scanner coverage and CI/CD-only signing. Actual
final authority and verified coverage precede readiness or related-PR closure.
A later dependency-only hotfix starts from published v0.55.4, not all dev runtime
commits. No merge, package publication or promotion is authorized here.

The owner approved `dev <- #744 <- #727 <- #752 <- #754 <- #753`, retaining
all PR numbers and compatible JSON 2.21.2/Jekyll 4.4.1. After #758 reserved
0.55.5 on protected dev, the required version gate selects one 0.55.6 bugfix release.
The merged #756 evidence remains historical and unchanged. Reconcile conflicting
planning PR #748 and the internal wiki; broader inventory and JSON 3 migration
remain deferred. Keep #747 open. New native RED/final evidence and ordinary quality,
security, signature and exact authority gates remain required for this stack.

## Focused #747 baseline repair (2026-10-09)

The owner authorized dependency-update-consolidation's focused security slice and
versioning fixture repair to unblock #755. Original #748 remains broader planning.
This branch covers only the focused scenarios; existing gates, authentic RED and final
authority remain required.

## Agentic SDLC adjustments (2026-10-04)

The owner-approved [delivery roadmap](AGENTIC_SDLC_ROADMAP.md) adds bounded compatibility, optional decision-context, ecosystem and calibration stories. It preserves the lean release chain and keeps context-bound assurance opt-in. This section supersedes stale status/dependency wording below. Modules #481 is **In Progress**, with takeover authorized; follow-up fetched issues are Todo. Runtime work is not completed by this planning update. Core #742 tracking and its amended proposal are present on refreshed dev. Modules #481 remains In Progress; paired workflow and roadmap implementation stories remain Todo on 2026-10-11.

| Order | Owning work | Delivery and dependency boundary |
|---|---|---|
| 1 | Modules [#481](https://github.com/nold-ai/specfact-cli-modules/issues/481) / core [#740](https://github.com/nold-ai/specfact-cli/issues/740) | Pure current-run reconciliation, then core protected execution/rollout. No context, graph, seal or telemetry prerequisite. |
| 2 | Core [#749](https://github.com/nold-ai/specfact-cli/issues/749) / modules [#490](https://github.com/nold-ai/specfact-cli-modules/issues/490) | Pinned upstream profiles: shared core contract before module consumption; does not block ordinary lean delivery. |
| 3 | Core [#750](https://github.com/nold-ai/specfact-cli/issues/750) / modules [#491](https://github.com/nold-ai/specfact-cli-modules/issues/491) | Optional context and separate digest: shared core contract before module consumption; does not block ordinary lean delivery. |
| 4 | Modules [#483](https://github.com/nold-ai/specfact-cli-modules/issues/483) / core [#742](https://github.com/nold-ai/specfact-cli/issues/742) | Signed #481 -> signed #483 -> core runtime adoption. Context-bound integration is optional; standalone adapter/projection development is independent. |
| 5 | Modules [#492](https://github.com/nold-ai/specfact-cli-modules/issues/492) | Thin Spec Kit invocation extension, GitHub Action/summary and located SARIF projection. Native JSON is authoritative. Hook import compatibility waits for the exact supported extension profile; full workflow use waits for released #483. |
| 6 | Modules [#164](https://github.com/nold-ai/specfact-cli-modules/issues/164) / core [#240](https://github.com/nold-ai/specfact-cli/issues/240), then modules [#230](https://github.com/nold-ai/specfact-cli-modules/issues/230) / core [#524](https://github.com/nold-ai/specfact-cli/issues/524) | Approved inputs first; one real usage cycle precedes Import Linter evidence. No duplicate graph engine or architecture authoring. |
| 7 | Core [#682](https://github.com/nold-ai/specfact-cli/issues/682) / modules [#431](https://github.com/nold-ai/specfact-cli-modules/issues/431), core [#684](https://github.com/nold-ai/specfact-cli/issues/684) / modules [#434](https://github.com/nold-ai/specfact-cli-modules/issues/434) | Optional context binding and affected obligations. Preserve the context-free optional assurance chain; selected context binding alone waits for its contracts. Share #483 budgets. |
| 8 | Modules [#169](https://github.com/nold-ai/specfact-cli-modules/issues/169) / core [#247](https://github.com/nold-ai/specfact-cli/issues/247); modules [#493](https://github.com/nold-ai/specfact-cli-modules/issues/493) | Optional Statement v1/SCAI v0.3 export and a separate exploratory pilot. No new signer/store or analytics platform; #170/#171 remain later consumers. |

## Minimal-evidence rescope (2026-09-20)

The paired `requirements-09-minimal-evidence` owns the default policy correction:
[core #740](https://github.com/nold-ai/specfact-cli/issues/740) and [modules #481](https://github.com/nold-ai/specfact-cli-modules/issues/481). Implementation order is signed modules
current-run contract -> core adoption/pilot -> coordinated organization/repository
cutover. Existing corrected R07 is superseded planning, not an additional prerequisite.
R08 remains abandoned. Runtime and branch rules have not changed in this planning update.

For every independently runnable change rescoped here, check effective governance
at implementation start. Lean evidence tasks apply after the governance migration
is merged or under an explicit owner-authorized exception; otherwise current
requirements still apply. A proposal does not bypass required checks. This
transition does not add a dependency on the complete R09 runtime rollout.

Optional preflight keeps core #682 -> modules #431, then core #683 after both
modules #431 and independently delivered C14 #680 -> modules #432 -> core #684/modules #434.
Remove default dependencies C14 #680 <- #431, C15 #417 <- #432, generic skills
core #251 <- #434, and native execution #460 <- #434. Optional adapters #433 require
both #434 and core #253 explicitly. C14/C15 retain their actual producer, layout,
policy/profile/exception and release prerequisites. No full-chain graph or preflight
release blocks the new MEB stories. This section supersedes contradictory historical
ordering prose below; individual affected proposals carry the same scope amendment.

Core #680/#679 and modules #417 were recovered from uncommitted planning-only feature worktrees into local `dev` and the R09 planning worktrees on 2026-09-20. Remote integration remains pending. All three remain planned; no implementation was imported. Modules C14 #416 shipped and is closed, but its existing proposal remains unarchived on dev; it is distinct from core C14 adoption #680.

## Risk-first workflow amendment (2026-10-08)

Extend the existing paired `workflow-01-turn-orchestration` stories, modules [#483](https://github.com/nold-ai/specfact-cli-modules/issues/483) and core [#742](https://github.com/nold-ai/specfact-cli/issues/742), preserving the owner-approved 2026-10-04 optional-context, producer trust/basis, structured-pytest identity and shared-budget amendment. Modules owns reusable guidance/runtime; core owns wrappers/projection. Deliver skills/projection -> deterministic verification -> bounded repair -> opt-in PR automation. Skills do not activate unavailable runtime commands. The signed modules #481 -> #483 -> core #742 runtime prerequisites remain; independent projection proceeds separately. Modules #483 also retains its existing blocking relationship to core #492.

Use one or two early critical-assumption probes, evidence-based finding triage and compact one-writer repair handoffs within existing gates/budgets. No default panel, pstack installation, ledger, new interfaces or policy cutover is added. Review the initial skills/projection investment after two engineer-days. Bounded trials await the next subsequently authorized nontrivial change per repository; measurements reuse available records and do not establish causal savings. Planning creation completes no implementation/trial task and does not archive either change.

## Bounded turn workflow (2026-09-20)

`workflow-01-turn-orchestration` pairs [core #742](https://github.com/nold-ai/specfact-cli/issues/742) with [modules #483](https://github.com/nold-ai/specfact-cli-modules/issues/483). Both are planning/Todo. Core owns repository check-only adoption and canonical wrapper projection; modules owns the reusable runtime, producer adapters, local progress and bounded loops.

Native release dependencies: modules #481 -> modules #483 -> core #742 runtime adoption. Repository projection and standalone adapter development can proceed independently. R09 #740 retains its own policy cutover; C15-specific consumption retains its own signed policy readiness. Optional preflight, full-chain graph, parked findings taxonomy and generic #251/#253 installation are related, not blanket prerequisites. No workflow receipt becomes mandatory historical delivery evidence or protected CI authority.

Delivery slices: projection -> signed deterministic pre-validation/verification -> bounded local repair -> opt-in local PR automation. Verification preserves source/index contents and independent gate outcomes. Implementation uses effective governance or an explicit owner-authorized exception. Publish through normal reviewed integration and the canonical signed release path before stable downstream adoption.

## Recovered planning proposals (2026-09-20)

Recovered from uncommitted proposal-only feature worktrees into local `dev`; remote integration is still pending. These are planned changes, not active implementations. Optional preflight does not block them; signed runtime, policy/profile and exception prerequisites remain.

| Change | Issue | Status / prerequisites |
|---|---|---|
| `code-review-14-protected-range-adoption` | [#680](https://github.com/nold-ai/specfact-cli/issues/680) | Planned core consumer; shipped signed C14 producer and runtime/layout compatibility |
| `cli-val-07-code-review-gate-adoption` | [#679](https://github.com/nold-ai/specfact-cli/issues/679) | Planned C15 consumer; core C14, signed modules C15, profile, policy and exceptions |

## Status snapshot

| Bucket | Count | Location |
|---|---:|---|
| **Active-tree entries** | 48 | [`openspec/changes/`](changes/) |
| **Parking-lot entries** | 21 | [`openspec/parking-lot/`](parking-lot/) |
| **Archived** | 120 | [`openspec/changes/archive/`](changes/archive/) |

Active-tree entries count direct change folders, excluding `archive/`. They
include merged changes awaiting native archival, so this is not a count of
unfinished implementations. `openspec list` reflects this tree and no longer
presents the closed R08 proposal as active work. Under an explicit owner decision
on 2026-08-30, its complete historical folder was relocated to the dated archive without running
`openspec archive`; no unimplemented delta entered canonical specifications.
Completed changes still use native OpenSpec archival. Parking-lot proposals are
paused pending external signal, such as paying customer pull, third-party
publisher adoption, or a real evidence corpus. See
[`parking-lot/README.md`](parking-lot/README.md) for un-park triggers.

## Abandoned changes archived without specification promotion

| Change | GitHub issue | Archive status |
|---|---|---|
| [`requirements-08-bounded-red-green-proof`](changes/archive/2026-08-30-requirements-08-bounded-red-green-proof/) | [#675](https://github.com/nold-ai/specfact-cli/issues/675) / modules [#414](https://github.com/nold-ai/specfact-cli-modules/issues/414) | Closed Not Planned; never implemented; manually relocated on 2026-08-30 without `openspec archive`; canonical specs unchanged |

This is a bounded exception for an abandoned, never-implemented proposal. It is
not precedent for completed work, which must still use `openspec archive` so
implemented deltas are validated and promoted normally.

## Product thesis

SpecFact is the local validation and AI-bloat defense CLI for AI-assisted and
brownfield delivery. The active roadmap should make that thesis stronger:

- produce deterministic evidence before merge;
- detect AI-bloat, drift, weak contracts, and orphaned artifacts;
- hand remediation packets to AI IDEs without becoming the IDE;
- consume Spec Kit, OpenSpec, backlog, ADR, contract, code, and test artifacts
  as upstream inputs;
- avoid competing with upstream planning stacks that already own spec-driven or
  intent-driven authoring.

## Naming convention

- **Folder**: `<module>-<NN>-<suffix>` such as `requirements-01-data-model`.
- **Order**: lower numbers within a module come first. Cross-module dependencies
  are listed in the **Blocked by** column.

## Active tracks

### Planning integration prerequisite

`fix-planning-evidence-multichange` ([#745](https://github.com/nold-ai/specfact-cli/issues/745), PR #746) corrects planning-only review selection in the existing Requirements workflow. It unblocks coordinated planning integration in PR #741 without activating R09 or relaxing implementation proof, trusted authority, or promotion verification. PR #746 merged into dev on 2026-09-21 after its evidence checks passed; integration into planning PR #741 is in progress.

The inventory includes five product tracks and scoped reliability and documentation
follow-ups. Tracks can run in parallel; within a track, follow the order column
and the explicit dependencies below.

### Track A - Validation Evidence Spine

This is the core product path. It turns existing repo and planning artifacts
into auditable validation evidence and cleanup feedback.

| Order | Change | Issue | Positioning | Blocked by |
|---:|---|---|---|---|
| 1 | `profile-01-config-layering` | [#237](https://github.com/nold-ai/specfact-cli/issues/237) | Rollout modes for validation severity and evidence strictness | - |
| 2 | `governance-01-evidence-output` | [#247](https://github.com/nold-ai/specfact-cli/issues/247) | Evidence JSON, CI verdicts, remediation packet attachment points | modules `policy-02` |
| 3 | `governance-02-exception-management` | [#248](https://github.com/nold-ai/specfact-cli/issues/248) | Time-bound validation exceptions and waiver evidence | governance-01; modules `policy-02` |
| 4 | `traceability-01-index-and-orphans` | [#242](https://github.com/nold-ai/specfact-cli/issues/242) | Generic artifact index and orphan/drift classification across normalized inputs | requirements input contracts; other adapters optional when present |
| 5 | `validation-02-full-chain-engine` | [#241](https://github.com/nold-ai/specfact-cli/issues/241) | Validation evidence graph over existing inputs, not a product lifecycle engine | governance-01, traceability-01 |
| 6 | `dogfooding-01-full-chain-e2e-proof` | [#255](https://github.com/nold-ai/specfact-cli/issues/255) | AI-bloat defense and validation proof on real PRs | governance-01, validation-02, traceability-01 |

**Critical path**: profile-01, governance-01, and traceability-01 converge at
validation-02 -> dogfooding proof. Traceability requires requirements inputs;
governance and traceability do not block each other.

### Track B - AI IDE Validation Distribution

AI integrations should teach agents how to run SpecFact validation, interpret
evidence, apply remediation packets, and rerun proof. They should not become an
upstream intent-engineering product.

| Order | Change | Issue | Positioning | Blocked by |
|---:|---|---|---|---|
| 1 | `ai-integration-01-agent-skill` | [#251](https://github.com/nold-ai/specfact-cli/issues/251) | Verified module-owned skill distribution merged to `dev` in [#814](https://github.com/nold-ai/specfact-cli/pull/814) | Optional #434 assets require their own signed publication |
| 2 | `ai-integration-03-instruction-files` | [#253](https://github.com/nold-ai/specfact-cli/issues/253) | Generate compact AGENTS/OpenSpec/Spec Kit and harness gate references; no validation logic or adapter packaging | ai-integration-01 |
| 3 | `ai-integration-02-mcp-server` | [#252](https://github.com/nold-ai/specfact-cli/issues/252) | Later thin adapter with 2-3 validation tools only | CLI pull from ai-integration-01 |

### Track C - Upstream Context Adapters

These changes are useful only when they improve validation evidence. They import
and normalize upstream context from Spec Kit, OpenSpec, backlog systems, ADRs,
and architecture docs. They do not own authoring, ceremonies, or bidirectional
planning workflows.

| Order | Change | Issue | Positioning | Blocked by |
|---:|---|---|---|---|
| 1 | `requirements-01-data-model` | [#238](https://github.com/nold-ai/specfact-cli/issues/238) | Normalized requirements-input records for evidence | arch-07 |
| 2 | `requirements-02-module-commands` | [#239](https://github.com/nold-ai/specfact-cli/issues/239) | Import and normalize existing requirement context | requirements-01 |
| 3 | `openspec-01-intent-trace` | [#350](https://github.com/nold-ai/specfact-cli/issues/350) | Import-first OpenSpec and Spec Kit requirement evidence with pass/fail gates (rescoped 2026-07-13) | requirements-01/02 |
| 4 | `requirements-04-upstream-source-readiness` | [#648](https://github.com/nold-ai/specfact-cli/issues/648) | Reject incomplete or policy-invalid native OpenSpec and Spec Kit sources before requirement normalization | openspec-01; paired modules #346 |
| 5 | `requirements-06-evidence-enforcement` | [#657](https://github.com/nold-ai/specfact-cli/issues/657) | Enforce released Requirements evidence reports in staged pre-commit and pull-request delivery gates | released modules #361 fixture |
| 6 | `requirements-07-runtime-proof-delivery` | [#662](https://github.com/nold-ai/specfact-cli/issues/662) | Reconcile superseded R07 after replacement delivery; no independent correction pipeline | core #740 and paired modules #481 |
| 8 | `architecture-01-solution-layer` | [#240](https://github.com/nold-ai/specfact-cli/issues/240) | Architecture-boundary records and drift validation | requirements input contracts |
| Parked | `requirements-03-backlog-sync` | [#244](https://github.com/nold-ai/specfact-cli/issues/244) | Read-first drift evidence; no write-back critical path. Deprioritized 2026-07-13 behind openspec-01 | requirements-02; modules `sync-01` |
| Gated | `architecture-02-well-architected-review` | [#524](https://github.com/nold-ai/specfact-cli/issues/524) | Architecture-boundary review findings | architecture-01 shipped plus one usage cycle |
| Gated | `telemetry-01-opentelemetry-default-on` | [#518](https://github.com/nold-ai/specfact-cli/issues/518) | Opt-in validation outcome telemetry only | governance-01 evidence fields |

### Release-blocking workflow trigger fix

| Change | Issue | Scope | Dependency |
|---|---|---|---|
| `required-check-workflow-trigger-parity` | [#733](https://github.com/nold-ai/specfact-cli/issues/733) | Native required check triggers for every supported PR; preserve push filters | none; unblocks PR #732 and release PR #731 |
| `ci-02-release-workflow-review` | [#736](https://github.com/nold-ai/specfact-cli/issues/736) | Base-owned module authentication, explicit Node runtime and supplemental filter evidence; merged in PR [#738](https://github.com/nold-ai/specfact-cli/pull/738), archival pending | required-check-workflow-trigger-parity (merged); precedes docs-17 fixture finalization |

### Scoped documentation follow-up

| Change | Issue | Scope | Dependency |
|---|---|---|---|
| `docs-16-code-review-runtime-parity` | [#728](https://github.com/nold-ai/specfact-cli/issues/728) | Docs-only immutable module source and generated Code Review runtime parity | final signed modules PR [#474](https://github.com/nold-ai/specfact-cli-modules/pull/474) identity for fixture finalization; no Requirements authority changes |
| `docs-17-code-review-pytest-fixture-parity` | [#728](https://github.com/nold-ai/specfact-cli/issues/728) | Fresh authenticated native pytest RED/GREEN proof and corrected signed documentation fixture; PR [#737](https://github.com/nold-ai/specfact-cli/pull/737) has local GREEN; protected reconciliation pending | ci-02 (merged); accepted CI-signed modules PR [#478](https://github.com/nold-ai/specfact-cli-modules/pull/478) before fixture GREEN and release PR #731 |

### Track D - CLI Validation Trust

These changes make the CLI itself trustworthy enough to be the validation tool.

| Order | Change | Issue | Positioning | Blocked by |
|---:|---|---|---|---|
| 0 | `module-scope-02-preserve-user-installs` | [#699](https://github.com/nold-ai/specfact-cli/issues/699) | Preserve user-scoped modules when project copies shadow them; remove destructive discovery/doctor guidance | none; paired modules [#452](https://github.com/nold-ai/specfact-cli-modules/issues/452) is coordinated but independently mergeable |
| 1 | `cli-val-03-misuse-safety-proof` | [#281](https://github.com/nold-ai/specfact-cli/issues/281) | Misuse safety proof for user-facing commands | - |
| 2 | `cli-val-04-acceptance-test-runner` | [#282](https://github.com/nold-ai/specfact-cli/issues/282) | Acceptance-test runner for CLI behavior proof | cli-val-03 |
| 3 | `cli-val-05-ci-integration` | [#643](https://github.com/nold-ai/specfact-cli/issues/643) | Fail-closed documentation accountability and CI validation enforcement | cli-val-02, cli-val-03, cli-val-04 |

### Track E - Deterministic Pre-Implementation Assurance

Core owns durable assurance interfaces and dogfood/readiness evidence. The
modules repository owns executable validators, CLI/workflow behavior, stable
publication, checkpoints/conformance, and external adapters. Checkpoints reuse
the approved seal during implementation; final range conformance remains a
separate authority class.

| Order | Change | Issue | Positioning | Blocked by |
|---:|---|---|---|---|
| 1 | `preflight-01-design-contract-core` | [#682](https://github.com/nold-ai/specfact-cli/issues/682) | Design-contract, validation-result, canonical digest, approval-seal, and side-effect-free verifier interfaces | architecture/governance/traceability/OpenSpec import are upstream inputs, not reowned blockers |
| 2 | `preflight-03-dogfood-hardening-and-release` (core) | [#683](https://github.com/nold-ai/specfact-cli/issues/683) | Optional identity-bound C14 dogfood and readiness | core C14 [#680](https://github.com/nold-ai/specfact-cli/issues/680) and modules [#431](https://github.com/nold-ai/specfact-cli-modules/issues/431) |
| 3 | `preflight-05-implementation-conformance` (core) | [#684](https://github.com/nold-ai/specfact-cli/issues/684) | Worktree/index/range snapshots, sealed-obligation mapping, local checkpoint/final conformance results, findings, authority, and pure verifier | signed modules hardening/publication [#432](https://github.com/nold-ai/specfact-cli-modules/issues/432) |

The optional assurance chain is core #682 -> modules #431; core #683 requires
both #431 and independently delivered C14 #680, then #683 -> modules #432 ->
core #684 -> modules #434. Optional adapters #433 require both #434 and
core #253. Generic #251 -> #253 and modules C15 #417 -> core C15 #679 do not depend
on that optional runtime chain. C15 retains its actual producer/profile/policy
prerequisites. Native GitHub relationships must match this scope at readiness.

## Modify queue before implementation

No behavior implementation should start from stale upstream-planning language.
Update each proposal first, then run strict OpenSpec validation.

| Change | Required adjustment |
|---|---|
| `validation-02-full-chain-engine` | Rewrite as a validation evidence graph engine over existing inputs. Do not own requirements-to-code lifecycle authoring. |
| `traceability-01-index-and-orphans` | Keep artifact drift, orphan, and linkage evidence. Remove ceremony/dashboard positioning. |
| `requirements-01-data-model` | Reduce to optional normalized requirements-input records for validation evidence. |
| `requirements-02-module-commands` | Drop requirement authoring as a flagship path. Keep import, normalization, validation, and coverage inspection. |
| `requirements-03-backlog-sync` | Make drift detection/read-first import the product value. Keep write-back preview out of the critical path. |
| `requirements-04-upstream-source-readiness` | Keep source readiness core-owned and atomic; do not create an upstream authoring schema or require the OpenSpec CLI outside explicit or strict/enterprise policy. |
| `architecture-01-solution-layer` | Reduce to architecture-boundary validation and drift evidence. Do not generate architecture. |
| `openspec-01-intent-trace` | Done 2026-07-13: rescoped to import-first adapter consuming native OpenSpec and Spec Kit artifacts with deterministic pass/fail gates. |
| `dogfooding-01-full-chain-e2e-proof` | Rewrite proof around real PR review, JSON evidence, AI-bloat findings, remediation packets, rerun proof. |
| `ai-integration-01-agent-skill` | Decision complete 2026-08-25: keep shared module-owned skill discovery, integrity, installation, update/uninstall, and canonical `.agents/skills` export only. |
| `ai-integration-03-instruction-files` | Decision complete 2026-08-25: generate compact AGENTS/OpenSpec/Spec Kit and harness gate references only; no validation logic or external adapter packaging. |
| `ai-integration-02-mcp-server` | Gate later, after CLI validation has pull; expose only 2-3 validation tools. |
| `telemetry-01-opentelemetry-default-on` | Keep opt-in only and measure validation outcomes, not product-management workflow analytics. |
| `architecture-02-well-architected-review` | Add explicit blocked status until architecture-01 ships and completes one usage cycle. |

## Implementation waves

### Optional preflight assurance sequence

1. Implement core `preflight-01-design-contract-core` [#682](https://github.com/nold-ai/specfact-cli/issues/682).
2. Implement the unpublished modules runtime `preflight-02-assurance-runtime` [#431](https://github.com/nold-ai/specfact-cli-modules/issues/431).
3. Independently complete core C14 adoption [#680](https://github.com/nold-ai/specfact-cli/issues/680); it does not wait for preflight.
4. Run the exact preflight loop through core dogfood/readiness [#683](https://github.com/nold-ai/specfact-cli/issues/683).
5. Harden, sign, and publish the stable modules release [#432](https://github.com/nold-ai/specfact-cli-modules/issues/432) from accepted dogfood evidence only.
6. Implement core seal-bound checkpoint/conformance contracts [#684](https://github.com/nold-ai/specfact-cli/issues/684).
7. Implement, dogfood, sign, and publish modules checkpoint/conformance runtime [#434](https://github.com/nold-ai/specfact-cli-modules/issues/434).
8. Optional external adapters #433 consume both that release and independently delivered #253. Generic #251 -> #253 and C15 #417 -> #679 do not wait for #432/#434.

Every implementation item starts in its own issue-linked worktree and dedicated
session. Proposal-stage preflight review may refine another pending change only
with its owner’s explicit approval; any refinement invalidates prior readiness
and requires a complete rerun.

### Wave 1 - Scope cleanup and archives

- Archive completed active OpenSpec folders whose GitHub issues are closed.
- Move `ai-integration-04-intent-skills` to the parking lot because upstream
  intent engineering is no longer active scope.
- Convert `integration-01-cross-change-contracts` into
  [`INTEGRATION.md`](INTEGRATION.md) and archive the change.
- Apply the modify queue above to active proposals and internal wiki mirrors.
- Recheck GitHub Project fields with a token that has `read:project` before
  implementation work begins.

### Wave 2 - Validation foundations

- `profile-01-config-layering`
- `governance-01-evidence-output`
- `governance-02-exception-management`
- `cli-val-03-misuse-safety-proof`
- `requirements-06` as the core delivery gate for released Requirements
  evidence; it consumes the immutable modules #361 fixture without duplicating
  module command semantics.

### Wave 3 - Evidence graph and drift detection

- `validation-02-full-chain-engine`
- `traceability-01-index-and-orphans`
- `cli-val-04-acceptance-test-runner`

### Wave 4 - AI IDE validation loop

- [#251](https://github.com/nold-ai/specfact-cli/issues/251) delivered the [module-owned skill distribution contract](specs/agent-skill-spec-intelligence/spec.md) to `dev` through [#814](https://github.com/nold-ai/specfact-cli/pull/814). #253 consumes its canonical descriptor and export layout. Optional preflight assets require their own signed publication. The [implementation CI](https://github.com/nold-ai/specfact-cli/actions/runs/46518883387) passed. The OpenSpec CLI validated and archived the change. The implementation worktree was removed after its evidence was retained.
- `ai-integration-03-instruction-files` after canonical installation/export is released.
- Dogfooding slice: run review on a real repo, emit JSON evidence, identify
  AI-bloat findings, hand remediation packets to an AI IDE, rerun review, and
  show improved evidence.

### Wave 5 - Optional adapters and later extensions

- `requirements-01/02` only as validation input adapters (shipped);
  `requirements-03` parked 2026-07-13.
- `architecture-01` only as architecture-boundary validation input.
- `openspec-01` as import-first OpenSpec and Spec Kit requirement evidence
  adapter with deterministic gates; pulled forward to Track C order 3 on
  2026-07-13 (rescoped, no longer positioned as optional-only).
- `requirements-04` as the core-owned source-readiness follow-up to
  `openspec-01`; it blocks the paired modules command/persistence patch.
- `architecture-02`, `telemetry-01`, and `ai-integration-02` only after pull
  from the validation loop exists.
- core/modules `preflight-05` after the signed #432 handoff, independently of
  generic installation/instructions. Optional modules `preflight-04-harness-adapters`
  require both #253 and the signed #434 checkpoint/conformance handoff.

## Wave exit gates

A wave is complete only when all listed criteria are auditable:

- **Wave 1**: Active changes match the validation positioning and completed
  work is archived.
- **Wave 2**: Evidence envelope, exception model, profile severity, and CLI
  misuse proof validate strictly.
- **Wave 3**: One evidence graph run proves drift/orphan detection over existing
  artifacts without ownership conflicts.
- **Wave 4**: One AI-bloat defense loop produces JSON evidence, remediation
  packets, rerun proof, and improved evidence on a real repository slice.
- **Wave 5**: External planning artifacts are consumed as inputs. They are not
  positioned as workflows SpecFact replaces.
- **Preflight sequence**: Exact C14 dogfood evidence produces a bounded go/no-go
  decision; no-go blocks that optional preflight publication and its assets/adapters,
  never generic #251/#253 delivery, C14/C15 or native review.

## Ownership authority

The cross-change ownership contract lives in
[`INTEGRATION.md`](INTEGRATION.md). No dependent change may redefine an owned
surface. Propose a delta to the authoritative change first.

## Parent issues and epic framing

Rename or reframe parent issues where possible:

| Current issue | Desired framing |
|---|---|
| [#256](https://github.com/nold-ai/specfact-cli/issues/256) | Validation evidence and context adapters |
| [#257](https://github.com/nold-ai/specfact-cli/issues/257) | AI IDE validation integration |
| [#258](https://github.com/nold-ai/specfact-cli/issues/258) | Evidence dogfooding and governance |
| [#285](https://github.com/nold-ai/specfact-cli/issues/285) | CLI validation trust |
| [#681](https://github.com/nold-ai/specfact-cli/issues/681) | Deterministic pre-implementation change assurance Feature under #285 |

Set GitHub **Type** to Epic on the project board and link child issues via
**Relationships -> tracks** or by setting the project **Parent** field. Project
board metadata was not available with the current token, so final issue
governance must recheck those fields before implementation.

## Cross-repo coordination

Module-side companions live in
[`nold-ai/specfact-cli-modules`](https://github.com/nold-ai/specfact-cli-modules).
The modules roadmap should now treat `specfact code` and AI-bloat defense as
the flagship product path, while backlog, ceremony, enterprise, FinOps, and
knowledge extensions remain parked unless validation evidence requires them.

## Archive

All implemented changes are under
[`openspec/changes/archive/`](changes/archive/) with date-prefixed folder names.
After a change merges to `dev`, run `openspec archive <change-id>` from the
repo root. Do not move folders manually.

## See also

- [`parking-lot/README.md`](parking-lot/README.md) - paused proposals and
  un-park triggers
- [`INTEGRATION.md`](INTEGRATION.md) - cross-change ownership contract
- [`config.yaml`](config.yaml) - repo-wide OpenSpec rules and context
- [`specfact-cli-modules/openspec/CHANGE_ORDER.md`](https://github.com/nold-ai/specfact-cli-modules/blob/main/openspec/CHANGE_ORDER.md) - module-side companion plan

## Lean evidence delivery

| Change | Issue | Dependency |
|---|---|---|
| `requirements-09-minimal-evidence` | [#740](https://github.com/nold-ai/specfact-cli/issues/740) | signed modules #481 for runtime adoption |

## Security stack gate readiness (2026-10-11, Europe/Berlin)

The owner resumed #747 to resolve stack #757 gates without bypasses.
Implement `security-stack-gate-readiness` as a reviewed prerequisite before
rebasing the approved five-layer `dependency-update-consolidation` slice.
Keep broader dependency work deferred and #747 open.

## Planning stack proof boundary (2026-10-11, Europe/Berlin)

Issue #760 / `requirements-planning-stack-boundary` is a protective prerequisite for stack #759.
Implement and review it on protected dev before restacking #719/#743/#751 and regenerating native proof.
Keep implemented root evidence and deferred planning maturity separate, with unchanged protected proof
workflow/local action bytes and independent exact-head member authority. Runtime, tests, delivery and
inherited source changes retain the full existing proof path. Owner mapping/grant/integration approval is
required for this separate prerequisite; stack membership does not infer it. The three stack PRs remain
unmerged, and future module-side work remains deferred under verified #481/#483 readiness.

## Native planning consumer lineage correction (2026-10-12)

Existing issue #760 / `fix-native-planning-lineage` corrects the independent execution preflight discovered
after merged #761. Preserve protected-base-to-review and planning-parent-to-candidate ancestry separately.
Reviewed protected integration precedes stack #759 restacking. No required proof, authority, review or
signature gate changes meaning. Leave #719/#743/#751 unmerged.

### Protected planning review context follow-up

Issue #760 / `fix-planning-review-proof-context` follows merged #767. Real #743 run 38303860784
rejects planning receipts at the immutable finalized Code Review boundary. Preserve full protected-dev
review scope and supply independently authenticated genuine root final proof. Protected integration,
fresh root RED/GREEN and sequential planning-child validation remain prerequisites; no gate is weakened.
