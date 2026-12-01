# v2-release-cutover Specification

## Purpose

Define the approved v2 module upgrade and rollback path, and the authorization required to publish Core releases.

## Requirements

### Requirement: Admit only reviewed replacement-signed modules

Core SHALL admit only the reviewed versions and pinned archive and installed-tree digests. The historical inventory SHALL remain available for explicit rollback. Default official catalog and install resolution SHALL use the same admitted versions and immutable archive locations.

#### Scenario: An official user upgrades and rolls back

- **GIVEN** a historical approved module is installed and the released CLI contains the reviewed v2 admission
- **WHEN** the user lists available upgrades, upgrades the module, and reinstalls the historical version
- **THEN** the catalog and installer resolve the same candidate and immutable archive
- **AND** the approved historical bytes can be restored by selecting the earlier version.

#### Scenario: The user supplies an unauthorized version or altered bytes

- **GIVEN** a retired signing key or a changed archive or installed tree
- **WHEN** Core evaluates an unapproved version, a relabeled release, or changed content
- **THEN** the retired key cannot authorize it and the exact archive and tree checks reject the unapproved content.

### Requirement: Publish Core only after an explicit reviewed release

Core SHALL require an explicit release request on protected main, publication opt-in, and protected environment approval for production writes. It SHALL preserve package validation and publish the exact distribution that passed it using PyPI Trusted Publishing.

#### Scenario: Validation runs without consent to publish

- **GIVEN** a PR, a push, a dispatch without release consent, or disabled production publication
- **WHEN** the release conditions are evaluated
- **THEN** no PyPI upload, production module publication or GitHub release is permitted.

### Requirement: Retire legacy release authorities

Core SHALL keep the retired module key rejected and SHALL remove legacy private module signing and long-lived PyPI upload credentials from the release paths.

#### Scenario: The production release is eligible

- **GIVEN** the protected environment approves an eligible release
- **WHEN** the reviewed wheel is published or its release is created
- **THEN** the run uses the scoped Trusted Publishing workflow and cannot fall back to a legacy signer or upload token.
