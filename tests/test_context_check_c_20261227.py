"""context-check-c guards: residual exact/secret/unbounded shapes."""
import json
import sqlite3

import pytest

from src.ai import context_budget as cb
from src.ai import context_compression as cc
from src.ai.personal_context import (
    PersonalContextManager, Preference, UserProfile)
from src.common import context_value as cv
from src.common.request_context import mask_ip

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def __new__(cls, value="lan"):
        return super().__new__(cls, value)

    def __hash__(self):
        raise RuntimeError("SECRET_HASH")

    def __eq__(self, other):
        raise RuntimeError("SECRET_EQ")

    def strip(self, *args):
        raise RuntimeError("SECRET_STRIP")

    def __iter__(self):
        raise RuntimeError("SECRET_ITER")


class EvilInt(int):
    def __new__(cls, value=5):
        return super().__new__(cls, value)

    def __lt__(self, other):
        raise RuntimeError("SECRET_LT")

    def __gt__(self, other):
        raise RuntimeError("SECRET_GT")


class EvilDict(dict):
    def items(self):
        raise RuntimeError("SECRET_ITEMS")

    def get(self, *args):
        raise RuntimeError("SECRET_GET")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("SECRET_ITER")


@pytest.fixture()
def manager(tmp_path):
    return PersonalContextManager(
        db_path=str(tmp_path / "p.db"),
        memory_kernel=type("K", (), {"store": lambda s, **k: None})())


def test_authority_exact_secret_bounded():
    assert cv.judged_channel(EvilStr()) == "lan"
    assert cv.judged_channel("evil") == "local"
    assert cv.judged_device_id(SECRET) == ""
    assert mask_ip(EvilStr("10.0.0.9")) == "10.0.0.*"
    assert mask_ip(" " * 100000 + "10.0.0.9") == ""
    assert cv.judged_limit(EvilInt(5), 8) == 5
    assert cv.judged_limit(5, 8, cap="x") == 8
    assert cv.judged_limit("x", EvilInt(7)) == 7
    assert cv.judged_text_or_none(SECRET, 256) is None
    assert cv.judged_text_or_none(" " * 100000 + "x", 256) is None
    assert cv.judged_profile_value(SECRET) == ""
    assert cv.judged_profile_value({"note": SECRET}) == {"note": ""}
    assert cv.judged_profile_value(EvilStr("hello world")) == "hello world"
    assert len(cv.judged_profile_value("x " * 200000)) <= 2000
    assert cv.judged_epoch(10 ** 400) == 0.0
    assert cv.loads_or_none('{"a":1,"a":2}') == (None, False)
    assert cv.loads_or_none('{"a":NaN}') == (None, False)
    assert cv.loads_or_none(EvilStr('{"a":1}')) == ({"a": 1}, True)
    assert cv.loads_or_none('["' + "x" * 2000000 + '"]') == (None, False)
    assert cv.bounded_id(SECRET) == ""
    assert cv.bounded_id("a\u202eb") == ""
    assert cv.bounded_id("  s1  ") == "s1"
    assert cv.verdict_int("²", 0, 10) is None
    assert cv.verdict_int("٥", 0, 10) is None
    assert cv.verdict_int("5", 0, 10) == 5
    assert cv.verdict_indices([0], EvilInt(2)) is None


def test_personal_secret_evil_mutated_unbounded(manager, tmp_path):
    manager.add_interest("u", EvilStr("music"))
    with pytest.raises(ValueError):
        manager.add_interest("u", SECRET)
    with pytest.raises(ValueError):
        manager.set_preference("u", SECRET, "v")
    manager.set_preference("u", "k", SECRET)
    assert SECRET not in manager.summarize("u")
    with pytest.raises(ValueError):
        manager.set_display_name("u", SECRET)
    pref = Preference(key="k", value="v")
    pref.key = SECRET
    pref.value = SECRET
    pref.source = SECRET
    pref.confidence = float("nan")
    pref.kernel_synced = "false"
    out = pref.to_dict()
    assert SECRET not in repr(out)
    assert out["kernel_synced"] is False
    prof = UserProfile(principal_id="u", preferences=EvilDict(),
                       facts=EvilDict(), interests=EvilList(["a"]))
    assert prof.to_dict()["interests"] == ["a"]
    conn = sqlite3.connect(str(tmp_path / "p.db"))
    conn.executemany(
        "INSERT OR IGNORE INTO profile_lists VALUES ('big','interest',?)",
        [(f"i{i}",) for i in range(5000)])
    conn.commit()
    conn.close()
    assert len(manager._list_items("big", "interest")) <= 1000


def test_pending_approve_failure_stays_pending(manager):
    item = manager.propose_fact("u2", "city", "Paris")
    orig = manager.record_fact

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    manager.record_fact = boom
    with pytest.raises(RuntimeError):
        manager.approve_pending_fact("u2", item["id"])
    manager.record_fact = orig
    assert [p["id"] for p in manager.list_pending_facts("u2")] == [item["id"]]
    assert manager.approve_pending_fact("u2", item["id"])["status"] == "approved"
    assert manager.get_facts("u2") == {"city": "Paris"}


def test_store_tamper_and_symlinked_space_dir(tmp_path):
    store = cc.SpaceOriginalStore(base=tmp_path / "store")
    tok = store.put("s1", "hello original")
    path = store._path("s1", tok)
    data = json.loads(path.read_text())
    data["text"] = "TAMPERED_OTHER"
    path.write_text(json.dumps(data))
    assert store.get("s1", tok) is None
    store2 = cc.SpaceOriginalStore(base=tmp_path / "store2")
    sdir = cc._space_dir("s2", tmp_path / "store2")
    sdir.parent.mkdir(parents=True, exist_ok=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    sdir.symlink_to(outside, target_is_directory=True)
    with pytest.raises((ValueError, OSError)):
        store2.put("s2", "outside write")
    assert list(outside.iterdir()) == []
    assert cc.classify('{"a":1,"a":2}') == cc.KIND_OTHER


def test_budget_verdict_partition_and_env_log(monkeypatch, caplog):
    monkeypatch.setenv("JARVIS_CONTEXT_WINDOW", SECRET)
    with caplog.at_level("WARNING"):
        assert cb.resolve_context_window(configured=32000) == (32000, "config")
    assert SECRET not in caplog.text
    import src.dual_engine.context_budget_judgement as jud
    orig = jud.judge

    def fake(method, space, facts):
        if method == "trim_plan":
            return {"action": "plan", "selected_indices": [0],
                    "dropped_indices": [0],
                    "summary_mode": "none", "budget": 100, "base": 90,
                    "used": 90, "dropped_turns": 0, "kept_turns": 1,
                    "window": 2000}
        if method == "trim_counts":
            return {"estimated": 2, "summary_tokens": 0}
        return orig(method, space, facts)

    monkeypatch.setattr(jud, "judge", fake)
    with pytest.raises(TypeError):
        cb.trim_history(
            [{"role": "user", "content": "first"},
             {"role": "assistant", "content": "second"}],
            window_tokens=2000, system_text="sys",
            current_message="now")


def test_legit_paths_still_work(manager, tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_CONTEXT_WINDOW", raising=False)
    assert cb.resolve_context_window(configured=32000) == (32000, "config")
    manager.set_preference("u", "language", "Chinese")
    assert "Chinese" in manager.summarize("u")
    store = cc.SpaceOriginalStore(base=tmp_path / "s")
    tok = store.put("s1", "hello original")
    assert store.get("s1", tok) == "hello original"
    assert cc.classify('{"a": 1}') == cc.KIND_JSON
    assert mask_ip("192.168.1.23") == "192.168.1.*"
