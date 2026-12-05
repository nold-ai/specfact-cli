# TDD evidence

## Failing before

On 2 December 2026 at 14:31 CET, the locked Requirements fixture accepted the
one-selector test plan at test-authored maturity. The analyzer matched protected
dev commit `4ebf165da309f61342287b11d219834e37f4cea0`.

```sh
python scripts/requirements_proof_executor.py \
  --plan "$receipt_dir/accepted-plan.json" --repo-root . \
  --junit "$receipt_dir/local-accepted-red.xml"
```

The executor ran
`tests/unit/analyzers/test_async_migration_guidance.py::test_custom_legacy_policy_reports_the_installed_builtin_command`.
It exited 1 on the assertion that the diagnostic names the supported installed
command. The diagnostic still recommended the repository Hatch task. The preceding
assertions verified exit 2, structured findings, a successful explicit built-in
run, and unchanged source and policy bytes.

The execution JUnit SHA-256 is
`517ec944a866768047ab5fca9227a66ac1ea01d4fcf0da5d9748fa6d694f789a`.
All 14 historical scanner retirement selectors passed separately and remain
mapped by `retire-core-semgrep`.

Hosted protection and passing-after evidence remain separate steps.

## Failing before on the current protected `dev`

On 5 December 2026 (CET), the pinned Requirements gate accepted the same
one-selector test plan at test-authored maturity on protected `dev`
`e784d9e913a79bcaee231cbd7c960ad7bc06e6d2`. The analyzer was unchanged.
The mapped selector failed at `assert 1 == 3`: the diagnostic still showed
one line of Hatch guidance. It collected one test and reported no errors.
The 41 neighboring analyzer controls passed separately.

The local JUnit SHA-256 is
`6e811d260e4d92ea3196c3b09fcfead805d4e029bb0f42b18c9b575b341103d5`.
Fresh hosted RED evidence remains a separate check.

## Passing after the installed-interpreter guidance fix

On 5 December 2026 (CET), the unchanged mapped selector passed after applying
the reviewed installed-interpreter fix. All 41 neighboring analyzer checks
passed. A fresh macOS wheel install in a virtual environment with spaces and
an apostrophe in its path ran the emitted command from an external project.
The invalid policy returned exit 2, the built-in command returned exit 0 with
the same finding, and the project files remained unchanged.

The local passing JUnit SHA-256 is
`deeeb2b4b3a2c6169cfddabf6d7f52356936ff9ba1e78e393b21d24f12769036`.
The hosted before-and-after proof is checked separately on #828.
