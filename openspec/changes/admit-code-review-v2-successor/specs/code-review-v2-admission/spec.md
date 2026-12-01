## ADDED Requirements

### Requirement: Admit the reviewed Code Review successor

Core SHALL resolve the default official Code Review version to one reviewed replacement-signed archive at its immutable Modules commit. Admission SHALL bind the exact archive and installed-tree digests. Core SHALL preserve the existing Project and Codebase admissions and the prior Code Review releases.

#### Scenario: An official user upgrades Code Review

- **GIVEN** a signed and verified Code Review successor and the existing official releases
- **WHEN** a user lists the official catalog or installs the default Code Review version
- **THEN** the catalog and installer resolve the exact successor archive and its digests
- **AND** the Project and Codebase identities remain unchanged.

#### Scenario: An official user rolls back or submits unapproved content

- **GIVEN** an approved Code Review successor and a previously approved Code Review release
- **WHEN** a user reinstalls the earlier release or attempts to install altered or unapproved Code Review content
- **THEN** the earlier archive and installed tree can be restored by exact digest
- **AND** altered content or a new version cannot be authorized by the revoked signing key.
