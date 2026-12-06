"""Verify installed migration guidance for a custom legacy async policy."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any


ANALYZER_MODULE = "specfact_cli.analyzers.async_checks"


def test_custom_legacy_policy_reports_the_installed_builtin_command(tmp_path: Path) -> None:
    source = tmp_path / "source.py"
    source_bytes = b"import asyncio\n\nasync def run():\n    await asyncio.sleep(1)\n"
    source.write_bytes(source_bytes)
    legacy_path = Path("tools/semgrep/async.yml")
    policy = tmp_path / legacy_path
    policy.parent.mkdir(parents=True)
    policy_bytes = b"rules: []\n"
    policy.write_bytes(policy_bytes)

    source_root = Path(__file__).resolve().parents[3] / "src"
    env = {**os.environ, "PYTHONPATH": str(source_root), "PYTHONDONTWRITEBYTECODE": "1"}
    analyzer = [sys.executable, "-m", ANALYZER_MODULE]
    invalid = subprocess.run(
        [*analyzer, "--legacy-config", legacy_path.as_posix(), "."],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert invalid.returncode == 2, invalid.stderr
    report = json.loads(invalid.stdout)
    diagnostic = _checked_policy_diagnostic(report, legacy_path)

    explicit = subprocess.run(
        [*analyzer, "."],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert explicit.returncode == 0, explicit.stderr
    assert json.loads(explicit.stdout) == {**report, "diagnostics": []}
    _check_missing_interpreter_guidance(legacy_path, tmp_path, env, report, str(tmp_path / "missing Python"))
    _assert_recovery_command(diagnostic["message"])
    _check_missing_interpreter_guidance(legacy_path, tmp_path, env, report, "")
    assert source.read_bytes() == source_bytes
    assert policy.read_bytes() == policy_bytes


def _assert_recovery_command(message: str) -> None:
    """Check that copyable guidance selects Core's interpreter and preserves the flags."""
    lines = message.splitlines()
    assert len(lines) == 3, message
    heading, command, fallback = lines
    assert "persistent Core installation" in fallback
    argv = [sys.executable, "-E", "-P", "-m", ANALYZER_MODULE, "."]
    if os.name == "nt":
        assert heading.endswith("PowerShell:")
        escaped = sys.executable.translate(str.maketrans({quote: quote * 2 for quote in "'‘’‚‛"}))
        assert command == f"& '{escaped}' {' '.join(argv[1:])}"
    else:
        assert heading.endswith("a POSIX shell:")
        assert shlex.split(command) == argv


def _check_missing_interpreter_guidance(
    legacy_path: Path, cwd: Path, env: dict[str, str], report: dict[str, Any], unavailable_executable: str
) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import runpy, sys; sys.executable = sys.argv.pop(1); "
            "runpy.run_module(sys.argv.pop(1), run_name='__main__')",
            unavailable_executable,
            ANALYZER_MODULE,
            "--legacy-config",
            legacy_path.as_posix(),
            ".",
        ],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 2, result.stderr
    fallback = json.loads(result.stdout)
    assert {**fallback, "diagnostics": []} == {**report, "diagnostics": []}
    message = _checked_policy_diagnostic(fallback, legacy_path)["message"]
    assert "persistent Core installation" in message
    assert "-m specfact_cli.analyzers.async_checks" not in message


def _checked_policy_diagnostic(report: dict[str, Any], legacy_path: Path) -> dict[str, Any]:
    """Check structured invalid-policy output and return the diagnostic."""
    assert report["engine"] == "python-ast"
    assert report["rules_run"] > 0
    assert report["targets_scanned"] == 1
    assert len(report["diagnostics"]) == 1
    diagnostic = report["diagnostics"][0]
    assert diagnostic["file"] == legacy_path.as_posix()
    assert "require migration" in diagnostic["message"]
    assert report["total_findings"] == 1
    assert report["findings"][0]["rule_id"] == "missing-cancellation-handling"
    return diagnostic
