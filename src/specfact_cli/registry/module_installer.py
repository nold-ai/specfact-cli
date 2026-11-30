"""Module artifact verification, user-root bootstrap, and installation workflows."""

from __future__ import annotations

import hashlib
import importlib.util
import logging
import os
import py_compile
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, cast

import yaml
from beartype import beartype
from icontract import ensure, require
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version

from specfact_cli import __version__ as cli_version
from specfact_cli.common import get_bridge_logger
from specfact_cli.models.module_package import ModulePackageMetadata
from specfact_cli.registry.crypto_validator import verify_checksum, verify_signature
from specfact_cli.registry.dependency_resolver import (
    DependencyConflictError,
    PipDependencyInstallError,
    install_resolved_pip_requirements,
    resolve_dependencies,
)
from specfact_cli.registry.marketplace_client import download_module
from specfact_cli.registry.module_discovery import (
    MARKETPLACE_MODULES_ROOT as DISCOVERY_MARKETPLACE_MODULES_ROOT,
    USER_MODULES_ROOT as DISCOVERY_USER_MODULES_ROOT,
    discover_all_modules,
)
from specfact_cli.registry.module_security import assert_module_allowed, ensure_publisher_trusted
from specfact_cli.registry.official_module_cutoff import (
    frozen_archive,
    frozen_tree_matches,
    is_frozen_bundled_module,
    is_official_module,
)
from specfact_cli.runtime import is_debug_mode


# Single source of truth for install/uninstall: re-export the canonical roots
# defined in module_discovery so discovery, install, and delete-safety stay in
# lockstep (see also docs/agent-rules/55-dependency-hygiene.md).
USER_MODULES_ROOT = DISCOVERY_USER_MODULES_ROOT
MARKETPLACE_MODULES_ROOT = DISCOVERY_MARKETPLACE_MODULES_ROOT


@beartype
@dataclass(slots=True)
class InstallModuleOptions:
    """Options for :func:`install_module`."""

    version: str | None = None
    reinstall: bool = False
    install_root: Path | None = None
    trust_non_official: bool = False
    non_interactive: bool = False
    skip_deps: bool = False
    force: bool = False


@dataclass(slots=True)
class _BundleDepsInstallContext:
    metadata: dict[str, Any]
    metadata_obj: ModulePackageMetadata
    target_root: Path
    trust_non_official: bool
    non_interactive: bool
    force: bool
    logger: logging.Logger


@dataclass(frozen=True, slots=True)
class _BundleDependencySpec:
    module_id: str
    version_specifier: str = ""


@beartype
def _path_is_under_user_modules_install_tree(module_dir: Path) -> bool:
    """True when *module_dir* resolves under :data:`USER_MODULES_ROOT` (``--scope user`` tree)."""
    try:
        resolved = module_dir.resolve()
        root = USER_MODULES_ROOT.resolve()
    except OSError:
        return False
    return resolved == root or root in resolved.parents


MODULE_DOWNLOAD_CACHE_ROOT = Path.home() / ".specfact" / "downloads" / "cache"
_IGNORED_MODULE_DIR_NAMES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "logs", "tests"}
_IGNORED_MODULE_FILE_SUFFIXES = {".pyc", ".pyo"}
REGISTRY_ID_FILE = ".specfact-registry-id"
# Installer-written runtime files; excluded from payload so post-install verification matches
INSTALL_VERIFIED_CHECKSUM_FILE = ".specfact-install-verified-checksum"
_IGNORED_MODULE_FILE_NAMES = {REGISTRY_ID_FILE, INSTALL_VERIFIED_CHECKSUM_FILE}
_MARKETPLACE_NAMESPACE_PATTERN = re.compile(r"^[a-z][a-z0-9-]*/[a-z][a-z0-9-]+$")


@beartype
def _validate_marketplace_namespace_format(module_id: str) -> None:
    """Raise ValueError if module_id does not match namespace/name (lowercase, alphanumeric + hyphens)."""
    if not _MARKETPLACE_NAMESPACE_PATTERN.match(module_id.strip()):
        raise ValueError(
            f"Marketplace module id must match namespace/name (lowercase, alphanumeric and hyphens): {module_id!r}"
        )


@beartype
def _check_namespace_collision(module_id: str, final_path: Path, reinstall: bool) -> None:
    """Raise ValueError if final_path already contains a module installed from a different module_id."""
    if reinstall or not final_path.exists():
        return
    id_file = final_path / REGISTRY_ID_FILE
    if not id_file.exists():
        return
    try:
        existing_id = id_file.read_text(encoding="utf-8").strip()
    except OSError:
        return
    if existing_id and existing_id != module_id:
        raise ValueError(
            f"Module namespace collision: {module_id!r} conflicts with existing {existing_id!r}. "
            "Use alias for disambiguation or uninstall the existing module first."
        )


@beartype
def _cache_archive_name(module_id: str, version: str | None = None) -> str:
    """Return deterministic archive cache filename for module id/version."""
    suffix = version.strip() if isinstance(version, str) and version.strip() else "latest"
    return f"{module_id.replace('/', '--')}--{suffix}.tar.gz"


@beartype
def _cache_downloaded_archive(archive_path: Path, module_id: str, version: str | None = None) -> Path:
    """Copy downloaded archive into deterministic local cache location."""
    logger = get_bridge_logger(__name__)
    cached_path = MODULE_DOWNLOAD_CACHE_ROOT / _cache_archive_name(module_id, version)
    try:
        MODULE_DOWNLOAD_CACHE_ROOT.mkdir(parents=True, exist_ok=True)
        if archive_path.resolve() == cached_path.resolve():
            return cached_path
        shutil.copy2(archive_path, cached_path)
        return cached_path
    except OSError as exc:
        logger.debug("Skipping module archive cache write for %s: %s", module_id, exc)
        return archive_path


@beartype
def _find_cached_archive(module_id: str, version: str | None = None) -> Path | None:
    """Find cached archive for module id/version; return newest matching artifact."""
    preferred: list[Path] = []
    if isinstance(version, str) and version.strip():
        preferred.append(MODULE_DOWNLOAD_CACHE_ROOT / _cache_archive_name(module_id, version))
    preferred.append(MODULE_DOWNLOAD_CACHE_ROOT / _cache_archive_name(module_id, None))
    for path in preferred:
        if path.exists():
            return path
    wildcard = sorted(MODULE_DOWNLOAD_CACHE_ROOT.glob(f"{module_id.replace('/', '--')}--*.tar.gz"))
    if wildcard:
        return wildcard[-1]
    return None


@beartype
def _download_archive_with_cache(module_id: str, version: str | None = None) -> Path:
    """Download module archive and fallback to cached artifact when offline."""
    logger = get_bridge_logger(__name__)
    try:
        archive = download_module(module_id, version=version)
        _cache_downloaded_archive(archive, module_id, version)
        return archive
    except Exception as exc:
        message = str(exc).lower()
        offline_like = "offline" in message or "cannot install from marketplace" in message
        if not offline_like:
            raise exc
        cached = _find_cached_archive(module_id, version)
        if cached is not None:
            logger.warning("Marketplace unavailable for %s; using cached archive %s", module_id, cached)
            return cached
        raise exc


@beartype
def _extract_bundle_dependency_specs(metadata: dict[str, Any]) -> list[_BundleDependencySpec]:
    """Extract validated bundle dependency ids and optional version specifiers."""
    if "bundle_dependencies" not in metadata:
        return []
    raw_dependencies = metadata["bundle_dependencies"]
    if not isinstance(raw_dependencies, list):
        raise ValueError(
            "bundle_dependencies must be a list of module ids or dependency objects "
            f"(invalid manifest; got {type(raw_dependencies).__name__})"
        )
    dependencies: list[_BundleDependencySpec] = []
    for index, value in enumerate(raw_dependencies):
        version_specifier = ""
        if isinstance(value, dict):
            entry = cast(dict[str, Any], value)
            raw_id = entry.get("id")
            if raw_id is None or not str(raw_id).strip():
                raise ValueError(
                    f"bundle_dependencies[{index}]: object entry must include non-empty 'id' "
                    f"(invalid manifest; got {value!r})"
                )
            dep = str(raw_id).strip()
            version_specifier = str(entry.get("version") or entry.get("version_specifier") or "").strip()
        else:
            dep = str(value).strip()
            if not dep:
                raise ValueError(
                    f"bundle_dependencies[{index}]: string entry must be non-empty (invalid manifest; got {value!r})"
                )
        _validate_marketplace_namespace_format(dep)
        dependencies.append(_BundleDependencySpec(dep, version_specifier))
    return dependencies


@beartype
def _installed_dependency_version(manifest_path: Path) -> str:
    """Return installed dependency version from manifest path."""
    if not manifest_path.exists():
        return "unknown"
    try:
        metadata = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        if isinstance(metadata, dict):
            return str(cast(dict[str, Any], metadata).get("version", "unknown"))
    except Exception:
        return "unknown"
    return "unknown"


@beartype
def _dependency_version_satisfies(installed_version: str, version_specifier: str) -> bool:
    """Return True when installed_version satisfies version_specifier or no specifier is declared."""
    if not version_specifier:
        return True
    try:
        return Version(installed_version) in SpecifierSet(version_specifier)
    except (InvalidSpecifier, InvalidVersion) as exc:
        get_bridge_logger(__name__).debug(
            "Skipping malformed bundle dependency version comparison (treating as unsatisfied): "
            "installed_version=%r, version_specifier=%r, error=%s",
            installed_version,
            version_specifier,
            exc,
        )
        return False


@beartype
def _raise_if_dependency_version_mismatch(
    dependency_module_id: str,
    installed_version: str,
    version_specifier: str,
) -> None:
    if _dependency_version_satisfies(installed_version, version_specifier):
        return
    raise ValueError(
        f"Dependency {dependency_module_id} requires {version_specifier}, "
        f"but installed version is {installed_version}. "
        f"Reinstall or upgrade the dependency in the same module scope."
    )


@beartype
def _verify_installed_dependency_identity(dependency_module_id: str, dependency_id_file: Path) -> None:
    if not dependency_id_file.exists():
        raise ValueError(
            f"Dependency install failed for {dependency_module_id}: missing {REGISTRY_ID_FILE} identity file"
        )
    installed_registry_id = dependency_id_file.read_text(encoding="utf-8").strip()
    if installed_registry_id != dependency_module_id:
        raise ValueError(
            f"Dependency install failed for {dependency_module_id}: {REGISTRY_ID_FILE} contains "
            f"{installed_registry_id!r}"
        )


@beartype
def _integrity_debug_details_enabled() -> bool:
    """Return True when verbose integrity diagnostics should be shown."""
    if is_debug_mode():
        return True
    return "--debug" in sys.argv[1:]


@beartype
def _bundled_public_key_path() -> Path:
    """Return the replacement module signing key bundled with the runtime."""
    return Path(__file__).with_name("module-signing-public-next.pem")


@beartype
def _load_public_key_pem(public_key_pem: str | None = None) -> str:
    """Resolve public key PEM from explicit arg, env var, or bundled key file."""
    explicit = (public_key_pem or "").strip()
    if explicit:
        return explicit
    env_value = os.environ.get("SPECFACT_MODULE_PUBLIC_KEY_PEM", "").strip()
    if env_value:
        return env_value
    key_path = _bundled_public_key_path()
    if key_path.exists():
        return key_path.read_text(encoding="utf-8").strip()
    return ""


@beartype
def _get_bundled_module_sources() -> dict[str, Path]:
    """Return bundled module source directories keyed by module name."""
    from specfact_cli.registry.module_packages import discover_package_metadata

    source_roots: list[Path] = []
    package_modules_root = Path(__file__).resolve().parents[1] / "resources" / "modules"
    if package_modules_root.exists():
        source_roots.append(package_modules_root)
    workspace_modules_root = Path(__file__).resolve().parents[3] / "modules"
    if workspace_modules_root.exists():
        source_roots.append(workspace_modules_root)

    sources: dict[str, Path] = {}
    for source_root in source_roots:
        for module_dir, metadata in discover_package_metadata(source_root):
            sources.setdefault(metadata.name, module_dir)
    return sources


@beartype
@ensure(lambda result: isinstance(result, dict), "Bundled module metadata mapping must be a dict")
def get_bundled_module_metadata() -> dict[str, ModulePackageMetadata]:
    """Return bundled module metadata keyed by module name."""
    from specfact_cli.registry.module_packages import discover_package_metadata

    metadata_by_name: dict[str, ModulePackageMetadata] = {}
    for source_root in {path.parent for path in _get_bundled_module_sources().values()}:
        for _module_dir, metadata in discover_package_metadata(source_root):
            metadata_by_name.setdefault(metadata.name, metadata)
    return metadata_by_name


@beartype
def _canonical_manifest_payload(manifest_path: Path) -> bytes:
    """Build deterministic manifest payload for checksum/signature verification."""
    try:
        parsed = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError("Invalid module manifest YAML") from error
    if not isinstance(parsed, dict):
        raise ValueError("Invalid module manifest format")
    cast(dict[str, Any], parsed).pop("integrity", None)
    return yaml.safe_dump(parsed, sort_keys=True, allow_unicode=False).encode("utf-8")


@beartype
def _module_artifact_payload(package_dir: Path) -> bytes:
    """Build deterministic legacy payload hash source from all files in module directory."""
    if not package_dir.exists() or not package_dir.is_dir():
        raise ValueError(f"Module directory not found: {package_dir}")

    entries: list[str] = []
    for path in sorted(
        (p for p in package_dir.rglob("*") if p.is_file() and p.name not in _IGNORED_MODULE_FILE_NAMES),
        key=lambda p: p.relative_to(package_dir).as_posix(),
    ):
        rel = path.relative_to(package_dir).as_posix()
        data = (
            _canonical_manifest_payload(path) if rel in {"module-package.yaml", "metadata.yaml"} else path.read_bytes()
        )
        file_digest = hashlib.sha256(data).hexdigest()
        entries.append(f"{rel}:{file_digest}")
    return "\n".join(entries).encode("utf-8")


@beartype
def _module_artifact_payload_stable(package_dir: Path) -> bytes:
    """Build deterministic payload excluding generated/cache files."""
    if not package_dir.exists() or not package_dir.is_dir():
        raise ValueError(f"Module directory not found: {package_dir}")

    def _is_hashable(path: Path) -> bool:
        rel = path.relative_to(package_dir)
        if any(part in _IGNORED_MODULE_DIR_NAMES for part in rel.parts):
            return False
        if path.name in _IGNORED_MODULE_FILE_NAMES:
            return False
        return path.suffix.lower() not in _IGNORED_MODULE_FILE_SUFFIXES

    entries: list[str] = []
    for path in sorted(
        (p for p in package_dir.rglob("*") if p.is_file() and _is_hashable(p)),
        key=lambda p: p.relative_to(package_dir).as_posix(),
    ):
        rel = path.relative_to(package_dir).as_posix()
        data = (
            _canonical_manifest_payload(path) if rel in {"module-package.yaml", "metadata.yaml"} else path.read_bytes()
        )
        file_digest = hashlib.sha256(data).hexdigest()
        entries.append(f"{rel}:{file_digest}")
    return "\n".join(entries).encode("utf-8")


def _signed_payload_is_hashable(path: Path, module_dir_resolved: Path) -> bool:
    rel = path.resolve().relative_to(module_dir_resolved)
    if any(part in _IGNORED_MODULE_DIR_NAMES for part in rel.parts):
        return False
    if path.name in _IGNORED_MODULE_FILE_NAMES:
        return False
    return path.suffix.lower() not in _IGNORED_MODULE_FILE_SUFFIXES


def _git_tracked_module_files(package_dir: Path, module_dir_resolved: Path) -> list[Path] | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=package_dir,
            capture_output=True,
            text=True,
            check=False,
            timeout=2,
        )
        if result.returncode != 0 or not result.stdout.strip():
            raise FileNotFoundError("not in git repo")
        git_root = Path(result.stdout.strip()).resolve()
        rel_to_repo = module_dir_resolved.relative_to(git_root)
        ls_result = subprocess.run(
            ["git", "ls-files", "--", rel_to_repo.as_posix()],
            cwd=git_root,
            capture_output=True,
            text=True,
            check=False,
            timeout=2,
        )
        if ls_result.returncode != 0:
            raise FileNotFoundError("git ls-files failed")
        lines = [line.strip() for line in ls_result.stdout.splitlines() if line.strip()]
        files = [git_root / line for line in lines]
        files = [p for p in files if p.is_file() and _signed_payload_is_hashable(p, module_dir_resolved)]
        files.sort(key=lambda p: p.resolve().relative_to(module_dir_resolved).as_posix())
        return files
    except (FileNotFoundError, ValueError, subprocess.TimeoutExpired):
        return None


def _rglob_signed_module_files(package_dir: Path, module_dir_resolved: Path) -> list[Path]:
    return sorted(
        (p for p in package_dir.rglob("*") if p.is_file() and _signed_payload_is_hashable(p, module_dir_resolved)),
        key=lambda p: p.resolve().relative_to(module_dir_resolved).as_posix(),
    )


def _signed_payload_entries_for_files(files: list[Path], module_dir_resolved: Path) -> list[str]:
    entries: list[str] = []
    for path in files:
        rel = path.resolve().relative_to(module_dir_resolved).as_posix()
        if rel in {"module-package.yaml", "metadata.yaml"}:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError(f"Invalid manifest YAML: {path}")
            data = _canonical_manifest_payload(path)
        else:
            data = path.read_bytes()
        entries.append(f"{rel}:{hashlib.sha256(data).hexdigest()}")
    return entries


def _module_artifact_payload_signed(package_dir: Path) -> bytes:
    """Build payload identical to scripts/sign-modules.py so verification matches after signing.

    Uses git ls-files when the module lives in a git repo (same file set and order as sign script);
    otherwise falls back to rglob + same hashable/sort rules so checksums match for non-git use.
    """
    if not package_dir.exists() or not package_dir.is_dir():
        raise ValueError(f"Module directory not found: {package_dir}")
    module_dir_resolved = package_dir.resolve()
    files = _git_tracked_module_files(package_dir, module_dir_resolved)
    if files is None:
        files = _rglob_signed_module_files(package_dir, module_dir_resolved)
    return "\n".join(_signed_payload_entries_for_files(files, module_dir_resolved)).encode("utf-8")


@beartype
def _is_signature_backend_unavailable(error: ValueError) -> bool:
    """Return True when signature verification backend is unavailable in runtime."""
    message = str(error)
    return (
        "No module named '_cffi_backend'" in message
        or "requires the 'cryptography' package" in message
        or "Signature verification backend unavailable" in message
    )


@lru_cache(maxsize=8)
def _warn_signature_backend_unavailable_once(error_message: str) -> None:
    """Emit signature-backend-unavailable warning at most once per distinct message."""
    get_bridge_logger(__name__).warning(
        "Module signature backend unavailable (%s). Falling back to checksum-only verification.",
        error_message,
    )


@beartype
@require(lambda module_name: cast(str, module_name).strip() != "", "module_name must not be empty")
@require(lambda target_root: isinstance(target_root, Path), "target_root must be a Path")
@ensure(lambda result: isinstance(result, bool), "Must return a bool")
def install_bundled_module(
    module_name: str,
    target_root: Path,
    *,
    trust_non_official: bool = False,
    non_interactive: bool = False,
) -> bool:
    """Install one bundled module into target root; returns False when module is not bundled."""
    sources = _get_bundled_module_sources()
    source_dir = sources.get(module_name)
    if source_dir is None:
        return False
    assert_module_allowed(module_name)
    metadata = get_bundled_module_metadata().get(module_name)
    if metadata is None:
        raise ValueError(f"Bundled module '{module_name}' metadata not found")
    publisher_name = metadata.publisher.name if metadata.publisher else None
    ensure_publisher_trusted(
        publisher_name,
        trust_non_official=trust_non_official,
        non_interactive=non_interactive,
    )
    allow_unsigned = os.environ.get("SPECFACT_ALLOW_UNSIGNED", "").strip().lower() in {"1", "true", "yes"}
    if not verify_module_artifact(
        source_dir,
        metadata,
        allow_unsigned=allow_unsigned,
        require_integrity=True,
    ):
        raise ValueError(f"Bundled module '{module_name}' failed integrity verification")
    target_root.mkdir(parents=True, exist_ok=True)
    _copy_module_dir(source_dir, target_root / module_name)
    return True


@beartype
@ensure(lambda result: isinstance(result, list), "Result must be a list")
def get_outdated_or_missing_bundled_modules(target_root: Path) -> list[str]:
    """Return bundled module names missing or outdated under target root."""
    outdated_or_missing: list[str] = []
    sources = _get_bundled_module_sources()
    for module_name, source_dir in sources.items():
        source_manifest = source_dir / "module-package.yaml"
        target_manifest = target_root / module_name / "module-package.yaml"
        if not target_manifest.exists():
            outdated_or_missing.append(module_name)
            continue
        if source_manifest.read_text(encoding="utf-8") != target_manifest.read_text(encoding="utf-8"):
            outdated_or_missing.append(module_name)
    return sorted(outdated_or_missing, key=str.lower)


@beartype
def _copy_module_dir(source_dir: Path, target_dir: Path) -> bool:
    """Copy/update one module directory; returns True when target changed."""
    source_manifest = source_dir / "module-package.yaml"
    target_manifest = target_dir / "module-package.yaml"

    if not target_dir.exists():
        shutil.copytree(source_dir, target_dir)
        return True

    source_manifest_text = source_manifest.read_text(encoding="utf-8")
    target_manifest_text = target_manifest.read_text(encoding="utf-8") if target_manifest.exists() else ""
    if source_manifest_text == target_manifest_text:
        return False

    staged_path = target_dir.parent / f".{target_dir.name}.tmp-sync"
    if staged_path.exists():
        shutil.rmtree(staged_path)
    shutil.copytree(source_dir, staged_path)
    if target_dir.exists():
        shutil.rmtree(target_dir)
    staged_path.replace(target_dir)
    return True


@beartype
@ensure(lambda result: result >= 0, "Seeded module count must be non-negative")
def sync_bundled_modules_to_user_root(
    target_root: Path | None = None,
    *,
    trust_non_official: bool = False,
    non_interactive: bool = False,
) -> int:
    """Seed/update shipped modules into canonical user root (~/.specfact/modules)."""
    target = target_root or USER_MODULES_ROOT
    target.mkdir(parents=True, exist_ok=True)
    copied = 0

    metadata_by_name = get_bundled_module_metadata()
    allow_unsigned = os.environ.get("SPECFACT_ALLOW_UNSIGNED", "").strip().lower() in {"1", "true", "yes"}
    for module_name, module_dir in _get_bundled_module_sources().items():
        assert_module_allowed(module_name)
        metadata = metadata_by_name.get(module_name)
        if metadata is None:
            raise ValueError(f"Bundled module '{module_name}' metadata not found")
        publisher_name = metadata.publisher.name if metadata.publisher else None
        ensure_publisher_trusted(
            publisher_name,
            trust_non_official=trust_non_official,
            non_interactive=non_interactive,
        )
        if not verify_module_artifact(
            module_dir,
            metadata,
            allow_unsigned=allow_unsigned,
            require_integrity=True,
        ):
            raise ValueError(f"Bundled module '{module_name}' failed integrity verification")
        if _copy_module_dir(module_dir, target / module_name):
            copied += 1
    return copied


@beartype
def _validate_archive_members(members: list[tarfile.TarInfo], extract_root: Path) -> None:
    """Reject tar members that would escape the intended extraction directory."""
    extract_root_resolved = extract_root.resolve()
    for member in members:
        member_path = (extract_root / member.name).resolve()
        if member_path == extract_root_resolved:
            continue
        if extract_root_resolved not in member_path.parents:
            raise ValueError(f"Downloaded module archive contains unsafe archive path: {member.name}")


def _resolve_checksum_verification_payload(
    package_dir: Path,
    meta: ModulePackageMetadata,
    logger: Any,
) -> bytes | None:
    assert meta.integrity is not None
    try:
        signed_payload = _module_artifact_payload_signed(package_dir)
        verify_checksum(signed_payload, meta.integrity.checksum)
        return signed_payload
    except ValueError:
        pass
    try:
        legacy_payload = _module_artifact_payload(package_dir)
        verify_checksum(legacy_payload, meta.integrity.checksum)
        return legacy_payload
    except ValueError as exc:
        legacy_exc = exc
        try:
            stable_payload = _module_artifact_payload_stable(package_dir)
            verify_checksum(stable_payload, meta.integrity.checksum)
            if _integrity_debug_details_enabled():
                logger.debug(
                    "Module %s: checksum matched with generated-file exclusions (cache/transient files ignored)",
                    meta.name,
                )
            return stable_payload
        except ValueError:
            if _integrity_debug_details_enabled():
                logger.warning("Module %s: Integrity check failed: %s", meta.name, legacy_exc)
            else:
                logger.debug("Module %s: Integrity check failed: %s", meta.name, legacy_exc)
            return _install_verified_checksum_fallback(package_dir, meta, logger)


def _install_verified_checksum_fallback(
    package_dir: Path,
    meta: ModulePackageMetadata,
    logger: Any,
) -> bytes | None:
    install_checksum_file = package_dir / INSTALL_VERIFIED_CHECKSUM_FILE
    if not install_checksum_file.is_file():
        if _integrity_debug_details_enabled():
            logger.debug(
                "Module %s: no %s (reinstall to write it)",
                meta.name,
                INSTALL_VERIFIED_CHECKSUM_FILE,
            )
        return None
    try:
        legacy_payload = _module_artifact_payload(package_dir)
        computed = f"sha256:{hashlib.sha256(legacy_payload).hexdigest()}"
        stored = install_checksum_file.read_text(encoding="utf-8").strip()
        if stored and computed == stored:
            if _integrity_debug_details_enabled():
                logger.debug(
                    "Module %s: accepted via install-time verified checksum",
                    meta.name,
                )
            return legacy_payload
        if _integrity_debug_details_enabled():
            logger.debug(
                "Module %s: install-verified checksum mismatch (computed=%s, stored=%s)",
                meta.name,
                computed[:32] + "...",
                stored[:32] + "..." if len(stored) > 32 else stored,
            )
        return None
    except (OSError, ValueError) as fallback_exc:
        if _integrity_debug_details_enabled():
            logger.debug(
                "Module %s: install-verified fallback error: %s",
                meta.name,
                fallback_exc,
            )
        return None


def _verify_signature_if_present(
    meta: ModulePackageMetadata,
    verification_payload: bytes,
    public_key_pem: str | None,
    require_signature: bool,
    logger: Any,
) -> bool:
    if meta.integrity and meta.integrity.signature:
        key_material = _load_public_key_pem(public_key_pem)
        if not key_material:
            if require_signature:
                logger.warning("Module %s: Signature verification requires public key material", meta.name)
                return False
            logger.warning(
                "Module %s: Signature present but no public key configured; checksum-only verification", meta.name
            )
            return True
        try:
            verify_signature(verification_payload, meta.integrity.signature, key_material)
        except ValueError as exc:
            if _is_signature_backend_unavailable(exc):
                if require_signature:
                    logger.warning("Module %s: signature is required but backend is unavailable", meta.name)
                    return False
                _warn_signature_backend_unavailable_once(str(exc))
                return True
            logger.warning("Module %s: Signature check failed: %s", meta.name, exc)
            return False
        return True
    if require_signature:
        logger.warning("Module %s: Signature is required but missing", meta.name)
        return False
    return True


@beartype
@require(lambda package_dir: isinstance(package_dir, Path), "package_dir must be a Path")
@require(lambda meta: isinstance(meta, ModulePackageMetadata), "meta must be a ModulePackageMetadata instance")
@ensure(lambda result: isinstance(result, bool), "Must return a bool")
def verify_module_artifact(
    package_dir: Path,
    meta: ModulePackageMetadata,
    allow_unsigned: bool = False,
    require_integrity: bool = False,
    require_signature: bool = False,
    public_key_pem: str | None = None,
) -> bool:
    """Run integrity verification for a module artifact."""
    if _managed_module_requires_cutoff(meta):
        return _verify_frozen_module_tree(package_dir, meta)
    logger = get_bridge_logger(__name__)
    manifest_path = package_dir / "module-package.yaml"
    if not manifest_path.exists():
        manifest_path = package_dir / "metadata.yaml"
    if not manifest_path.exists():
        logger.warning("Module %s: No manifest file for integrity check (skipped)", meta.name)
        return allow_unsigned and not require_integrity

    if meta.integrity is None:
        if allow_unsigned:
            logger.debug("Module %s: No integrity metadata; allowing (allow-unsigned)", meta.name)
            return True
        if require_integrity:
            logger.warning("Module %s: Missing integrity metadata", meta.name)
            return False
        return True

    if (package_dir / REGISTRY_ID_FILE).exists() and _integrity_debug_details_enabled():
        logger.debug(
            "Excluding installer-written %s from verification payload",
            REGISTRY_ID_FILE,
        )

    assert meta.integrity is not None
    verification_payload = _resolve_checksum_verification_payload(package_dir, meta, logger)
    if verification_payload is None:
        return False
    return _verify_signature_if_present(
        meta, verification_payload, public_key_pem, require_signature and not allow_unsigned, logger
    )


@dataclass(frozen=True, slots=True)
class _FilesystemPayloadSnapshot:
    """Retain the exact authenticated payload inputs for code and metadata binding."""

    payload: bytes
    sources: dict[Path, bytes]
    canonical_manifests: dict[str, bytes]
    file_digests: dict[Path, str]


def _managed_module_requires_cutoff(meta: ModulePackageMetadata) -> bool:
    publisher = meta.publisher.name if meta.publisher is not None else None
    return is_official_module(meta.name, publisher, meta.tier) or is_frozen_bundled_module(meta.name)


def _verify_frozen_module_tree(package_dir: Path, meta: ModulePackageMetadata) -> bool:
    """Match exact published files, with standard caches and install receipts handled separately."""
    return _verified_frozen_tree(package_dir, meta) is not None


@dataclass(frozen=True, slots=True)
class VerifiedModuleFiles:
    """Relative paths and SHA-256 digests captured by module authentication."""

    digests: dict[str, str]
    frozen_tree_digest: str | None = None


@dataclass(frozen=True, slots=True)
class _FrozenTreeFiles:
    digests: dict[str, str]
    caches: list[Path]
    sources: dict[Path, bytes]
    manifests: dict[str, bytes]
    digest: str


def _frozen_tree_files(package_dir: Path) -> _FrozenTreeFiles:
    digests: dict[str, str] = {}
    caches: list[Path] = []
    sources: dict[Path, bytes] = {}
    manifests: dict[str, bytes] = {}
    for path in sorted(package_dir.rglob("*"), key=lambda entry: entry.relative_to(package_dir).as_posix()):
        relative = path.relative_to(package_dir).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if not stat.S_ISREG(mode):
            raise ValueError("Frozen module trees require regular files")
        if relative in _IGNORED_MODULE_FILE_NAMES:
            continue
        if path.parent.name == "__pycache__" and path.suffix == ".pyc":
            caches.append(path)
            continue
        data = path.read_bytes()
        if relative in {"module-package.yaml", "metadata.yaml"}:
            manifests[relative] = data
        elif path.suffix in {".py", ".pyw"}:
            sources[path] = data
        digests[relative] = hashlib.sha256(data).hexdigest()
    payload = "\n".join(f"{relative}:{digest}" for relative, digest in digests.items())
    return _FrozenTreeFiles(digests, caches, sources, manifests, hashlib.sha256(payload.encode()).hexdigest())


def _verified_frozen_tree(package_dir: Path, meta: ModulePackageMetadata) -> _FrozenTreeFiles | None:
    """Return the captured file digests and manifest bytes covered by the approved tree."""
    try:
        if package_dir.is_symlink() or not package_dir.is_dir():
            return None
        tree = _frozen_tree_files(package_dir)
        if not frozen_tree_matches(meta.name, meta.version, tree.digest):
            return None
        return tree if all(_release_cache_matches(path, package_dir, tree.sources) for path in tree.caches) else None
    except (
        OSError,
        ValueError,
        EOFError,
        TypeError,
        SyntaxError,
        py_compile.PyCompileError,
        subprocess.SubprocessError,
    ):
        return None


def _filesystem_payload_snapshot(package_dir: Path, module_dir_resolved: Path) -> _FilesystemPayloadSnapshot:
    """Capture code and manifest bytes in the same canonical payload later authenticated by the core key."""
    entries: list[str] = []
    sources: dict[Path, bytes] = {}
    manifests: dict[str, bytes] = {}
    file_digests: dict[Path, str] = {}
    for path in _rglob_signed_module_files(package_dir, module_dir_resolved):
        relative = path.resolve().relative_to(module_dir_resolved).as_posix()
        if relative in {"module-package.yaml", "metadata.yaml"}:
            data = _canonical_manifest_payload(path)
            manifests[relative] = data
        else:
            data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        entries.append(f"{relative}:{digest}")
        file_digests[path.resolve()] = digest
        if path.suffix.lower() in {".py", ".pyw"}:
            sources[path.resolve()] = data
    return _FilesystemPayloadSnapshot("\n".join(entries).encode("utf-8"), sources, manifests, file_digests)


def _metadata_matches_authenticated_manifest(meta: ModulePackageMetadata, manifests: dict[str, bytes]) -> bool:
    """Bind registration fields to authenticated manifest bytes."""
    from specfact_cli.registry.module_grouping import ModuleManifestError
    from specfact_cli.registry.module_packages import normalize_module_manifest

    manifest = manifests.get("module-package.yaml")
    if manifest is None:
        manifest = manifests.get("metadata.yaml")
    if manifest is None:
        return False
    try:
        raw = yaml.safe_load(manifest.decode("utf-8"))
        if not isinstance(raw, dict) or "name" not in raw or "commands" not in raw:
            return False
        cast(dict[str, Any], raw).pop("integrity", None)
        expected = normalize_module_manifest(cast(dict[str, Any], raw), meta.source)
        excluded = {"integrity", "source", "protocol_operations"}
        return expected.model_dump(exclude=excluded) == meta.model_dump(exclude=excluded)
    except (yaml.YAMLError, ModuleManifestError, KeyError, TypeError, ValueError):
        return False


def _compiled_authenticated_source_body(
    source: Path, data: bytes, *, isolated: bool = False, optimization: int | None = None
) -> bytes:
    """Derive a standard cache from captured authenticated bytes without executing module code."""
    optimize = sys.flags.optimize if optimization is None else optimization
    with tempfile.TemporaryDirectory(prefix="specfact-source-cache-") as temporary:
        input_file = Path(temporary) / "source.py"
        output_file = Path(temporary) / "cache.pyc"
        input_file.write_bytes(data)
        if isolated:
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    "-c",
                    (
                        "import py_compile, sys; py_compile.compile(*sys.argv[1:4], "
                        + "doraise=True, optimize=int(sys.argv[4]))"
                    ),
                    str(input_file),
                    str(output_file),
                    str(source),
                    str(optimize),
                ],
                capture_output=True,
                check=True,
                timeout=10,
            )
        else:
            py_compile.compile(
                str(input_file), cfile=str(output_file), dfile=str(source), doraise=True, optimize=optimize
            )
        return output_file.read_bytes()[16:]


def _relocated_cache_filename(cache: bytes, expected: bytes, source: Path, relative: Path) -> str | None:
    """Read a filename field at the offset established by trusted compiler output."""
    filename = str(source).encode()
    if expected.count(filename) != 1:
        return None
    offset = expected.index(filename) - (2 if filename.isascii() and len(filename) < 256 else 5)
    if offset < 0 or len(cache) <= offset + 5:
        return None
    # CPython marshal uses one length byte for short ASCII strings and four otherwise.
    tag = cache[offset] & 0x7F
    if tag in b"zZ":
        width = 1
    elif tag in b"aAu":
        width = 4
    else:
        return None
    start = offset + 1 + width
    length = int.from_bytes(cache[offset + 1 : start], "little")
    if not 0 < length <= min(4096, len(cache) - start):
        return None
    name = cache[start : start + length].decode()
    if not name.replace("\\", "/").endswith("/" + relative.as_posix()):
        return None
    return name


def _compiler_short_ascii_tags(reference: bytes) -> set[int]:
    """Locate short ASCII type tags in the CPython 3.11 compiler output."""
    position = 0
    offsets: set[int] = set()

    def take(size: int) -> bytes:
        nonlocal position
        if not 0 <= size <= len(reference) - position:
            raise ValueError("Invalid compiler reference length")
        start = position
        position += size
        return reference[start:position]

    def count() -> int:
        return int.from_bytes(take(4), "little", signed=True)

    def visit() -> None:
        offset = position
        tag = chr(take(1)[0] & 0x7F)
        if tag == "c":
            take(20)
            for _ in range(8):
                visit()
            take(4)
            visit()
            visit()
            return
        if tag in ")(<>":
            children = take(1)[0] if tag == ")" else count()
            if not 0 <= children <= len(reference) - position:
                raise ValueError("Invalid compiler reference count")
            for _ in range(children):
                visit()
            return
        if tag in "zZ":
            offsets.add(offset)
            take(take(1)[0])
            return
        if tag in "satAu":
            take(count())
            return
        if tag == "l":
            take(abs(count()) * 2)
            return
        widths = {"i": 4, "r": 4, "g": 8, "y": 16, "N": 0, "F": 0, "T": 0, "S": 0, ".": 0}
        if tag not in widths:
            raise ValueError("Unsupported compiler reference tag")
        take(widths[tag])

    visit()
    if position != len(reference):
        raise ValueError("Trailing compiler reference bytes")
    return offsets


def _authenticated_cache_body_matches(body: bytes, reference: bytes) -> bool:
    if body == reference:
        return True
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 11) or len(body) != len(reference):
        return False

    differences: set[int] = set()
    for offset, (actual, expected) in enumerate(zip(body, reference, strict=True)):
        if actual == expected:
            continue
        # Z/z records share the same string bytes and reference index layout.
        if {actual, expected} != {0xDA, 0xFA}:
            return False
        differences.add(offset)
    try:
        return differences.issubset(_compiler_short_ascii_tags(reference))
    except (ValueError, RecursionError):
        return False


def _cache_header_matches(data: bytes, magic: bytes) -> bool:
    return len(data) > 16 and data[:4] == magic and int.from_bytes(data[4:8], "little") in (0, 1, 3)


def _release_cache_optimization(path: Path, source: Path) -> int | None:
    for level in (0, 1, 2):
        if path == Path(importlib.util.cache_from_source(str(source), optimization=level or "")):
            return level
    return None


_CPYTHON_RELEASE_CACHE_MAGICS = {
    "cpython-311": 3495,
    "cpython-312": 3531,
    "cpython-313": 3571,
    "cpython-314": 3627,
}


def _foreign_release_cache(path: Path, source: Path, data: bytes) -> bool:
    """Recognize standard caches whose bytecode this interpreter cannot load."""
    if sys.implementation.name != "cpython" or sys.pycache_prefix is not None:
        return False
    if path.parent != source.parent / "__pycache__":
        return False
    for tag, number in _CPYTHON_RELEASE_CACHE_MAGICS.items():
        if tag == sys.implementation.cache_tag:
            continue
        if path.name in {f"{source.stem}.{tag}{suffix}.pyc" for suffix in ("", ".opt-1", ".opt-2")}:
            magic = number.to_bytes(2, "little") + b"\r\n"
            return magic != importlib.util.MAGIC_NUMBER and _cache_header_matches(data, magic)
    return False


def _pytest_rewrite_selects_cache(cache_name: str, source_stem: str) -> bool:
    """Check whether an active assertion rewriting hook could load the cache."""
    rewrite_module = sys.modules.get("_pytest.assertion.rewrite")
    rewrite_hook = getattr(rewrite_module, "AssertionRewritingHook", None)
    if not isinstance(rewrite_hook, type):
        return False
    tail = getattr(rewrite_module, "PYC_TAIL", None)
    return any(
        isinstance(finder, rewrite_hook)
        and (type(finder) is not rewrite_hook or not isinstance(tail, str) or cache_name == f"{source_stem}{tail}")
        for finder in sys.meta_path
    )


def _inactive_pytest_release_cache(path: Path, sources: dict[Path, bytes]) -> bool:
    """Recognize a pytest cache that neither the runtime nor an active rewrite hook selects."""
    if sys.implementation.name != "cpython" or sys.pycache_prefix is not None:
        return False
    match = re.fullmatch(r"(.+)\.(cpython-\d+)-pytest-\d+\.\d+\.\d+[a-zA-Z0-9.+-]*\.pyc", path.name)
    if match is None:
        return False
    name, tag = match.groups()
    if path.parent.parent / f"{name}.py" not in sources:
        return False

    if tag == sys.implementation.cache_tag:
        if _pytest_rewrite_selects_cache(path.name, name):
            return False
        magic = importlib.util.MAGIC_NUMBER
    else:
        number = _CPYTHON_RELEASE_CACHE_MAGICS.get(tag)
        if number is None:
            return False
        magic = number.to_bytes(2, "little") + b"\r\n"
    with path.open("rb") as stream:
        return _cache_header_matches(stream.read(17), magic)


def _release_cache_matches(path: Path, root: Path, sources: dict[Path, bytes]) -> bool:
    """Authenticate local bytecode or recognize an inactive cache for authenticated source."""
    try:
        source = Path(importlib.util.source_from_cache(str(path)))
    except ValueError:
        return _inactive_pytest_release_cache(path, sources)
    if source not in sources:
        return False
    optimization = _release_cache_optimization(path, source)
    if optimization is None:
        with path.open("rb") as stream:
            return _foreign_release_cache(path, source, stream.read(17))
    data = path.read_bytes()
    if not _cache_header_matches(data, importlib.util.MAGIC_NUMBER):
        return False
    expected = _compiled_authenticated_source_body(source, sources[source], optimization=optimization)
    body = data[16:]
    if _authenticated_cache_body_matches(body, expected):
        return True
    # pip can compile in a staging directory before moving the installed source.
    name = _relocated_cache_filename(body, expected, source, source.relative_to(root))
    if name is None:
        return False
    # A fresh interpreter avoids cache serialization differences from imported modules.
    return _authenticated_cache_body_matches(
        body, _compiled_authenticated_source_body(Path(name), sources[source], optimization=optimization)
    ) or _authenticated_cache_body_matches(
        body, _compiled_authenticated_source_body(Path(name), sources[source], isolated=True, optimization=optimization)
    )


def _authenticated_source_cache_body(path: Path, authenticated_sources: dict[Path, bytes]) -> bytes | None:
    """Reproduce one canonical cache from authenticated bytes before the final inventory traversal."""
    try:
        source = Path(importlib.util.source_from_cache(str(path))).resolve()
    except ValueError:
        return None
    return (
        _compiled_authenticated_source_body(source, authenticated_sources[source])
        if source in authenticated_sources
        and Path(importlib.util.cache_from_source(str(source))).resolve() == path.resolve()
        else None
    )


def _authenticated_source_cache_bodies(package_dir: Path, snapshot: _FilesystemPayloadSnapshot) -> dict[Path, bytes]:
    """Finish all standard compiler work before making a final live-file authority decision."""
    bodies: dict[Path, bytes] = {}
    for path in package_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() == ".pyc":
            body = _authenticated_source_cache_body(path, snapshot.sources)
            if body is not None:
                bodies[path.resolve()] = body
    return bodies


def _source_cache_matches_authenticated_body(path: Path, bodies: dict[Path, bytes]) -> bool:
    """Compare live candidate bytes without compilation, execution or deserialization."""
    expected = bodies.get(path.resolve())
    if expected is None:
        return False
    data = path.read_bytes()
    return (
        len(data) >= 16
        and data[:4] == importlib.util.MAGIC_NUMBER
        and int.from_bytes(data[4:8], "little") in (0, 1, 3)
        and data[16:] == expected
    )


def _filesystem_file_is_executable(path: Path) -> bool:
    """Recognize code suffixes, executable modes and standard headers without running artifacts."""
    suffixes = {".py", ".pyw", ".pyc", ".pyo", ".so", ".pyd", ".dll", ".dylib", ".bundle"}
    if path.suffix.lower() in suffixes or path.stat().st_mode & 0o111:
        return True
    with path.open("rb") as stream:
        header = stream.read(4)
    return header.startswith((b"#!", b"MZ")) or header in {
        b"\x7fELF",
        b"\xfe\xed\xfa\xce",
        b"\xce\xfa\xed\xfe",
        b"\xfe\xed\xfa\xcf",
        b"\xcf\xfa\xed\xfe",
        b"\xca\xfe\xba\xbe",
        b"\xbe\xba\xfe\xca",
        b"\xca\xfe\xba\xbf",
        b"\xbf\xba\xfe\xca",
        importlib.util.MAGIC_NUMBER,
    }


def _filesystem_executable_payload_is_covered(
    package_dir: Path, module_dir_resolved: Path, snapshot: _FilesystemPayloadSnapshot
) -> bool:
    """Check authenticated membership/content and unsigned executables after cache reproduction."""
    cache_bodies = _authenticated_source_cache_bodies(package_dir, snapshot)
    covered: set[Path] = set()
    for path in package_dir.rglob("*"):
        if path.is_symlink():
            return False
        if not path.is_file():
            continue
        if _signed_payload_is_hashable(path, module_dir_resolved):
            relative = path.resolve().relative_to(module_dir_resolved).as_posix()
            data = _canonical_manifest_payload(path) if relative in snapshot.canonical_manifests else path.read_bytes()
            if snapshot.file_digests.get(path.resolve()) != hashlib.sha256(data).hexdigest():
                return False
            covered.add(path.resolve())
            continue
        if _filesystem_file_is_executable(path) and (
            path.suffix.lower() != ".pyc" or not _source_cache_matches_authenticated_body(path, cache_bodies)
        ):
            return False
    return covered == set(snapshot.file_digests)


def _verified_frozen_registration_files(package_dir: Path, meta: ModulePackageMetadata) -> VerifiedModuleFiles | None:
    try:
        resolved = package_dir.resolve(strict=True)
        tree = _verified_frozen_tree(package_dir, meta)
        if (
            tree is not None
            and _metadata_matches_authenticated_manifest(meta, tree.manifests)
            and not package_dir.is_symlink()
            and package_dir.resolve(strict=True) == resolved
        ):
            return VerifiedModuleFiles(tree.digests, tree.digest)
    except (OSError, RuntimeError):
        return None
    return None


def _verified_signed_registration_files(
    package_dir: Path, meta: ModulePackageMetadata, public_key_pem: str
) -> VerifiedModuleFiles | None:
    if meta.integrity is None or not meta.integrity.signature or not public_key_pem.strip():
        return None
    try:
        if package_dir.is_symlink() or any(path.is_symlink() for path in package_dir.rglob("*")):
            return None
        resolved = package_dir.resolve()
        snapshot = _filesystem_payload_snapshot(package_dir, resolved)
        verify_checksum(snapshot.payload, meta.integrity.checksum)
        verify_signature(snapshot.payload, meta.integrity.signature, public_key_pem)
        if not _metadata_matches_authenticated_manifest(meta, snapshot.canonical_manifests):
            return None
        if not _filesystem_executable_payload_is_covered(package_dir, resolved, snapshot) or package_dir.is_symlink():
            return None
        return VerifiedModuleFiles(
            {path.relative_to(resolved).as_posix(): digest for path, digest in snapshot.file_digests.items()}
        )
    except (OSError, ValueError, EOFError, TypeError, SyntaxError, py_compile.PyCompileError):
        return None


@require(lambda package_dir: isinstance(package_dir, Path), "Package directory must be a path")
@ensure(lambda result: result is None or isinstance(result, VerifiedModuleFiles), "Return only authenticated digests")
def verified_module_files(
    package_dir: Path, meta: ModulePackageMetadata, public_key_pem: str
) -> VerifiedModuleFiles | None:
    """Authenticate a filesystem module and return its exact covered file digests."""
    if _managed_module_requires_cutoff(meta):
        return _verified_frozen_registration_files(package_dir, meta)
    return _verified_signed_registration_files(package_dir, meta, public_key_pem)


@beartype
@require(lambda package_dir: isinstance(package_dir, Path), "package_dir must be a Path")
@require(lambda meta: isinstance(meta, ModulePackageMetadata), "meta must be a ModulePackageMetadata instance")
@ensure(lambda result: isinstance(result, bool), "Must return a bool")
def verify_module_artifact_from_filesystem(package_dir: Path, meta: ModulePackageMetadata, public_key_pem: str) -> bool:
    """Verify every filesystem payload file with no unsigned, key-override or receipt fallback."""
    return verified_module_files(package_dir, meta, public_key_pem) is not None


def _clear_reinstall_download_cache(module_id: str, logger: Any) -> None:
    from specfact_cli.registry.marketplace_client import get_modules_branch

    get_modules_branch.cache_clear()
    for stale in MODULE_DOWNLOAD_CACHE_ROOT.glob(f"{module_id.replace('/', '--')}--*.tar.gz"):
        try:
            stale.unlink()
            logger.debug("Cleared cached archive %s for reinstall", stale.name)
        except OSError:
            pass


def _extract_marketplace_archive(archive_path: Path, extract_root: Path) -> None:
    with tarfile.open(archive_path, "r:gz") as archive:
        members = archive.getmembers()
        _validate_archive_members(members, extract_root)
        try:
            archive.extractall(path=extract_root, members=members, filter="data")
        except TypeError:
            archive.extractall(path=extract_root, members=members)  # nosec B202 - members were validated above.


def _load_first_extracted_module_manifest(extract_root: Path) -> tuple[Path, dict[str, Any]]:
    candidate_dirs = [p for p in extract_root.rglob("module-package.yaml") if p.is_file()]
    if not candidate_dirs:
        raise ValueError("Downloaded module archive does not contain module-package.yaml")
    extracted_manifest = candidate_dirs[0]
    metadata = yaml.safe_load(extracted_manifest.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        raise ValueError("Invalid module manifest format")
    return extracted_manifest.parent, metadata


def _validate_install_manifest_constraints(
    metadata: dict[str, Any],
    module_name: str,
    trust_non_official: bool,
    non_interactive: bool,
) -> str:
    manifest_module_name = str(metadata.get("name", module_name)).strip() or module_name
    assert_module_allowed(manifest_module_name)
    compatibility = str(metadata.get("core_compatibility", "")).strip()
    if compatibility and Version(cli_version) not in SpecifierSet(compatibility):
        raise ValueError(
            f"Module '{manifest_module_name}' requires SpecFact CLI {compatibility}, "
            f"but the installed version is {cli_version}. "
            f"Run: specfact upgrade  (or: pip install --upgrade specfact-cli)"
        )
    publisher_name: str | None = None
    publisher_raw = metadata.get("publisher")
    if isinstance(publisher_raw, dict):
        publisher_name = str(cast(dict[str, Any], publisher_raw).get("name", "")).strip() or None
    ensure_publisher_trusted(
        publisher_name,
        trust_non_official=trust_non_official,
        non_interactive=non_interactive,
    )
    return manifest_module_name


def _metadata_obj_from_install_dict(metadata: dict[str, Any], manifest_module_name: str) -> ModulePackageMetadata:
    try:
        return ModulePackageMetadata(**metadata)
    except Exception:
        return ModulePackageMetadata(
            name=manifest_module_name,
            version=str(metadata.get("version", "0.1.0")),
            commands=[str(command) for command in metadata.get("commands", []) if str(command).strip()],
        )


def _verify_installed_official_dependency(module_id: str, manifest: Path) -> None:
    installed = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    if not isinstance(installed, dict):
        raise ValueError(f"Invalid installed dependency manifest: {module_id}")
    meta = _metadata_obj_from_install_dict(installed, module_id)
    if meta.name != module_id or not _verify_frozen_module_tree(manifest.parent, meta):
        raise ValueError(f"Dependency '{module_id}' is outside the approved release cutoff")


def _install_bundle_dependencies_for_module(module_id: str, ctx: _BundleDepsInstallContext) -> None:
    for dependency in _extract_bundle_dependency_specs(ctx.metadata):
        dependency_module_id = dependency.module_id
        if dependency_module_id == module_id:
            continue
        dependency_name = dependency_module_id.split("/", 1)[1]
        dependency_manifest = ctx.target_root / dependency_name / "module-package.yaml"
        dependency_id_file = dependency_manifest.parent / REGISTRY_ID_FILE
        if (
            dependency_manifest.exists()
            and dependency_id_file.exists()
            and dependency_id_file.read_text(encoding="utf-8").strip() == dependency_module_id
        ):
            dependency_version = _installed_dependency_version(dependency_manifest)
            if dependency_module_id.startswith("nold-ai/"):
                _verify_installed_official_dependency(dependency_module_id, dependency_manifest)
            _raise_if_dependency_version_mismatch(
                dependency_module_id,
                dependency_version,
                dependency.version_specifier,
            )
            ctx.logger.info("Dependency %s already satisfied (version %s)", dependency_module_id, dependency_version)
            continue
        try:
            install_module(
                dependency_module_id,
                InstallModuleOptions(
                    install_root=ctx.target_root,
                    trust_non_official=ctx.trust_non_official,
                    non_interactive=ctx.non_interactive,
                    skip_deps=False,
                    force=ctx.force,
                ),
            )
        except Exception as dep_exc:
            raise ValueError(f"Dependency install failed for {dependency_module_id}: {dep_exc}") from dep_exc
        _verify_installed_dependency_identity(dependency_module_id, dependency_id_file)
        dependency_version = _installed_dependency_version(dependency_manifest)
        _raise_if_dependency_version_mismatch(
            dependency_module_id,
            dependency_version,
            dependency.version_specifier,
        )
    _install_pip_dependencies_for_module(ctx)


def _install_pip_dependencies_for_module(ctx: _BundleDepsInstallContext) -> None:
    try:
        all_metas = [
            entry.metadata
            for entry in discover_all_modules()
            if not _managed_module_requires_cutoff(entry.metadata)
            or _verify_frozen_module_tree(entry.package_dir, entry.metadata)
        ]
        all_metas.append(ctx.metadata_obj)
        resolved = resolve_dependencies(all_metas, allow_unvalidated=True)
    except DependencyConflictError as dep_err:
        if not ctx.force:
            raise ValueError(
                f"Dependency conflict: {dep_err}. Use --force to bypass or --skip-deps to skip resolution."
            ) from dep_err
        ctx.logger.warning("Dependency conflict bypassed by --force: %s", dep_err)
        return
    if not resolved:
        return
    try:
        install_resolved_pip_requirements(resolved)
    except PipDependencyInstallError as pip_err:
        raise ValueError(f"Failed to install resolved pip dependencies: {pip_err}") from pip_err


def _verify_existing_official_install(manifest_path: Path, module_id: str, expected_version: str | None) -> None:
    installed = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(installed, dict):
        raise ValueError("Installed module has an invalid manifest")
    meta = _metadata_obj_from_install_dict(installed, module_id)
    if (
        meta.name != module_id
        or (expected_version is not None and meta.version != expected_version)
        or not _verify_frozen_module_tree(manifest_path.parent, meta)
    ):
        raise ValueError(f"Installed module '{module_id}' is outside the approved release cutoff; reinstall it")


def _verify_extracted_install_cutoff(
    module_dir: Path, metadata: ModulePackageMetadata, module_id: str, approved_version: str | None
) -> None:
    if approved_version is not None and (metadata.name != module_id or metadata.version != approved_version):
        raise ValueError("Module archive identity does not match the approved release cutoff")
    if (_managed_module_requires_cutoff(metadata) or approved_version is not None) and not _verify_frozen_module_tree(
        module_dir, metadata
    ):
        raise ValueError("Module files do not match the approved release cutoff")


def _atomic_place_verified_module(
    extracted_module_dir: Path,
    metadata_obj: ModulePackageMetadata,
    module_id: str,
    final_path: Path,
) -> None:
    allow_unsigned = os.environ.get("SPECFACT_ALLOW_UNSIGNED", "").strip().lower() in {"1", "true", "yes"}
    if not verify_module_artifact(
        extracted_module_dir,
        metadata_obj,
        allow_unsigned=allow_unsigned,
    ):
        raise ValueError("Downloaded module failed integrity verification")

    install_verified_checksum = f"sha256:{hashlib.sha256(_module_artifact_payload(extracted_module_dir)).hexdigest()}"

    staged_path = final_path.with_name(f".{final_path.name}.tmp-install")
    if staged_path.exists():
        shutil.rmtree(staged_path)
    shutil.copytree(extracted_module_dir, staged_path)

    try:
        if final_path.exists():
            shutil.rmtree(final_path)
        staged_path.replace(final_path)
        (final_path / REGISTRY_ID_FILE).write_text(module_id, encoding="utf-8")
        (final_path / INSTALL_VERIFIED_CHECKSUM_FILE).write_text(install_verified_checksum, encoding="utf-8")
    except Exception:
        if staged_path.exists():
            shutil.rmtree(staged_path)
        raise


@beartype
@require(
    lambda module_id: "/" in cast(str, module_id) and len(cast(str, module_id).split("/")) == 2,
    "module_id must be namespace/name",
)
@ensure(lambda result: cast(Path, result).exists(), "Installed module path must exist")
def install_module(
    module_id: str,
    options: InstallModuleOptions | None = None,
) -> Path:
    """Install a marketplace module from tarball into canonical user modules root."""
    o = options or InstallModuleOptions()
    logger = get_bridge_logger(__name__)
    target_root = o.install_root or USER_MODULES_ROOT
    target_root.mkdir(parents=True, exist_ok=True)

    _validate_marketplace_namespace_format(module_id)
    _namespace, module_name = module_id.split("/", 1)
    final_path = target_root / module_name
    manifest_path = final_path / "module-package.yaml"

    _check_namespace_collision(module_id, final_path, o.reinstall)
    official = module_id.startswith("nold-ai/")
    approved = frozen_archive(module_id, o.version) if official else None
    if manifest_path.exists() and not o.reinstall:
        if approved is not None:
            _verify_existing_official_install(manifest_path, module_id, approved[0] if o.version is not None else None)
        logger.debug("Module already installed (%s)", module_name)
        return final_path

    if o.reinstall:
        _clear_reinstall_download_cache(module_id, logger)

    archive_path = _download_archive_with_cache(module_id, version=approved[0] if approved else o.version)

    with tempfile.TemporaryDirectory(prefix="specfact-module-install-") as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        extract_root = tmp_dir_path / "extract"
        extract_root.mkdir(parents=True, exist_ok=True)

        if approved is not None:
            frozen_path = tmp_dir_path / "verified-module.tar.gz"
            shutil.copyfile(archive_path, frozen_path)
            with frozen_path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != approved[1]["archive"]:
                raise ValueError(f"Module '{module_id}' archive does not match the approved release cutoff")
            archive_path = frozen_path
        _extract_marketplace_archive(archive_path, extract_root)

        extracted_module_dir, metadata = _load_first_extracted_module_manifest(extract_root)
        manifest_module_name = _validate_install_manifest_constraints(
            metadata, module_name, o.trust_non_official, o.non_interactive
        )
        metadata_obj = _metadata_obj_from_install_dict(metadata, manifest_module_name)

        _verify_extracted_install_cutoff(
            extracted_module_dir, metadata_obj, module_id, approved[0] if approved is not None else None
        )

        if not o.skip_deps:
            _install_bundle_dependencies_for_module(
                module_id,
                _BundleDepsInstallContext(
                    metadata=metadata,
                    metadata_obj=metadata_obj,
                    target_root=target_root,
                    trust_non_official=o.trust_non_official,
                    non_interactive=o.non_interactive,
                    force=o.force,
                    logger=logger,
                ),
            )

        _atomic_place_verified_module(extracted_module_dir, metadata_obj, module_id, final_path)

    logger.debug("Installed marketplace module '%s' to '%s'", module_id, final_path)
    return final_path


@beartype
@require(lambda module_name: cast(str, module_name).strip() != "", "module_name must be non-empty")
def uninstall_module(
    module_name: str,
    *,
    install_root: Path | None = None,
    source_map: dict[str, str] | None = None,
    confirm_user_scope: bool = False,
) -> None:
    """Uninstall a marketplace module from discovered install roots.

    Deleting under :data:`USER_MODULES_ROOT` (``~/.specfact/modules``) is guarded: callers must pass
    ``confirm_user_scope=True`` (the ``specfact module uninstall`` CLI does this) or set environment
    variable ``SPECFACT_CONFIRM_USER_SCOPE_UNINSTALL=1`` for explicit scripted removal. This prevents
    accidental user-scope data loss from non-interactive or mistaken programmatic calls (for example
    hooks or agents). Tests should pass ``install_root`` pointing at a temporary directory, or set the
    env var for intentional user-root coverage.
    """
    logger = get_bridge_logger(__name__)

    if source_map is None:
        from specfact_cli.registry.module_discovery import discover_all_modules

        source_map = {entry.metadata.name: entry.source for entry in discover_all_modules()}

    source = source_map.get(module_name)
    if source == "builtin":
        raise ValueError("Cannot uninstall built-in module")
    if source not in {"marketplace", "user"}:
        raise ValueError(f"Cannot uninstall module from source '{source or 'unknown'}'")

    if install_root is not None:
        candidate_roots = [install_root]
    elif source == "marketplace":
        candidate_roots = [MARKETPLACE_MODULES_ROOT, USER_MODULES_ROOT]
    else:
        candidate_roots = [USER_MODULES_ROOT, MARKETPLACE_MODULES_ROOT]

    env_confirms_user = os.environ.get("SPECFACT_CONFIRM_USER_SCOPE_UNINSTALL", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    for root in candidate_roots:
        module_path = root / module_name
        if not module_path.exists():
            continue
        if _path_is_under_user_modules_install_tree(module_path) and not (confirm_user_scope or env_confirms_user):
            raise ValueError(
                "Refusing to remove a module under the canonical user install tree "
                f"({USER_MODULES_ROOT}) at {module_path!s} without explicit confirmation. "
                "User-scope modules must not be deleted by accident from library or hook code. "
                "Use the `specfact module uninstall` command, pass confirm_user_scope=True from a "
                "trusted caller, or set SPECFACT_CONFIRM_USER_SCOPE_UNINSTALL=1 for scripted uninstalls."
            )
        shutil.rmtree(module_path)
        logger.debug("Uninstalled module '%s' from '%s'", module_name, root)
        return

    roots_str = ", ".join(str(root) for root in candidate_roots)
    raise ValueError(f"Module '{module_name}' is not installed under expected roots: {roots_str}")
