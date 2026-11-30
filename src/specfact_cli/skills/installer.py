"""Inventory-backed skill writes that touch only paths owned by SpecFact."""

from __future__ import annotations

import errno
import json
import os
import shutil
import stat
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from icontract import ensure

from specfact_cli.skills.discovery import VerifiedSkill
from specfact_cli.skills.models import (
    INVENTORY_FILE,
    SkillInventory,
    asset_directories,
    contained_path,
    content_digest,
    validate_skill_id,
)


class SkillScope(StrEnum):
    """Canonical roots supported by all distribution commands."""

    PROJECT = "project"
    USER = "user"


@ensure(
    lambda result: isinstance(result, Path) and result.name == "skills" and result.parent.name == ".agents",
    "Canonical skill root",
)
def canonical_root(project: Path, scope: SkillScope) -> Path:
    """Select the portable project or home root, rejecting linked export directories."""
    base = (Path.home() if scope == SkillScope.USER else project).resolve(strict=True)
    root = base / ".agents" / "skills"
    _check_root(root)
    return root


def _check_root(root: Path) -> None:
    base = root.parent.parent
    for path in (root.parent, root):
        if path.is_symlink() or path.resolve() != base.resolve() / path.relative_to(base):
            raise ValueError(f"Unsafe symlink in canonical skill root: {path}")
        if path.exists() and not path.is_dir():
            raise ValueError(f"Unsafe non-directory canonical skill root: {path}")


def _skill_directory(root: Path, skill_id: str) -> Path:
    validate_skill_id(skill_id)
    _check_root(root)
    directory = contained_path(root, skill_id)
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"Unsafe non-directory skill target: {directory}")
    return directory


def _owned_path(directory: Path, relative: str) -> Path:
    if relative != INVENTORY_FILE:
        return contained_path(directory, relative)
    path = directory / INVENTORY_FILE
    if path.is_symlink():
        raise ValueError(f"Unsafe symlink inventory: {path}")
    return path


def _regular_file(path: Path) -> bool:
    try:
        return stat.S_ISREG(path.lstat().st_mode)
    except FileNotFoundError:
        return False


@dataclass(frozen=True, slots=True)
class _InstalledSkill:
    inventory: SkillInventory
    record_digest: str


def _read_inventory(directory: Path, skill_id: str) -> _InstalledSkill:
    path = _owned_path(directory, INVENTORY_FILE)
    if not _regular_file(path):
        raise ValueError(f"Unmanaged skill directory {directory}. Move it aside before installation.")
    raw = path.read_bytes()
    inventory = SkillInventory.model_validate_json(raw)
    if inventory.skill_id != skill_id:
        raise ValueError(f"Inventory identity does not match selected skill: {skill_id}")
    for relative in (*inventory.files, *inventory.directories):
        contained_path(directory, relative)
    return _InstalledSkill(inventory, content_digest(raw))


def _assert_owned_digest(path: Path, expected: str) -> None:
    if not _regular_file(path) or content_digest(path.read_bytes()) != expected:
        raise ValueError(f"Installed skill drift: {path}. Restore the recorded bytes or move the skill aside.")


def _verify_owned_files(directory: Path, inventory: SkillInventory) -> None:
    for relative, expected in inventory.files.items():
        _assert_owned_digest(contained_path(directory, relative), expected)


@contextmanager
def _root_lock(root: Path) -> Iterator[None]:
    """Serialize writers, leaving interrupted locks visible for explicit recovery."""
    _check_root(root)
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".specfact-skills.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError(
            f"Skill operation already active or interrupted: {lock}. Inspect the owner before retrying."
        ) from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(f"pid={os.getpid()}\n")
        yield
    finally:
        lock.unlink()


def _existing_inventory(directory: Path, requested: SkillInventory) -> _InstalledSkill | None:
    if not directory.exists():
        return None
    old = _read_inventory(directory, requested.skill_id)
    if old.inventory.module_id != requested.module_id:
        raise ValueError(f"Skill owner collision: {old.inventory.module_id} vs {requested.module_id}")
    _verify_owned_files(directory, old.inventory)
    return old


def _rmdir_if_empty(path: Path) -> bool:
    try:
        path.rmdir()
    except OSError as exc:
        if exc.errno not in {errno.ENOTEMPTY, errno.EEXIST, errno.ENOENT}:
            raise
        return False
    return True


@dataclass(slots=True)
class _SkillWrite:
    """Track only the file and directory operations that may need reversal."""

    directory: Path
    staging: Path
    retired_files: list[str] = field(default_factory=list)
    published_files: dict[str, str] = field(default_factory=dict)
    removed_directories: list[str] = field(default_factory=list)
    created_directories: list[Path] = field(default_factory=list)

    def _retire_file(self, relative: str, expected: str) -> None:
        target = _owned_path(self.directory, relative)
        _assert_owned_digest(target, expected)
        backup = self.staging / "previous" / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        self.retired_files.append(relative)
        target.rename(backup)
        _assert_owned_digest(backup, expected)

    def _retire_directory(self, relative: str) -> None:
        if _rmdir_if_empty(contained_path(self.directory, relative)):
            self.removed_directories.append(relative)

    def _publish(self, relative: str, data: bytes) -> None:
        target = _owned_path(self.directory, relative)
        for parent in reversed(target.parents):
            if parent.is_relative_to(self.directory) and not parent.is_dir():
                parent.mkdir()
                self.created_directories.append(parent)
        staged = self.staging / "next" / relative
        staged.parent.mkdir(parents=True, exist_ok=True)
        staged.write_bytes(data)
        try:
            os.link(staged, target)
        except FileExistsError as exc:
            raise ValueError(f"Unmanaged asset collision: {relative}. Move it aside before retrying.") from exc
        self.published_files[relative] = content_digest(data)

    def _rollback(self) -> list[str]:
        failures: list[str] = []
        for relative, digest in reversed(self.published_files.items()):
            try:
                self._withdraw(relative, digest)
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        for path in reversed(self.created_directories):
            try:
                _rmdir_if_empty(path)
            except OSError as exc:
                failures.append(str(exc))
        for relative in reversed(self.removed_directories):
            try:
                contained_path(self.directory, relative).mkdir(exist_ok=True)
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        for relative in reversed(self.retired_files):
            backup = self.staging / "previous" / relative
            try:
                if backup.exists() or backup.is_symlink():
                    os.link(backup, _owned_path(self.directory, relative))
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        return failures

    def _withdraw(self, relative: str, digest: str) -> None:
        target = _owned_path(self.directory, relative)
        if not target.exists():
            return
        staged = self.staging / "next" / relative
        if not _regular_file(target) or not target.samefile(staged) or content_digest(target.read_bytes()) != digest:
            raise ValueError(f"Concurrent skill change preserved: {target}")
        target.unlink()


@contextmanager
def _skill_write(directory: Path) -> Iterator[_SkillWrite]:
    staging = Path(tempfile.mkdtemp(prefix=".specfact-skill-", dir=directory.parent))
    transaction = _SkillWrite(directory, staging)
    try:
        yield transaction
    except (OSError, ValueError, KeyboardInterrupt) as exc:
        failures = transaction._rollback()
        if failures:
            raise OSError(f"{exc}. Recovery files kept in {staging}. {'; '.join(failures)}") from exc
        shutil.rmtree(staging, ignore_errors=True)
        raise
    else:
        shutil.rmtree(staging, ignore_errors=True)


def _retire_owned(
    transaction: _SkillWrite, old: _InstalledSkill, retained_files: dict[str, str], retained_directories: set[str]
) -> None:
    for relative, digest in old.inventory.files.items():
        if retained_files.get(relative) != digest:
            transaction._retire_file(relative, digest)
    obsolete = set(old.inventory.directories) - retained_directories
    for relative in sorted(obsolete, key=lambda path: (-path.count("/"), path)):
        transaction._retire_directory(relative)
    transaction._retire_file(INVENTORY_FILE, old.record_digest)


def _apply_install(directory: Path, skill: VerifiedSkill, old: _InstalledSkill | None) -> None:
    desired_directories = asset_directories(skill.inventory.files)
    with _skill_write(directory) as transaction:
        if old is None:
            directory.mkdir()
            transaction.created_directories.append(directory)
            previous_files, previous_directories = {}, set()
        else:
            _retire_owned(transaction, old, skill.inventory.files, desired_directories)
            previous_files = old.inventory.files
            previous_directories = set(old.inventory.directories) & desired_directories

        for relative, data in skill.contents.items():
            if previous_files.get(relative) != skill.inventory.files[relative]:
                transaction._publish(relative, data)
        created = {
            path.relative_to(directory).as_posix() for path in transaction.created_directories if path != directory
        }
        inventory = skill.inventory.model_copy(update={"directories": sorted(previous_directories | created)})
        _verify_owned_files(directory, inventory)
        transaction._publish(INVENTORY_FILE, (inventory.model_dump_json(indent=2) + "\n").encode())


def _already_current(old: _InstalledSkill | None, requested: SkillInventory) -> bool:
    return old is not None and old.inventory == requested.model_copy(update={"directories": old.inventory.directories})


@ensure(
    lambda result, skill: (
        isinstance(result, str) and isinstance(skill, VerifiedSkill) and skill.inventory.skill_id in result
    ),
    "Report the installed skill identity",
)
def install_skill(skill: VerifiedSkill, root: Path) -> str:
    """Install verified bytes while preserving unowned paths and prior owned bytes."""
    directory = _skill_directory(root, skill.inventory.skill_id)
    for relative in skill.contents:
        contained_path(directory, relative)
    already_current = f"Skill {skill.inventory.skill_id} already current."
    if _already_current(_existing_inventory(directory, skill.inventory), skill.inventory):
        return already_current
    with _root_lock(root):
        directory = _skill_directory(root, skill.inventory.skill_id)
        old = _existing_inventory(directory, skill.inventory)
        if _already_current(old, skill.inventory):
            return already_current
        _apply_install(directory, skill, old)
    return f"Installed {skill.inventory.skill_id}: {skill.inventory.workflow}. Invocation: {skill.inventory.invocation}"


@ensure(lambda result, skill_id: isinstance(result, str) and skill_id in result, "Report the verified skill identity")
def verify_skill(root: Path, skill_id: str) -> str:
    """Check installed bytes without requiring the source module to remain installed."""
    directory = _skill_directory(root, skill_id)
    inventory = _read_inventory(directory, skill_id).inventory
    _verify_owned_files(directory, inventory)
    return f"Verified {skill_id}: {inventory.module_id}@{inventory.module_version}."


@ensure(lambda result, skill_id: isinstance(result, str) and skill_id in result, "Report the removed skill identity")
def uninstall_skill(root: Path, skill_id: str) -> str:
    """Remove only unchanged inventory-owned files and empty managed directories."""
    directory = _skill_directory(root, skill_id)
    _verify_owned_files(directory, _read_inventory(directory, skill_id).inventory)
    with _root_lock(root):
        directory = _skill_directory(root, skill_id)
        installed = _read_inventory(directory, skill_id)
        _verify_owned_files(directory, installed.inventory)
        with _skill_write(directory) as transaction:
            _retire_owned(transaction, installed, {}, set())
            remains = not _rmdir_if_empty(directory)
    return f"Uninstalled {skill_id}." + (f" Unrecorded files remain in {directory}. Review them." if remains else "")


@ensure(lambda result: isinstance(result, list), "The installed rows include provenance or drift")
def installed_skills(root: Path) -> list[dict[str, object]]:
    """Return installed provenance and current drift status for canonical inventories."""
    if not root.exists():
        return []
    rows: list[dict[str, object]] = []
    for entry in sorted(root.iterdir()):
        if entry.name.startswith(".") or not entry.is_dir():
            continue
        path = entry / INVENTORY_FILE
        if not (path.exists() or path.is_symlink()):
            continue
        try:
            directory = _skill_directory(root, entry.name)
            inventory = _read_inventory(directory, directory.name).inventory
            _verify_owned_files(directory, inventory)
            rows.append(json.loads(inventory.model_dump_json()))
        except (OSError, ValueError) as exc:
            rows.append({"skill_id": entry.name, "error": str(exc)})
    return rows
