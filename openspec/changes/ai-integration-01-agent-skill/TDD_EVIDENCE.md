# Core #251 verification evidence

## Scope and implementation choices

Approved planning snapshot: `03158b4e1f0c9144a3add0c9c54166c51f164d6a`, retained in `refs/specfact/approved-scope/core-251`; signed planning tree at `e8a557abf5616639a3d71ed10763c468d5b33bca` over `489949c2`.

Descriptor: `skills/skills.yaml` within the module package. Project and user exports use `.agents/skills/<skill-id>/` relative to the selected project or home directory. Export copies authenticated assets byte for byte. `specfact module skill` extends the existing accepted builtin core registry through composition; it creates no permanent root command or signed-module edit.

## Failing first (2026-11-30, Europe/Berlin)

Before production changes:

```sh
SPECFACT_MODULES_REPO="$SPECFACT_MODULES_REPO" hatch run pytest tests/unit/skills/test_module_skills.py -q --no-cov
```

Observed `test_generic_discovery_and_export` fail at the CLI result assertion: exit code 2, `Error: No such command 'skill'.` under the existing `module` command. The independent module fixture uses a temporary Ed25519 key and the existing canonical module payload format. No production code had been changed. The complete local signed tests-only run reported 36 failures.

An earlier harness trial incorrectly supplied unsupported `--no-banner`, then isolated away the builtin registry. Both test harness errors were corrected before recording the behavioral RED above.

Schema-v2 `requirements-evidence.yaml` maps approved requirements and scenarios to executable public CLI selectors. The owner accepted mapping digest
`sha256:a4a3ab5d2b653d8565a7e505e33ba0cc29d82fa77af339ac88ac62420d72d670`.
The [previous tests-only Requirements run](https://github.com/nold-ai/specfact-cli/actions/runs/46510020751)
recorded 36 actual failing selectors. The fixture-helper-only correction retained
all selectors, assertions, inputs, and the mapping digest. See its
[tests-only Requirements run](https://github.com/nold-ai/specfact-cli/actions/runs/46510932522).

Use the exact modules repository revision pinned by `ci/module-fixture.lock.json`
as `SPECFACT_MODULES_REPO`. Run the additional regression checks with the same
fixture:

```sh
SPECFACT_MODULES_REPO="$SPECFACT_MODULES_REPO" hatch run pytest tests/unit/skills/test_module_skill_safety.py -q --no-cov
```

The supplemental tests strengthen discovery and publication isolation, descriptor
and signature integrity, full directory snapshots for reinstall idempotence,
preservation of user files and directories, and recovery after a failed rollback.
They leave the accepted 36-case Requirements mapping unchanged.

On signed tests-only commit `0be4d4f2d1024cc9e663728f79ca07ab39f2db88`,
the complete local selection reported 45 failures. Hosted Requirements
reported 36 actual failures, with no errors or skips. [Hosted RED run and artifacts](https://github.com/nold-ai/specfact-cli/actions/runs/46515066265).

## Passing evidence

On 2026-11-30, the frozen Python 3.12 environment ran the full 45-case skill
selection with the lean-help, module installer, and package path authority tests.
111 tests passed. One pre-existing lean-help case skipped. The module installer
tests also exercised cache handling with Python 3.13.

```sh
.venv/bin/pytest tests/unit/cli/test_lean_help_output.py tests/unit/skills \
  tests/unit/registry/test_module_installer.py \
  tests/unit/security/test_package_path_link_authority.py -q --no-cov
```

Set `SPECFACT_TEST_OTHER_PYTHON` to a Python 3.13 executable to include the
cross-version cache case. The signed fixture also checks the signature alone,
an inert descriptor digest discrepancy, and failed rollback with a recoverable
copy of the prior bytes.

The integrated test exposed a capture failure when a content-only module
logged a warning about command categories. A trace identified pytest live
logging as the stream owner at the failure. The runtime now reports the
command-category warning only for modules that register commands. The builtin
module command also avoids merging the same Typer app instance twice.

Local verification passed for formatting, frozen Ruff lint, BasedPyright,
focused contract imports, strict OpenSpec, docs validation, the 124 generated
command paths, lock consistency, frozen delivery inputs, and version parity.
The local version `0.56.0` exceeded PyPI `0.55.20` at the check. Independent
Python SAST scanned 313 files with zero new findings. Bandit reported zero
medium or high findings.

On 2026-11-30 at 22:20 CET, the scoped SpecFact review reported zero blocking
findings and zero findings introduced by this change. The 14 remaining
findings were matched to unchanged functions in the development base.

```sh
specfact code review run --json --out .specfact/code-review.json \
  src/specfact_cli/skills/*.py src/specfact_cli/registry/module_installer.py \
  src/specfact_cli/registry/module_packages.py scripts/check-command-contract.py \
  scripts/generate-command-overview.py tests/unit/skills/*.py
```

## Installed-copy fallback

On signed head `ea629667f8b98c671ec80051f86495210bcab286`, five public CLI
controls either listed no skill or reported the wrong source. They supplied a
higher-priority copy that was tampered with or incompatible with the core,
schema, module dependency, or command authority rules. A signed primary with
no descriptor correctly kept its precedence. A separate local run also
caught an early metadata-only shadowing warning in JSON output when a
verified user copy won.

Skill discovery now retains ordered candidates through module eligibility
and reuses registration's dependency selection. Command authority applies
to packages that supply commands. A selected package with an absent or
incompatible skill descriptor still owns its module identity. The selected
descriptor and assets remain bound to their authenticated bytes.

The frozen run passed 151 tests with one pre-existing lean-help skip. The
run included the unmodified mapped tests, the supplemental fallback
controls, registration eligibility, module discovery and availability,
version constraints, and installer and path authority tests.

```sh
.venv/bin/pytest tests/unit/cli/test_lean_help_output.py tests/unit/skills \
  tests/unit/security/test_package_candidate_eligibility.py \
  tests/unit/registry/test_module_installer.py tests/unit/registry/test_module_discovery.py \
  tests/unit/security/test_package_path_link_authority.py \
  tests/unit/specfact_cli/registry/test_module_availability.py \
  tests/unit/specfact_cli/registry/test_version_constraints.py -q --no-cov
```

On 2026-11-30 at 22:36 CET, the scoped review found zero blocking or
introduced findings. All five reports were in unchanged registry functions.

```sh
specfact code review run --json --out .specfact/code-review.json \
  src/specfact_cli/skills/discovery.py src/specfact_cli/registry/bootstrap.py \
  src/specfact_cli/registry/module_discovery.py src/specfact_cli/registry/module_packages.py \
  tests/unit/skills/test_module_skill_safety.py
```

The current full-suite and hosted checks are tracked in [PR #814](https://github.com/nold-ai/specfact-cli/pull/814).
