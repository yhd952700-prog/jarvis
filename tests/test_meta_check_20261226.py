# docs/META-CHECK-20261226.md
import httpx
import pytest

from src.integrations.approval_gate import WriteApprovalGate
from src.integrations.base_adapter import IntegrationConfig, IntegrationError
from src.integrations.meta_social_adapter import MetaSocialAdapter


def _meta(consumer=None, resolver=None, extra=None, transport=None,
          cfgkw=None):
    if consumer is not None:
        gate = WriteApprovalGate(consumer=consumer)
    else:
        gate = WriteApprovalGate(checker=lambda aid: "approved")
    cfg = IntegrationConfig(name="meta_social", base_url="",
                            extra=extra or {}, **(cfgkw or {}))
    adapter = MetaSocialAdapter(
        cfg, approval_gate=gate, transport=transport,
        token_resolver=resolver if resolver is not None else (
            lambda: {"access_token": "tok-1", "page_id": "111",
                     "ig_user_id": "999"}))
    adapter.calls = []

    def fake_request(method, path, data=None):
        adapter.calls.append((method, path, data))
        return {"id": "x1"}

    if transport is None:
        adapter._request = fake_request
    return adapter


def test_publish_ig_photo_single_consumption():
    consumed = []

    def consumer(op, aid):
        if consumed:
            return "denied_already_consumed"
        consumed.append(op)
        return None

    adapter = _meta(consumer=consumer)
    out = adapter.publish_ig_photo(
        "https://img.example/x.jpg", approval_id="ok")
    assert out["published"] is True
    assert consumed == ["meta.publish_ig_photo"]
    assert [c[1] for c in adapter.calls] == [
        "999/media", "999/media_publish"]


def test_garbage_and_missing_token_do_not_consume_approval():
    consumed = []
    adapter = _meta(consumer=lambda op, aid: consumed.append(op) or None)
    with pytest.raises(ValueError):
        adapter.post_to_page(["hi"], approval_id="ok")
    with pytest.raises(ValueError):
        adapter.create_ig_container(
            "javascript:alert(1)", approval_id="ok")
    assert consumed == [] and adapter.calls == []

    consumed2 = []
    adapter = _meta(
        consumer=lambda op, aid: consumed2.append(op) or None,
        resolver=lambda: {"page_id": "111"})
    with pytest.raises(IntegrationError):
        adapter.post_to_page("hi", approval_id="ok")
    assert consumed2 == [] and adapter.calls == []


def test_blank_extra_id_falls_back_to_vault():
    adapter = _meta(extra={"page_id": "   ", "ig_user_id": ["999"]})
    out = adapter.post_to_page("hi", approval_id="ok")
    assert out["page_id"] == "111"
    out = adapter.create_ig_container(
        "https://img.example/x.jpg", approval_id="ok")
    assert out["ig_user_id"] == "999"


def test_vault_path_shape_no_repr():
    adapter = _meta(resolver=None, extra={"vault_path": ["secret-x"]},
                    cfgkw={"access_token": "tok-1"})
    adapter._token_resolver = None
    with pytest.raises(IntegrationError) as exc:
        adapter.post_to_page("hi", approval_id="ok")
    assert "secret-x" not in str(exc.value)
    assert adapter.calls == []


def test_error_body_shape_and_token_not_echoed():
    def handler(request):
        return httpx.Response(
            200, json={"id": "111_222", "error": "false"})

    adapter = _meta(transport=httpx.MockTransport(handler))
    out = adapter.post_to_page("hi", approval_id="ok")
    assert out["published"] is True

    def handler2(request):
        return httpx.Response(400, json={"error": {
            "code": 100, "message": "bad tok-1 here"}})

    adapter = _meta(transport=httpx.MockTransport(handler2))
    with pytest.raises(IntegrationError) as exc:
        adapter.post_to_page("hi", approval_id="ok")
    assert "tok-1" not in str(exc.value)
    assert "tok-1" not in (exc.value.response_body or "")
