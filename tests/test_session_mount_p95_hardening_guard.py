"""Mount concurrency p95 margin hardening guard.

database-7cc438cf229b: 20-concurrent history mount p95 sat at
1387/1883ms against the 2000ms gate with a 2669ms fluctuation
(session-scale run 53244288898). Root cause was per-read
repeated deterministic judgement, not SQL: three TS-core IPC
calls per read (message-pages + lifecycle enabled flag +
activity label clean), the 201-row skeleton params judged
twice with per-key helper imports, and per-row stored_*
cleaning with no memo. The hardening memoises only pure
verdicts (exact input, client identity for IPC verdicts,
per-call caches for params) -- this guard pins verdict
equivalence so the caches cannot drift from the authorities.
"""
from __future__ import annotations

import pytest


def test_ascii_unsafe_fast_path_matches_authority():
    from src.common.audit_value import _unsafe
    from src.common.failure_value import (
        _BODY_UNSAFE_ASCII, _KEY_UNSAFE_ASCII)
    for code in range(128):
        char = chr(code)
        assert bool(_KEY_UNSAFE_ASCII.search(char)) is _unsafe(char)
        body = _unsafe(char, body=True) and char not in "\x0b\x0c"
        assert bool(_BODY_UNSAFE_ASCII.search(char)) is body


def test_params_judgement_repeated_skeleton_verdicts():
    from src.common.failure_value import failure_params_or_none
    rows = [{"seq": i, "id": None, "role": "user",
             "created_at": 1700000000.0} for i in range(201)]
    params = {"rows": rows, "thread_id": "session-0001",
              "page_size": 200, "before": None,
              "around_seq": None, "bot_id": None}
    judged = failure_params_or_none(params)
    assert judged == params
    assert failure_params_or_none(params) == params
    # Secret-named keys still drop on every occurrence, the
    # bool/str value-class split for *_token keys is preserved,
    # and strict mode still poisons on a repeated drop.
    dirty = {"rows": [{"api_key": "x", "seq": 1},
                      {"api_key": "y", "seq": 2}],
             "count_token": 3, "name_token": "secret-material",
             "flag_token": True}
    cleaned = failure_params_or_none(dirty)
    assert cleaned == {"rows": [{"seq": 1}, {"seq": 2}],
                       "count_token": 3, "flag_token": True}
    assert failure_params_or_none(dirty, strict=True) is None
    # Unsafe / split-secret strings still drop, repeated or not.
    evil = {"a": "sk- abcdefghijklmnop", "b": "sk- abcdefghijklmnop",
            "c": "clean text", "d": "clean text"}
    assert failure_params_or_none(evil) == {
        "c": "clean text", "d": "clean text"}


def test_stored_cleaning_memo_equivalence():
    from src.common.chat_value import (
        stored_attachments, stored_content, stored_role,
        stored_status)
    for _ in range(3):
        assert stored_role("user") == "user"
        assert stored_role("assistant") == "assistant"
        assert stored_role("system") == "system"  # label face; model-face filtering is load()
        assert stored_role(None) == ""
        assert stored_status("completed") == "completed"
        assert stored_status("bogus") == "completed"
        assert stored_attachments("[]") == []
        assert stored_attachments("") == []
        assert stored_attachments("not json") == []
    text = "季度复盘要点\n第二行\t制表\x00控制\u202e双向\ud800孤代理"
    assert stored_content(text) == "季度复盘要点\n第二行\t制表控制双向孤代理"
    assert stored_content(text) == stored_content(text)
    assert stored_content(None) == ""
    assert stored_content("a\r\nb\rc") == "a\nb\nc"


def test_lifecycle_verdict_memo_still_fails_closed(monkeypatch):
    from src.dual_engine import session_lifecycle_judgement as contract
    from src.integrations.hermes.session_lifecycle import (
        clean_activity_label, session_lifecycle_enabled)
    monkeypatch.delenv(
        "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", raising=False)
    assert session_lifecycle_enabled() is True
    assert session_lifecycle_enabled() is True
    assert clean_activity_label("chat") == "chat"
    assert clean_activity_label("chat") == "chat"
    monkeypatch.setenv(
        "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", "off")
    assert session_lifecycle_enabled() is False

    def _boom():
        raise RuntimeError("core down")

    # A warmed cache must not serve verdicts once the client
    # cannot be resolved: fail-closed is preserved.
    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        session_lifecycle_enabled()
    with pytest.raises(RuntimeError, match="core down"):
        clean_activity_label("chat")


def test_read_history_helpers_skip_duplicate_resolution():
    from src.gateway.chat import _register_chat_session, session_title

    class StubStore:
        db_path = "/tmp/stub.db"

        def has_rows(self, principal_id):
            raise AssertionError("duplicate resolve round-trip")

        def get_session_title(self, principal_id):
            assert principal_id == "jarvis-owner-s1"
            return "人工标题"

        def register_chat_session(self, *args, **kwargs):
            raise AssertionError("memo should skip re-register")

    stub = StubStore()
    assert session_title(
        "s1", "owner", history_principal="jarvis-owner-s1",
        store=stub) == "人工标题"
    # First register touches lifecycle best-effort; a stub with
    # no touch method and a memoised second call must not
    # re-resolve or re-register.
    _register_chat_session(
        "s1", "owner", history_principal="jarvis-owner-s1",
        store=stub)


def test_activity_touch_throttled_per_session():
    from src.gateway.chat import _register_chat_session

    class StubStore:
        db_path = "/tmp/stub-touch.db"

        def __init__(self):
            self.registers = 0
            self.touches = 0

        def register_chat_session(self, *args, **kwargs):
            self.registers += 1
            return {}

        def touch_session_activity(self, *args, **kwargs):
            self.touches += 1
            return {}

    stub = StubStore()
    for _ in range(5):
        _register_chat_session(
            "s-touch", "owner",
            history_principal="jarvis-owner-s-touch", store=stub)
    # Register memo + 60s activity resolution: one register and
    # one FULL-commit touch per window, not one per read.
    assert stub.registers == 1
    assert stub.touches == 1


def test_judged_transport_skips_second_params_walk():
    from src.dual_engine import message_pages
    from src.dual_engine.contract import sidecar_transport

    class Sidecar:
        def __init__(self):
            self.calls = []

        def call(self, method, params, space_id=None):
            self.calls.append((method, params, space_id))
            return {"outcome": {"messages": []}}

    side = Sidecar()
    spec = message_pages._SPEC
    request = message_pages.build_request(
        "load_message_page", "global_legacy",
        {"rows": [{"seq": 1, "id": None, "role": "user",
                   "created_at": 1.0}],
         "thread_id": "s1", "page_size": 50, "before": None,
         "around_seq": None, "bot_id": None})
    out = sidecar_transport(spec, side, _judged=True)(request)
    assert out == {"ok": True, "result": {"messages": []}}
    assert side.calls[0][1]["payload"] == request["params"]
    # Unjudged garbage envelope still fails closed with zero
    # sidecar touch, and a judged flag cannot smuggle a
    # non-dict params or unknown method past the envelope.
    for bad in ({"method": "load_message_page",
                 "space_id": "global_legacy", "params": "nope"},
                {"method": "bogus", "space_id": "global_legacy",
                 "params": {}}):
        with pytest.raises(Exception):
            sidecar_transport(spec, side, _judged=True)(bad)
    assert len(side.calls) == 1
    assert message_pages._supervisor_transport \
        ._jarvis_judged_transport is True


def test_pagination_verdict_memo_and_fail_closed(monkeypatch):
    # database-b8d47f4973ec: clamp_offset/clamp_limit IPC per
    # history read memoised by (client identity, exact facts);
    # a client that cannot be resolved still fails closed.
    import src.dual_engine.pagination_judgement as contract
    from src.common import pagination as page

    class FakeClient:
        def __init__(self):
            self.calls = []

        def call(self, method, space_id, params):
            self.calls.append((method, params))
            if method == "clamp_limit":
                return {"limit": params["limit"]["value"]}
            return {"offset": params["offset"]["value"]}

    fake = FakeClient()
    monkeypatch.setattr(contract, "default_client", lambda: fake)
    assert page.clamp_offset(0) == 0
    assert page.clamp_offset(0) == 0
    assert page.clamp_limit(200, max_limit=2000) == 200
    assert page.clamp_limit(200, max_limit=2000) == 200
    assert len(fake.calls) == 2
    # Different facts are a different verdict, never a memo hit.
    assert page.clamp_offset(5) == 5
    assert len(fake.calls) == 3
    # Caller mutation cannot poison the cached verdict.
    verdict = page._judge("clamp_offset", {
        "offset": {"kind": "value", "value": "0"},
        "max_offset": "1000000"})
    verdict["offset"] = "999999"
    assert page.clamp_offset(0) == 0
    assert len(fake.calls) == 3

    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    assert page.clamp_limit(200, max_limit=2000) == 1
    assert page.clamp_offset(0) == 0
    with pytest.raises(RuntimeError):
        page.paginate([1, 2, 3], limit=2)


def test_protocol_validate_registered_schema_cache():
    # Registered module-constant schemas reuse the judged copy;
    # validation itself is unchanged and a caller-owned schema
    # is re-judged every call (mutation cannot ride a cache).
    from src.dual_engine.protocol import (
        REQUEST_ENVELOPE_SCHEMA, SidecarError, method_schema,
        validate)
    envelope = {"protocol": 1, "id": "x" * 32,
                "method": "message.pages", "params": {},
                "timestamp_ms": 1, "nonce": "0" * 32,
                "space_id": "global_legacy"}
    validate(REQUEST_ENVELOPE_SCHEMA, envelope)
    validate(REQUEST_ENVELOPE_SCHEMA, envelope)
    with pytest.raises(SidecarError):
        validate(REQUEST_ENVELOPE_SCHEMA,
                 {**envelope, "surprise": True})
    schema = {"type": "object",
              "properties": {"a": {"type": "string"}},
              "additionalProperties": False}
    validate(schema, {"a": "x"})
    schema["properties"]["a"] = {"type": "integer"}
    with pytest.raises(SidecarError):
        validate(schema, {"a": "x"})
    # Mutating the public deepcopy never rewrites the contract.
    copied = method_schema("message.pages")
    copied["params"]["properties"].clear()
    validate(method_schema("message.pages")["params"],
             {"space_id": "global_legacy", "op": "load_message_page",
              "payload": {}})


def test_stored_content_fast_path_exhaustive_equivalence():
    # Regex fast path must refuse exactly the codepoints the
    # authoritative per-character predicate refuses, on this
    # unicodedata version (chunked under the 100k bound; CR is
    # normalised before cleaning, so it is excluded here and
    # pinned separately below).
    from src.common.chat_value import _stored_char_kept, stored_content
    for start in range(0, 0x110000, 50000):
        text = "".join(
            chr(code) for code in range(
                start, min(start + 50000, 0x110000))
            if code != 0x0D)
        expected = "".join(
            char for char in text if _stored_char_kept(char))
        assert stored_content(text) == expected
    assert stored_content("a\r\nb\rc") == "a\nb\nc"
    assert stored_content("clean 季度复盘\ttext\n") == \
        "clean 季度复盘\ttext\n"


def test_failure_params_exact_dispatch_subclass_equivalence():
    # Exact-type fast dispatch must keep subclass semantics:
    # base-value reads, evil hooks never run, secret/unsafe
    # drops and strict poison unchanged.
    from src.common.failure_value import failure_params_or_none

    class EvilInt(int):
        def __int__(self):
            raise AssertionError("evil __int__ ran")

    class EvilStr(str):
        def __getitem__(self, key):
            raise AssertionError("evil __getitem__ ran")

    class EvilList(list):
        def __iter__(self):
            raise AssertionError("evil __iter__ ran")

    params = {
        "seq": EvilInt(7),
        "role": EvilStr("user"),
        "ratio": 1.5,
        "neg_zero": -0.0,
        "huge": 10**19,
        "rows": EvilList([{"seq": 1}, {"api_key": "x", "seq": 2}]),
        "flag_token": True,
        "name_token": "secret-material",
    }
    cleaned = failure_params_or_none(params)
    assert cleaned == {
        "seq": 7, "role": "user", "ratio": 1.5, "neg_zero": 0.0,
        "huge": None, "rows": [{"seq": 1}, {"seq": 2}],
        "flag_token": True}
    assert type(cleaned["seq"]) is int
    assert type(cleaned["role"]) is str
    assert failure_params_or_none(params, strict=True) is None


def test_mount_second_pass_principal_seq_index(tmp_path):
    # database-530a717b55e5: page query principal+ORDER BY seq
    # sorted the whole session in a temp B-tree per read under
    # the store lock; (principal_id, seq) serves it ordered.
    from src.ai.conversation_store import ConversationStore
    store = ConversationStore(str(tmp_path / "c.db"))
    names = {row[1] for row in store._conn.execute(
        "PRAGMA index_list(conversation_turns)")}
    assert "idx_conv_principal_seq" in names
    plan = " ".join(
        str(row[-1]) for row in store._conn.execute(
            "EXPLAIN QUERY PLAN SELECT seq, turn, role, content,"
            " created_at, status, attachments"
            " FROM conversation_turns WHERE principal_id = ?"
            " ORDER BY seq DESC LIMIT ?", ("jarvis-owner-s1", 201)))
    assert "idx_conv_principal_seq" in plan
    assert "TEMP B-TREE" not in plan


def test_mount_second_pass_title_narrow_equivalence(tmp_path):
    from src.ai.conversation_store import ConversationStore
    from src.gateway.chat import session_title
    store = ConversationStore(str(tmp_path / "c.db"))
    store._conn.executemany(
        "INSERT INTO conversation_turns (principal_id,"
        " owner_principal, turn, role, content, created_at,"
        " status, attachments) VALUES (?,?,?,?,?,?,?,?)",
        [("jarvis-owner-s1", "owner", 0, "user",
          "第一条消息内容用于派生标题啊啊啊", 1.0, "completed", "[]"),
         ("jarvis-owner-s2", "owner", 0, "system",
          "系统首条不派生标题", 1.0, "completed", "[]"),
         ("jarvis-owner-s3", "owner", 0, "user",
          "第三会话首条", 1.0, "completed", "[]")])
    store._conn.commit()
    store.set_session_title("jarvis-owner-s3", "人工标题三")
    # Manual title wins; derived title is first-row 16 chars;
    # system first row derives nothing (load(1) semantics).
    assert store.get_session_title("jarvis-owner-s3") == "人工标题三"
    assert store.get_session_title("jarvis-owner-s1") == ""
    assert store.first_title_text("jarvis-owner-s1") == \
        "第一条消息内容用于派生标题啊啊啊"
    assert store.first_title_text("jarvis-owner-s2") == ""
    assert store.first_title_text("jarvis-owner-none") == ""
    assert store.first_title_text(None) == ""
    assert store.get_session_title(None) == ""
    assert session_title(
        "s1", "owner", history_principal="jarvis-owner-s1",
        store=store) == "第一条消息内容用于派生标题啊啊啊"
    assert session_title(
        "s3", "owner", history_principal="jarvis-owner-s3",
        store=store) == "人工标题三"
    # Bare-id suffix rule unchanged: unique suffix hits, and a
    # second owner with the same bare id makes it ambiguous.
    assert store.get_session_title("s3") == "人工标题三"
    store.set_session_title("jarvis-other-s3", "别人的标题")
    assert store.get_session_title("s3") == ""


def test_mount_second_pass_exact_scalar_params_equivalence():
    import math
    from src.common.failure_value import failure_params_or_none
    params = {
        "huge": 10**19, "neg_zero": -0.0, "nan": math.nan,
        "inf": math.inf, "ok_int": 7, "ok_float": 1.5,
        "flag_token": True, "count_token": 3,
        "name_token": "secret-material", "plain": "clean",
        "rows": [1, "two", None, True, -0.0, 10**19],
    }
    cleaned = failure_params_or_none(params)
    assert cleaned == {
        "huge": None, "neg_zero": 0.0, "nan": None, "inf": None,
        "ok_int": 7, "ok_float": 1.5, "flag_token": True,
        "count_token": 3, "plain": "clean",
        "rows": [1, "two", None, True, 0.0, None]}
    assert failure_params_or_none(params, strict=True) is None
    # scan_secrets slot separation: the same string verdict
    # must not leak across scan modes within one walk or
    # across calls (per-call cache, exact facts).
    secretish = {"a": "sk- abcdefghijklmnop"}
    assert failure_params_or_none(secretish) == {}
    assert failure_params_or_none(
        secretish, scan_secrets=False) == secretish
    assert failure_params_or_none(secretish) == {}


def test_mount_third_pass_sqlite_no_mmap_verdict_memo(monkeypatch):
    # database-a05b79bc5eea: staged pragma judgement IPCs per
    # connect memoised by (client identity, exact params);
    # verdicts copied, failures never cached, a swapped/dead
    # client never serves a cached verdict.
    import src.common.sqlite_no_mmap as mod
    import src.dual_engine.sqlite_no_mmap_judgement as contract

    calls = []

    class FakeClient:
        pass

    fake = FakeClient()

    def fake_judge(method, space, params):
        calls.append(dict(params))
        if params.get("phase") == "boom":
            raise RuntimeError("core down")
        return {"action": "continue", "pragmas": ["mmap_size"]}

    monkeypatch.setattr(contract, "default_client", lambda: fake)
    monkeypatch.setattr(contract, "judge", fake_judge)
    mod._VERDICT_CACHE.clear()
    params = {"phase": "journal_probe", "is_sqlite_error": False,
              "error_source": None}
    first = mod._judge(params, {})
    second = mod._judge(params, {})
    assert first == second == {"action": "continue",
                               "pragmas": ["mmap_size"]}
    assert len(calls) == 1
    # Caller mutation cannot poison the cached verdict.
    first["pragmas"].append("evil")
    assert mod._judge(params, {})["pragmas"] == ["mmap_size"]
    assert len(calls) == 1
    # Different facts are a different verdict.
    mod._judge({**params, "is_sqlite_error": True}, {})
    assert len(calls) == 2
    # Failures are never cached.
    for _ in range(2):
        with pytest.raises(RuntimeError):
            mod._judge({"phase": "boom"}, {})
    assert len(calls) == 4
    # A client that cannot be resolved fails closed even with
    # a warmed cache.
    def _boom():
        raise RuntimeError("no client")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="no client"):
        mod._judge(params, {})
    mod._VERDICT_CACHE.clear()


def test_mount_third_pass_expiry_finite_memo(monkeypatch):
    # Pure finite face memoised; now-carrying faces are not.
    import src.common.expiry as mod
    import src.dual_engine.expiry_judgement as contract

    calls = []

    class FakeClient:
        pass

    fake = FakeClient()

    def fake_judge(method, space, facts):
        calls.append((method, dict(facts)))
        if method == "finite":
            return {"epoch": facts.get("epoch")}
        return {"expired": False, "not_yet": False}

    monkeypatch.setattr(contract, "default_client", lambda: fake)
    monkeypatch.setattr(contract, "judge", fake_judge)
    mod._FINITE_CACHE.clear()
    assert mod.finite_epoch(1700000000.0) == 1700000000.0
    assert mod.finite_epoch(1700000000.0) == 1700000000.0
    assert len(calls) == 1
    assert mod.finite_epoch("garbage") is None
    assert mod.finite_epoch("garbage") is None
    assert len(calls) == 2
    # epoch_expired carries a fresh now: never memoised.
    assert mod.epoch_expired(4102444800.0) is False
    assert mod.epoch_expired(4102444800.0) is False
    assert len(calls) == 4
    # Time-free facts (unset nbf) are memoised: one IPC total.
    assert mod.epoch_not_yet_valid(0) is False
    assert mod.epoch_not_yet_valid(None) is False
    assert len(calls) == 5
    mod._FINITE_CACHE.clear()


def test_mount_third_pass_ensured_dir_recreates(tmp_path):
    # Ensured-dir memo must not lose the recreate-after-delete
    # outcome for the log lock/append paths.
    import shutil

    from src.common.atomic_write import exclusive_file_lock
    from src.logging_config import _append_log_text

    directory = tmp_path / "logs"
    log_file = directory / "app.log"
    _append_log_text(str(directory), str(log_file), "utf-8", "one\n")
    with exclusive_file_lock(str(log_file) + ".lock"):
        pass
    shutil.rmtree(directory)
    _append_log_text(str(directory), str(log_file), "utf-8", "two\n")
    assert log_file.read_text(encoding="utf-8") == "two\n"
    shutil.rmtree(directory)
    with exclusive_file_lock(str(log_file) + ".lock"):
        pass
    assert directory.is_dir()


def test_mount_third_pass_history_json_response_shape(monkeypatch):
    # Direct JSONResponse: same wire payload as the dict face,
    # no jsonable_encoder re-walk.
    import json

    from fastapi.responses import JSONResponse

    import src.gateway.chat as chat
    from src.gateway.account_context import AccountContext
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal="owner", parent_id=None, depth=0,
        root_id="owner", permissions=frozenset(),
        source="standalone")
    context = AccountContext(
        principal="owner", node=node, subtree=("owner",),
        standalone=True)
    monkeypatch.setattr(
        chat, "_session_owner_candidate_for_read",
        lambda ctx, sid: ("owner", "jarvis-owner-s1"))
    payload = {"session_id": "s1", "history": [
        {"turn": 1, "role": "user", "content": "你好",
         "created_at": 1700000000.0, "status": "completed",
         "attachments": [], "seq": 7}],
        "count": 1, "total": 1, "has_more": False}
    monkeypatch.setattr(
        chat, "read_history", lambda *a, **k: payload)
    response = chat.chat_history(
        session_id="s1", limit=None, offset=0, page_size=200,
        before=None, around_seq=None, space_id=None,
        context=context)
    assert isinstance(response, JSONResponse)
    assert json.loads(response.body) == payload
    # Empty-history branch keeps the same neutral shape.
    monkeypatch.setattr(
        chat, "_session_owner_candidate_for_read",
        lambda ctx, sid: (None, None))
    empty = chat.chat_history(
        session_id="nope", limit=200, offset=0, page_size=None,
        before=None, around_seq=None, space_id=None,
        context=context)
    body = json.loads(empty.body)
    assert body["history"] == [] and body["total"] == 0


def test_mount_third_pass_getter_observe_debug():
    # Singleton getter EXIT log is DEBUG, not INFO per call.
    import logging
    from pathlib import Path

    store = Path(__file__).resolve().parents[1] / \
        "src/ai/conversation_store.py"
    text = store.read_text(encoding="utf-8")
    assert '@observe("conversation.get_conversation_store", ' \
        'level=logging.DEBUG)' in text
    assert logging.DEBUG < logging.INFO


def test_mount_third_pass_lock_handle_cache_semantics(tmp_path):
    # Cached lock handle: nested same-thread still times out,
    # another thread is excluded until release, and a deleted
    # lock file is recreated on the next acquisition.
    import threading

    from src.common.atomic_write import exclusive_file_lock

    lock_path = str(tmp_path / "app.log.lock")
    with exclusive_file_lock(lock_path, timeout=1.0):
        with pytest.raises(TimeoutError):
            with exclusive_file_lock(lock_path, timeout=0.1):
                pass
    entered = []
    release = threading.Event()

    def hold():
        with exclusive_file_lock(lock_path, timeout=2.0):
            entered.append("holder")
            release.wait(2.0)

    thread = threading.Thread(target=hold)
    thread.start()
    try:
        for _ in range(100):
            if entered:
                break
            release.wait(0.01)
        assert entered == ["holder"]
        with pytest.raises(TimeoutError):
            with exclusive_file_lock(lock_path, timeout=0.1):
                pass
    finally:
        release.set()
        thread.join(2.0)
    import os
    os.remove(lock_path)
    with exclusive_file_lock(lock_path, timeout=1.0):
        pass
    assert os.path.exists(lock_path)
