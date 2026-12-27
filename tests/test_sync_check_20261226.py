"""sync-check guards: state/bundle/conflict shape judgement."""
import json

import pytest


@pytest.fixture()
def sync_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from src.sync import state as S
    return S


def test_enabled_false_string_never_opens(sync_env):
    S = sync_env
    S.save_state({**S._default_state(), "enabled": "false"})
    assert S.load_state()["enabled"] is False
    S.save_state({**S._default_state(), "enabled": True})
    assert S.load_state()["enabled"] is True


def test_garbage_state_shapes_cleaned_not_crash(sync_env):
    S = sync_env
    S.save_state({**S._default_state(), "peers": "abc",
                  "pairing_token_hashes": "abc", "crdt_docs": ["x"],
                  "tombstones": {"bots": ["x"], "tasks": {"t1": "2026-01-01", "bad": 5}}})
    from src.sync import service as V
    status = V.sync_status("owner")
    assert status["peers"] == [] and status["pairing_tokens_issued"] == 0
    assert S.tombstones("bots") == {}
    assert S.tombstones("tasks") == {"t1": "2026-01-01"}
    assert S.crdt_docs() == {}
    S.save_crdt_docs({"k": "abc", "bad": 123})
    assert S.crdt_docs() == {"k": "abc"}
    with pytest.raises(ValueError):
        S.record_tombstone(["bots"], "id", "2026-01-01")
    S.record_tombstone("bots", "b1", "2026-01-02")
    assert S.tombstones("bots") == {"b1": "2026-01-02"}


def test_bundle_entity_shapes_refused():
    from src.sync import engine as E
    bad = [
        {"kind": ["evil"], "id": "1", "deleted": False,
         "payload": {"a": 1}, "sha256": E.entity_sha({"a": 1})},
        {"kind": "bots", "id": ["evil"], "deleted": False,
         "payload": {"a": 1}, "sha256": E.entity_sha({"a": 1})},
        {"kind": "bots", "id": "1", "deleted": False,
         "payload": ["x"], "sha256": E.entity_sha(["x"])},
        {"kind": "bots", "id": "1", "deleted": "false",
         "payload": {}, "sha256": E.entity_sha({})},
        {"kind": "bots", "id": "1", "deleted": False,
         "payload": {"a": 1}, "sha256": E.entity_sha({"a": 1}), "crdt": 123},
    ]
    for ent in bad:
        with pytest.raises(ValueError):
            E.verify_bundle(E.build_bundle("n", "owner", [ent]),
                            expected_owner="owner")
    good = E.make_entity("bots", "1", "2026-01-01", {"a": 1})
    E.verify_bundle(E.build_bundle("n", "owner", [good]), expected_owner="owner")
    with pytest.raises(ValueError):
        E.make_entity(["k"], "1", "t", {"a": 1})
    with pytest.raises(ValueError):
        E.make_entity("bots", "1", "t", ["p"])
    with pytest.raises(ValueError):
        E.make_entity("bots", "1", "t", {"a": 1}, deleted="false")


def test_apply_non_dict_bundle_refused(sync_env):
    from src.sync import service as V
    with pytest.raises(ValueError):
        V.apply_remote_bundle(["x"], "owner")


def test_conflicts_garbage_lines_and_secret_fields(sync_env):
    S = sync_env
    path = S.sync_dir() / "conflicts.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('[1,2]\n"str"\n{"kind":"bots","id":"1"}\n', encoding="utf-8")
    assert S.read_conflicts(5) == [{"kind": "bots", "id": "1"}]
    assert S.read_conflicts("x") == [{"kind": "bots", "id": "1"}]
    assert S.log_conflict({"kind": "bots", "id": "2", "token": "secret",
                           "approval_id": "evil"}) is True
    text = path.read_text(encoding="utf-8")
    assert "secret" not in text and "approval_id" not in text
    rows = [json.loads(line) for line in text.splitlines()[-1:]]
    assert rows[0]["kind"] == "bots"
