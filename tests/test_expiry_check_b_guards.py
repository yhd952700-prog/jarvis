"""Expiry residual b guards: HIPAA BAA, external ready, knowledge."""
import math
import time

from src.ai.external_requests import _expire_stale_ready
from src.ai.knowledge.service import _normalize_expiry, expiry_state
from src.compliance.hipaa import BaaManager


def _baa():
    m = BaaManager()
    return m, m.create_baa("Acme", "vendor", [], ["svc"])


def test_sign_baa_garbage_refused_no_mutate():
    m, b = _baa()
    now = time.time()
    for eff, exp in [(now, None), (now, math.inf), ("x", now + 9),
                     (now, str(now + 9)), (True, True),
                     (now, ["secret"]), (now + 100, now),
                     (math.nan, now + 9)]:
        assert m.sign_baa(b.baa_id, eff, exp) is False
        assert b.expiration_date is None
    assert m.sign_baa(b.baa_id, now - 10, now + 86400) is True


def test_baa_reads_tampered_rows_no_crash():
    m, b = _baa()
    now = time.time()
    assert m.sign_baa(b.baa_id, now - 10, now + 86400)
    b.effective_date = "x"
    assert m.get_active_baas() == []
    assert m.has_baa("Acme") is False
    b.effective_date = now - 10
    b.expiration_date = str(now + 86400)
    assert m.get_expiring_baas() == []
    for days in ["30", None, math.nan, -5, True, 10 ** 18]:
        assert m.get_expiring_baas(days) == []


def test_external_future_or_garbage_ready_expires():
    now = time.time()
    for ready in [now + 10 * 365 * 86400, str(now), True, [now]]:
        st = {"requests": [{"status": "ready_to_send", "ready_at": ready,
                            "lines": [1], "approval_id": "a",
                            "flags": []}]}
        assert _expire_stale_ready(st, now) == 1
    st = {"requests": [{"status": "ready_to_send", "ready_at": now - 60,
                        "lines": [1], "approval_id": "a", "flags": []}]}
    assert _expire_stale_ready(st, now) == 0


def test_knowledge_expiry_state_garbage():
    assert expiry_state("garbage", 7)[0] == "expired"
    assert expiry_state(["2999"], 7)[0] == "expired"
    assert expiry_state(123, 7)[0] == "expired"
    assert expiry_state(None, 7) == ("none", None)
    assert expiry_state("", 7) == ("none", None)
    for notice in ["x", None, math.nan, True, -1, 10 ** 9]:
        state, days = expiry_state("2999-01-01", notice)
        assert state in ("ok", "expiring") and days > 0


def test_knowledge_normalize_expiry_shapes():
    assert _normalize_expiry("") is None
    assert _normalize_expiry(None) is None
    assert _normalize_expiry("2026-12-19") == "2026-12-19T23:59:59"
    for bad in [20260101, 0, False, ["2026-01-01"], {"x": 1}]:
        try:
            _normalize_expiry(bad)
        except Exception:
            pass
        else:
            raise AssertionError(f"accepted {bad!r}")
