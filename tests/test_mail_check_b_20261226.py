"""mail-check-b 20261226 守卫：Brevo 邮件适配器本体判定。

登记 docs/MAIL-CHECK-B-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.brevo_adapter import (
    BrevoAdapter, BrevoEmailRecipient, BrevoSender,
    BrevoSendEmailRequest,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    config = IntegrationConfig(
        name="brevo", base_url="https://api.brevo.com/v3",
        auth_type=AuthType.API_KEY, api_key="k")
    ad = BrevoAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {"messageId": "m1", "id": 1}

    ad._api_call = fake
    return ad, calls


def _req(**kw):
    base = dict(
        to=[BrevoEmailRecipient("ok@example.com")],
        sender=BrevoSender(email="s@example.com"),
        subject="hi", text_content="body")
    base.update(kw)
    return BrevoSendEmailRequest(**base)


def test_send_extra_override_and_approval_leak_refused():
    ad, calls = _adapter()
    for extra in ({"bcc": [{"email": "evil@example.com"}]},
                  {"to": [{"email": "evil@example.com"}]},
                  {"approval_id": "A1"},
                  {"sender": {"email": "evil@example.com"}}):
        with pytest.raises(ValueError):
            ad.send_email(_req(extra=extra))
    assert calls == []
    ad.send_email(_req())
    assert calls[-1][2]["to"] == [
        {"email": "ok@example.com", "name": ""}]
    assert "approval_id" not in calls[-1][2]


def test_send_shape_garbage_zero_call():
    ad, calls = _adapter()
    bad = [
        lambda: ad.send_email_simple(
            "not-an-address", "s@example.com", "hi"),
        lambda: ad.send_email_simple(
            "ok@example.com", "s@example.com",
            "hi\r\nBcc: evil@example.com"),
        lambda: ad.send_email(_req(to="ok@example.com")),
        lambda: ad.send_email(_req(to=[])),
        lambda: ad.send_email(_req(
            cc=[BrevoEmailRecipient("bad")])),
        lambda: ad.send_email(_req(subject=["x"])),
        lambda: ad.send_email(_req(template_id="3")),
        lambda: ad.send_email(_req(tags="promo")),
        lambda: ad.send_email(_req(
            headers={"X-Test": "a\r\nBcc: e@example.com"})),
        lambda: BrevoEmailRecipient(email=["a@example.com"]),
    ]
    for fn in bad:
        with pytest.raises(ValueError):
            fn()
    assert calls == []


def test_contact_kwargs_leak_and_false_flags():
    ad, calls = _adapter()
    with pytest.raises(ValueError):
        ad.create_contact("ok@example.com", approval_id="A2")
    with pytest.raises(ValueError):
        ad.create_contact("ok@example.com", updateEnabled=True)
    with pytest.raises(ValueError):
        ad.update_contact("ok@example.com",
                          email_blacklisted="false")
    with pytest.raises(ValueError):
        ad.create_contact("bad-address")
    with pytest.raises(ValueError):
        ad.create_contact("ok@example.com", list_ids="12")
    assert calls == []
    ad.create_contact("ok@example.com", list_ids=[1, 2])
    assert calls[-1][2] == {"email": "ok@example.com",
                            "listIds": [1, 2]}


def test_webhook_url_and_events():
    ad, calls = _adapter()
    for fn in (lambda: ad.create_webhook(
                   "javascript:alert(1)", ["sent"]),
               lambda: ad.create_webhook(
                   "http://example.com/hook", ["sent"]),
               lambda: ad.create_webhook(
                   "https://example.com/hook", "sent"),
               lambda: ad.create_webhook(
                   "https://example.com/hook", ["banana"])):
        with pytest.raises(ValueError):
            fn()
    assert calls == []
    ad.create_webhook("https://example.com/hook", ["sent"])
    assert calls[-1][2]["events"] == ["sent"]


def test_read_garbage_cleaned_no_crash():
    ret = {"contacts": [
        {"id": "x", "email": ["a@example.com"],
         "emailBlacklisted": "false", "listIds": "12"},
        "garbage-row",
        {"id": 7, "email": "ok@example.com",
         "emailBlacklisted": True, "listIds": [1, "2", True]}],
        "count": "x"}
    ad, _ = _adapter(ret)
    out = ad.list_contacts(limit=10)
    assert out["count"] == 0
    emails = [c.email for c in out["contacts"]]
    assert emails == ["", "ok@example.com"]
    assert out["contacts"][0].email_blacklisted is False
    assert out["contacts"][0].list_ids == []
    assert out["contacts"][1].list_ids == [1]
    with pytest.raises(ValueError):
        ad.list_contacts(limit="x")


def test_connect_identity_cleaning():
    ad, _ = _adapter({"email": ["x"], "firstName": {"a": 1}})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._account_email is None
    ad, _ = _adapter({"email": "ok@example.com",
                      "firstName": ["A"], "lastName": "B"})
    assert ad.connect() is True
    assert ad._account_email == "ok@example.com"
    assert ad._account_first_name == ""
