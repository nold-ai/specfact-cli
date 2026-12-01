"""Exercise the v2 admissions through the public marketplace interfaces."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

import pytest

from specfact_cli.registry.crypto_validator import verify_signature
from specfact_cli.registry.marketplace_client import fetch_registry_index
from specfact_cli.registry.official_module_cutoff import (
    frozen_archive,
    frozen_archive_url,
    frozen_index_url,
    frozen_tree_matches,
)


_ADMITTED = (
    ("specfact-project", "0.41.27", "0.41.34"),
    ("specfact-code-review", "0.49.76", "0.51.5"),
    ("specfact-codebase", "0.41.16", "0.42.4"),
)
_HISTORICAL = "4aab95e2c6b0c7f5ede00b0643a532433fd4d4fc"
_INITIAL_CANDIDATE_REF = "e9edacde86f02a99e69a8a89ab7de835bd12f2e7"
_UNCHANGED_ADMISSIONS = {
    "specfact-project": {
        "archive": "4f704bff1647f3322fa5a712132b092d58e84b4548ecc97648e21e1934cf225f",
        "candidate_ref": _INITIAL_CANDIDATE_REF,
        "tree": "8a31ae10aca054970dbde1910847848324a51ecc483e8bf7e5d7852d707c787b",
    },
    "specfact-codebase": {
        "archive": "426d09d2452c37e3af7b1e8ea5d58e4879e5a5144175aacdf55e085c2ee438ce",
        "candidate_ref": _INITIAL_CANDIDATE_REF,
        "tree": "a050c28e7429e4907a253fa08f4d62c2f6dc722886a23a41e89ac11c485a1631",
    },
}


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
    assert revision == admission.get("candidate_ref")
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
        _, admission = frozen_archive(module_id, candidate)
        assert entry["checksum_sha256"] == admission["archive"]
        if name in _UNCHANGED_ADMISSIONS:
            assert admission == _UNCHANGED_ADMISSIONS[name]
        assert entry["description"] == name
    assert official["modules"][-1] == old_index["modules"][-1]
    mirror = fetch_registry_index(index_url=str(tmp_path / "index.json"))
    assert mirror is not None and mirror["modules"] == old_index["modules"]


def test_code_review_successor_preserves_exact_rollback_and_rejects_unapproved_content() -> None:
    module_id = "nold-ai/specfact-code-review"
    version, admission = frozen_archive(module_id, None)
    assert version == "0.51.5"
    assert frozen_tree_matches(module_id, version, admission["tree"])
    assert not frozen_tree_matches(module_id, version, "0" * 64)
    assert not frozen_tree_matches(module_id, "9999.0.0", admission["tree"])
    with pytest.raises(ValueError, match="outside the approved release cutoff"):
        frozen_archive(module_id, "9999.0.0")

    assert frozen_archive(module_id, "0.51.4") == (
        "0.51.4",
        {
            "archive": "8f77ee457ca720baba00c53fd1955cc616e14d6db244535a4968f287be033333",
            "candidate_ref": _INITIAL_CANDIDATE_REF,
            "tree": "af6bb633f830db5350fc7af96c28e2890e5a4d4e66c12fb6ad069098f8905aac",
        },
    )
    historic_tree = "7f194dc7b8c933719bddffc5b0c824e7a22594c0aef7473cf52af988755c7be3"
    assert frozen_archive(module_id, "0.49.76") == (
        "0.49.76",
        {"archive": "f9d80b6f166c5686fbe92c3fadfd34a546078ae31519b50a210778e7e598c97e", "tree": historic_tree},
    )
    assert frozen_tree_matches(module_id, "0.49.76", historic_tree)

    revoked_key = Path(__file__).resolve().parents[3] / "resources/keys/module-signing-public.pem"
    with pytest.raises(ValueError, match="signing key is revoked"):
        verify_signature(admission["archive"].encode(), "YQ==", revoked_key.read_text(encoding="utf-8"))
