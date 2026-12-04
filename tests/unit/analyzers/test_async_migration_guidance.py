"""Verify installed migration guidance for a custom legacy async policy."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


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
    analyzer = [sys.executable, "-m", "specfact_cli.analyzers.async_checks"]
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
    assert source.read_bytes() == source_bytes
    assert policy.read_bytes() == policy_bytes
    assert "python -E -P -m specfact_cli.analyzers.async_checks ." in diagnostic["message"]
    assert "hatch run scan" not in diagnostic["message"]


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
