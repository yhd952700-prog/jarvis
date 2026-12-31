"""network-check-d guards: shadow/invisible/split-secret/consistency.

network first (bus), b (remote verdict), c (exact/secret/unbounded),
egress a-c, lan/proxy/httpx surfaces are not redone. Probes were
temp-dir only with a fake secret.
"""
import unicodedata
from datetime import datetime, timedelta, timezone

import pytest

from src.common import network_value as nv
from src.kernels.network import (
    Message, MessageStatus, NetworkBus, ProtocolType, Route,
)

SECRET = "sk-" + "A" * 32
SPLIT = "sk- " + "A" * 32


def test_identity_shadow_invisible_split_secret():
    assert nv.judged_identity(unicodedata.normalize("NFD", "café")) == "café"
    assert nv.judged_identity("a\u00a0b") == nv.judged_identity("a b") == "a b"
    for bad in ("a\u034fb", "a\ufe0fb", "a\U000e0041b", "a\ufdd0b",
                "\u0301", "\u200d", SPLIT, "sk-\u00a0" + "A" * 32):
        assert nv.judged_identity(bad) is None, repr(bad)
    # legitimate ZWNJ/ZWJ names and wildcard patterns survive
    assert nv.judged_identity("family \U0001f468\u200d\U0001f469")
    assert nv.judged_identity("svc.*") == "svc.*"
    with pytest.raises(ValueError):
        Message(destination=SPLIT)
    bus = NetworkBus()
    seen = []
    bus.register_internal_handler("a b", seen.append)
    out = bus.send(type="t", content="hi", source="s",
                   destination="a\u00a0b")
    assert out.status is MessageStatus.DELIVERED and len(seen) == 1


def test_handlers_routes_canonical_dedupe_and_limit_cap():
    handlers = nv.clean_handlers({
        "a\u00a0b": lambda m: 1, "a b": lambda m: 2,
        unicodedata.normalize("NFD", "café"): lambda m: 3,
        "café": lambda m: 4})
    assert sorted(handlers) == ["a b", "café"]
    r1 = Route(id="r", pattern="*", protocol=ProtocolType.INTERNAL,
               adapter="internal", priority=5)
    r2 = Route(id="r\u00a0", pattern="*", protocol=ProtocolType.INTERNAL,
               adapter="internal", priority=1)
    # tampered shadow id canonicalizes to the same route identity
    r2.__dict__["id"] = "r"
    assert nv.clean_routes([r1, r2], Route, ProtocolType) == [r1]
    assert nv.judged_limit(10 ** 9, cap=10 ** 30) == nv.MAX_HISTORY
    assert nv.judged_limit(5, cap=-1) == 0
    assert nv.judged_limit(5, cap="x") == 0


def test_errors_and_history_path_shadow_secret():
    errors = nv.clean_errors([SECRET, SPLIT, "err\u034fx", "plain error"])
    assert errors == ["plain error"]
    assert nv.judged_history_path("/tmp/a\u034f.json") is None
    assert nv.judged_history_path("CON.json") is None
    assert nv.judged_history_path("/tmp/x.json\u00a0") is None
    assert nv.judged_history_path("/tmp/my hist.json") == "/tmp/my hist.json"


def test_payload_total_budget_and_split_secret_strip():
    ok, _ = nv.judged_payload(["x" * 900000] * 5)
    assert ok is False
    ok, cleaned = nv.judged_payload(
        {"note": SPLIT, "ok": "hi", "a\u034fb": 1,
         unicodedata.normalize("NFD", "café"): 2, "café": 3})
    assert ok is True
    assert cleaned == {"note": None, "ok": "hi", "café": 2}
    assert SECRET not in repr(cleaned) and SPLIT not in repr(cleaned)


def test_projection_future_inconsistent_stamps_and_retry():
    now = datetime.now(timezone.utc)
    msg = Message(destination="b")
    msg.__dict__.update(
        created_at=now + timedelta(days=3650),
        sent_at=now - timedelta(days=1),
        delivered_at=now - timedelta(days=2),
        expires_at=now - timedelta(days=3),
        retry_count=99, max_retries=3)
    projected = msg.to_dict()
    assert projected["created_at"] is None
    assert projected["delivered_at"] is None
    assert projected["retry_count"] == 3
    with pytest.raises(ValueError):
        Message.from_dict({
            "destination": "b",
            "created_at": (now + timedelta(days=3650)).isoformat()})
    # legitimate round-trip survives
    good = Message(destination="b", content={"ok": 1})
    loaded = Message.from_dict(good.to_dict())
    assert loaded.destination == "b" and loaded.content == {"ok": 1}
