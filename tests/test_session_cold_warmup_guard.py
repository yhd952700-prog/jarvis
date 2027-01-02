"""Session cold-warmup margin guard (database-93f7294584b1).

Run 53298313188: steady list p95 105.4ms but cold
list_warmup 2291.2ms. Root cause: the first list request
paid conversation-store construction -- canonicalize ran a
DISTINCT scan over all 500k owner-index entries, chat-session
backfill ran a GROUP BY over all 500k turns even when every
entity already existed, and chat.warmup() only imported the
store module (construction happened only when the search
index warmup was on), so the cold cost landed on the first
user-facing list. Title-key resolution also paid one
has_rows seek per page session.

Pins: skip-scan distinct, missing-only backfill with exact
row semantics, bulk has_rows equivalence, and warmup
constructing the store singleton even with the index
warmup off. Steady 2000ms gate unchanged.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _store(tmp_path):
    from src.ai.conversation_store import ConversationStore

    return ConversationStore(str(tmp_path / "conv.db"))


def _seed_turns(store, rows):
    store._conn.executemany(
        "INSERT INTO conversation_turns "
        "(principal_id, turn, role, content, created_at,"
        " owner_principal) VALUES (?, ?, 'user', 'x', ?, ?)",
        rows)
    store._conn.commit()


def test_backfill_missing_only_exact_semantics(tmp_path):
    store = _store(tmp_path)
    _seed_turns(store, [
        ("jarvis-owner-s1", 1, 100.0, "owner"),
        ("jarvis-owner-s1", 2, 200.0, "owner"),
        ("jarvis-owner-s2", 1, 300.0, "human:owner"),
        ("jarvis-owner-s2", 2, 50.0, ""),
    ])
    store._conn.execute(
        "INSERT INTO conversation_session_titles "
        "(principal_id, title, updated_at) VALUES (?, ?, ?)",
        ("jarvis-owner-s2", "手动标题", 999.0))
    store._conn.execute(
        "INSERT INTO conversation_session_titles "
        "(principal_id, title, updated_at) VALUES (?, ?, ?)",
        ("jarvis-owner-title-only", "只有标题", 777.0))
    # s1 already registered + archived: backfill must not touch it.
    store._conn.execute(
        "INSERT INTO chat_sessions (session_id, agent_id,"
        " owner_principal, title, archived, created_at,"
        " updated_at, title_source) VALUES"
        " ('jarvis-owner-s1', 'jarvis', 'owner', 'keep', 1,"
        "  10.0, 20.0, 'user')")
    store._conn.commit()

    assert store.backfill_chat_sessions() == 2
    rows = {
        r[0]: r[1:]
        for r in store._conn.execute(
            "SELECT session_id, owner_principal, title, archived,"
            " created_at, updated_at, title_source"
            " FROM chat_sessions")
    }
    assert rows["jarvis-owner-s1"] == (
        "owner", "keep", 1, 10.0, 20.0, "user")
    # MAX(owner) picks human:owner -> normalised owner; times
    # are MIN/MAX(created_at), not title updated_at.
    assert rows["jarvis-owner-s2"] == (
        "owner", "手动标题", 0, 50.0, 300.0, "user")
    assert rows["jarvis-owner-title-only"] == (
        "", "只有标题", 0, 777.0, 777.0, "user")

    # Second run: nothing missing -> no GROUP BY aggregate
    # over the turns table, no inserts.
    seen = []
    store._conn.set_trace_callback(seen.append)
    try:
        assert store.backfill_chat_sessions() == 0
    finally:
        store._conn.set_trace_callback(None)
    assert not any("GROUP BY" in sql for sql in seen), seen
    assert not any("INSERT" in sql for sql in seen), seen


def test_canonicalize_skip_scan_folds_and_bounds(tmp_path):
    store = _store(tmp_path)
    _seed_turns(store, [
        ("jarvis-bob-s1", 1, 100.0, "human:bob"),
        ("jarvis-bob-s1", 2, 101.0, "bob"),
        ("jarvis-x-s1", 1, 100.0, "human:" + "x" * 600),
        ("jarvis-y-s1", 1, 100.0, ""),
    ])
    seen = []
    store._conn.set_trace_callback(seen.append)
    try:
        store._canonicalize_owner_columns()
    finally:
        store._conn.set_trace_callback(None)
    owners = sorted(
        r[0] for r in store._conn.execute(
            "SELECT owner_principal FROM conversation_turns"))
    assert owners[0] == ""
    assert owners[1] == owners[2] == "bob"
    assert len(owners[3]) > 600  # overlong garbage untouched
    assert not any("SELECT DISTINCT" in sql for sql in seen), seen


def test_has_rows_bulk_equivalence(tmp_path):
    store = _store(tmp_path)
    _seed_turns(store, [("jarvis-owner-s1", 1, 100.0, "owner")])
    keys = ["jarvis-owner-s1", "jarvis-owner-nope", "",
            "role:admin", None, 123, "jarvis-owner-s1"]
    bulk = store.has_rows_bulk(keys)
    assert bulk == {"jarvis-owner-s1"}
    for key in keys:
        assert store.has_rows(key) == (key in bulk)
    assert store.has_rows_bulk([]) == set()
    assert store.has_rows_bulk("jarvis-owner-s1") == set()


def test_warmup_constructs_store_even_index_warmup_off(
        tmp_path, monkeypatch):
    from src.ai import conversation_store as cs
    from src.gateway import chat

    db = tmp_path / "warm.db"
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(db))
    monkeypatch.setenv("JARVIS_SEARCH_INDEX_WARMUP", "0")
    saved = cs._conversation_store
    cs._conversation_store = None
    try:
        chat.warmup()
        assert cs._conversation_store is not None
        assert os.path.exists(db)
    finally:
        warmed = cs._conversation_store
        cs._conversation_store = saved
        if warmed is not None and warmed is not saved:
            try:
                warmed._conn.close()
            except Exception:
                pass


def test_cold_path_pins_in_source():
    store = (ROOT / "src/ai/conversation_store.py").read_text(
        encoding="utf-8")
    chat = (ROOT / "src/gateway/chat.py").read_text(
        encoding="utf-8")
    assert "database-93f7294584b1" in store
    assert "database-93f7294584b1" in chat
    assert "def has_rows_bulk" in store
    assert "has_rows_bulk" in chat
    # Warmup exercises the list read path, and the baseline
    # discloses whether warmup finished before the first list
    # (cold-path attribution, not hidden in p95).
    assert "probe_limit=50" in chat
    script_text = (ROOT / "scripts/acceptance"
                   / "session_scale_baseline.py").read_text(
                       encoding="utf-8")
    assert "bg_before_list" in script_text
    assert "bg_status=" in script_text
    # Steady gate untouched.
    script = (ROOT / "scripts/acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    assert "SLOW_THRESHOLD_MS = 2000.0" in script


def test_reregister_noop_skips_write_cold_mount(tmp_path):
    """database-3ad5ed52bcf7: first mount read per session
    re-registered an entity backfill already created, paying
    upsert+FULL commit for an updated_at bump alone."""
    store = _store(tmp_path)
    row = store.register_chat_session(
        "jarvis-owner-s1", "owner", source="gateway")
    before = store._conn.execute(
        "SELECT * FROM chat_sessions WHERE session_id = ?",
        ("jarvis-owner-s1",)).fetchone()
    seen = []
    store._conn.set_trace_callback(seen.append)
    try:
        again = store.register_chat_session(
            "jarvis-owner-s1", "owner", source="gateway")
    finally:
        store._conn.set_trace_callback(None)
    assert not any("INSERT" in sql for sql in seen), seen
    after = store._conn.execute(
        "SELECT * FROM chat_sessions WHERE session_id = ?",
        ("jarvis-owner-s1",)).fetchone()
    assert after == before  # updated_at not bumped, row intact
    assert again["session_id"] == row["session_id"] == "jarvis-owner-s1"
    assert again["owner_principal"] == "owner"
    assert again["source"] == "gateway"


def test_reregister_fill_and_title_still_write(tmp_path):
    store = _store(tmp_path)
    store.register_chat_session("jarvis-owner-s2")
    # Owner + source fill is a real change: still writes.
    filled = store.register_chat_session(
        "jarvis-owner-s2", "owner", source="gateway")
    assert filled["owner_principal"] == "owner"
    assert filled["source"] == "gateway"
    # Explicit title change still writes.
    titled = store.register_chat_session(
        "jarvis-owner-s2", "owner", title="新标题",
        source="gateway")
    assert titled["title"] == "新标题"
    assert titled["title_source"] == "user"
    # Space mismatch still fails closed on a would-be no-op.
    store.register_chat_session(
        "jarvis-owner-s3", "owner", space_id="space-a",
        source="gateway")
    from src.ai.conversation_store import ChatSessionSpaceMismatch
    try:
        store.register_chat_session(
            "jarvis-owner-s3", "owner", space_id="space-b",
            source="gateway")
    except ChatSessionSpaceMismatch:
        pass
    else:
        raise AssertionError("space mismatch must fail closed")


def test_warmup_mount_probe_and_pins(tmp_path, monkeypatch):
    from src.ai import conversation_store as cs
    from src.gateway import chat

    db = tmp_path / "warm2.db"
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(db))
    monkeypatch.setenv("JARVIS_SEARCH_INDEX_WARMUP", "0")
    calls = []
    real_page = cs.ConversationStore.load_message_page

    def spy(self, principal_id, thread_id, page_size=50, **kw):
        calls.append((principal_id, thread_id, page_size))
        return real_page(self, principal_id, thread_id,
                         page_size=page_size, **kw)

    monkeypatch.setattr(
        cs.ConversationStore, "load_message_page", spy)
    saved = cs._conversation_store
    cs._conversation_store = None
    try:
        chat.warmup()
        assert calls == [("jarvis-__warmup__", "__warmup__", 1)]
        # Probe wrote no session row and no turn.
        store = cs._conversation_store
        assert store._conn.execute(
            "SELECT COUNT(*) FROM chat_sessions").fetchone()[0] == 0
        assert store._conn.execute(
            "SELECT COUNT(*) FROM conversation_turns"
        ).fetchone()[0] == 0
    finally:
        warmed = cs._conversation_store
        cs._conversation_store = saved
        if warmed is not None and warmed is not saved:
            try:
                warmed._conn.close()
            except Exception:
                pass
    store_text = (ROOT / "src/ai/conversation_store.py").read_text(
        encoding="utf-8")
    chat_text = (ROOT / "src/gateway/chat.py").read_text(
        encoding="utf-8")
    assert "database-3ad5ed52bcf7" in store_text
    assert "database-3ad5ed52bcf7" in chat_text
    assert "skip_noop=True" in store_text
    script = (ROOT / "scripts/acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    assert "SLOW_THRESHOLD_MS = 2000.0" in script


def test_warmup_imports_overlap_store_probes(monkeypatch):
    """database-8f41da3e0bf1: chat_step 1847.3ms run
    53303764871 ran heavy jarvis/model_router imports and
    store construction+probes strictly in series. The import
    half must overlap the store half: here the jarvis import
    blocks until the list probe runs -- serial warmup would
    stall the full timeout, overlapped warmup completes."""
    import builtins
    import threading
    import time

    from src.ai import conversation_store as cs
    from src.gateway import chat

    monkeypatch.setenv("JARVIS_SEARCH_INDEX_WARMUP", "0")
    probe_ran = threading.Event()
    import_waited = []

    class _FakeStore:
        def list_session_ids(self, principal, known, legacy, **kw):
            probe_ran.set()
            return []

        def load_message_page(self, *args, **kwargs):
            return {}

    saved = cs._conversation_store
    cs._conversation_store = _FakeStore()
    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None,
                    fromlist=(), level=0):
        if name == "src.ai.jarvis":
            import_waited.append(probe_ran.wait(timeout=10))
            return real_import(name, globals, locals, fromlist, level)
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(chat, "__import__", fake_import,
                        raising=False)
    try:
        started = time.perf_counter()
        chat.warmup()
        elapsed = time.perf_counter() - started
    finally:
        cs._conversation_store = saved
    assert import_waited == [True]
    assert elapsed < 10


def test_warmup_import_failure_still_fails_step(monkeypatch):
    """Overlap must not swallow import failure: the step
    joins the import thread and re-raises, so /v1/startup
    background.errors still surfaces a broken chat chain."""
    import builtins

    from src.ai import conversation_store as cs
    from src.gateway import chat

    monkeypatch.setenv("JARVIS_SEARCH_INDEX_WARMUP", "0")

    class _FakeStore:
        def list_session_ids(self, principal, known, legacy, **kw):
            return []

        def load_message_page(self, *args, **kwargs):
            return {}

    saved = cs._conversation_store
    cs._conversation_store = _FakeStore()
    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None,
                    fromlist=(), level=0):
        if name == "src.ai.jarvis":
            raise ImportError("boom-jarvis")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(chat, "__import__", fake_import,
                        raising=False)
    try:
        try:
            chat.warmup()
        except ImportError as exc:
            assert "boom-jarvis" in str(exc)
        else:
            raise AssertionError("import failure must propagate")
    finally:
        cs._conversation_store = saved


def test_chat_step_cold_pins_in_source():
    chat_text = (ROOT / "src/gateway/chat.py").read_text(
        encoding="utf-8")
    store_text = (ROOT / "src/ai/conversation_store.py").read_text(
        encoding="utf-8")
    assert "database-8f41da3e0bf1" in chat_text
    assert "database-8f41da3e0bf1" in store_text
    assert "jarvis-chat-warmup-imports" in chat_text
    assert "chat warmup breakdown" in chat_text
    assert "executemany" in store_text
    script = (ROOT / "scripts/acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    assert "SLOW_THRESHOLD_MS = 2000.0" in script


def test_space_backfill_skips_jarvis_only(tmp_path, monkeypatch):
    """database-8f41da3e0bf1: space backfill inside store
    construction imported company_space.store even when
    every NULL-space session is jarvis-owned (stays NULL by
    contract). A jarvis binding in the mapping must not
    fill it, and a bot-owned row still fills."""
    import sys
    import types

    store = _store(tmp_path)
    store.register_chat_session("jarvis-owner-s1", "owner")
    fake = types.ModuleType("src.company_space")
    fake.bot_space_map_if_exists = lambda: {"jarvis": "space-x"}
    monkeypatch.setitem(sys.modules, "src.company_space", fake)
    assert store.backfill_chat_session_space_ids() == 0
    row = store._conn.execute(
        "SELECT space_id FROM chat_sessions"
        " WHERE session_id = 'jarvis-owner-s1'").fetchone()
    assert row[0] is None
    # Bot-owned NULL-space row still consults the mapping.
    store._conn.execute(
        "INSERT INTO chat_sessions (session_id, agent_id,"
        " owner_principal, title, archived, created_at,"
        " updated_at) VALUES ('jarvis-owner-workbench-bot-a',"
        " 'bot-a', 'owner', '', 0, 1.0, 1.0)")
    store._conn.commit()
    fake.bot_space_map_if_exists = lambda: {"bot-a": "space-a"}
    assert store.backfill_chat_session_space_ids() == 1
    row = store._conn.execute(
        "SELECT space_id FROM chat_sessions"
        " WHERE session_id = 'jarvis-owner-workbench-bot-a'"
    ).fetchone()
    assert row[0] == "space-a"


def test_chat_breakdown_pins_in_source():
    main_text = (ROOT / "src/gateway/main.py").read_text(
        encoding="utf-8")
    profile_text = (
        ROOT / "src/gateway/startup_profile.py").read_text(
            encoding="utf-8")
    script = (ROOT / "scripts/acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    workflow = (
        ROOT / ".github/workflows"
        / "session-scale-baseline.yml").read_text(
            encoding="utf-8")
    assert "database-8f41da3e0bf1" in main_text
    assert "database-8f41da3e0bf1" in profile_text
    assert "chat_breakdown=" in script
    assert "chat_step_detail" in script
    assert '"src/gateway/main.py"' in workflow
    assert '"src/gateway/startup_profile.py"' in workflow


def test_list_probe_limit_bounds_warmup(tmp_path):
    """database-8f41da3e0bf1: probes were 1745.3ms of
    chat_step 1941.2ms run 53307722604 (imports 176.3ms,
    store 187.2ms) because the list probe pre-judged all
    1000 persisted keys. probe_limit bounds it to a page;
    full list semantics unchanged, garbage limit = full."""
    store = _store(tmp_path)
    _seed_turns(store, [
        (f"jarvis-owner-s{i:02d}", 1, 100.0 + i, "owner")
        for i in range(20)])
    full = store.list_session_ids(None, [], True)
    assert len(full) == 20
    bounded = store.list_session_ids(
        None, [], True, probe_limit=5)
    assert bounded == full[:5]
    for garbage in (0, -1, "5", 5.0, True, None):
        assert store.list_session_ids(
            None, [], True, probe_limit=garbage) == full


def test_prejudge_chunks_warm_memo_semantics_unchanged(tmp_path):
    """database-8f41da3e0bf1 QG rework: bounded probe moved
    cold judgement to list_warmup 2160.3ms run 53309114087.
    prejudge_session_ids warms the judgement memo chunk by
    chunk; full list result identical, garbage bounds no-op,
    garbage rows still filtered by the real list."""
    store = _store(tmp_path)
    _seed_turns(store, [
        (f"jarvis-owner-cont{i:03d}", 1, 100.0 + i, "owner")
        for i in range(120)] + [
        ("jarvis-['evil']", 1, 1.0, "owner"),
        ("not-jarvis-x", 1, 2.0, "owner")])
    assert store.prejudge_session_ids(0, 25) == 25
    assert store.prejudge_session_ids(25, 25) == 25
    assert store.prejudge_session_ids(100, 25) == 22
    assert store.prejudge_session_ids(122, 25) == 0
    for bad in ((-1, 25), (0, 0), (0, -1), ("0", 25),
                (0, "25"), (True, 25), (0, True), (None, None)):
        assert store.prejudge_session_ids(*bad) == 0
    full = store.list_session_ids(None, [], True)
    assert len(full) == 120
    assert "owner-cont000" in full
    assert not any("evil" in sid for sid in full)
    # Memo really warmed: re-judging a pre-judged rest hits.
    from src.common.session_value import _chat_session_id_cached
    before = _chat_session_id_cached.cache_info().hits
    store.list_session_ids(None, [], True)
    assert _chat_session_id_cached.cache_info().hits > before


def test_list_continuation_nonblocking_single_flight():
    """Continuation must not block warmup/chat_step and must
    not duplicate: while one chunk loop is stuck, a second
    start is refused; after release it drains and a fresh
    start is accepted again."""
    import threading
    import time

    from src.gateway import chat

    entered = threading.Event()
    release = threading.Event()
    offsets = []

    class _FakeStore:
        def prejudge_session_ids(self, offset, limit):
            offsets.append(offset)
            entered.set()
            release.wait(timeout=10)
            return 0

    store = _FakeStore()
    started = time.perf_counter()
    assert chat._start_list_continuation(store) is True
    assert time.perf_counter() - started < 2
    assert entered.wait(timeout=10)
    assert offsets == [50]
    assert chat._start_list_continuation(store) is False
    release.set()
    deadline = time.perf_counter() + 10
    while chat._LIST_CONTINUATION_RUNNING:
        assert time.perf_counter() < deadline
        time.sleep(0.01)
    # Stub store without the face: skipped, never raises.
    assert chat._start_list_continuation(object()) is False
    chat_text = (ROOT / "src/gateway/chat.py").read_text(
        encoding="utf-8")
    assert "jarvis-session-list-continuation" in chat_text
    assert "list_continuation_started" in chat_text
    main_text = (ROOT / "src/gateway/main.py").read_text(
        encoding="utf-8")
    assert "list_continuation=" in main_text


def test_mount_warmup_second_no_wasted_space_resolve(tmp_path, monkeypatch):
    """database-4414b21df1d4: mount_warmup 1167.4ms run
    53311418224 (chat_step 352.0/list_warmup 492.9 double-low
    must stay). Bot-space resolution ran on every register
    before the existing-row read, yet it only fills a NULL
    binding: jarvis agent is None by definition and a bound
    row keeps its space. Resolve only when a fill is possible;
    bot-owned NULL-space rows still resolve and fill."""
    import sys
    import types

    store = _store(tmp_path)
    calls = []
    fake = types.ModuleType("src.company_space")

    def _resolve(bot_id):
        calls.append(bot_id)
        return {"bot-a": "space-a"}.get(bot_id)

    fake.resolve_bot_space = _resolve
    monkeypatch.setitem(sys.modules, "src.company_space", fake)
    # jarvis agent: never resolves, space stays NULL.
    store.register_chat_session("jarvis-owner-s1", "owner")
    store.register_chat_session_light(
        "jarvis-owner-s1", "owner", source="gateway")
    assert calls == []
    row = store.get_chat_session("jarvis-owner-s1")
    assert row["space_id"] is None
    # Bot-owned new row: resolves once and fills.
    store.register_chat_session(
        "jarvis-owner-workbench-bot-a", "owner")
    assert calls == ["bot-a"]
    row = store.get_chat_session("jarvis-owner-workbench-bot-a")
    assert row["space_id"] == "space-a"
    # Already-bound row: no re-resolve, binding kept.
    store.register_chat_session(
        "jarvis-owner-workbench-bot-a", "owner")
    assert calls == ["bot-a"]
    # Explicit mismatched space still fails closed first.
    import pytest

    from src.ai.conversation_store import ChatSessionSpaceMismatch
    with pytest.raises(ChatSessionSpaceMismatch):
        store.register_chat_session_light(
            "jarvis-owner-workbench-bot-a", "owner",
            space_id="space-b")


def test_mount_warmup_second_light_register_touch_semantics(tmp_path):
    """Light faces keep exact semantics: register creates and
    fills, touch persists synchronously, ended/Space-mismatch
    touch updates zero rows, bare-id touch falls back to the
    full face (suffix resolution + not-found refusal)."""
    import pytest

    from src.ai.conversation_store import ConversationStoreError

    store = _store(tmp_path)
    store.register_chat_session_light(
        "jarvis-owner-s1", "owner", source="gateway")
    row = store.get_chat_session("jarvis-owner-s1")
    assert row is not None and row["source"] == "gateway"
    assert row["activity_at"] == 0
    assert store.touch_session_activity_light(
        "jarvis-owner-s1", description="chat",
        provenance="gateway") is True
    row = store.get_chat_session("jarvis-owner-s1")
    assert row["activity_at"] > 0
    assert row["activity_label"] == "chat"
    # Space mismatch: zero rows, activity untouched.
    before = row["activity_at"]
    assert store.touch_session_activity_light(
        "jarvis-owner-s1", ts=before + 100,
        space_id="space-b") is False
    assert store.get_chat_session(
        "jarvis-owner-s1")["activity_at"] == before
    # Ended: zero rows.
    store.end_session("jarvis-owner-s1", "user_closed")
    assert store.touch_session_activity_light(
        "jarvis-owner-s1", ts=before + 200) is False
    assert store.get_chat_session(
        "jarvis-owner-s1")["activity_at"] == before
    # Bare id with unique suffix falls back and touches.
    store.register_chat_session_light("jarvis-owner-s2", "owner")
    assert store.touch_session_activity_light(
        "s2", description="chat") is True
    assert store.get_chat_session(
        "jarvis-owner-s2")["activity_at"] > 0
    # Unknown bare id keeps the full-face refusal.
    with pytest.raises(ConversationStoreError):
        store.touch_session_activity_light("nope")


def test_mount_warmup_second_gateway_prefers_light_faces():
    """Gateway register discards both rows: it must call the
    light faces when present and keep stub-store fallback."""
    chat_text = (ROOT / "src/gateway/chat.py").read_text(
        encoding="utf-8")
    store_text = (ROOT / "src/ai/conversation_store.py").read_text(
        encoding="utf-8")
    assert "database-4414b21df1d4" in chat_text
    assert "database-4414b21df1d4" in store_text
    assert "register_chat_session_light" in chat_text
    assert "touch_session_activity_light" in chat_text
    script = (ROOT / "scripts/acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    assert "SLOW_THRESHOLD_MS = 2000.0" in script


def test_list_warmup_canonical_id_gate_equivalence():
    """list_warmup margin (database-0fdfe311e9cc): run
    53318820989 list_warmup 1929.1ms bg pending -- first
    list paid full cold judgement of 1000 unique rests.
    Canonical ids take the gate with the identical verdict;
    labelled/reserved/windows/leet/long-digit spellings
    keep the full authority judgement and its refusal."""
    from src.common.session_value import (
        _canonical_list_id, chat_session_id_or_none,
        session_id_or_none)

    for ok in (
            "default", "session-0000", "owner-session-0000",
            "owner-session-0999", "jarvis-owner-session-0000",
            "alice-chat", "team-sales-2027", "bot1", "chat2",
            "agent-bot", "machine-room", "workbench-a1",
            "ab-cd-ef-gh-12345678"):
        assert _canonical_list_id(ok), ok
        assert session_id_or_none(ok) == ok
        assert chat_session_id_or_none(ok) == ok
    # Scale rests: every sampled rest keeps its verdict.
    for i in range(0, 1000, 37):
        rest = f"owner-session-{i:04d}"
        assert chat_session_id_or_none(rest) == rest
    for refused in (
            "none", "null", "undefined", "global-legacy",
            "unassigned", "con", "com1", "lpt9", "nu11",
            "password-1", "token-123", "secret-123",
            "mobile-1234", "api-key-12", "bearer-123",
            "auth-123456", "session-a1b2c3d4e5f6",
            "a-13800138000", "x-4111111111111111",
            "s3ssion-1234", "owner-sessi0n-0000",
            "weekly9099-chat3196-80449872"):
        assert not _canonical_list_id(refused), refused
        assert session_id_or_none(refused) is None, refused
    # Non-canonical spellings still canonicalise/judge
    # below the gate (no second identity from the gate).
    assert session_id_or_none("  default  ") == "default"
    assert session_id_or_none("ＤＥＦＡＵＬＴ") == "DEFAULT"
    # Gate is wired in the session authority, gate number
    # in the acceptance script unchanged.
    text = (ROOT / "src/common/session_value.py").read_text(
        encoding="utf-8")
    assert "database-0fdfe311e9cc" in text
    assert "_canonical_list_id(value)" in text
    script = (ROOT / "scripts/acceptance"
              / "session_scale_baseline.py").read_text(
                  encoding="utf-8")
    assert "SLOW_THRESHOLD_MS = 2000.0" in script
