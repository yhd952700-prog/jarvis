"""brevo-check 20261226 守卫：mail-check-b 残留面。离线 mock。"""
import pytest
from src.integrations.brevo_adapter import (
    BrevoAdapter, BrevoEmailRecipient, BrevoSender,
    BrevoSendEmailRequest)
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    ad = BrevoAdapter(IntegrationConfig(
        name="brevo", base_url="https://api.brevo.com/v3",
        auth_type=AuthType.API_KEY, api_key="x"))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {"messageId": "m", "id": 1}

    ad._api_call = fake
    return ad, calls


def _req(**kw):
    base = dict(to=[BrevoEmailRecipient("ok@example.com")],
                sender=BrevoSender(email="s@example.com"),
                subject="hi", text_content="body")
    base.update(kw)
    return BrevoSendEmailRequest(**base)


def test_attachment_shape_and_ssrf_refused():
    ad, calls = _adapter()
    for att in ([{"url": "javascript:alert(1)", "name": "x.pdf"}],
                [{"url": "http://169.254.169.254/", "name": "x"}],
                [{"url": "https://127.0.0.1/x", "name": "x"}],
                [{"content": 123, "name": ["x"]}],
                [{"content": "!!!not-b64!!!", "name": "x.txt"}],
                [{"content": "aGk=", "name": "../x.txt"}],
                [{"content": "aGk=", "url": "https://x.com/a",
                  "name": "x.txt"}],
                [{"name": "x.txt"}]):
        with pytest.raises(ValueError):
            ad.send_email(_req(attachment=att))
    assert calls == []
    ad.send_email(_req(attachment=[{"content": "aGk=",
                                    "name": "x.txt"}]))
    assert calls[-1][2]["attachment"] == [
        {"content": "aGk=", "name": "x.txt"}]


def test_nested_sensitive_keys_refused():
    ad, calls = _adapter()
    for kw in ({"params": {"approval_id": "S"}},
               {"params": {"x": {"token": "T"}}},
               {"extra": {"x": {"approval_id": "S"}}}):
        with pytest.raises(ValueError):
            ad.send_email(_req(**kw))
    with pytest.raises(ValueError):
        ad.create_contact("a@example.com",
                          attributes={"approval_id": "S"})
    assert calls == []


def test_dates_phone_and_empty_writes_refused():
    ad, calls = _adapter()
    with pytest.raises(ValueError):
        ad.send_email(_req(scheduled_at="banana"))
    with pytest.raises(ValueError):
        ad.send_sms_simple("S", "banana", "hi")
    with pytest.raises(ValueError):
        ad.send_sms_simple("S", "+85298718421", "x" * 5000)
    with pytest.raises(ValueError):
        ad.get_aggregated_report("banana", "2026-01-01")
    with pytest.raises(ValueError):
        ad.get_aggregated_report("2026-12-31", "2026-01-01")
    with pytest.raises(ValueError):
        ad.import_contacts([1])
    with pytest.raises(ValueError):
        ad.import_contacts([1], file_body="a@b.com",
                           file_url="https://x.com/f.csv")
    with pytest.raises(ValueError):
        ad.update_contact("a@example.com")
    with pytest.raises(ValueError):
        ad.update_list(1)
    with pytest.raises(ValueError):
        ad.create_email_campaign("n", "s", "S", "s@example.com")
    assert calls == []
    ad.send_sms_simple("S", "+85298718421", "hi")
    assert calls[-1][2]["recipient"] == "+85298718421"


def test_read_alias_and_nan_cleaned():
    plan = [{"k": "v"}]
    ad, _ = _adapter({"plan": plan, "remainingCredits": float("nan")})
    stats = ad.get_account_stats()
    plan[0]["k"] = "mutated"
    assert stats.plan == [{"k": "v"}]
    resp = ad.send_sms_simple("S", "+85298718421", "hi")
    assert resp.remaining_credits == 0.0
