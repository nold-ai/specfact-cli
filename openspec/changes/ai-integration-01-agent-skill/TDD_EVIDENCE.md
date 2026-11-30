# Core #251 verification evidence

## Scope and implementation choices

Approved planning snapshot: `03158b4e1f0c9144a3add0c9c54166c51f164d6a`, retained in `refs/specfact/approved-scope/core-251`; signed planning tree at `e8a557abf5616639a3d71ed10763c468d5b33bca` over `489949c2`.

Descriptor: `skills/skills.yaml` within the module package. Project and user exports use `.agents/skills/<skill-id>/` relative to the selected project or home directory. Export copies authenticated assets byte for byte. `specfact module skill` extends the existing accepted builtin core registry through composition; it creates no permanent root command or signed-module edit.

## Failing first (2026-11-30, Europe/Berlin)

Before production changes:

```sh
SPECFACT_MODULES_REPO=/Users/dom/git/nold-ai/specfact-cli/.specfact/worktrees/251-pinned-modules hatch run pytest tests/unit/skills/test_module_skills.py -x -q --no-cov
```

Observed `test_generic_discovery_and_export` fail at the CLI result assertion: exit code 2, `Error: No such command 'skill'.` under the existing `module` command. The independent module fixture uses a temporary Ed25519 key and the existing canonical module payload format. No production code had been changed. Local raw log: `/tmp/core-251-red.log`.

An earlier harness trial incorrectly supplied unsupported `--no-banner`, then isolated away the builtin registry. Both test harness errors were corrected before recording the behavioral RED above.

Schema-v2 `requirements-evidence.yaml` maps approved requirements and scenarios to executable public CLI selectors. The tests-only checkpoint is provided for signed hosted RED evidence before implementation.

## Passing evidence

Pending implementation and current-run quality gates. No passing result or review is claimed.
