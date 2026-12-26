"""工具输出上下文压缩单权威测试（fake engine 注入，不依赖 headroom 实装）。

覆盖：分类分工（JSON 无损/日志 Space 隔离/散文代码不压）、阈值直通、
lossless 不为 True 回退、膨胀回退、引擎不可用/失败回退、Retrieve
标记替换、Space 隔离负测（跨 Space/非成员中立失败）、TTL/容量、
离线 env 写死、审计不记原文。
"""
from __future__ import annotations

import json
import os

import pytest

from src.ai import context_compression as cc


class FakeEngine:
    def __init__(self, *, available=True, lossless=True, fail=False,
                 inflate=False):
        self._available = available
        self._lossless = lossless
        self._fail = fail
        self._inflate = inflate
        self.calls = []

    def available(self):
        return self._available

    def compress_text(self, text, kind):
        self.calls.append(kind)
        if self._fail:
            raise RuntimeError("boom")
        if self._inflate:
            return cc.EngineResult(text + "x" * 100, self._lossless,
                                   100, 200)
        if kind == cc.KIND_JSON:
            return cc.EngineResult('{"compact":true}', self._lossless,
                                   1000, 300)
        return cc.EngineResult(
            "ERROR payment failed order=88412\n"
            "[3000 lines compressed to 7. Retrieve more: "
            "hash=e26e1bde3a410e1ef2afc4ca]",
            None, 65027, 224)


def _json_text(n=400):
    return json.dumps([{"id": i, "status": "ok"} for i in range(n)])


def _log_text(n=3000):
    lines = [f"2026-12-20T10:00:00 INFO worker step {i} ok"
             for i in range(n)]
    lines[1500] = "2026-12-20T10:25:00 ERROR payment failed order=88412"
    return "\n".join(lines)


def _audit_sink(events):
    return lambda event, details: events.append((event, details))


def test_classify():
    assert cc.classify(_json_text()) == cc.KIND_JSON
    assert cc.classify('{"a": 1}') == cc.KIND_JSON
    assert cc.classify(_log_text()) == cc.KIND_LOG
    assert cc.classify("这是一段普通散文。" * 500) == cc.KIND_OTHER
    assert cc.classify("def f():\n    return 1\n" * 200) == cc.KIND_OTHER
    assert cc.classify("") == cc.KIND_OTHER
    assert cc.classify(None) == cc.KIND_OTHER
    assert cc.classify("[not json") == cc.KIND_OTHER


def test_json_lossless_compressed(tmp_path):
    events = []
    out = cc.compress_tool_output(
        _json_text(), engine=FakeEngine(),
        store=cc.SpaceOriginalStore(tmp_path),
        audit=_audit_sink(events))
    assert out.compressed and out.kind == cc.KIND_JSON
    assert out.lossless is True and out.tokens_saved == 700
    assert events and events[0][0] == "compressed"
    assert _json_text() not in json.dumps(events)  # 审计不记原文


def test_json_not_lossless_falls_back(tmp_path):
    text = _json_text()
    out = cc.compress_tool_output(
        text, engine=FakeEngine(lossless=False),
        store=cc.SpaceOriginalStore(tmp_path), audit=lambda *a: None)
    assert not out.compressed and out.text == text
    assert out.reason == "not_lossless"


def test_below_threshold_and_other_passthrough(tmp_path):
    engine = FakeEngine()
    small = cc.compress_tool_output(
        '{"a":1}', engine=engine,
        store=cc.SpaceOriginalStore(tmp_path), audit=lambda *a: None)
    assert not small.compressed and small.reason == "below_threshold"
    prose = "散文内容。" * 2000
    out = cc.compress_tool_output(
        prose, engine=engine, store=cc.SpaceOriginalStore(tmp_path),
        audit=lambda *a: None)
    assert not out.compressed and out.text == prose
    assert engine.calls == []


def test_engine_unavailable_and_failure_fall_back(tmp_path):
    text = _json_text()
    for engine in (FakeEngine(available=False), FakeEngine(fail=True),
                   FakeEngine(inflate=True)):
        out = cc.compress_tool_output(
            text, engine=engine, store=cc.SpaceOriginalStore(tmp_path),
            audit=lambda *a: None)
        assert not out.compressed and out.text == text


def test_log_compressed_marker_replaced_and_retrievable(tmp_path):
    store = cc.SpaceOriginalStore(tmp_path)
    events = []
    text = _log_text()
    out = cc.compress_tool_output(
        text, space_id="space-a", principal_id="alice",
        engine=FakeEngine(), store=store, audit=_audit_sink(events))
    assert out.compressed and out.kind == cc.KIND_LOG
    assert "Retrieve more" not in out.text
    assert "e26e1bde" not in out.text  # headroom hash 不外泄
    assert f"{cc.RETRIEVE_MARKER_PREFIX}{out.retrieve_token}" in out.text
    got = cc.retrieve_original(
        "space-a", "alice", out.retrieve_token, store=store,
        membership_checker=lambda s, p: (s, p) == ("space-a", "alice"),
        audit=_audit_sink(events))
    assert got == text
    assert [e for e, _ in events] == ["compressed", "retrieved"]


def test_log_without_space_not_compressed(tmp_path):
    text = _log_text()
    out = cc.compress_tool_output(
        text, engine=FakeEngine(), store=cc.SpaceOriginalStore(tmp_path),
        audit=lambda *a: None)
    assert not out.compressed and out.text == text
    assert out.reason == "no_space_context"


def test_space_isolation_negative(tmp_path):
    store = cc.SpaceOriginalStore(tmp_path)
    text = _log_text()
    out = cc.compress_tool_output(
        text, space_id="space-a", principal_id="alice",
        engine=FakeEngine(), store=store, audit=lambda *a: None)
    token = out.retrieve_token
    # 同文异 Space token 必异，跨 Space 取同一 token 中立失败
    assert cc.retrieve_token("space-b", text) != token
    member_b = lambda s, p: s == "space-b"  # noqa: E731
    assert cc.retrieve_original(
        "space-b", "bob", token, store=store,
        membership_checker=member_b, audit=lambda *a: None) is None
    # 非成员（同 Space）中立失败，与不存在同形
    assert cc.retrieve_original(
        "space-a", "mallory", token, store=store,
        membership_checker=lambda s, p: False,
        audit=lambda *a: None) is None
    assert cc.retrieve_original(
        "space-a", "alice", "0" * 32, store=store,
        membership_checker=lambda s, p: True,
        audit=lambda *a: None) is None
    # 成员门故障 fail-closed
    def boom(s, p):
        raise RuntimeError("store down")
    assert cc.retrieve_original(
        "space-a", "alice", token, store=store,
        membership_checker=boom, audit=lambda *a: None) is None


def test_store_ttl_and_capacity(tmp_path):
    store = cc.SpaceOriginalStore(tmp_path, ttl_seconds=3600,
                                  max_entries=2, max_bytes=10**9)
    tokens = [store.put("space-a", f"log-body-{i}" + "x" * 50)
              for i in range(3)]
    assert store.get("space-a", tokens[0]) is None  # 最旧被淘汰
    assert store.get("space-a", tokens[2]) is not None
    # 负 TTL 经 duration 唯一权威钳到 >=60（test_duration_sweep
    # 钉住），过期面改真回拨落盘 expires_at 验 get 拒绝+清理。
    expired = cc.SpaceOriginalStore(tmp_path / "e", ttl_seconds=60)
    token = expired.put("space-a", "old")
    assert expired.get("space-a", token) == "old"
    for entry in (tmp_path / "e").rglob(f"{token}.json"):
        data = json.loads(entry.read_text(encoding="utf-8"))
        data["expires_at"] = data["created_at"] - 1
        entry.write_text(json.dumps(data), encoding="utf-8")
    assert expired.get("space-a", token) is None
    assert store.get("space-a", "../etc/passwd") is None


def test_offline_env_forced(monkeypatch, tmp_path):
    monkeypatch.setenv("HEADROOM_OFFLINE", "0")
    monkeypatch.setenv("HEADROOM_BEACON", "on")
    monkeypatch.setenv("JARVIS_CONTEXT_COMPRESSION_DIR", str(tmp_path))
    cc._force_offline_env()
    assert os.environ["HEADROOM_OFFLINE"] == "1"
    assert os.environ["HEADROOM_BEACON"] == "off"
    assert os.environ["HEADROOM_TELEMETRY"] == "off"
    assert os.environ["DO_NOT_TRACK"] == "1"
    assert os.environ["HEADROOM_STATELESS"] == "1"
    assert os.environ["HEADROOM_WORKSPACE_DIR"].startswith(str(tmp_path))


def test_trim_stubs_forbidden():
    cc._install_trim()
    assert cc.forbidden_real_modules() == []
    import sys
    for name in cc.FORBIDDEN_SUBPACKAGES:
        assert getattr(sys.modules[name], "__jarvis_stub__", False)


def test_engine_status_honest():
    status = cc.engine_status()
    assert status["engine"] == "headroom"
    assert status["pinned_version"] == cc.HEADROOM_VERSION
    assert isinstance(status["available"], bool)
