## Before implementation

- `pytest tests/unit/registry/test_v2_official_admissions.py -q --override-ini addopts=` failed four assertions on the protected Core base. The three admissions resolved to the historical module versions and the official catalog retained its historical versions.
- `pytest tests/unit/workflows/test_production_release_policy.py tests/unit/scripts/test_check_local_version_ahead_of_pypi.py -q --override-ini addopts=` failed ten checks with fourteen existing tests passing. The original workflows lacked explicit release dispatch gates and used a long-lived PyPI upload token and legacy signing jobs.

## After implementation

- The scoped registry suite passed all 25 tests on Python 3.12.13. The existing standard import-cache test also failed on the protected runtime under the local Python 3.15.2 setup and passed on 3.12.13.
- The workflow implementation suite passed 312 tests, including the production release policy, PyPI strictly-newer selection, read-only module verification, and release tag identity checks. Actionlint, ShellCheck, Ruff, type checking, and reproducible delivery checks passed.
- The installed Core wheel `0.56.1` has SHA-256 `364ce59e64535192e9dc10822091c48a7bad327707cf02a6c3c3735b7570457b`. Using its packaged production admission records and a local archive mirror, all three modules upgraded from the published `0.55.19` baseline and rolled back to matching historical tree digests. Installer dependency installation was outside this proof. The retired key and unapproved versions failed at every stage, and tampered upgrade archives left the baseline intact.
- GitHub reported a valid signature for exact Modules artifact commit `e9edacde86f02a99e69a8a89ab7de835bd12f2e7`. All three Core-pinned download URLs returned the original reviewed SHA-256 values.

## Hosted runtime smoke follow-up

- The first hosted implementation run found that runtime smoke and compatibility tests assumed every release lived in the historical fixture checkout. Local reproduction then found that the offline wheelhouse omitted Cryptography, which the admitted Code Review archive declares.
- The smoke registry reads v2 candidates at their pinned Modules commit, verifies the approved SHA-256 before extraction, and selects committed dependency hashes from the verified staged manifests. The prior-key compatibility tests use the explicit historical bundle versions.
- The complete direct and console runtime smoke both passed on macOS with real dependency resolution against the offline wheelhouse. The tampered candidate fixture is rejected before its manifest is extracted.

- The hosted Python 3.11 run found one obsolete assertion that prohibited any workflow dispatch. The replacement assertion keeps the compatibility fixture schedule-only and checks that manual release dispatch has only the default-off publication input. All 43 focused security and release-policy tests passed after the repair.

- The hosted Docs Review found a parity assertion that still required the removed push-to-publish instructions. It now checks the documented protected dispatch, explicit opt-in, and environment review. The corresponding 138-test local Docs Review collection passed 137 tests with one expected opt-in skip.

## Protected before-fix proof

GitHub ran the accepted six selectors on signed tests-only head `1682794a`. All six failed their intended assertions with zero execution errors. The evidence plan records the accepted source mapping and the producer reported red maturity. The hosted artifact ID is `15431094879`, SHA-256 `609b3426f21e27a76078e7d6ba1eecd764f8b5687159db0276efe9d796f29884`.
