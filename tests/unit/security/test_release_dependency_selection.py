from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("name", "version"),
    [
        ("certifi", "2026.10.19"),
        ("gitpython", "3.2.1"),
        ("pyjwt", "2.15.1"),
        ("hatchling", "1.32.4"),
        ("urllib3", "2.8.0"),
        ("virtualenv", "21.14.13"),
        ("filelock", "4.2.1"),
        ("msgpack", "1.2.3"),
        ("setuptools", "84.1.0"),
        ("opentelemetry-api", "1.45.2"),
        ("opentelemetry-sdk", "1.45.2"),
        ("opentelemetry-exporter-otlp-proto-http", "1.45.2"),
        ("python-discovery", "1.6.1"),
        ("packaging", "26.3"),
        ("pycparser", "3.12"),
    ],
)
def test_reviewed_tooling_versions_match_frozen_export(name: str, version: str) -> None:
    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text(encoding="utf-8"))
    packages = [package for package in lock["package"] if package["name"] == name]
    source = {"registry": "https://pypi.org/simple"}
    assert [(package["version"], package["source"]) for package in packages] == [(version, source)]
    export = (REPO_ROOT / "requirements/ci/locked.txt").read_text(encoding="utf-8")
    requirements = re.findall(
        rf"^{re.escape(name)}=={re.escape(version)}(?:[ \t][^\n]*|$)",
        export.replace("\\\n", ""),
        re.MULTILINE,
    )
    assert len(requirements) == 1
    artifacts = packages[0]["wheels"] + ([packages[0]["sdist"]] if "sdist" in packages[0] else [])
    expected_hashes = {artifact["hash"] for artifact in artifacts}
    assert expected_hashes
    assert all(re.fullmatch(r"sha256:[0-9a-f]{64}", digest) for digest in expected_hashes)
    assert set(re.findall(r"--hash=(\S+)", requirements[0])) == expected_hashes


def test_frozen_parser_build_uses_a_wheel() -> None:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text(encoding="utf-8"))
    (parser,) = (package for package in lock["package"] if package["name"] == "pycparser")
    assert "pycparser" in project["tool"]["uv"]["no-build-package"]
    assert "sdist" not in parser


def test_retired_scanner_graph_is_absent_from_frozen_delivery() -> None:
    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text(encoding="utf-8"))
    names = {package["name"] for package in lock["package"]}
    assert names.isdisjoint({"semgrep", "mcp", "wcmatch"})


@pytest.mark.parametrize(
    ("name", "version"),
    [("jekyll-feed", "0.18.0"), ("jekyll-redirect-from", "0.17.0"), ("jekyll-relative-links", "0.9.1")],
)
def test_reviewed_documentation_plugins_are_locked(name: str, version: str) -> None:
    locked = (REPO_ROOT / "docs/Gemfile.lock").read_text(encoding="utf-8")
    assert re.search(rf"^    {re.escape(name)} \({re.escape(version)}\)$", locked, re.MULTILINE)


def test_documentation_json_has_reviewed_floor_and_major_bound() -> None:
    gemfile = (REPO_ROOT / "docs/Gemfile").read_text(encoding="utf-8")
    assert 'gem "json", ">= 3.3.1", "< 4"' in gemfile
    assert 'gem "jekyll", "~> 4.3.4"' in gemfile


@pytest.mark.parametrize(
    "requirement",
    [
        pytest.param("gitpython>=3.2.1", id="gitpython-floor"),
        pytest.param("pycparser>=3.12,!=3.0.*", id="pycparser-floor"),
    ],
)
def test_public_declarations_require_reviewed_security_floor(requirement: str) -> None:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert requirement in project["project"]["dependencies"]
    setup = ast.parse((REPO_ROOT / "setup.py").read_text(encoding="utf-8"))
    declarations = [
        ast.literal_eval(keyword.value)
        for node in ast.walk(setup)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "setup"
        for keyword in node.keywords
        if keyword.arg == "install_requires"
    ]
    assert len(declarations) == 1
    assert requirement in declarations[0]
