# Filelock frozen input evidence

## Local baseline observation

On 6 December 2026, the mapped `filelock-4.3.3` case ran under Python 3.12.13 with both frozen inputs at protected dev `e784d9e913a79bcaee231cbd7c960ad7bc06e6d2`. The case collected once and failed at the expected version assertion (`4.2.1` actual, `4.3.3` expected).

Command: `python -m pytest -q 'tests/unit/security/test_release_dependency_selection.py::test_reviewed_tooling_versions_match_frozen_export[filelock-4.3.3]'`

Local JUnit SHA-256: `a43c9ae55ec7f01b064815c9164e7790e37c1f8b6bf59d05c33997444d77a731`.

This observation precedes mapping acceptance and protected hosted proof.
