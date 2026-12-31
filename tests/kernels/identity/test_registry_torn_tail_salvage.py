"""R1 P1-1 regression: a torn registry tail must not refuse the whole table.

Before the fix, one torn tail row made ``json.load`` fail for the whole
document and EVERY human row was refused. The fix salvages syntactically
complete rows at load time; each salvaged row still faces the per-row
integrity check, so a tampered complete row stays refused (fail-closed)
and the torn remainder is quarantined, never guessed.
"""
import json
import os

import pytest

from src.kernels.identity._persistence import JsonFileStore

KEY_ENV = "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY"


@pytest.fixture()
def store_path(tmp_path, monkeypatch):
    monkeypatch.setenv(KEY_ENV, "verify-" "key-1234567890")
    return str(tmp_path / "human_identities.json")


def _seed(path):
    store = JsonFileStore(path)
    for name in ("alice", "bob", "carol"):
        assert store.upsert(
            {"principal": name, "permissions": ["approve"], "scope": "L1"}
        )
    assert store.upsert_account(
        {"principal": "alice", "parent_id": "", "root_id": "alice"}
    )
    assert store.upsert_account(
        {"principal": "bob", "parent_id": "alice", "root_id": "alice"}
    )


def test_torn_tail_salvages_complete_rows_and_still_refuses_tampered(store_path):
    _seed(store_path)
    raw = open(store_path, encoding="utf-8").read()
    # Tamper one complete row (bob's human row): scope L1 -> L9, tag stale.
    bob_at = raw.index('"principal": "bob"')
    scope_at = raw.index('"scope": "L1"', bob_at)
    tampered = raw[:scope_at] + '"scope": "L9"' + raw[scope_at + len('"scope": "L1"'):]
    # Tear the tail inside bob's account entry (last row of the document).
    acct_bob_at = tampered.rindex('"principal": "bob"')
    with open(store_path, "w", encoding="utf-8") as handle:
        handle.write(tampered[: acct_bob_at + 30])
    with pytest.raises(ValueError):
        json.load(open(store_path, encoding="utf-8"))

    store = JsonFileStore(store_path)
    admitted = sorted(r["principal"] for r in store.load_all())
    assert admitted == ["alice", "carol"]  # bob tampered -> refused
    assert store.last_load_report["rejected"] == ["bob"]
    salvage = store.last_salvage_report
    assert salvage is not None
    assert salvage["salvaged_humans"] == 3
    assert salvage["salvaged_accounts"] == 1
    assert salvage["torn_tail_bytes"] > 0
    sidecars = [
        name
        for name in os.listdir(os.path.dirname(store_path))
        if ".torn-" in name
    ]
    assert len(sidecars) == 1
    accounts = store.load_accounts()
    assert [a["principal"] for a in accounts] == ["alice"]


def test_clean_file_loads_without_salvage(store_path):
    _seed(store_path)
    store = JsonFileStore(store_path)
    admitted = sorted(r["principal"] for r in store.load_all())
    assert admitted == ["alice", "bob", "carol"]
    assert store.last_salvage_report is None
