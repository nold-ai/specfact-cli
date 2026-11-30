"""Supplemental CLI regressions for skill integrity and ownership."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml

from tests.unit.skills.test_module_skills import (
    SKILL_BYTES,
    SkillFixture,
    SkillPublication,
    _digest,
    _installed,
    _run,
    _success,
    publisher as publisher,
)


def test_same_module_keeps_ordinary_skill(publisher: SkillFixture, tmp_path: Path) -> None:
    def add_optional(descriptor: dict[str, Any]) -> None:
        ordinary = descriptor["skills"][0]
        descriptor["skills"].append({**ordinary, "id": "specfact-preflight"})

    publisher.publish(SkillPublication(skill_id="specfact-preflight"))
    publisher.publish(SkillPublication(descriptor_edit=add_optional))
    optional = _run(tmp_path, "install", "specfact-preflight")
    assert optional.exit_code != 0 and "publication" in optional.output.lower()
    assert not _installed(tmp_path, "specfact-preflight").exists()
    _success(_run(tmp_path, "install", "fixture-skill"))
    assert (_installed(tmp_path) / "SKILL.md").read_bytes() == SKILL_BYTES


def test_unrelated_workflow_identity_has_no_publication_gate(publisher: SkillFixture, tmp_path: Path) -> None:
    def change_workflow(descriptor: dict[str, Any]) -> None:
        descriptor["skills"][0]["workflow"] = "pet-care/checkpoint-summary"

    publisher.publish(SkillPublication(descriptor_edit=change_workflow))
    _success(_run(tmp_path, "install", "fixture-skill"))


def test_descriptor_read_is_bound_to_signature(
    publisher: SkillFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from specfact_cli.registry import module_installer

    package = publisher.publish()
    control = tmp_path / "control"
    control.mkdir()
    _success(_run(control, "install", "fixture-skill"))
    assert (_installed(control) / "SKILL.md").read_bytes() == SKILL_BYTES
    path = package / "skills" / "skills.yaml"
    different_descriptor = path.read_bytes().replace(b"Read SKILL.md", b"Read another note")
    verified = SimpleNamespace(
        digests={"skills/skills.yaml": _digest(different_descriptor).removeprefix("sha256:")},
        frozen_tree_digest=None,
    )
    checked_packages: list[Path] = []

    def report_mismatching_coverage(package_dir: Path, *_args: object) -> SimpleNamespace:
        checked_packages.append(package_dir)
        return verified

    monkeypatch.setattr(module_installer, "verified_module_files", report_mismatching_coverage)
    result = _run(tmp_path, "install", "fixture-skill")
    assert checked_packages == [package]
    assert result.exit_code and "integrity" in result.output.lower()
    assert not _installed(tmp_path).exists()


def test_preserve_unowned_empty_directory(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    notes = _installed(tmp_path) / "notes"
    notes.mkdir()
    _success(_run(tmp_path, "uninstall", "fixture-skill"))
    assert notes.is_dir()


def test_update_preserves_concurrent_unowned_file(
    publisher: SkillFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    directory = _installed(tmp_path)
    notes = directory / "notes.txt"
    notes.write_bytes(b"first")
    publisher.publish(SkillPublication(version="2.0.0", content=b"new contents"))
    rename = Path.rename

    def write_during_rename(source: Path, target: Path) -> Path:
        if source in (directory, directory / "SKILL.md"):
            notes.write_bytes(b"new user bytes")
        return rename(source, target)

    monkeypatch.setattr(Path, "rename", write_during_rename)
    _success(_run(tmp_path, "update", "fixture-skill"))
    assert notes.read_bytes() == b"new user bytes"
    assert (directory / "SKILL.md").read_bytes() == b"new contents"


def test_uninstall_cleans_dirs_it_created(publisher: SkillFixture, tmp_path: Path) -> None:
    def insert_nested_asset(descriptor: dict[str, Any]) -> None:
        descriptor["skills"][0]["files"]["note/directory/extra.md"] = _digest(b"text")

    package = publisher.publish(SkillPublication(descriptor_edit=insert_nested_asset))
    path = package / "skills" / "fixture-skill" / "note" / "directory" / "extra.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"text")
    manifest = yaml.safe_load((package / "module-package.yaml").read_bytes())
    del manifest["integrity"]
    publisher._sign(package, manifest)

    _success(_run(tmp_path, "install", "fixture-skill"))
    _success(_run(tmp_path, "uninstall", "fixture-skill"))
    assert not _installed(tmp_path).exists()


def test_reinstall_creates_no_additional_paths(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    root = _installed(tmp_path)
    _success(_run(tmp_path, "install", "fixture-skill"))

    def snapshot() -> dict[Path, tuple[bytes | None, int]]:
        return {
            path.relative_to(root): (path.read_bytes() if path.is_file() else None, path.stat().st_mtime_ns)
            for path in root.rglob("*")
        }

    before = snapshot()
    _success(_run(tmp_path, "install", "fixture-skill"))
    assert snapshot() == before


def test_invalid_signature_rejects_unchanged_payload(publisher: SkillFixture, tmp_path: Path) -> None:
    package = publisher.publish()
    path = package / "module-package.yaml"
    manifest = yaml.safe_load(path.read_bytes())
    signature = base64.b64decode(manifest["integrity"]["signature"])
    manifest["integrity"]["signature"] = base64.b64encode(bytes([signature[0] ^ 1]) + signature[1:]).decode()
    path.write_text(yaml.safe_dump(manifest), encoding="utf-8")

    result = _run(tmp_path, "install", "fixture-skill")
    assert result.exit_code and "integrity" in result.output.lower()
    assert not (tmp_path / ".agents").exists()


def test_failed_rollback_retains_prior_owned_bytes(
    publisher: SkillFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    directory = _installed(tmp_path)
    new_contents = b"new contents"
    publisher.publish(SkillPublication(version="2.0.0", content=new_contents))
    link = os.link
    attempted_links: list[bytes] = []

    def reject_file_restore(source: Path, target: Path) -> None:
        if target == directory / "SKILL.md":
            attempted_links.append(source.read_bytes())
            raise OSError("injected file publication and restore failure")
        link(source, target)

    monkeypatch.setattr(os, "link", reject_file_restore)
    result = _run(tmp_path, "update", "fixture-skill")
    assert result.exit_code and "Recovery files kept" in result.output
    assert attempted_links == [new_contents, SKILL_BYTES]
    backups = list(directory.parent.glob(".specfact-skill-*/previous/SKILL.md"))
    assert [backup.read_bytes() for backup in backups] == [SKILL_BYTES]


@pytest.mark.parametrize("rejection", ["integrity", "compatibility", "schema version", "dependency", "authority"])
def test_skill_discovery_uses_next_eligible_copy(
    publisher: SkillFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rejection: str
) -> None:
    from specfact_cli.registry import module_discovery

    fallback = publisher.publish()
    expected_source = "custom"
    if rejection == "integrity":
        expected_source = "user"
        monkeypatch.setattr(module_discovery, "USER_MODULES_ROOT", publisher.root)
        monkeypatch.delenv("SPECFACT_MODULES_ROOTS")
    publisher.root = tmp_path / ".specfact" / "modules"
    primary = publisher.publish(SkillPublication(version="2.0.0", content=b"Higher-priority fixture.\n"))
    if rejection == "integrity":
        (primary / "skills" / "fixture-skill" / "SKILL.md").write_bytes(b"Changed after signing.\n")
    else:
        manifest = yaml.safe_load((primary / "module-package.yaml").read_bytes())
        del manifest["integrity"]
        changes = {
            "compatibility": {"core_compatibility": ">=99"},
            "schema version": {"schema_version": "incompatible-schema"},
            "dependency": {"module_dependencies": ["fixture/missing-provider"]},
            "authority": {"category": "core", "commands": ["module"]},
        }
        manifest.update(changes[rejection])
        publisher._sign(primary, manifest)

    listed = _run(tmp_path, "list")
    _success(listed)
    assert listed.stdout.strip(), listed.output
    row = json.loads(listed.stdout)
    assert row["package_dir"] == str(fallback) and row["source"] == expected_source
    assert row["module_version"] == "1.0.0"
    _success(_run(tmp_path, "install", "fixture-skill"))
    assert (_installed(tmp_path) / "SKILL.md").read_bytes() == SKILL_BYTES


def test_eligible_primary_with_no_skill_does_not_expose_shadowed_assets(
    publisher: SkillFixture, tmp_path: Path
) -> None:
    publisher.publish()
    publisher.root = tmp_path / ".specfact" / "modules"
    primary = publisher.publish(SkillPublication(version="2.0.0"))
    (primary / "skills" / "skills.yaml").unlink()
    manifest = yaml.safe_load((primary / "module-package.yaml").read_bytes())
    del manifest["integrity"]
    publisher._sign(primary, manifest)

    listed = _run(tmp_path, "list")
    _success(listed)
    assert "fixture-skill" not in listed.output
    rejected = _run(tmp_path, "install", "fixture-skill")
    assert rejected.exit_code and "No verified skill fixture-skill" in rejected.output
    assert not _installed(tmp_path).exists()
