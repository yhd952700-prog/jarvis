"""email-check 20261227 guard: gmail sync record, policy verdict
backfill, typo shapes. Probes temp-only, true defects only."""
import pytest

S = "SECRET-XYZ"


class Evil(str):
    def __str__(self):
        raise RuntimeError(S)


def test_gmail_record_container_secret_never_rides():
    from src.gateway.gmail_inbox_sync import _gmail_record
    r = _gmail_record(
        {"id": {"api_key": S}, "from": {"api_key": S},
         "subject": ["x"], "snippet": {"k": S}, "date": {"k": S}},
        space_id={"api_key": S}, owner_account_id={"api_key": S})
    assert r is None or S not in str(r)
    r2 = _gmail_record(
        {"id": "m1", "from": {"api_key": S}, "subject": "s" * 100000,
         "snippet": "t" * 100000, "date": "not a date " + S},
        space_id="sp1", owner_account_id="root")
    assert r2 is not None and S not in str(r2)
    assert len(r2["title"]) <= 998 and len(r2["text"]) <= 5000
    assert r2["created_at"] is None
    assert r2["space_id"] == "sp1"
    # garbage stamp present: fail closed, never unstamped/global
    assert _gmail_record({"id": "m1"}, space_id={"api_key": S}) is None
    assert _gmail_record({"id": "m1\nBcc: evil"}) is None
    assert _gmail_record({"id": Evil("m1")}) is None
    ok = _gmail_record({"id": "m1", "from": "a@example.com",
                        "subject": "hi", "snippet": "body",
                        "date": "Sun, 27 Dec 2026 10:00:00 +0000"})
    assert ok["title"] == "hi" and ok["created_at"].startswith("2026-12-27")


def test_sync_shapes_and_error_neutral(monkeypatch):
    import src.integrations.google_workspace as gw
    from src.gateway.gmail_inbox_sync import sync_gmail_inbox
    monkeypatch.setattr(gw, "is_google_configured", lambda *a, **k: True)
    seen = {}

    class C:
        def list_recent_unread(self, max_results=None):
            seen["max"] = max_results
            return {"id": "m1"}

    out = sync_gmail_inbox(client=C(), max_results="false")
    assert seen["max"] == 10 and out["total"] == 0

    class C2:
        def list_recent_unread(self, max_results=None):
            raise RuntimeError("boom " + S)

    out2 = sync_gmail_inbox(client=C2())
    assert out2["status"] == "error" and S not in str(out2)


def _fake_policy(monkeypatch, verdict):
    from src.company_space import email_policy

    class Fake:
        def call(self, method, space, params):
            return verdict

    monkeypatch.setattr(email_policy, "_core_client", lambda: Fake())
    monkeypatch.setattr(
        email_policy, "organization_domains_enabled", lambda: True)
    monkeypatch.setattr(email_policy, "email_typo_enabled", lambda: True)
    return email_policy


def test_policy_verdict_tamper_reads_unchecked(monkeypatch):
    ep = _fake_policy(monkeypatch, {
        "email": "ada@example.com", "suggestion": {"api_key": S},
        "email_typo_checked": "false", "allowed_domains": "example.com",
        "invalid_domains": [{"api_key": S}],
        "organization_domains_checked": "false",
        "matches_allowed_domains": "false", "api_key": S})
    out = ep.check_member_email("ada@example.com", ["example.com"])
    assert S not in str(out)
    assert out["matches_allowed_domains"] is None
    assert out["organization_domains_checked"] is False
    ep2 = _fake_policy(monkeypatch, {
        "checked": "false", "allowed_domains": "example.com",
        "invalid_domains": [{"api_key": S}],
        "max_allowed_domains": 99999, "exceeds_max": "false",
        "valid": "false", "api_key": S})
    out2 = ep2.validate_allowed_domains(["example.com"])
    assert S not in str(out2) and out2["checked"] is False
    assert out2["valid"] is False and out2["max_allowed_domains"] == 20


def test_policy_unchecked_echo_bounded(monkeypatch):
    from src.company_space import email_policy
    monkeypatch.setattr(
        email_policy, "organization_domains_enabled", lambda: False)
    out = email_policy.validate_allowed_domains(["x" * 100000])
    assert len(str(out)) < 2000
    out2 = email_policy.check_member_email(Evil("ada@example.com"),
                                           [{"api_key": S}])
    assert S not in str(out2)


def test_typo_shapes_bounded():
    from src.integrations.rakazo.email_typo import (
        suggest_email_correction)
    seen = {}

    class Fake:
        def call(self, method, space, params):
            seen.update(params)
            return {"suggestion": "evil\nBcc: x " + "y" * 100000}

    assert suggest_email_correction(
        "a@gmial.com", space_id={"api_key": S}, client=Fake()) is None
    assert S not in str(seen)
    with pytest.raises(ValueError):
        suggest_email_correction(Evil("a@gmial.com"), client=Fake())
    assert suggest_email_correction("a" * 100000, client=Fake()) is None

    class Ok:
        def call(self, method, space, params):
            return {"suggestion": "a@gmail.com"}

    assert suggest_email_correction("a@gmial.com", client=Ok()) \
        == "a@gmail.com"
