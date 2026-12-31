"""Principal-check-f: viewer root/principal shapes + model owner principal."""
import types

import pytest


def _viewer(**kw):
    return types.SimpleNamespace(**kw)


def test_participants_false_string_root_no_bypass(monkeypatch):
    from src.gateway import a2b
    monkeypatch.setattr(a2b, "load_state", lambda: {"participants": {
        "s1": {"owner": "alice", "session_id": "s1",
               "participants": {"bob": {"said": [{"text": "hi"}],
                                        "responsible": []}}}}})
    out = a2b.session_participants(
        "s1", viewer=_viewer(is_root="false", principal="mallory"))
    assert out["participants"] == []
    # human: spelling of the owner is the same principal
    out = a2b.session_participants(
        "s1", viewer=_viewer(is_root=False, principal=" human:alice "))
    assert out["participants"] and out["participants"][0]["name"] == "bob"


def test_operation_log_and_audit_false_string_root(monkeypatch):
    from src.gateway import a2b
    monkeypatch.setattr(a2b, "load_state", lambda: {
        "op_log": [{"kind": "x"}], "notifications": [
            {"owner": "alice", "kind": "weird", "id": 1, "title": "t"}]})
    assert a2b.list_operation_log(
        viewer=_viewer(is_root="false", principal="mallory")) == []
    from src.gateway import a2a
    monkeypatch.setattr(a2a, "load_state", lambda: {"notifications": [
        {"owner": "alice", "kind": "weird", "id": 1, "title": "t"}]})
    audit = a2b.audit_result_only_notices(
        viewer=_viewer(is_root=1, principal="mallory"))
    assert audit["total"] == 0


def test_org_assignment_false_string_root(monkeypatch):
    from src.gateway import org, space_guard
    seen = {}
    monkeypatch.setattr(space_guard, "agent_space_member_ok",
                        lambda p, a, is_root=False: seen.update(
                            root=is_root, principal=p) or True)
    monkeypatch.setattr(space_guard, "agent_name_space_member_ok",
                        lambda p, a, is_root=False: True)
    # org imports inside function from .space_guard: patch there too
    import src.gateway.space_guard as sg
    monkeypatch.setattr(sg, "agent_space_member_ok",
                        lambda p, a, is_root=False: seen.update(
                            root=is_root, principal=p) or True)
    monkeypatch.setattr(sg, "agent_name_space_member_ok",
                        lambda p, a, is_root=False: True)
    org._assignment_space_ok(
        _viewer(is_root="false", standalone="false",
                principal=" human:alice "),
        {"subject_type": "employee", "subject_id": "e1",
         "subject_agent_id": "a1"})
    assert seen == {"root": False, "principal": "alice"}


def test_model_owner_principal_judged(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    from src.ai.model_config import ModelConfigError, ModelConfigStore
    store = ModelConfigStore(str(tmp_path / "m.db"))
    base = {"provider": "openai", "model": "gpt",
            "base_url": "https://api.example.com"}
    row = store.create({**base, "name": "m1"}, actor="alice",
                       owner_principal=" human:alice ")
    assert row["owner_principal"] == "alice"
    assert [r["name"] for r in store.list_models(
        visible_to=("alice",), allow_unowned=False)] == ["m1"]
    with pytest.raises(ModelConfigError):
        store.create({**base, "name": "m2"}, actor="alice",
                     owner_principal="role:admin")
    with pytest.raises(ModelConfigError):
        store.create({**base, "name": "m3", "owner_principal": ["alice"]},
                     actor="alice")
