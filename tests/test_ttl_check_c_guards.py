"""TTL residual guards c (ttl-check-c 20261227).

Chat dedup env NaN silently disabled the window / shrank the
idempotency TTL to 1s; tampered dedup entries with inf/container
TTL never expired or crashed prune; inbox dedupe rows with a
future/huge/container seen_at blocked replay forever and crashed
prune/warmup sorting.
"""
import math
import time


def test_chat_dedup_env_ttl_judged(monkeypatch):
    from src.gateway import chat

    for raw in ("nan", "inf", "-inf", "garbage", ""):
        monkeypatch.setenv("JARVIS_CHAT_DEDUP_WINDOW_SECONDS", raw)
        monkeypatch.setenv("JARVIS_CHAT_IDEMPOTENCY_TTL_SECONDS", raw)
        assert chat._dedup_window() == chat._DEDUP_WINDOW_DEFAULT
        assert chat._dedup_idempotency_ttl() == \
            chat._DEDUP_IDEMPOTENCY_TTL_DEFAULT
    monkeypatch.setenv("JARVIS_CHAT_DEDUP_WINDOW_SECONDS", "99999")
    monkeypatch.setenv("JARVIS_CHAT_IDEMPOTENCY_TTL_SECONDS", "99999999")
    assert chat._dedup_window() == 300.0
    assert chat._dedup_idempotency_ttl() == 86400.0
    monkeypatch.setenv("JARVIS_CHAT_DEDUP_WINDOW_SECONDS", "0")
    assert chat._dedup_window() == 0.0


def test_chat_dedup_entry_ttl_judged():
    from src.gateway import chat

    chat._dedup_entries.clear()
    try:
        for ttl in (math.nan, math.inf, -5, True, {"token": "secret"},
                    "false", 10 ** 18):
            entry, cached = chat._dedup_claim("g", ttl)
            assert entry is None and cached is None
            assert "g" not in chat._dedup_entries
        entry, _ = chat._dedup_claim("ok", 60)
        assert entry is not None and entry.ttl == 60
        # Tampered completed entries: garbage TTL/finished prunes,
        # never crashes, never pins forever.
        for key, ttl, finished in (
                ("inf", math.inf, time.monotonic() - 10 ** 9),
                ("nan", math.nan, time.monotonic() - 10 ** 9),
                ("box", {"token": "secret"}, time.monotonic()),
                ("fin", 60, {"token": "secret"})):
            bad = chat._DedupEntry(key, 60)
            bad.state = "completed"
            bad.ttl = ttl
            bad.finished_at = finished
            bad.payload = {"reply": "x"}
            chat._dedup_entries[key] = bad
        chat._prune_dedup(time.monotonic())
        for key in ("inf", "nan", "box", "fin"):
            assert key not in chat._dedup_entries
        assert "ok" in chat._dedup_entries
    finally:
        chat._dedup_entries.clear()


def test_inbox_dedupe_seen_at_judged(tmp_path, monkeypatch):
    from src.gateway import inbox_store as ib

    monkeypatch.setenv(ib.STORE_ENV, str(tmp_path / "inbox.json"))
    now = time.time()
    # Future/huge seen_at cannot block beyond one TTL from now:
    # prune normalizes it to now so the next write bounds it.
    rows = [{"key": "future", "seen_at": now + 10 ** 9, "ttl": 60,
             "state": "committed"},
            {"key": "huge", "seen_at": 1e30, "ttl": 60,
             "state": "committed"},
            {"key": "box", "seen_at": {"token": "secret"}, "ttl": 60,
             "state": "committed"},
            {"key": "old", "seen_at": now - 3600, "ttl": 60,
             "state": "committed"},
            {"key": "live", "seen_at": now - 10, "ttl": 60,
             "state": "committed"}]
    kept = {r["key"]: r for r in ib._prune_dedupe(rows, now)}
    assert "old" not in kept
    for key in ("future", "huge", "box"):
        assert kept[key]["seen_at"] == now
    assert kept["live"]["seen_at"] == now - 10
    # Over-cap prune with corrupt rows does not crash.
    many = [{"key": str(i), "seen_at": {"s": 1}, "ttl": 60,
             "state": "committed"}
            for i in range(ib._MAX_DEDUPE + 5)]
    assert len(ib._prune_dedupe(many, now)) <= ib._MAX_DEDUPE
    # Warmup returns judged numbers only.
    import json
    (tmp_path / "inbox.json").write_text(json.dumps(
        {"messages": [], "dedupe": rows}), encoding="utf-8")
    warm = dict((k, (s, t)) for k, s, t in ib.dedupe_warmup(now=now))
    assert warm["future"][0] == now
    assert warm["box"][0] == now
    assert "old" not in warm


def test_inbox_dedupe_now_judged(tmp_path, monkeypatch):
    from src.gateway import inbox_store as ib

    monkeypatch.setenv(ib.STORE_ENV, str(tmp_path / "inbox.json"))
    for bad_now in (math.nan, math.inf, {"token": "secret"}, "false",
                    True, 1e30):
        try:
            ib.claim_dedupe("k", ttl_seconds=60, now=bad_now)
        except ValueError as exc:
            assert "secret" not in str(exc)
        else:
            raise AssertionError(f"now={bad_now!r} accepted")
    assert ib.claim_dedupe("k", ttl_seconds=60) == "claimed"
    assert ib.claim_dedupe("k", ttl_seconds=60) == "duplicate"
