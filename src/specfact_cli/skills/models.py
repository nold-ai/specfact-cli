"""Strict external descriptor and installed ownership records."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from pathlib import Path, PurePosixPath
from typing import Literal

from icontract import ensure
from packaging.specifiers import SpecifierSet
from packaging.version import Version
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


INVENTORY_FILE = ".specfact-skill.json"


@ensure(
    lambda result: isinstance(result, str) and result.startswith("sha256:") and len(result) == 71,
    "Canonical SHA-256 digest",
)
def content_digest(data: bytes) -> str:
    """Return the immutable byte identity used by descriptors and inventory."""
    return "sha256:" + hashlib.sha256(data).hexdigest()


@ensure(lambda result, value: result == value, "Preserve the validated skill identity")
def validate_skill_id(value: str) -> str:
    """Accept only portable single-directory skill identities."""
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", value):
        raise ValueError(f"Unsafe skill identity: {value!r}")
    return value


def _validate_relative_path(value: str) -> str:
    """Reject traversal, platform-specific paths and inventory ownership claims."""
    path = PurePosixPath(value)
    if (
        not value
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in value.split("/"))
        or any(ord(char) < 32 or char in '<>:"\\|?*' for char in value)
        or path.parts[0].casefold() == INVENTORY_FILE.casefold()
        or any(part.endswith((".", " ")) for part in path.parts)
    ):
        raise ValueError(f"Unsafe asset or inventory path: {value!r}")
    return value


def _validate_files(files: dict[str, str]) -> dict[str, str]:
    """Validate file names, byte digests, and file/directory collisions."""
    seen: set[str] = set()
    for name, digest in files.items():
        _validate_relative_path(name)
        normalized = name.casefold()
        if normalized in seen or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
            raise ValueError(f"Unsafe duplicate path or invalid digest: {name}")
        seen.add(normalized)
    for name in seen:
        if any(parent.as_posix() in seen for parent in PurePosixPath(name).parents if str(parent) != "."):
            raise ValueError(f"Unsafe file/directory collision: {name}")
    if "SKILL.md" not in files:
        raise ValueError("Skill files must include the canonical SKILL.md entrypoint")
    return files


@ensure(lambda result: "." not in result, "The skill root is excluded")
def asset_directories(files: Iterable[str]) -> set[str]:
    """Get the relative parent directories used by managed asset files."""
    return {
        parent.as_posix()
        for relative in files
        for parent in PurePosixPath(relative).parents
        if parent.as_posix() != "."
    }


class SkillDescriptor(BaseModel):
    """One module-owned workflow and its authenticated file inventory."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    version: str
    workflow: str = Field(min_length=1)
    core_compatibility: str = Field(min_length=1)
    invocation: str = Field(min_length=1)
    files: dict[str, str]

    _identity = field_validator("id")(validate_skill_id)
    _files = field_validator("files")(_validate_files)

    @field_validator("version")
    @classmethod
    def _valid_version(cls, value: str) -> str:
        """Require PEP 440 versions before comparisons."""
        Version(value)
        return value

    @field_validator("core_compatibility")
    @classmethod
    def _valid_compatibility(cls, value: str) -> str:
        """Require a valid PEP 440 compatibility declaration."""
        SpecifierSet(value)
        return value


class SkillManifest(BaseModel):
    """Versioned skills/skills.yaml document signed with its owning module."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal[1]
    skills: list[object]


class SkillInventory(BaseModel):
    """Per-skill ownership record, committed together with installed files."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal[1] = 1
    module_id: str = Field(min_length=1)
    module_version: str = Field(min_length=1)
    skill_id: str
    skill_version: str
    workflow: str
    invocation: str
    core_compatibility: str
    source: str
    package_dir: str
    files: dict[str, str]
    directories: list[str] = Field(default_factory=list)

    _identity = field_validator("skill_id")(validate_skill_id)
    _files = field_validator("files")(_validate_files)

    @field_validator("directories")
    @classmethod
    def _validate_directories(cls, value: list[str], info: ValidationInfo) -> list[str]:
        """Restrict recorded directories to unique parents of validated owned files."""
        paths = {_validate_relative_path(path) for path in value}
        if len(paths) != len(value) or not paths.issubset(asset_directories(info.data.get("files", {}))):
            raise ValueError("Unsafe owned directories in skill inventory")
        return sorted(paths)


@ensure(
    lambda result, root: isinstance(result, Path) and result.is_relative_to(root),
    "The asset path is under the skill root",
)
def contained_path(root: Path, relative: str) -> Path:
    """Resolve one validated relative path without traversing links."""
    _validate_relative_path(relative)
    candidate = root / relative
    for path in (candidate, *candidate.parents):
        if path == root.parent:
            break
        if path.is_symlink():
            raise ValueError(f"Unsafe symlink in skill path: {path}")
    if candidate.resolve() != root.resolve() / relative:
        raise ValueError(f"Unsafe path outside selected skill root: {candidate}")
    return candidate
