"""Exercise the v2 admissions through the public marketplace interfaces."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

import pytest

from specfact_cli.registry.marketplace_client import fetch_registry_index
from specfact_cli.registry.official_module_cutoff import frozen_archive, frozen_archive_url, frozen_index_url


_ADMITTED = (
    ("specfact-project", "0.41.27", "0.41.34"),
    ("specfact-code-review", "0.49.76", "0.51.4"),
    ("specfact-codebase", "0.41.16", "0.42.4"),
)
_HISTORICAL = "4aab95e2c6b0c7f5ede00b0643a532433fd4d4fc"


@pytest.mark.parametrize(("name", "previous", "candidate"), _ADMITTED)
def test_official_install_and_rollback_resolve_immutable_artifacts(name: str, previous: str, candidate: str) -> None:
    module_id = f"nold-ai/{name}"
    version, admission = frozen_archive(module_id, None)
    assert version == candidate
    assert len(admission["archive"]) == len(admission["tree"]) == 64
    absolute = urlparse(frozen_archive_url(module_id, candidate))
    assert absolute.netloc == "raw.githubusercontent.com"
    _, owner, repo, revision, *path = absolute.path.split("/")
    assert (owner, repo) == ("nold-ai", "specfact-cli-modules")
    assert len(revision) == 40 and revision != _HISTORICAL
    assert path == ["registry", "candidates", "v2-cutover", f"{name}-{candidate}.tar.gz"]
    assert frozen_archive(module_id, previous)[0] == previous
    assert frozen_archive_url(module_id, previous).endswith(f"/{_HISTORICAL}/registry/modules/{name}-{previous}.tar.gz")
    with pytest.raises(ValueError, match="outside the approved release cutoff"):
        frozen_archive(module_id, "9999.0.0")


def test_official_catalog_shows_only_reviewed_upgrades(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    old_index = {
        "modules": [
            {"id": f"nold-ai/{name}", "latest_version": previous, "description": name}
            for name, previous, _candidate in _ADMITTED
        ]
        + [{"id": "nold-ai/specfact-govern", "latest_version": "0.40.27"}]
    }
    contents = json.dumps(old_index).encode()
    monkeypatch.setattr("specfact_cli.registry.marketplace_client._load_registry_index_bytes", lambda *_: contents)
    official = fetch_registry_index(index_url=frozen_index_url())
    assert official is not None
    for entry, (name, _previous, candidate) in zip(official["modules"], _ADMITTED, strict=False):
        module_id = f"nold-ai/{name}"
        assert entry["latest_version"] == candidate
        assert entry["download_url"] == frozen_archive_url(module_id, candidate)
        assert entry["checksum_sha256"] == frozen_archive(module_id, candidate)[1]["archive"]
        assert entry["description"] == name
    assert official["modules"][-1] == old_index["modules"][-1]
    mirror = fetch_registry_index(index_url=str(tmp_path / "index.json"))
    assert mirror is not None and mirror["modules"] == old_index["modules"]
