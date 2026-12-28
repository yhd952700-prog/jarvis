"""state-check 20261228: selfupgrade state snapshot residual shapes.

Garbage state.json must fail closed readably (never crash with
AttributeError/int() and never silently reset the failure counter
past the lock threshold), secret/container detail/reason/history/
known-good/journal text must never land on disk, and the typed
facts crossing IPC must not crash on huge/evil values.
"""
from __future__ import annotations

import json

import pytest

SECRET = "sk-" + "A" * 40


@pytest.fixture
def fake_judge(monkeypatch):
    import src.selfupgrade.state as state_mod

    def judge(method, params):
        return {
            "recovered": False, "valid": True, "set_last_error": True,
            "state": "IDLE", "consecutive_failures": 0, "event": "x",
        }

    monkeypatch.setattr(state_mod, "_judge", judge)
    return state_mod


def _store(tmp_path, data=None, raw=None):
    from src.selfupgrade.state import StateStore

    store = StateStore(tmp_path / "broker")
    if raw is not None:
        store.state_path.write_text(raw, encoding="utf-8")
    elif data is not None:
        store.state_path.write_text(json.dumps(data), encoding="utf-8")
    return store


def test_garbage_snapshot_fails_closed_readably(fake_judge, tmp_path):
    for raw in ("[]", "{", '"IDLE"', "123"):
        store = _store(tmp_path, raw=raw)
        with pytest.raises(ValueError, match="状态文件"):
            store.load()
    for data in (
        {"consecutive_failures": "2"},
        {"consecutive_failures": True},
        {"consecutive_failures": 2.9},
        {"consecutive_failures": -5},
        {"consecutive_failures": 10 ** 30},
        {"max_consecutive_failures": 0},
        {"max_consecutive_failures": "3"},
        {"state": ["IDLE"]},
        {"state": SECRET},
        {"state": "ＩＤＬＥ"},
        {"state": "idle"},
    ):
        store = _store(tmp_path, data=data)
        with pytest.raises(ValueError, match="状态文件"):
            store.load()


def test_stock_text_and_history_cleaned_on_read(fake_judge, tmp_path):
    store = _store(tmp_path, data={
        "state": "IDLE", "consecutive_failures": 1,
        "attempt_id": SECRET, "last_error": {"x": SECRET},
        "updated_at": "2999-01-01T00:00:00+00:00",
        "history": [{"at": "t", "event": "enter", "detail": SECRET},
                    "junk", {"event": "ok", "detail": "正常"}] * 30,
    })
    snap = store.load()
    assert snap.attempt_id == "" and snap.last_error == ""
    assert snap.updated_at == ""
    assert len(snap.history) <= 50
    assert SECRET not in json.dumps(snap.to_dict(), ensure_ascii=False)
    assert any(h.get("detail") == "正常" for h in snap.history)


def test_detail_reason_secret_container_never_lands(fake_judge, tmp_path):
    from src.selfupgrade.state import StateSnapshot

    store = _store(tmp_path)
    snap = store.enter(StateSnapshot(), "IDLE", SECRET)
    assert snap.last_error == ""
    snap = store.enter(StateSnapshot(), "IDLE", {"x": SECRET})
    assert snap.last_error == ""
    snap = store.failure(StateSnapshot(), SECRET)
    assert snap.last_error == ""
    with pytest.raises(ValueError, match="解锁必须写明理由"):
        store.unlock(StateSnapshot(), {"x": 1})
    with pytest.raises(ValueError, match="解锁必须写明理由"):
        store.unlock(StateSnapshot(), SECRET)
    snap = store.unlock(StateSnapshot(), "Boss 手动解锁")
    assert snap.state == "IDLE"
    with pytest.raises(ValueError, match="未知状态") as caught:
        store.enter(StateSnapshot(), SECRET)
    assert SECRET not in str(caught.value)
    assert SECRET not in store.state_path.read_text(encoding="utf-8")
    assert SECRET not in store.journal_path.read_text(encoding="utf-8")


def test_refresh_garbage_disk_fails_closed(fake_judge, tmp_path):
    from src.selfupgrade.state import StateSnapshot

    store = _store(tmp_path, data={"consecutive_failures": "garbage"})
    with pytest.raises(ValueError, match="状态文件"):
        store.failure(StateSnapshot(), "x")


def test_known_good_and_journal_whitelist(fake_judge, tmp_path):
    store = _store(tmp_path)
    store.known_good_path.write_text("[]", encoding="utf-8")
    assert store.known_good() is None
    store.known_good_path.write_text("{", encoding="utf-8")
    assert store.known_good() is None
    store.set_known_good({
        "version": "2.0.1", "installer": "C:/x/setup.exe",
        "sha256": "a" * 64, "install_dir": "C:/Jarvis",
        "data_dir": "C:/data", "port": 19052,
        "api_key": SECRET, "nested": {"x": SECRET},
    })
    known = store.known_good()
    assert known["version"] == "2.0.1" and known["port"] == 19052
    assert "api_key" not in known and "nested" not in known
    assert SECRET not in store.known_good_path.read_text(encoding="utf-8")
    assert SECRET not in store.journal_path.read_text(encoding="utf-8")
    store.journal({"event": "x", "detail": SECRET, "blob": {"y": SECRET}})
    assert SECRET not in store.journal_path.read_text(encoding="utf-8")


def test_facts_exact_and_bounded():
    from src.dual_engine.selfupgrade_state import numeric_fact, state_fact

    assert numeric_fact(10 ** 400)["value"] >= 10 ** 15
    assert numeric_fact(True) == {"bool": True}
    assert numeric_fact(3) == {"value": 3.0}

    class EvilInt(int):
        def __float__(self):
            raise RuntimeError(SECRET)

    assert numeric_fact(EvilInt(3)) == {"other": True}

    class EvilStr(str):
        pass

    assert state_fact(EvilStr("IDLE")) == {"kind": "other"}
    assert state_fact("IDLE") == {"kind": "text", "text": "IDLE"}
    assert state_fact(["IDLE"]) == {"kind": "unhashable"}
