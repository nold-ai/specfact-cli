"""Discover and authenticate assets through the shared effective module resolver."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml
from icontract import ensure
from packaging.specifiers import SpecifierSet
from packaging.version import Version

from specfact_cli import __version__
from specfact_cli.models.module_package import ModulePackageMetadata
from specfact_cli.registry import module_installer, module_security, official_module_cutoff
from specfact_cli.registry.bootstrap import get_category_grouping_enabled
from specfact_cli.registry.module_discovery import DiscoveredModule, discover_all_modules_for_project_with_shadowed
from specfact_cli.registry.module_installer import VerifiedModuleFiles
from specfact_cli.registry.module_packages import (
    merge_module_state,
    module_command_authority_error,
    module_schema_compatibility_error,
    select_eligible_module_packages,
)
from specfact_cli.registry.module_state import read_modules_state
from specfact_cli.skills.models import (
    SkillDescriptor,
    SkillInventory,
    SkillManifest,
    contained_path,
    content_digest,
    validate_skill_id,
)


_OPTIONAL_RELEASE_IDENTITIES = frozenset(
    {
        "specfact-preflight",
        "specfact-checkpoint",
        "specfact-conformance",
        "preflight",
        "checkpoint",
        "conformance",
    }
)


@dataclass(frozen=True)
class VerifiedSkill:
    """Authenticated bytes and their source, ready for byte-preserving export."""

    inventory: SkillInventory
    contents: dict[str, bytes]


@dataclass(frozen=True)
class SkillDiscovery:
    """Verified skills and rejection diagnostics from effective modules."""

    skills: list[VerifiedSkill]
    rejected: list[str]


def _module_admission_error(module: DiscoveredModule, category_grouping_enabled: bool) -> str | None:
    metadata = module.metadata
    schema_error = module_schema_compatibility_error(metadata)
    if schema_error is not None or not metadata.commands:
        return schema_error
    return module_command_authority_error(module.package_dir, metadata, category_grouping_enabled)


def _verify_module(module: DiscoveredModule) -> VerifiedModuleFiles:
    metadata = module.metadata
    module_security.assert_module_allowed(metadata.name)
    publisher = metadata.publisher.name.strip() if metadata.publisher else ""
    if not publisher or not (
        module_security.is_official_publisher(publisher)
        or publisher.lower() in module_security.get_trusted_publishers()
    ):
        raise ValueError(f"Untrusted publisher for {metadata.name}: {publisher or '<missing>'}")
    key_path = module_installer._bundled_public_key_path()
    key = key_path.read_text(encoding="utf-8") if key_path.is_file() else ""
    verified = module_installer.verified_module_files(module.package_dir, metadata, key)
    if verified is None:
        raise ValueError(f"Module integrity verification failed: {metadata.name}")
    if metadata.core_compatibility and Version(__version__) not in SpecifierSet(metadata.core_compatibility):
        raise ValueError(f"Module compatibility does not include core {__version__}: {metadata.name}")
    return verified


def _read_authenticated_file(package_dir: Path, verified: VerifiedModuleFiles, relative: str) -> bytes:
    digest = verified.digests.get(relative)
    if digest is None:
        raise ValueError(f"Asset is outside authenticated integrity coverage: {relative}")
    path = contained_path(package_dir, relative)
    if not path.is_file():
        raise ValueError(f"Missing authenticated asset: {relative}")
    data = path.read_bytes()
    if content_digest(data) != f"sha256:{digest}":
        raise ValueError(f"Asset integrity changed during discovery: {relative}")
    return data


def _matches_signed_archive(module: DiscoveredModule, verified: VerifiedModuleFiles) -> bool:
    metadata = module.metadata
    if verified.frozen_tree_digest is None or metadata.integrity is None or not metadata.integrity.signature:
        return False
    try:
        _selected, archive = official_module_cutoff.frozen_archive(metadata.name, metadata.version)
    except ValueError:
        return False
    if verified.frozen_tree_digest != archive["tree"]:
        return False
    relative = "module-package.yaml" if "module-package.yaml" in verified.digests else "metadata.yaml"
    manifest = yaml.safe_load(_read_authenticated_file(module.package_dir, verified, relative))
    integrity = cast(dict[str, object], manifest).get("integrity") if isinstance(manifest, dict) else None
    return (
        isinstance(integrity, dict)
        and cast(dict[str, object], integrity).get("signature") == metadata.integrity.signature
    )


def _read_skill(module: DiscoveredModule, verified: VerifiedModuleFiles, descriptor: SkillDescriptor) -> VerifiedSkill:
    if Version(__version__) not in SpecifierSet(descriptor.core_compatibility):
        raise ValueError(f"Skill compatibility does not include core {__version__}: {descriptor.id}")
    workflow = descriptor.workflow.strip().lower().removeprefix("nold-ai/")
    if {descriptor.id, workflow} & _OPTIONAL_RELEASE_IDENTITIES and not _matches_signed_archive(module, verified):
        raise ValueError(f"Optional skill {descriptor.id} requires its own signed publication: {module.metadata.name}")
    contents: dict[str, bytes] = {}
    for relative, expected in descriptor.files.items():
        data = _read_authenticated_file(module.package_dir, verified, f"skills/{descriptor.id}/{relative}")
        if content_digest(data) != expected:
            raise ValueError(f"Skill integrity digest mismatch: {descriptor.id}/{relative}")
        contents[relative] = data
    metadata = module.metadata
    inventory = SkillInventory(
        module_id=metadata.name,
        module_version=metadata.version,
        skill_id=descriptor.id,
        skill_version=descriptor.version,
        workflow=descriptor.workflow,
        invocation=descriptor.invocation,
        core_compatibility=descriptor.core_compatibility,
        source=module.source,
        package_dir=str(module.package_dir.resolve()),
        files=descriptor.files,
    )
    return VerifiedSkill(inventory, contents)


def _has_skill_descriptor(module: DiscoveredModule) -> bool:
    path = module.package_dir / "skills" / "skills.yaml"
    return path.exists() or path.is_symlink()


def _discover_module_skills(module: DiscoveredModule, verified: VerifiedModuleFiles) -> SkillDiscovery:
    if not _has_skill_descriptor(module):
        return SkillDiscovery([], [])
    raw = _read_authenticated_file(module.package_dir, verified, "skills/skills.yaml")
    manifest = SkillManifest.model_validate(yaml.safe_load(raw))
    result = SkillDiscovery([], [])
    for index, entry in enumerate(manifest.skills, start=1):
        try:
            descriptor = SkillDescriptor.model_validate(entry)
            result.skills.append(_read_skill(module, verified, descriptor))
        except (OSError, ValueError, yaml.YAMLError) as exc:
            result.rejected.append(f"{module.metadata.name} descriptor {index}: {exc}")
    return result


def _related_module_names(modules: list[DiscoveredModule], skill_names: set[str]) -> set[str]:
    dependencies: dict[str, set[str]] = defaultdict(set)
    for module in modules:
        metadata = module.metadata
        dependencies[metadata.name].update(metadata.module_dependencies)
        dependencies[metadata.name].update(dependency.name for dependency in metadata.module_dependencies_versioned)
    related = set(skill_names)
    pending = list(skill_names)
    while pending:
        added = dependencies[pending.pop()] - related
        related.update(added)
        pending.extend(added)
    return related


def _selected_skill_modules(
    modules: list[DiscoveredModule], enabled: dict[str, bool], rejected: list[str]
) -> list[tuple[DiscoveredModule, VerifiedModuleFiles]]:
    skill_names = {module.metadata.name for module in modules if _has_skill_descriptor(module)}
    related = _related_module_names(modules, skill_names)
    grouping = get_category_grouping_enabled()
    captured: dict[tuple[Path, str], tuple[DiscoveredModule, VerifiedModuleFiles]] = {}
    packages: list[tuple[Path, ModulePackageMetadata]] = []
    for module in modules:
        name = module.metadata.name
        if name not in related:
            continue
        try:
            admission_error = _module_admission_error(module, grouping)
            if admission_error is not None:
                raise ValueError(admission_error)
            verified = _verify_module(module)
            captured[module.package_dir, module.source] = (module, verified)
            packages.append((module.package_dir, module.metadata))
        except (OSError, ValueError) as exc:
            rejected.append(f"{name} ({module.package_dir}): {exc}")

    selection = select_eligible_module_packages(
        packages, enabled, lambda names: rejected.append(f"Conflicting module dependency selection: {', '.join(names)}")
    )
    return [captured[path, meta.source] for path, meta in selection.packages if meta.name in skill_names]


@ensure(lambda result: isinstance(result, SkillDiscovery), "Discovery includes skills and diagnostics")
def discover_skills(project: Path) -> SkillDiscovery:
    """List skills from each enabled module's first eligible copy."""
    modules = discover_all_modules_for_project_with_shadowed(project, report_shadowing=False)
    enabled = merge_module_state(
        [(module.metadata.name, module.metadata.version) for module in modules], read_modules_state(), [], []
    )
    result = SkillDiscovery([], [])
    enabled_modules = [module for module in modules if enabled[module.metadata.name]]
    for module, verified in _selected_skill_modules(enabled_modules, enabled, result.rejected):
        try:
            discovered = _discover_module_skills(module, verified)
            result.skills.extend(discovered.skills)
            result.rejected.extend(discovered.rejected)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            result.rejected.append(f"{module.metadata.name}: {exc}")
    return result


@ensure(
    lambda result, skill_id: isinstance(result, VerifiedSkill) and result.inventory.skill_id == skill_id,
    "The resolved skill matches the requested ID",
)
def resolve_skill(project: Path, skill_id: str) -> VerifiedSkill:
    """Fail closed when no verified source or multiple owners claim the selected ID."""
    validate_skill_id(skill_id)
    discovery = discover_skills(project)
    matches = [skill for skill in discovery.skills if skill.inventory.skill_id == skill_id]
    if len(matches) > 1:
        owners = ", ".join(f"{skill.inventory.module_id}@{skill.inventory.module_version}" for skill in matches)
        raise ValueError(f"Skill identity collision for {skill_id}: {owners}. Disable a competing module.")
    if not matches:
        diagnostics = "; ".join(discovery.rejected)
        raise ValueError(f"No verified skill {skill_id}. {diagnostics}")
    return matches[0]
