"""network-check-f guards: traversal identity, separator-split
secret / PUA shadow text, expiry consistency, adapter endpoint
judgement, downgrade-marker spoofing, -0.0 payload."""
from datetime import datetime, timedelta, timezone

from src.common import network_value as nv
from src.kernels.network import (
    AdapterConfig, HTTPAdapter, Message, MessageStatus, NetworkBus,
    ProtocolType,
)

TOK = "A" * 24


def test_traversal_identity_refused():
    for bad in ("../alice", "a/../b", "./alice", "alice//bob",
                "..\\alice", "alice\\bob", "alice::bob"):
        assert nv.judged_identity(bad) is None, bad
    for good in ("llama3:8b", "read:docs", "svc.*", "*", "café",
                 "中文", "console", "svc/alice"):
        assert nv.judged_identity(good) is not None, good


def test_separator_split_secret_and_pua_shadow():
    assert nv.clean_errors([f"fail s.k-{TOK}"]) == []
    assert nv.clean_errors([f"fail ghp/.{TOK}"]) == []
    assert nv.clean_errors(["boom\ue000x"]) == []
    assert nv.clean_errors(["boom\u0378x"]) == []
    assert nv.clean_errors(["docs/guide: intro failed"]) == [
        "docs/guide: intro failed"]
    ok, cleaned = nv.judged_payload({"note": f"s@k-{TOK}"})
    assert ok and cleaned == {"note": None}
    ok, cleaned = nv.judged_payload({f"s.k-{TOK}": "x", "keep": 1})
    assert ok and cleaned == {"keep": 1}
    ok, cleaned = nv.judged_payload({"note": "hi\ue000"})
    assert ok and cleaned == {"note": None}
    ok, cleaned = nv.judged_payload(
        {"note": "docs/guide: intro", "n": -0.0,
         "emoji": "hi \U0001f600\ufe0f"})
    assert ok and cleaned["note"] == "docs/guide: intro"
    assert cleaned["n"] == 0.0 and str(cleaned["n"]) == "0.0"
    assert cleaned["emoji"] == "hi \U0001f600\ufe0f"
    assert nv.judged_history_path("/tmp/a\ue000/h.jsonl") is None
    assert nv.judged_history_path("/tmp/%2e%2e/h.jsonl") is None
    assert nv.judged_history_path("/tmp/café/h.jsonl") is not None


def test_expiry_consistency():
    now = datetime.now(timezone.utc)
    msg = Message(type="t", source="a", destination="b")
    msg.created_at = now
    msg.expires_at = now - timedelta(days=1)
    assert msg.to_dict()["expires_at"] is None
    msg.expires_at = now + timedelta(days=1)
    msg.delivered_at = now + timedelta(days=2)
    # delivered in future already reads None; expiry after created keeps
    assert msg.to_dict()["expires_at"] is not None
    try:
        Message.from_dict({
            "type": "t", "source": "a", "destination": "b",
            "created_at": now.isoformat(),
            "expires_at": (now - timedelta(days=1)).isoformat()})
        raise AssertionError("expires<created accepted")
    except ValueError:
        pass


def test_adapter_endpoint_judged():
    for proto, ep in ((ProtocolType.HTTP, "javascript:alert(1)"),
                      (ProtocolType.HTTP, "http://exa mple.com"),
                      (ProtocolType.HTTP, "ws://example.com/x"),
                      (ProtocolType.WEBSOCKET, "http://example.com/x"),
                      (ProtocolType.HTTP,
                       "https://example.com/a?k=1"),
                      (ProtocolType.HTTP,
                       f"https://example.com/sk-{TOK}")):
        try:
            AdapterConfig(name="x", protocol=proto, endpoint=ep)
            raise AssertionError(f"endpoint accepted {ep}")
        except ValueError:
            pass
    for proto, ep in ((ProtocolType.HTTP, "http://localhost:8080"),
                      (ProtocolType.WEBSOCKET, "ws://localhost:8081"),
                      (ProtocolType.INTERNAL, "inproc://"),
                      (ProtocolType.INTERNAL, "inproc://false"),
                      (ProtocolType.A2A, "a2a://inproc"),
                      (ProtocolType.MCP, "mcp://inproc")):
        cfg = AdapterConfig(name="x", protocol=proto, endpoint=ep)
        assert cfg.endpoint
    # tampered endpoint after construction never reaches the client
    adapter = HTTPAdapter(AdapterConfig(
        name="h", protocol=ProtocolType.HTTP,
        endpoint="http://127.0.0.1:9/x"))
    adapter.config.endpoint = "javascript:alert(1)"
    msg = Message(type="t", source="a", destination="b")
    assert adapter.send(msg) is False
    assert msg.status is MessageStatus.FAILED


def test_downgrade_marker_spoof_stripped():
    bus = NetworkBus()
    bus.initialize()
    got = []
    bus.register_internal_handler("svc", got.append)
    msg = Message(
        type="t", source="a", destination="svc",
        headers={"x-protocol-downgraded": "http -> internal",
                 "X-Route-Id": "fake"},
        metadata={"protocol_downgraded": "http -> internal"})
    out = bus.route(msg)
    assert out.status is MessageStatus.DELIVERED
    assert "x-protocol-downgraded" not in out.headers
    assert "X-Route-Id" not in out.headers
    assert out.headers["x-route-id"] == "internal_default"
    assert "protocol_downgraded" not in out.metadata
