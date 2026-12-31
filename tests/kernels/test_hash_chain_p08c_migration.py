"""P0-8c — legacy hash-chain envelope migration (store-agnostic).

The handwritten marketplace store that used to host this test was deleted
2026-12-19 (skill share package is the sole authority; see
tests/gateway/test_skill_share.py for the undeclared-algorithm
fail-closed property on share packages). The migration script itself is
generic JSON: it stamps ``hash_alg`` on legacy chain envelopes without
touching a single existing hash or record. That property is pinned here
on a synthetic legacy envelope.
"""
from __future__ import annotations

import importlib.util
import json
import os
import tempfile

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MIGRATION_PATH = os.path.join(_REPO_ROOT, "scripts", "migrate_p08_hash_alg.py")


def _load_migration():
    spec = importlib.util.spec_from_file_location("p08c_migration", _MIGRATION_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _legacy_file() -> str:
    d = tempfile.mkdtemp()
    p = os.path.join(d, "chain.json")
    with open(p, "w", encoding="utf-8") as handle:
        json.dump(
            {
                "version": 1,
                "hash_chain": ["abc123"],
                "records": {"p1": {"name": "n1"}},
            },
            handle,
            indent=2,
        )
    return p


def test_migration_stamps_declaration_and_preserves_evidence() -> None:
    mig = _load_migration()
    p = _legacy_file()
    before = json.load(open(p, encoding="utf-8"))
    assert "STAMPED" in mig.migrate_file(p, apply=True)
    after = json.load(open(p, encoding="utf-8"))
    assert after["hash_alg"] == "sha256"
    assert after["hash_chain"] == before["hash_chain"]
    assert after["records"] == before["records"]
    assert os.path.exists(p + ".bak")


def test_migration_dry_run_does_not_write() -> None:
    mig = _load_migration()
    p = _legacy_file()
    assert "WOULD-STAMP" in mig.migrate_file(p, apply=False)
    assert "hash_alg" not in json.load(open(p, encoding="utf-8"))


def test_migration_is_idempotent() -> None:
    mig = _load_migration()
    p = _legacy_file()
    mig.migrate_file(p, apply=True)
    assert "ALREADY-DECLARED" in mig.migrate_file(p, apply=True)
