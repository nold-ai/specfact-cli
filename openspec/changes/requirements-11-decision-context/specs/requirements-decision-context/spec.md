## Purpose

Preserve recorded requirement decisions as optional, versioned context. Keep decision identity separate from legacy plan hashes and imported assertions separate from assurance authority.

## ADDED Requirements

### Requirement: Optional versioned decision context

Inputs SHALL support optional versioned RequirementDecisionContext. Reuse existing clarification Q&A/integration records with no competing workflow. V1 SHALL use stable IDs, assumption/clarification-decision types, explicit disposition, original source refs/digests and typed requirement/acceptance-case/component/ADR links. Record only explicit source assertions. Never invent or claim to discover unrecorded assumptions. Ordinary use MAY omit owner, review date and falsifying verification links.

#### Scenario: Legacy input has no context

- **GIVEN** a valid existing requirement input without decision context
- **WHEN** the input is parsed
- **THEN** it remains valid and no new decision fields are required.

#### Scenario: Architectural decision has no test

- **GIVEN** an explicit ADR clarification with component and ADR links but no test
- **WHEN** ordinary context normalization runs
- **THEN** the record remains valid and the available links are preserved without fabricating a test.

#### Scenario: Reuse clarification records

- **GIVEN** an existing clarification question, answer and integrated_into references
- **WHEN** it is imported as decision context
- **THEN** its source identity and disposition are retained with stable typed links and no duplicate decision workflow.

### Requirement: Separate decision context identity

The separate versioned canonical decision digest SHALL cover normalized IDs, kinds, dispositions, Q&A or assumption statements, typed links and explicit verification refs. Source digests SHALL bind assertions to original artifacts. Historic timestamps and non-decision metadata SHALL affect it only by policy selection. Legacy plan hashes SHALL stay unchanged and exclude clarifications. Decision or source digest drift SHALL bar bound reuse. Absent context SHALL preserve ordinary legacy evidence.

#### Scenario: Decision answer changes

- **GIVEN** evidence bound to a decision digest
- **WHEN** the bound answer, disposition or affected links change
- **THEN** its decision digest changes and context-dependent evidence cannot be reused.

#### Scenario: Historical metadata changes

- **GIVEN** a plan with unchanged decision content
- **WHEN** only a historical clarification session timestamp changes
- **THEN** its legacy plan hash and decision-content digest remain unchanged.

#### Scenario: Source assertion changes

- **GIVEN** a context record referencing a digest-addressed source
- **WHEN** the source bytes change
- **THEN** source-bound reuse is rejected even if the previously normalized record was retained.

### Requirement: Assertions and assurance authority remain distinct

Imported dispositions and answered_by/owner text SHALL NOT authenticate approval. Ordinary evaluation SHALL report touched unresolved recorded assumptions as nonblocking advisories. Explicitly selected assurance policy MAY require resolution, ownership, review date or verification links. Unavailable or ambiguous required evidence SHALL stay UNKNOWN. Reconciled behavioral contradictions SHALL stay FAIL. Trace links SHALL show only association, never satisfaction or absence of unmapped behavior.

#### Scenario: Unresolved ordinary assumption

- **GIVEN** a touched unresolved recorded assumption with no assurance policy
- **WHEN** feedback is generated
- **THEN** it produces an advisory with its source and affected obligations without blocking ordinary validation.

#### Scenario: Policy requires resolution

- **GIVEN** an explicitly selected policy requiring resolution and no verifiable disposition
- **WHEN** assurance is evaluated
- **THEN** an unmet assurance obligation retains UNKNOWN and does not become authenticated approval.

#### Scenario: Verified contradiction

- **GIVEN** current correctly bound evidence contradicts an accepted decision observable
- **WHEN** the selected required obligation is evaluated
- **THEN** the contradiction is FAIL with the evidence reference, independent of any advisory reviewer verdict.
