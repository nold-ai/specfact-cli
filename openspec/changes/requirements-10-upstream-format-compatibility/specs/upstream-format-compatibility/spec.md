## Purpose

Define supported native artifact profiles and failure-atomic import for OpenSpec and Spec Kit sources.

## ADDED Requirements

### Requirement: Pinned upstream artifact profiles

Integrate #648 readiness before implementation and archive it canonically first. Preserve zero-record errors, structured
diagnostics and source bytes. Test pinned Spec Kit v0.12.18/v1.1.0 and supported OpenSpec fixtures with tag/commit,
paths and digests.

Trusted importer settings outside the checkout SHALL select the artifact-only source profile. Version the effective
profile allowlist. Reject missing or unsupported profiles with actionable diagnostics. Never infer from Markdown or
CLI claims.

#### Scenario: Legacy input remains supported

- **GIVEN** retained Spec Kit v0.12.18, pinned Spec Kit v1.1.0 and supported OpenSpec fixtures
- **AND** their metadata identifies upstream tags or commits, artifact paths and content digests
- **WHEN** each is imported using its supported profile and the existing `openspec-speckit-evidence-adapter` readiness contract
- **THEN** each produces the expected normalized requirements and readiness findings without rewriting upstream artifacts.

#### Scenario: Explicit profile for artifact-only input

- **GIVEN** an artifact-only source with no upstream profile metadata
- **AND** trusted importer configuration explicitly selects a supported versioned profile for that source
- **WHEN** profile-aware import runs
- **THEN** it uses the selected allowlist entry's enabled extensions and resolved templates
- **AND** it preserves the #648 readiness result and source bytes.

#### Scenario: Artifact-only input has no trusted profile selection

- **GIVEN** an artifact-only source without an explicit profile selection in trusted importer configuration
- **WHEN** profile-aware import runs, even if the artifacts claim a CLI version or profile
- **THEN** it returns zero records and a structured diagnostic that tells the caller to select a supported profile
- **AND** it leaves the source and previously persisted import state unchanged.

#### Scenario: Unknown template override

- **GIVEN** a custom or unresolved template/extension profile
- **WHEN** native import is requested
- **THEN** the import rejects the unsupported profile with an actionable diagnostic instead of using the default format.

### Requirement: Extension coexistence and atomic import

A supported invocation-only SpecFact extension SHALL NOT invalidate a supported profile. A template-altering extension
SHALL require a tested effective profile. The caller SHALL consume #648 readiness and complete profile and parse
validation before persistence. A profile, parse, readiness or write failure SHALL preserve prior persisted bytes and
publish no partial or new output. Import SHALL stay offline and SHALL NOT execute upstream scripts, fetch templates or
rewrite upstream inputs.

#### Scenario: SpecFact invocation extension coexists

- **GIVEN** the pinned invocation-only SpecFact extension and native upstream artifacts
- **WHEN** requirements import runs
- **THEN** the effective profile is recognized and import remains usable.

#### Scenario: Failed import preserves state

- **GIVEN** previously persisted requirements and a mixed valid/invalid new input
- **WHEN** profile, parse or readiness validation fails
- **THEN** the base readiness contract still returns zero records on any readiness error with its structured diagnostic
- **AND** no partial replacement or new persisted artifact is produced and the original bytes remain unchanged.

#### Scenario: Failed write preserves published state

- **GIVEN** previously persisted requirements and new input that passes profile, parse and readiness validation
- **WHEN** a write fails after writing part of the replacement
- **THEN** the import reports the failure and the previously persisted bytes remain identical
- **AND** no new or partial replacement becomes visible to readers.
