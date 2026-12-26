## ADDED Requirements

### Requirement: Exact frozen docutils wheel for development

The frozen development and CI inputs SHALL resolve docutils 0.23.1 and verify
the selected wheel against the reviewed SHA-256. The exact license
classification SHALL apply to this version in the development scope only.
The existing 0.23 entry and runtime and module-manifest policy SHALL remain intact.

#### Scenario: Both frozen inputs pin docutils 0.23.1 and the reviewed wheel

- **GIVEN** the protected baseline development and CI graph resolves docutils through Twine and readme-renderer
- **WHEN** the generated frozen inputs are checked together
- **THEN** both inputs SHALL pin docutils 0.23.1 and contain the reviewed wheel SHA-256 `08633ce67a7bf227823a363043f0b0e7b6d731e473276349f3a44f5cba39b0e4`
- **AND** unrelated frozen versions and artifact hashes SHALL match the baseline

#### Scenario: Trusted frozen CI establishes the reviewed wheel and dev-only scope

- **GIVEN** the signed comparison carries a dev-only classification for docutils 0.23.1 with the observed expression `BSD License; GNU General Public License (GPL); Public Domain` and a rationale identifying the reviewed wheel and the development dependency path
- **WHEN** trusted frozen CI installs docutils for the development license check
- **THEN** evidence from that install SHALL bind the selected wheel bytes to the reviewed SHA-256
- **AND** formal independent review SHALL approve the exact classification before merge
- **AND** the classification SHALL NOT apply to runtime or distributed modules

#### Scenario: Missing or different artifact evidence leaves verification incomplete

- **WHEN** the trusted frozen install selects an sdist, a different wheel digest, or produces no verifiable artifact identity
- **THEN** the wheel-specific verification SHALL remain incomplete
- **AND** a package name, version, or filename alone SHALL NOT satisfy it

### Requirement: Frozen filelock advisory remediation

The authoritative CI lock and export SHALL select the reviewed official filelock 4.3.3 release and bind its published artifacts to matching SHA-256 hashes.

#### Scenario: Official filelock 4.3.3 is frozen in both inputs

- **GIVEN** GHSA-cx2x-xp53-fq3w affects the previous filelock selection
- **WHEN** the frozen dependency selection is validated
- **THEN** the lock SHALL contain one filelock 4.3.3 entry from official PyPI
- **AND** the CI export SHALL contain one matching filelock 4.3.3 entry with the same nonempty set of valid SHA-256 artifact hashes
