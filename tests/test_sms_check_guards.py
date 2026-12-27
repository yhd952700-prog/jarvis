"""sms-check 20261226 guards: Brevo SMS residual face. Offline mock."""
import pytest
from src.integrations.brevo_adapter import (
    BrevoAdapter, BrevoSmsMessage, BrevoSmsResponse)
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    ad = BrevoAdapter(IntegrationConfig(
        name="brevo", base_url="https://api.brevo.com/v3",
        auth_type=AuthType.API_KEY, api_key="<redacted>"))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {"messageId": 1}

    ad._api_call = fake
    return ad, calls


def test_sms_dataclass_direct_construct_judged():
    for kw in (dict(sender=["x"], recipient="+85298718421", content="hi"),
               dict(sender="S", recipient="banana", content="hi"),
               dict(sender="S", recipient="+85298718421",
                    content=["hi"]),
               dict(sender="S", recipient="+85298718421", content="hi",
                    type="banana"),
               dict(sender="S", recipient="+85298718421", content="hi",
                    web_url="javascript:alert(1)"),
               dict(sender="S", recipient="+85298718421", content="hi",
                    scheduled_at="banana")):
        with pytest.raises(ValueError):
            BrevoSmsMessage(**kw)
    with pytest.raises(ValueError):
        BrevoSmsResponse(reference=["x"])
    with pytest.raises(ValueError):
        BrevoSmsResponse(message_id="false", sms_count=True)
    with pytest.raises(ValueError):
        BrevoSmsResponse(remaining_credits=float("nan"))
    r = BrevoSmsResponse(extra={"token": "sek", "ok": 1})
    assert "token" not in r.extra and r.extra["ok"] == 1


def test_sms_blank_bidi_and_schedule_refused_zero_calls():
    ad, calls = _adapter()
    for kw in (dict(content="   "), dict(content="\u200b"),
               dict(content="hi\u202e there"),
               dict(content="hi",
                    scheduled_at="2020-01-01T00:00:00Z"),
               dict(content="hi",
                    scheduled_at="2999-01-01T00:00:00")):
        with pytest.raises(ValueError):
            ad.send_sms(BrevoSmsMessage(
                "S", "+85298718421", **kw))
    assert calls == []


def test_sms_recipient_strict_e164():
    ad, calls = _adapter()
    for phone in ("85298718421", "+085298718421", "+852 9871 8421"):
        with pytest.raises(ValueError):
            ad.send_sms_simple("S", phone, "hi")
    assert calls == []
    ad.send_sms_simple("S", "+85298718421", "hi")
    assert calls[-1][2]["recipient"] == "+85298718421"


def test_sms_response_and_events_read_cleaned():
    ad, _ = _adapter({
        "reference": ["x"], "messageId": "9", "smsCount": "false",
        "usedCredits": -1, "remainingCredits": "lots",
        "token": "sek", "approval_id": "a"})
    resp = ad.send_sms_simple("S", "+85298718421", "hi")
    assert resp.reference == "" and resp.used_credits == 0
    assert resp.remaining_credits == 0.0
    assert "token" not in resp.extra
    assert "approval_id" not in resp.extra

    ad2, _ = _adapter({"events": [
        {"phoneNumber": ["x"], "event": "banana", "token": "sek"},
        "junk",
        {"phoneNumber": "+85298718421", "event": "sent",
         "messageId": 7, "token": "sek"}],
        "count": "false"})
    out = ad2.get_sms_events()
    assert out["count"] == 0
    assert len(out["events"]) == 1
    assert out["events"][0]["event"] == "sent"
    assert "token" not in out["events"][0]
