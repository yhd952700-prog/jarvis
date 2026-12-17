"""S3-2 TEACH2 键入脱敏收口测试。

证明：
- 含键入的合成事件流跑完录制→草案全链后，teach.db 原始行与草案
  JSON 全文检索不到原文任何片段（哨兵字符串断言）；
- 非键入事件（click/navigate 等）不受影响、原样保留；
- 脱敏收口函数 redact_event 被 record_hook 与 replay 两路共用，
  且存储层 append_event 兜底，无旁路；
- 键入步 needs_manual_input + approval_required 强制，PATCH 摘不掉；
- 存量明文行可被 migrate_redact_legacy_events 迁移脱敏。
"""

from __future__ import annotations

import hashlib
import inspect
import json
import sqlite3

import pytest

from src.tasks.routines import RoutineStore
from src.tasks.teach import (
    ReplayEventSource,
    TeachService,
    TeachStore,
    migrate_redact_legacy_events,
    redact_event,
    summarize_events,
    validate_event,
)

OWNER = "boss"
SENTINEL = "SENTINEL-SECRET- hunter2-密码片段"
SENTINEL_FRAGMENTS = ["SENTINEL", "hunter2", "密码片段", "SECRET"]


@pytest.fixture()
def service(tmp_path):
    routine_store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    svc = TeachService(
        store=TeachStore(db_path=str(tmp_path / "teach.db")),
        routine_store=routine_store,
    )
    yield svc
    svc.store.close()
    routine_store.close()


def _sentinel_events():
    base = 1_700_000_100.0
    return [
        {"kind": "browser_navigate", "params": {"url": "https://example.com/login"}, "ts": base},
        {"kind": "browser_click", "params": {"selector": "#pw"}, "ts": base + 0.5},
        {"kind": "browser_type", "params": {"text": SENTINEL[:10]}, "ts": base + 1.0},
        {"kind": "browser_type", "params": {"text": SENTINEL[10:]}, "ts": base + 1.1},
        {"kind": "key_text", "params": {"text": SENTINEL}, "ts": base + 2.0},
        {"kind": "mouse_click", "params": {"x": 7, "y": 9, "label": "登录"}, "ts": base + 3.0},
    ]


def _db_raw_text(db_path):
    conn = sqlite3.connect(db_path)
    try:
        chunks = []
        for table in ("teach_sessions", "teach_events", "teach_drafts"):
            for row in conn.execute(f"SELECT * FROM {table}"):
                chunks.append(repr(row))
        return "\n".join(chunks)
    finally:
        conn.close()


def _assert_no_sentinel(text):
    for fragment in SENTINEL_FRAGMENTS:
        assert fragment not in text, f"明文片段 {fragment!r} 泄漏"


def test_full_chain_no_plaintext_anywhere(service, tmp_path):
    session = service.start_recording(
        owner_account_id=OWNER, name="登录示教",
        source=ReplayEventSource(_sentinel_events()),
    )
    result = service.stop_recording(session["session_id"])
    draft = result["draft"]

    # 1) teach.db 原始行全文无哨兵片段
    _assert_no_sentinel(_db_raw_text(str(tmp_path / "teach.db")))

    # 2) 草案 JSON 全文无哨兵片段
    _assert_no_sentinel(json.dumps(draft, ensure_ascii=False))

    # 3) 存储的键入事件只剩脱敏留痕：length + sha256 对得上，无原文
    events = service.store.list_events(session["session_id"])
    typing = [e for e in events if e["kind"] in ("key_text", "browser_type")]
    assert typing, "应有键入事件落盘（脱敏形态）"
    for event in typing:
        marker = event["params"]["text"]
        assert marker["redacted"] is True
        assert set(marker.keys()) == {"redacted", "length", "sha256"}
    key_event = [e for e in typing if e["kind"] == "key_text"][0]
    assert key_event["params"]["text"]["length"] == len(SENTINEL)
    assert key_event["params"]["text"]["sha256"] == hashlib.sha256(
        SENTINEL.encode("utf-8")
    ).hexdigest()

    # 4) 非键入事件原样保留
    nav = [e for e in events if e["kind"] == "browser_navigate"][0]
    assert nav["params"] == {"url": "https://example.com/login"}
    click = [e for e in events if e["kind"] == "mouse_click"][0]
    assert click["params"] == {"x": 7, "y": 9, "label": "登录"}

    # 5) 键入步口径：两段 browser_type 合并一步 + key_text 一步
    typing_steps = [s for s in draft["steps"] if s.get("needs_manual_input")]
    assert len(typing_steps) == 2
    for step in typing_steps:
        assert step["approval_required"] is True
        assert "在此处键入" in step["what"]
        assert "内容已脱敏，运行时由机主补入" in step["what"]
    browser_step = typing_steps[0]
    assert browser_step["what"] == (
        f"在此处键入（{len(SENTINEL)} 字，内容已脱敏，运行时由机主补入）"
    )
    # 非键入步不受影响
    nav_step = [s for s in draft["steps"] if "打开网页" in s["title"]][0]
    assert nav_step["what"] == "在浏览器打开 https://example.com/login"
    assert not nav_step.get("needs_manual_input")


def test_record_hook_path_also_redacted(service):
    session = service.start_recording(owner_account_id=OWNER, name="钩子路")
    recorder = service.recorder_for(session["session_id"])
    out = recorder.record_hook(
        {"kind": "key_text", "params": {"text": SENTINEL}, "ts": 1.0}
    )
    assert out["event"]["params"]["text"]["redacted"] is True
    stored = service.store.list_events(session["session_id"])
    assert stored[0]["params"]["text"]["length"] == len(SENTINEL)
    _assert_no_sentinel(json.dumps(stored, ensure_ascii=False))


def test_shared_redaction_chokepoint_structure():
    # 结构证据：validate_event 源码调用 redact_event；ReplayEventSource
    # 与 ingest_event 都经 validate_event；append_event 存储层再兜底。
    import src.tasks.teach as teach_mod

    assert "redact_event(" in inspect.getsource(teach_mod.validate_event)
    assert "validate_event" in inspect.getsource(teach_mod.ReplayEventSource.__init__)
    assert "validate_event" in inspect.getsource(teach_mod.TeachService.ingest_event)
    assert "redact_event" in inspect.getsource(teach_mod.TeachStore.append_event)
    assert "redact_event" in inspect.getsource(teach_mod.summarize_events)
    # redact_event 幂等 + 非键入事件原样
    once = redact_event({"kind": "key_text", "params": {"text": SENTINEL}, "ts": 1.0})
    twice = redact_event(once)
    assert once == twice
    click = {"kind": "mouse_click", "params": {"x": 1}, "ts": 1.0}
    assert redact_event(click) is click


def test_store_layer_backstop(service):
    # 绕过 validate_event 直接 append_event 写库，明文也落不进去
    session = service.store.create_session(owner_account_id=OWNER, name="直写")
    service.store.append_event(
        session["session_id"],
        {"kind": "browser_type", "params": {"text": SENTINEL}, "ts": 1.0},
    )
    stored = service.store.list_events(session["session_id"])
    assert stored[0]["params"]["text"]["redacted"] is True
    _assert_no_sentinel(json.dumps(stored, ensure_ascii=False))


def test_summarize_direct_feed_no_plaintext():
    # 绕过录制层直接把原始事件喂草案生成，也不许落明文
    raw = []
    for i, e in enumerate(_sentinel_events()):
        event = dict(e)
        event["_seq"] = i
        raw.append(event)
    steps = summarize_events(raw)
    _assert_no_sentinel(json.dumps(steps, ensure_ascii=False))


def test_patch_cannot_strip_manual_input_approval(service):
    session = service.start_recording(
        owner_account_id=OWNER, name="改草案",
        source=ReplayEventSource(_sentinel_events()),
    )
    draft = service.stop_recording(session["session_id"])["draft"]
    forged = []
    for step in draft["steps"]:
        clone = dict(step)
        clone.pop("needs_manual_input", None)
        clone["approval_required"] = False  # 试图摘掉审批
        forged.append(clone)
    updated = service.update_draft(draft["draft_id"], steps=forged)
    typing_steps = [s for s in updated["steps"] if s.get("needs_manual_input")]
    assert typing_steps, "PATCH 后键入步标记必须被强制回填"
    assert all(s["approval_required"] is True for s in typing_steps)
    # 确认成例程后标记与强制审批仍在
    routine = service.confirm_draft(draft["draft_id"], owner_account_id=OWNER)["routine"]
    r_typing = [s for s in routine["plan_steps"] if s.get("needs_manual_input")]
    assert r_typing and all(s["approval_required"] is True for s in r_typing)
    _assert_no_sentinel(json.dumps(routine, ensure_ascii=False))


def test_legacy_migration_redacts_stored_rows(tmp_path):
    db_path = str(tmp_path / "teach.db")
    store = TeachStore(db_path=db_path)
    session = store.create_session(owner_account_id=OWNER, name="存量")
    # 模拟 TEACH2 之前的明文行：直接 SQL 写（绕过一切收口）
    with store._lock:
        store._conn.execute(
            "INSERT INTO teach_events(session_id, seq, kind, params_json, ts)"
            " VALUES(?,?,?,?,?)",
            (session["session_id"], 0, "key_text",
             json.dumps({"text": SENTINEL}, ensure_ascii=False), 1.0),
        )
        store._conn.commit()
    assert SENTINEL in _db_raw_text(db_path)  # 迁移前确有明文（测试数据）
    result = migrate_redact_legacy_events(store)
    assert result["events_redacted"] == 1
    _assert_no_sentinel(_db_raw_text(db_path))
    stored = store.list_events(session["session_id"])
    assert stored[0]["params"]["text"]["length"] == len(SENTINEL)
    store.close()
