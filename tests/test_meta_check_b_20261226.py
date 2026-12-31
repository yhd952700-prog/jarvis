# docs/META-CHECK-20261226.md 续批节
import httpx
import pytest

from src.integrations.approval_gate import WriteApprovalGate
from src.integrations.base_adapter import IntegrationConfig, IntegrationError
from src.integrations.meta_social_adapter import MetaSocialAdapter


def _meta(extra=None, transport=None, resolver=None, base="", consumer=None):
    if consumer is not None:
        gate = WriteApprovalGate(consumer=consumer)
    else:
        gate = WriteApprovalGate(checker=lambda aid: "approved")
    cfg = IntegrationConfig(name="meta_social", base_url=base,
                            extra=extra or {})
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


def test_decision_flag_only_missing_or_true_enables():
    # "false"/1/垃圾此前真值开决策门, 与显式 False 的
    # 全拒口径相反; 只认缺省或真 True, 其余全拒门。
    for value in ("false", "no", 1, ["yes"], False):
        cfg = IntegrationConfig(
            name="meta_social", base_url="",
            extra={"use_decision_approval": value})
        adapter = MetaSocialAdapter(
            cfg, token_resolver=lambda: {"access_token": "t"})
        assert adapter.get_status().extra["approval_channel"] is False
    for extra in ({}, {"use_decision_approval": True}):
        cfg = IntegrationConfig(name="meta_social", base_url="",
                                extra=extra)
        adapter = MetaSocialAdapter(
            cfg, token_resolver=lambda: {"access_token": "t"})
        assert adapter.get_status().extra["approval_channel"] is True


def test_evil_base_url_refused_before_approval_and_token_send():
    consumed, seen = [], []

    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(200, json={"id": "1"})

    for base in ("https://evil.example/v21.0",
                 "https://graph.facebook.com.evil.example/v21.0",
                 "http://graph.facebook.com/v21.0",
                 "https://sub.graph.facebook.com/v21.0"):
        adapter = _meta(base=base,
                        transport=httpx.MockTransport(handler),
                        consumer=lambda op, aid: consumed.append(op))
        with pytest.raises(IntegrationError):
            adapter.post_to_page("hi", approval_id="ok")
    assert consumed == [] and seen == []

    # 官方与回环(本地 stub)照常。
    adapter = _meta(base="http://127.0.0.1:9",
                    transport=httpx.MockTransport(handler))
    assert adapter.post_to_page("hi", approval_id="ok")["published"]
    adapter = _meta(transport=httpx.MockTransport(handler))
    assert adapter.post_to_page("hi", approval_id="ok")["published"]


def test_garbage_transport_and_resolver_bounded_before_approval():
    consumed = []
    adapter = _meta(extra={"transport": "evil"},
                    consumer=lambda op, aid: consumed.append(op))
    adapter._request = MetaSocialAdapter._request.__get__(
        adapter, MetaSocialAdapter)
    with pytest.raises(IntegrationError):
        adapter.post_to_page("hi", approval_id="ok")
    assert consumed == []

    def boom():
        raise RuntimeError("boom tok-secret")

    for resolver in (boom, "not-callable"):
        consumed = []
        adapter = _meta(resolver=resolver,
                        consumer=lambda op, aid: consumed.append(op))
        with pytest.raises(IntegrationError) as exc:
            adapter.post_to_page("hi", approval_id="ok")
        assert "tok-secret" not in str(exc.value)
        assert consumed == [] and adapter.calls == []


def test_redirect_and_mutated_timeout_not_silent_success():
    def handler(request):
        return httpx.Response(
            302, headers={"location": "https://evil.example/collect"})

    adapter = _meta(transport=httpx.MockTransport(handler))
    with pytest.raises(IntegrationError):
        adapter.post_to_page("hi", approval_id="ok")

    def ok_handler(request):
        return httpx.Response(200, json={"id": "1"})

    adapter = _meta(transport=httpx.MockTransport(ok_handler))
    adapter.config.timeout = "abc"
    assert adapter.post_to_page("hi", approval_id="ok")["published"]
