"""preview-check guards: preview residual shapes fail-closed (2026-12-26).

web-check already judged ``preview_server`` itself; these guards cover
the residual preview faces around it: the local preview tool wrappers,
the transmission preview notice, and the model discovery preview echo.
"""
from types import SimpleNamespace

from src.ai.tools_local import _make_preview_tools


def test_preview_tool_garbage_rejected_without_repr(tmp_path):
    (tmp_path / "index.html").write_text("hi", encoding="utf-8")
    start, stop = _make_preview_tools(str(tmp_path))
    for kw in (
        {"root": {"token": "SECRET1"}},
        {"directory": ["SECRET2"]},
        {"entry": ["SECRET3"]},
        {"path": {"token": "SECRET4"}},
        {"entry": 123},
        {"entry": "index.html", "idle_seconds": True},
        {"entry": "index.html", "idle_seconds": "nan"},
        {"entry": "index.html", "idle_seconds": float("inf")},
        {"entry": "index.html", "idle_seconds": {"token": "SECRET5"}},
        {"entry": "index.html", "idle_seconds": 10 ** 18},
    ):
        result = start(**kw)
        assert result["success"] is False, kw
        assert "SECRET" not in str(result), kw
    for kw in (
        {"handle": ["SECRET6"]},
        {"id": {"token": "SECRET7"}},
        {"handle": 123},
        {"handle": "bad\x00id"},
    ):
        result = stop(**kw)
        assert result["success"] is False, kw
        assert "SECRET" not in str(result), kw
        assert result.get("stopped_all") is not True, kw


def test_preview_stop_explicit_empty_handle_never_stops_all(tmp_path):
    _start, stop = _make_preview_tools(str(tmp_path))
    for kw in ({"handle": ""}, {"handle": "   "}, {"handle": []},
               {"preview_id": 0}, {"id": False}):
        result = stop(**kw)
        assert result["success"] is False, kw
        assert result.get("stopped_all") is not True, kw
    # No handle at all keeps the documented stop-all semantics.
    result = stop()
    assert result["success"] is True
    assert result["stopped_all"] is True


def test_transmission_preview_shapes_judged(monkeypatch):
    from src.gateway import a3s
    from src.gateway.e11_capabilities import (
        TransmissionPreviewRequest,
        transmission_preview,
    )

    monkeypatch.setattr(
        a3s, "list_custom_endpoints",
        lambda owner: [
            "garbage",
            {"id": ["SECRET"], "name": {"token": "SECRET"},
             "base_url": "https://custom.example.com/v1"},
        ],
    )
    ctx = SimpleNamespace(principal="u1")
    # Control characters in host never ride into the notice.
    result = transmission_preview(
        ctx, TransmissionPreviewRequest(host="api.openai.com\nSECRET"))
    assert result["host"] == ""
    assert "SECRET" not in str(result)
    assert result["registered_in_egress_registry"] is False
    # Huge message_chars is capped, not echoed verbatim.
    result = transmission_preview(
        ctx, TransmissionPreviewRequest(host="x.com",
                                        message_chars=10 ** 30))
    assert 0 <= result["message_chars"] <= 10_000_000
    # Custom endpoint garbage fields are cleaned on read.
    result = transmission_preview(
        ctx, TransmissionPreviewRequest(host="custom.example.com"))
    assert result["custom_endpoint"] is not None
    assert "SECRET" not in str(result)
    # Tampered payload (model_construct) never repr-rides or crashes.
    payload = TransmissionPreviewRequest.model_construct(
        host=["SECRET"], provider={"token": "SECRET"}, model=123,
        message_chars="x", include_history="false",
        include_knowledge=1, include_memory=None)
    result = transmission_preview(ctx, payload)
    assert result["host"] == ""
    assert result["provider"] == "" and result["model"] == ""
    assert result["message_chars"] == 0
    assert "SECRET" not in str(result)
    # Only a real True counts as an include flag.
    assert "最近对话" not in result["will_send"]
    assert "知识片段" not in result["will_send"]


def test_discover_preview_echo_never_carries_credentials(monkeypatch):
    import src.gateway.model_hub_api as mh

    monkeypatch.setattr(mh, "require_owner_admin", lambda ctx: None)
    seen = {}

    def fake_discover(**kw):
        seen.update(kw)
        return {"ok": True, "models": []}

    monkeypatch.setattr(mh._discovery, "discover_models", fake_discover)
    ctx = SimpleNamespace(principal="u1")
    body = mh.DiscoverPreview(
        adapter_type="openai_compatible",
        base_url="https://user:SECRET@api.example.com/v1?api_key=SECRET2#x")
    result = mh.discover_preview(body, ctx)
    assert result["base_url"] == "https://api.example.com/v1"
    assert "SECRET" not in str(result)
    # Clean base_url echo is preserved verbatim (existing contract).
    body = mh.DiscoverPreview(base_url="https://proxy.example.com/v1")
    assert mh.discover_preview(body, ctx)["base_url"] == \
        "https://proxy.example.com/v1"
    # Tampered body never crashes and never repr-rides into discovery.
    body = mh.DiscoverPreview.model_construct(
        adapter_type=["SECRET"], protocol={"token": "SECRET"},
        base_url=["SECRET"], api_key="k")
    result = mh.discover_preview(body, ctx)
    assert "SECRET" not in str(result)
    assert "SECRET" not in str(seen)
    # Non-dict discovery result reads as honest failure, not a crash.
    monkeypatch.setattr(mh._discovery, "discover_models",
                        lambda **kw: ["SECRET"])
    result = mh.discover_preview(mh.DiscoverPreview(), ctx)
    assert result["models"] == []
    assert result["error"]["code"] == "invalid_discovery_result"
    assert "SECRET" not in str(result)
