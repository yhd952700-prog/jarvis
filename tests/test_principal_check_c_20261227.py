"""principal-check-c: actor/approver/principal surfaces judged fail-closed."""
from __future__ import annotations

import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture()
def key_store(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_KEY_LIMITS_DB", str(tmp_path / "k.db"))
    import src.common.sqlite_no_mmap as nm

    monkeypatch.setattr(nm, "apply_no_mmap", lambda conn, **kw: conn)
    import src.ai.key_limits as kl

    monkeypatch.setattr(kl, "apply_no_mmap", lambda conn, **kw: conn, raising=False)
    return kl.KeyLimitStore()


def test_key_limits_actor_judged(key_store):
    for actor in ({"api_key": "SECRET123"}, ["alice"], "role:admin",
                  "alice\nFAKELOG", 123, True):
        row = key_store.set_limits("cfg1", spend_cap=5, actor=actor)
        assert row["updated_by"] == "", actor
        assert "SECRET123" not in str(row)
    row = key_store.set_limits("cfg1", spend_cap=5, actor=" human:alice ")
    assert row["updated_by"] == "alice"
    row = key_store.set_status("cfg1", "active", actor={"x": 1})
    assert row["updated_by"] == ""


class _Store:
    def __init__(self, status="draft"):
        self.meta = {"origin": "skill_learn", "status": status, "grade": "B"}
        self.enabled = status == "approved"

    def get(self, sid):
        return {"id": sid, "name": "x", "enabled": self.enabled,
                "metadata": dict(self.meta)}

    def set_enabled(self, sid, v):
        self.enabled = v

    def set_metadata(self, sid, m):
        self.meta.update(m)


def test_skill_learn_approver_judged():
    from src.ai.skill_learn import approve_draft, reject_draft, teach_skill_to_bot

    s = _Store()
    approve_draft(s, "sk1", {"api_key": "SECRET123"})
    assert s.meta["approved_by"] == ""
    assert "SECRET123" not in str(s.meta)
    s = _Store()
    reject_draft(s, "sk1", " human:alice ")
    assert s.meta["rejected_by"] == "alice"

    seen = {}

    class Bind:
        def bind(self, **kw):
            seen.update(kw)
            return {}

    s = _Store("approved")
    teach_skill_to_bot(s, Bind(), "sk1", "bot1", ["alice\nFAKE"])
    assert seen["actor"] == ""
    assert s.meta["last_taught_by"] == ""


def test_observe_principal_present_judged():
    src = (ROOT / "src/automation/observe.py").read_text()
    assert "str(principal or" not in src
    assert "identity_or_none(principal)" in src


def test_world_actor_judged():
    src = (ROOT / "src/ai/world_interface.py").read_text()
    assert 'str(request.metadata.get("actor")' not in src
    assert "principal_or_none" in src
