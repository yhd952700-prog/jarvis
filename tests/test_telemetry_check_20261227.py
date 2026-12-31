"""telemetry-check 20261227 guards: third-party telemetry-off
enforcement + context-compression shapes fail-closed."""
import os
import sys
import types

import pytest

from src.ai import context_compression as cc
from src.ai.tools.jcode_tool import build_env

LOG = "\n".join(
    f"2026-01-01 00:00:{i % 60:02d} INFO line {i} " + "x" * 80
    for i in range(60))


class _Eng:
    def __init__(self, result):
        self._result = result

    def available(self):
        return True

    def compress_text(self, text, kind):
        return self._result


def test_trim_finder_exact_and_segment_shapes():
    f = cc._TrimFinder()
    assert f.find_spec("headroom.telemetry") is not None
    assert f.find_spec("headroom.proxy") is not None
    assert f.find_spec("headroom.telemetry.beacon") is not None
    assert f.find_spec("headroom.copilot") is not None
    assert f.find_spec("headroom.telemetry_evil") is None
    assert f.find_spec("mycopilotx") is None
    assert f.find_spec("headroom.compress") is None


def test_real_forbidden_preloaded_engine_refuses(monkeypatch):
    real = types.ModuleType("headroom.telemetry")
    monkeypatch.setitem(sys.modules, "headroom.telemetry", real)
    eng = cc.HeadroomEngine()
    assert eng._load() is False
    assert eng._compress is None
    assert "sekret" not in (eng._load_error or "")


def test_load_error_type_name_only(monkeypatch):
    for name in list(sys.modules):
        if name.startswith("headroom"):
            monkeypatch.delitem(sys.modules, name, raising=False)
    fake = types.ModuleType("headroom")

    def _boom(name):
        raise RuntimeError("sekret-value")

    fake.__getattr__ = _boom
    monkeypatch.setitem(sys.modules, "headroom", fake)
    eng = cc.HeadroomEngine()
    assert eng._load() is False
    assert eng._load_error == "RuntimeError"
    assert "sekret" not in str(eng.status())


def test_membership_only_real_true():
    store = types.SimpleNamespace(get=lambda s, t: "TEXT")
    for bad in ("false", "true", 1, {"x": 1}, [True]):
        assert cc.retrieve_original(
            "s1", "p1", "a" * 32, store=store,
            membership_checker=lambda s, p, b=bad: b,
            audit=lambda e, d: None) is None
    assert cc.retrieve_original(
        "s1", "p1", "a" * 32, store=store,
        membership_checker=lambda s, p: True,
        audit=lambda e, d: None) == "TEXT"
    # garbage ids never reach the checker as containers
    assert cc.retrieve_original(
        {"x": 1}, "p1", "a" * 32, store=store,
        membership_checker=lambda s, p: True,
        audit=lambda e, d: None) is None


def test_engine_result_garbage_falls_back():
    bad = types.SimpleNamespace(
        text={"token": "sek"}, lossless="false",
        tokens_before={"t": 1}, tokens_after=float("nan"),
        reverted_messages=0)
    out = cc.compress_tool_output(
        LOG, space_id="s1", engine=_Eng(bad), audit=lambda e, d: None)
    assert out.compressed is False
    assert out.text == LOG
    assert out.tokens_before is None
    assert out.tokens_after is None
    assert out.tokens_saved is None


def test_min_chars_garbage_uses_default():
    small_log = "\n".join(
        f"2026-01-01 00:00:{i % 60:02d} INFO line {i}" for i in range(30))
    eng = _Eng(cc.EngineResult("short", None, 10, 1, 0))
    for bad in ("9", float("nan"), True, {"x": 1}, -5):
        out = cc.compress_tool_output(
            small_log, space_id="s1", engine=eng,
            audit=lambda e, d: None, min_chars=bad)
        assert out.reason == "below_threshold", bad


def test_audit_garbage_never_breaks_outcome(tmp_path):
    eng = _Eng(cc.EngineResult("short", None, 100, 10, 0))
    store = cc.SpaceOriginalStore(base=tmp_path)
    out = cc.compress_tool_output(
        LOG, space_id="s1", engine=eng, store=store, audit="nope")
    assert out.compressed is True

    def boom(e, d):
        raise RuntimeError("sekret")

    out = cc.compress_tool_output(
        LOG, space_id="s1", engine=eng, store=store, audit=boom)
    assert out.compressed is True
    store2 = types.SimpleNamespace(get=lambda s, t: "TEXT")
    assert cc.retrieve_original(
        "s1", "p1", "a" * 32, store=store2,
        membership_checker=lambda s, p: True, audit=boom) == "TEXT"


def test_store_garbage_rows_and_put(tmp_path):
    store = cc.SpaceOriginalStore(base=tmp_path)
    tok = store.put("s1", "hello")
    store._path("s1", tok).write_text('["x"]', encoding="utf-8")
    assert store.get("s1", tok) is None
    # evict path with the bad row present must not crash
    tok2 = store.put("s1", "world")
    assert store.get("s1", tok2) == "world"
    with pytest.raises(ValueError):
        store.put("s1", {"x": 1})
    with pytest.raises(ValueError):
        store.put({"x": 1}, "hello")
    assert store.get("s1", {"x": 1}) is None


def test_compress_text_garbage_result_neutral():
    eng = cc.HeadroomEngine()
    eng._config_cls = lambda **kw: object()
    eng._compress = lambda msgs, model, config: types.SimpleNamespace(
        messages=[], lossless="false", tokens_before={"t": 1},
        tokens_after=float("nan"), reverted_messages={"x": 1})
    with pytest.raises(RuntimeError) as ei:
        eng.compress_text("x" * 5000, cc.KIND_JSON)
    assert "sek" not in str(ei.value)
    eng._compress = lambda msgs, model, config: types.SimpleNamespace(
        messages=[{"content": "y" * 10}], lossless="false",
        tokens_before={"t": 1}, tokens_after=float("nan"),
        reverted_messages=0)
    r = eng.compress_text("x" * 5000, cc.KIND_JSON)
    assert r.lossless is None
    assert r.tokens_before is None
    assert r.tokens_after is None
    assert r.reverted_messages == 0


def test_jcode_env_garbage_judged(tmp_path):
    env = build_env(
        home=tmp_path / "h", workdir=tmp_path / "w",
        api_key={"k": "sek"},
        parent_env={"PATH": {"x": 1}, "LANG": ["en"],
                    "HTTPS_PROXY": {"p": 1}})
    assert env["JCODE_NO_TELEMETRY"] == "1"
    assert isinstance(env["PATH"], str) and env["PATH"]
    assert isinstance(env["LANG"], str)
    assert "HTTPS_PROXY" not in env
    assert "DEEPSEEK_API_KEY" not in env
    with pytest.raises(ValueError):
        build_env(home=tmp_path / "h", workdir=tmp_path / "w",
                  api_key="k", provider_key_var={"x": 1})
    with pytest.raises(ValueError):
        build_env(home={"x": 1}, workdir=tmp_path / "w", api_key="k")


def test_mem0_preimported_telemetry_on_refused(monkeypatch):
    from src.knowledge import memory as km
    fake = types.ModuleType("mem0")
    fake.Memory = object
    telem = types.ModuleType("mem0.memory.telemetry")
    telem.MEM0_TELEMETRY = True
    monkeypatch.setitem(sys.modules, "mem0", fake)
    monkeypatch.setitem(sys.modules, "mem0.memory.telemetry", telem)
    monkeypatch.setattr(km, "_mem0_probed", False)
    monkeypatch.setattr(km, "_mem0_class", None)
    assert km._mem0() is None
    assert os.environ["MEM0_TELEMETRY"] == "false"
