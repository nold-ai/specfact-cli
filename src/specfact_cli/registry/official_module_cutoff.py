"""Release inventory for official modules during the signing incident."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, NotRequired, TypedDict, cast

from beartype import beartype
from icontract import ensure


_MODULES_RAW = "https://raw.githubusercontent.com/nold-ai/specfact-cli-modules"


class FrozenArchive(TypedDict):
    archive: str
    tree: str
    candidate_ref: NotRequired[str]


class _Inventory(TypedDict):
    modules_cutoff: str
    latest: dict[str, str]
    archives: dict[str, dict[str, FrozenArchive]]
    bundled: dict[str, dict[str, str]]


@lru_cache(maxsize=1)
def _inventory() -> _Inventory:
    return cast(
        _Inventory,
        json.loads(Path(__file__).with_name("official-module-cutoff.json").read_text(encoding="utf-8")),
    )


@ensure(lambda result, version: not version or result[0] == version, "An explicit version must be preserved")
def frozen_archive(module_id: str, version: str | None) -> tuple[str, FrozenArchive]:
    """Resolve one allowed archive by ID and version."""
    inventory = _inventory()
    selected = version or inventory["latest"].get(module_id)
    releases = inventory["archives"].get(module_id, {})
    if selected is None or selected not in releases:
        raise ValueError(f"Module '{module_id}' is outside the approved release cutoff")
    return selected, releases[selected]


@ensure(lambda result: cast(str, result).endswith(".tar.gz"), "The release URL must name a module archive")
def frozen_archive_url(module_id: str, version: str) -> str:
    selected, release = frozen_archive(module_id, version)
    name = module_id.split("/", 1)[1]
    if candidate_ref := release.get("candidate_ref"):
        if re.fullmatch(r"[0-9a-f]{40}", candidate_ref) is None:
            raise ValueError("An official candidate must pin a full Modules commit")
        return f"{_MODULES_RAW}/{candidate_ref}/registry/candidates/v2-cutover/{name}-{selected}.tar.gz"
    cutoff = _inventory()["modules_cutoff"]
    return f"{_MODULES_RAW}/{cutoff}/registry/modules/{name}-{selected}.tar.gz"


@ensure(lambda result: cast(str, result).endswith("/registry/index.json"), "The release URL must name a registry index")
def frozen_index_url() -> str:
    cutoff = _inventory()["modules_cutoff"]
    return f"{_MODULES_RAW}/{cutoff}/registry/index.json"


@beartype
@ensure(lambda result: result is None, "Catalog projection mutates only the supplied index")
def project_v2_official_catalog(index: dict[str, Any]) -> None:
    """Overlay reviewed releases on the historical official catalog."""
    entries = index.get("modules")
    if not isinstance(entries, list):
        return
    inventory = _inventory()
    for raw_entry in entries:
        if not isinstance(raw_entry, dict):
            continue
        entry = cast(dict[str, object], raw_entry)
        module_id = entry.get("id")
        if not isinstance(module_id, str):
            continue
        version = inventory["latest"].get(module_id)
        release = inventory["archives"].get(module_id, {}).get(version or "")
        if version and release and release.get("candidate_ref"):
            entry.update(
                latest_version=version,
                download_url=frozen_archive_url(module_id, version),
                checksum_sha256=release["archive"],
            )


@ensure(
    lambda result, module_id: result or not cast(str, module_id).strip().lower().startswith("nold-ai/"),
    "The official namespace must be recognized",
)
def is_official_module(module_id: str, publisher: str | None = None, tier: str | None = None) -> bool:
    name = module_id.strip().lower()
    return name.startswith("nold-ai/") or (publisher or "").strip().lower() == "nold-ai" or tier == "official"


@ensure(lambda result: isinstance(result, bool), "The tree check must return a boolean")
def frozen_tree_matches(module_id: str, version: str, digest: str) -> bool:
    inventory = _inventory()
    archive = inventory["archives"].get(module_id, {}).get(version)
    return (archive is not None and digest == archive["tree"]) or (
        digest == inventory["bundled"].get(module_id, {}).get(version)
    )


@ensure(lambda result: isinstance(result, bool), "The bundled-module check must return a boolean")
def is_frozen_bundled_module(module_id: str) -> bool:
    return module_id in _inventory()["bundled"]
