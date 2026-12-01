"""Production release capabilities stay behind explicit dispatch and review."""

from pathlib import Path
from typing import Any, cast

import yaml


WORKFLOWS = Path(__file__).resolve().parents[3] / ".github" / "workflows"


def _load_workflow(name: str) -> dict[str, Any]:
    return cast(dict[str, Any], yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8")))


def _events(workflow: dict[str, Any]) -> dict[str, Any]:
    return cast(dict[str, Any], workflow.get("on") or cast(dict[object, Any], workflow)[True])


def _require_production_dispatch(job: dict[str, Any], consent: str) -> None:
    condition = job["if"]
    assert "||" not in condition
    assert "github.event_name == 'workflow_dispatch'" in condition
    assert "github.ref == 'refs/heads/main'" in condition
    assert "github.ref_protected" in condition
    assert f"inputs.{consent}" in condition
    assert "vars.PRODUCTION_PUBLISH_ENABLED == 'true'" in condition
    assert "&&" in condition


def test_production_core_release_requires_reviewed_dispatch() -> None:
    workflow = _load_workflow("pr-orchestrator.yml")
    events = _events(workflow)
    assert {"pull_request", "push", "schedule", "workflow_dispatch"} <= events.keys()
    consent = events["workflow_dispatch"]["inputs"]["publish_release"]
    assert consent["type"] == "boolean"
    assert consent["default"] is False

    jobs = workflow["jobs"]
    for job_id in ("publish-pypi", "create-release"):
        _require_production_dispatch(jobs[job_id], "publish_release")
    assert "github.event_name == 'push'" in jobs["package-validation"]["if"]
    assert jobs["publish-pypi"]["environment"] == "pypi"
    assert jobs["create-release"]["environment"] == "pypi"
    assert set(jobs["create-release"]["needs"]) == {"package-validation", "publish-pypi"}
    assert jobs["create-release"]["permissions"] == {"contents": "write"}


def _require_validated_wheel(build: dict[str, Any]) -> str:
    assert build["permissions"] == {"contents": "read"}
    commands = "\n".join(step.get("run", "") for step in build["steps"])
    assert "check_local_version_ahead_of_pypi.py --release" in commands
    assert "uv build --wheel" in commands
    assert "twine check dist/*" in commands
    assert "--no-deps dist/*.whl" in commands
    upload = build["steps"][-1]
    assert upload["uses"].startswith("actions/upload-artifact@")
    assert upload["with"]["path"] == "dist/"
    return upload["with"]["name"]


def test_pypi_upload_is_tokenless_and_uses_the_validated_wheel() -> None:
    workflow = _load_workflow("pr-orchestrator.yml")
    jobs = workflow["jobs"]
    assert "id-token" not in workflow["permissions"]
    uploaded_name = _require_validated_wheel(jobs["package-validation"])

    publisher = jobs["publish-pypi"]
    assert publisher["needs"] == ["package-validation"]
    assert publisher["permissions"] == {"id-token": "write"}
    assert [job_id for job_id, job in jobs.items() if "id-token" in job.get("permissions", {})] == ["publish-pypi"]
    download, publish = publisher["steps"]
    assert download["uses"].startswith("actions/download-artifact@")
    assert download["with"]["name"] == uploaded_name
    assert download["with"]["path"] == "dist"
    assert publish["uses"] == "pypa/gh-action-pypi-publish@7245906fb61fa33a13554f9d5fb856fe61758086"
    assert publish.get("with", {}) == {}
    assert "PYPI_API_TOKEN" not in str(workflow)
    assert not (WORKFLOWS / "scripts" / "check-and-publish-pypi.sh").exists()


def test_release_validation_runs_on_dispatch_without_paths_filter_results() -> None:
    jobs = _load_workflow("pr-orchestrator.yml")["jobs"]
    steps = jobs["changes"]["steps"]
    filter_step = next(step for step in steps if step.get("id") == "filter")
    assert "github.event_name != 'workflow_dispatch'" in filter_step["if"]
    output = next(step for step in steps if step.get("id") == "out")["run"]
    assert '|| [ "$EVENT_NAME" = "workflow_dispatch" ]' in output
    assert 'echo "code_changed=true"' in output
    assert 'echo "workflow_changed=true"' in output
    assert 'echo "license_inputs_changed=true"' in output


def test_bundled_release_requires_reviewed_dispatch() -> None:
    workflow = _load_workflow("publish-modules.yml")
    events = _events(workflow)
    assert set(events) == {"workflow_dispatch"}
    consent = events["workflow_dispatch"]["inputs"]["publish_module"]
    assert consent["type"] == "boolean"
    assert consent["default"] is False

    jobs = workflow["jobs"]
    assert set(jobs) == {"publish"}
    job = jobs["publish"]
    _require_production_dispatch(job, "publish_module")
    assert "vars.MODULE_PUBLICATION_ENABLED == 'true'" in job["if"]
    assert job["environment"] == "bundled-module-release"
    steps = job["steps"]
    commands = "\n".join(step.get("run", "") for step in steps)
    assert commands.index("scripts/verify-publish-module.py") < commands.index("scripts/publish-module.py")
    assert commands.index("scripts/publish-module.py") < commands.index("gh release create")


def _require_read_only_module_verifier() -> None:
    verifier = _load_workflow("sign-modules.yml")["jobs"]
    assert set(verifier) == {"verify"}
    assert verifier["verify"]["name"] == "Verify Module Signatures"
    assert verifier["verify"]["permissions"] == {"contents": "read"}
    commands = "\n".join(step.get("run", "") for step in verifier["verify"]["steps"])
    assert "VERIFY_MODULES_STRICT" in commands
    assert "git push" not in commands
    assert "scripts/sign-modules.py" not in commands


def test_legacy_core_signing_automation_is_retired() -> None:
    assert not (WORKFLOWS / "sign-modules-on-approval.yml").exists()
    for path in WORKFLOWS.glob("*.yml"):
        assert "secrets.SPECFACT_MODULE_PRIVATE_SIGN_KEY" not in path.read_text(encoding="utf-8"), path.name

    _require_read_only_module_verifier()
    preflight = _load_workflow("module-signing-key-preflight.yml")["jobs"]["verify-replacement-key"]
    assert preflight["environment"] == "module-signing"
    assert "MODULE_SIGNING_PRIVATE_KEY_V2" in str(preflight)
