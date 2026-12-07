## ADDED Requirements

### Requirement: Frozen filelock advisory remediation

The authoritative CI lock and export SHALL select the reviewed official filelock 4.3.3 release and bind its published artifacts to matching SHA-256 hashes.

#### Scenario: Official filelock 4.3.3 is frozen in both inputs

- **GIVEN** GHSA-cx2x-xp53-fq3w affects the previous filelock selection
- **WHEN** the frozen dependency selection is validated
- **THEN** the lock SHALL contain one filelock 4.3.3 entry from official PyPI
- **AND** the CI export SHALL contain one matching filelock 4.3.3 entry with the same nonempty set of valid SHA-256 artifact hashes
