"""Public CLI proofs for distribution of independently signed module skill bytes."""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from typer.testing import CliRunner

from specfact_cli.registry import module_discovery, module_installer, module_security, module_state


SKILL_BYTES = (
    b"---\nname: fixture-skill\ndescription: Independent distribution fixture.\n---\n\nModule-owned bytes.\r\n"
)
SUPPORT_BYTES = b"supporting bytes\x00\xff\n"


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class SkillPublication:
    """Readable signed module input; no production descriptor parser is reused."""

    module: str = "fixture-one"
    skill_id: str = "fixture-skill"
    version: str = "1.0.0"
    compatibility: str = ">=0.1,<1"
    content: bytes = SKILL_BYTES
    publisher_name: str = "fixture-publisher"
    descriptor_edit: Callable[[dict[str, Any]], None] | None = None


class SkillFixture:
    """Independent publisher producing the existing canonical signed module format."""

    def __init__(self, root: Path, key: Ed25519PrivateKey) -> None:
        self.root = root
        self.key = key

    def publish(self, publication: SkillPublication | None = None) -> Path:
        if publication is None:
            publication = SkillPublication()
        module = publication.module
        skill_id = publication.skill_id
        version = publication.version
        compatibility = publication.compatibility
        content = publication.content
        publisher_name = publication.publisher_name
        descriptor_edit = publication.descriptor_edit
        package = self.root / module
        asset_root = package / "skills" / skill_id
        asset_root.mkdir(parents=True, exist_ok=True)
        (asset_root / "SKILL.md").write_bytes(content)
        (asset_root / "support.bin").write_bytes(SUPPORT_BYTES)
        descriptor: dict[str, Any] = {
            "schema_version": 1,
            "skills": [
                {
                    "id": skill_id,
                    "version": version,
                    "workflow": "fixture/distribution",
                    "core_compatibility": compatibility,
                    "invocation": "Read SKILL.md",
                    "files": {"SKILL.md": _digest(content), "support.bin": _digest(SUPPORT_BYTES)},
                }
            ],
        }
        if descriptor_edit is not None:
            descriptor_edit(descriptor)
        (package / "skills" / "skills.yaml").write_text(yaml.safe_dump(descriptor), encoding="utf-8")
        manifest: dict[str, Any] = {
            "name": module,
            "version": version,
            "commands": [],
            "publisher": {"name": publisher_name, "email": "fixture@example.invalid"},
        }
        self._sign(package, manifest)
        return package

    def _sign(self, package: Path, manifest: dict[str, Any]) -> None:
        """Sign independently constructed canonical bytes with the temporary fixture key."""
        manifest_path = package / "module-package.yaml"
        manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        entries: list[str] = []
        for path in sorted(package.rglob("*")):
            if not path.is_file():
                continue
            data = (
                yaml.safe_dump(manifest, sort_keys=True, allow_unicode=False).encode()
                if path == manifest_path
                else path.read_bytes()
            )
            entries.append(f"{path.relative_to(package).as_posix()}:{hashlib.sha256(data).hexdigest()}")
        payload = "\n".join(entries).encode()
        manifest["integrity"] = {
            "checksum": _digest(payload),
            "signature": base64.b64encode(self.key.sign(payload)).decode(),
        }
        manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")


@pytest.fixture
def publisher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SkillFixture:
    """Keep module discovery, enablement and the legitimate test trust anchor isolated."""
    key = Ed25519PrivateKey.generate()
    public_key = tmp_path / "public.pem"
    public_key.write_bytes(
        key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    )
    monkeypatch.setattr(module_installer, "_bundled_public_key_path", lambda: public_key)
    monkeypatch.setattr(module_security, "get_trusted_publishers", lambda: {"fixture-publisher"})
    empty = tmp_path / "empty"
    empty.mkdir()
    for name in ("USER_MODULES_ROOT", "MARKETPLACE_MODULES_ROOT", "CUSTOM_MODULES_ROOT"):
        monkeypatch.setattr(module_discovery, name, empty)
    monkeypatch.setattr(module_state, "get_modules_state_path", lambda: tmp_path / "modules.json")
    root = tmp_path / "configured-modules"
    root.mkdir()
    monkeypatch.setenv("SPECFACT_MODULES_ROOTS", str(root))
    monkeypatch.delenv("SPECFACT_MODULE_PUBLIC_KEY_PEM", raising=False)
    monkeypatch.delenv("SPECFACT_ALLOW_UNSIGNED", raising=False)
    return SkillFixture(root, key)


def _run(project: Path, *args: str) -> Any:
    from specfact_cli.cli import app

    return CliRunner().invoke(app, ["module", "skill", *args, "--project", str(project)])


def _installed(project: Path, skill_id: str = "fixture-skill") -> Path:
    return project / ".agents" / "skills" / skill_id


def _success(result: Any) -> None:
    assert result.exit_code == 0, f"CLI failed: {result.output}\n{result.exception!r}"


def test_generic_discovery_and_export(publisher: SkillFixture, tmp_path: Path) -> None:
    package = publisher.publish()
    project = tmp_path / "project"
    project.mkdir()
    listed = _run(project, "list")
    _success(listed)
    for value in ("fixture-one", "1.0.0", "fixture/distribution", ">=0.1,<1", _digest(SKILL_BYTES), str(package)):
        assert value in listed.output
    _success(_run(project, "export", "fixture-skill"))
    assert (_installed(project) / "SKILL.md").read_bytes() == SKILL_BYTES
    assert (_installed(project) / "support.bin").read_bytes() == SUPPORT_BYTES
    inventory = json.loads((_installed(project) / ".specfact-skill.json").read_text())
    assert inventory["files"] == {"SKILL.md": _digest(SKILL_BYTES), "support.bin": _digest(SUPPORT_BYTES)}


def test_workspace_discovery_and_enablement(publisher: SkillFixture, tmp_path: Path) -> None:
    project = tmp_path / "workspace"
    project.mkdir()
    publisher.root = project / ".specfact" / "modules"
    package = publisher.publish()
    listed = _run(project, "list")
    _success(listed)
    assert str(package) in listed.output and "project" in listed.output
    module_state.get_modules_state_path().write_text(json.dumps({"modules": [{"id": "fixture-one", "enabled": False}]}))
    disabled = _run(project, "list")
    _success(disabled)
    assert "fixture-skill" not in disabled.output


def test_configured_root_disabled_module(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    module_state.get_modules_state_path().write_text(json.dumps({"modules": [{"id": "fixture-one", "enabled": False}]}))
    result = _run(tmp_path, "list")
    _success(result)
    assert "fixture-skill" not in result.output


def test_reinstall_is_idempotent(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    files = {
        path: (path.read_bytes(), path.stat().st_mtime_ns) for path in _installed(tmp_path).rglob("*") if path.is_file()
    }
    result = _run(tmp_path, "install", "fixture-skill")
    _success(result)
    assert "already current" in result.output.lower()
    assert files == {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in files}


def test_update_and_verify(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    publisher.publish(SkillPublication(version="1.1.0", content=b"New signed bytes\n"))
    _success(_run(tmp_path, "update", "fixture-skill"))
    assert (_installed(tmp_path) / "SKILL.md").read_bytes() == b"New signed bytes\n"
    _success(_run(tmp_path, "verify", "fixture-skill"))


def test_update_preserves_user_drift(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    target = _installed(tmp_path) / "SKILL.md"
    target.write_bytes(b"my changes")
    inventory = (_installed(tmp_path) / ".specfact-skill.json").read_bytes()
    publisher.publish(SkillPublication(version="1.1.0"))
    result = _run(tmp_path, "update", "fixture-skill")
    assert result.exit_code != 0 and "drift" in result.output.lower()
    assert target.read_bytes() == b"my changes"
    assert (_installed(tmp_path) / ".specfact-skill.json").read_bytes() == inventory
    assert _run(tmp_path, "verify", "fixture-skill").exit_code != 0


def test_colliding_owners_fail_closed(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    publisher.publish(SkillPublication(module="fixture-two"))
    result = _run(tmp_path, "install", "fixture-skill")
    assert result.exit_code != 0
    assert "fixture-one" in result.output and "fixture-two" in result.output
    assert not _installed(tmp_path).exists()


def test_uninstall_preserves_unrelated_files(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    extra = _installed(tmp_path) / "mine.txt"
    extra.write_text("mine")
    result = _run(tmp_path, "uninstall", "fixture-skill")
    _success(result)
    assert extra.read_text() == "mine"
    assert not (_installed(tmp_path) / "SKILL.md").exists()
    assert "remain" in result.output.lower()


def test_uninstall_drift_is_all_or_nothing(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    target = _installed(tmp_path) / "support.bin"
    target.write_bytes(b"user")
    result = _run(tmp_path, "uninstall", "fixture-skill")
    assert result.exit_code != 0 and "drift" in result.output.lower()
    assert (_installed(tmp_path) / "SKILL.md").read_bytes() == SKILL_BYTES
    assert target.read_bytes() == b"user"


def test_unmanaged_skill_is_not_adopted(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _installed(tmp_path).mkdir(parents=True)
    target = _installed(tmp_path) / "SKILL.md"
    target.write_bytes(SKILL_BYTES)
    result = _run(tmp_path, "install", "fixture-skill")
    assert result.exit_code != 0 and "unmanaged" in result.output.lower()
    assert target.read_bytes() == SKILL_BYTES
    assert not (_installed(tmp_path) / ".specfact-skill.json").exists()


@pytest.mark.parametrize(
    "path",
    ["../escape", "/absolute", "nested/../../escape", "..\\escape"],
    ids=["parent", "absolute", "nested-parent", "windows-parent"],
)
def test_descriptor_paths_are_contained(publisher: SkillFixture, tmp_path: Path, path: str) -> None:
    def escape(descriptor: dict[str, Any]) -> None:
        descriptor["skills"][0]["files"][path] = _digest(b"escape")

    publisher.publish(SkillPublication(descriptor_edit=escape))
    result = _run(tmp_path, "install", "fixture-skill")
    assert result.exit_code != 0 and "unsafe" in result.output.lower()
    assert not (tmp_path / ".agents").exists()


def test_inventory_traversal_is_rejected(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    outside = tmp_path / "outside"
    outside.write_bytes(b"untouched")
    inventory_path = _installed(tmp_path) / ".specfact-skill.json"
    inventory = json.loads(inventory_path.read_text())
    inventory["files"]["../../../outside"] = _digest(b"untouched")
    inventory_path.write_text(json.dumps(inventory))
    result = _run(tmp_path, "uninstall", "fixture-skill")
    assert result.exit_code != 0 and "unsafe" in result.output.lower()
    assert outside.read_bytes() == b"untouched"
    assert (_installed(tmp_path) / "SKILL.md").exists()


def test_target_symlink_is_rejected(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    outside = tmp_path / "outside"
    outside.mkdir()
    (tmp_path / ".agents").symlink_to(outside, target_is_directory=True)
    result = _run(tmp_path, "install", "fixture-skill")
    assert result.exit_code != 0 and "symlink" in result.output.lower()
    assert list(outside.iterdir()) == []


@pytest.mark.parametrize("tamper", ["asset", "descriptor", "unsigned", "incompatible", "untrusted"])
def test_invalid_source_fails_before_writes(publisher: SkillFixture, tmp_path: Path, tamper: str) -> None:
    package = publisher.publish(
        SkillPublication(
            compatibility=">99" if tamper == "incompatible" else ">=0.1,<1",
            publisher_name="untrusted" if tamper == "untrusted" else "fixture-publisher",
        )
    )
    if tamper == "asset":
        (package / "skills" / "fixture-skill" / "SKILL.md").write_bytes(b"tampered")
    if tamper == "descriptor":
        (package / "skills" / "skills.yaml").write_text("schema_version: 1\nskills: []\n")
    if tamper == "unsigned":
        manifest_path = package / "module-package.yaml"
        manifest = yaml.safe_load(manifest_path.read_text())
        manifest.pop("integrity")
        manifest_path.write_text(yaml.safe_dump(manifest))
    result = _run(tmp_path, "install", "fixture-skill")
    diagnostic = {
        "asset": "integrity",
        "descriptor": "integrity",
        "unsigned": "integrity",
        "incompatible": "compatib",
        "untrusted": "publisher",
    }[tamper]
    assert result.exit_code != 0 and diagnostic in result.output.lower()
    assert not (tmp_path / ".agents").exists()


def test_optional_unsigned_asset_does_not_block_ordinary_skill(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    package = publisher.publish(SkillPublication(module="optional", skill_id="specfact-preflight"))
    manifest_path = package / "module-package.yaml"
    manifest = yaml.safe_load(manifest_path.read_text())
    manifest.pop("integrity")
    manifest_path.write_text(yaml.safe_dump(manifest))
    assert _run(tmp_path, "install", "specfact-preflight").exit_code != 0
    _success(_run(tmp_path, "install", "fixture-skill"))


def test_signed_optional_skill_is_only_copied(
    publisher: SkillFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = publisher.publish(
        SkillPublication(
            module="published-owner",
            skill_id="specfact-preflight",
            content=b"Do not execute.\n",
            publisher_name="nold-ai",
        )
    )
    entries = [
        f"{path.relative_to(package).as_posix()}:{hashlib.sha256(path.read_bytes()).hexdigest()}"
        for path in sorted(package.rglob("*"))
        if path.is_file()
    ]
    published_digest = hashlib.sha256("\n".join(entries).encode()).hexdigest()
    monkeypatch.setattr(
        module_installer,
        "frozen_tree_matches",
        lambda module_id, version, digest: (
            (module_id, version, digest) == ("published-owner", "1.0.0", published_digest)
        ),
    )
    from specfact_cli.registry import official_module_cutoff

    monkeypatch.setattr(
        official_module_cutoff,
        "frozen_archive",
        lambda module_id, version: (
            (version, {"archive": "test-published", "tree": published_digest})
            if (module_id, version) == ("published-owner", "1.0.0")
            else (_ for _ in ()).throw(ValueError("not published"))
        ),
    )
    _success(_run(tmp_path, "install", "specfact-preflight"))
    assert (_installed(tmp_path, "specfact-preflight") / "SKILL.md").read_bytes() == b"Do not execute.\n"
    assert not (tmp_path / "AGENTS.md").exists()


def test_user_scope_uses_canonical_home(
    publisher: SkillFixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    publisher.publish()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    _success(_run(tmp_path, "install", "fixture-skill", "--scope", "user"))
    assert (_installed(home) / "SKILL.md").read_bytes() == SKILL_BYTES
    assert not _installed(tmp_path).exists()


@pytest.mark.parametrize(
    "skill_id",
    ["/absolute", "../escape", "nested/id", "..\\escape"],
    ids=["absolute", "parent", "nested", "windows-parent"],
)
def test_unsafe_skill_identity(publisher: SkillFixture, tmp_path: Path, skill_id: str) -> None:
    def escape(descriptor: dict[str, Any]) -> None:
        descriptor["skills"][0]["id"] = skill_id

    publisher.publish(SkillPublication(descriptor_edit=escape))
    result = _run(tmp_path, "install", "fixture-skill")
    assert result.exit_code != 0 and "unsafe" in result.output.lower()
    assert not (tmp_path / ".agents").exists()


@pytest.mark.parametrize(
    "skill_id",
    ["specfact-preflight", "specfact-checkpoint", "specfact-conformance", "preflight", "checkpoint", "conformance"],
)
def test_locally_signed_optional_identity_requires_publication(
    publisher: SkillFixture, tmp_path: Path, skill_id: str
) -> None:
    publisher.publish(SkillPublication(skill_id=skill_id))
    result = _run(tmp_path, "install", skill_id)
    assert result.exit_code != 0 and "publication" in result.output.lower()
    assert not _installed(tmp_path, skill_id).exists()


def test_tampered_inventory_owner_blocks_update(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    path = _installed(tmp_path) / ".specfact-skill.json"
    inventory = json.loads(path.read_text())
    inventory["module_id"] = "different-owner"
    path.write_text(json.dumps(inventory))
    publisher.publish(SkillPublication(version="1.1.0", content=b"new"))
    result = _run(tmp_path, "update", "fixture-skill")
    assert result.exit_code != 0 and "owner" in result.output.lower()
    assert (_installed(tmp_path) / "SKILL.md").read_bytes() == SKILL_BYTES


def test_canonical_project_install_inventory(publisher: SkillFixture, tmp_path: Path) -> None:
    publisher.publish()
    _success(_run(tmp_path, "install", "fixture-skill"))
    root = _installed(tmp_path)
    assert (root / "SKILL.md").read_bytes() == SKILL_BYTES
    inventory = json.loads((root / ".specfact-skill.json").read_text())
    assert inventory["module_id"] == "fixture-one"
    assert inventory["skill_id"] == "fixture-skill"
    assert inventory["files"] == {"SKILL.md": _digest(SKILL_BYTES), "support.bin": _digest(SUPPORT_BYTES)}
