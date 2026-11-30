## Before implementation

- `pytest tests/unit/registry/test_v2_official_admissions.py -q --override-ini addopts=` failed four assertions on the protected Core base. The three admissions resolved to the historical module versions and the official catalog retained its historical versions.
- `pytest tests/unit/workflows/test_production_release_policy.py tests/unit/scripts/test_check_local_version_ahead_of_pypi.py -q --override-ini addopts=` failed ten checks with fourteen existing tests passing. The original workflows lacked explicit release dispatch gates and used a long-lived PyPI upload token and legacy signing jobs.
