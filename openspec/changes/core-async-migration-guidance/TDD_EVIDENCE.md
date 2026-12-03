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
