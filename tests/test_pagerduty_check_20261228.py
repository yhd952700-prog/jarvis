"""pagerduty-check: PagerDuty adapter judged faces.

Probe-proven at baseline da6be3e77: evil/http/metadata base_url
accepted with Authorization sent there; empty/garbage user payload
read CONNECTED; garbage enum/nested rows crashed whole lists,
javascript: URLs, secret titles and api_key extra rode read faces,
billed/active "false" rode truthy; bare-string statuses/events
were char-split, garbage sort/limit/filter/alert_creation and
secret body/resolution were sent, From header CRLF injection rode;
empty service update sent, bare-string urgency/status crashed;
webhook verify multi-signature never matched while bare/v2 did;
transport unbounded read, duplicate JSON keys, empty-body crash.
"""
from __future__ import annotations

import hashlib
import hmac

import pytest

from src.integrations.base_adapter import IntegrationConfig
from src.integrations.pagerduty_adapter import PagerDutyAdapter

SECRET = "sk-1234567890abcdefghij"


class _Gate:
    def require(self, *args, **kwargs):
        return True


def _adapter(resp=None, base="https://api.pagerduty.com"):
    cfg = IntegrationConfig(name="pd", base_url=base, api_key="tok")
    adapter = PagerDutyAdapter(cfg)
    adapter._approval_gate = _Gate()
    calls = []

    def fake(path, params=None, data=None, http_method="GET",
             from_email=""):
        calls.append((path, params, data, http_method, from_email))
        return resp

    adapter._api_call = fake
    return adapter, calls


def test_base_url_official_https_only():
    for base in ("https://evil.example.com",
                 "http://api.pagerduty.com",
                 "http://169.254.169.254",
                 "https://api.pagerduty.com.evil.com",
                 "https://api.pagerduty.com:8443"):
        with pytest.raises(ValueError):
            _adapter(base=base)
    adapter, _ = _adapter(base="https://api.eu.pagerduty.com/")
    assert adapter.config.base_url == "https://api.eu.pagerduty.com"
    adapter, _ = _adapter(base="")
    assert adapter.config.base_url == "https://api.pagerduty.com"


def test_connect_requires_real_identity():
    for resp in ({}, {"user": {}}, {"user": "x"},
                 {"user": {"id": 123, "name": ["x"]}},
                 {"user": {"name": "alice"}}):
        adapter, _ = _adapter(resp)
        with pytest.raises(Exception):
            adapter.connect()
        assert adapter._status.value != "connected"
    adapter, _ = _adapter({"user": {
        "id": "PABC123", "name": "alice",
        "email": "alice@example.com"}})
    assert adapter.connect() is True
    assert adapter._user_id == "PABC123"


def test_list_and_parse_garbage_never_crashes_or_rides():
    adapter, _ = _adapter({"incidents": {"a": 1}, "total": -5,
                           "more": "false", "limit": "x"})
    page = adapter.list_incidents()
    assert page["incidents"] == [] and page["total"] == 0
    assert page["more"] is False and page["limit"] == 0

    adapter, _ = _adapter({"incidents": [
        {"id": "P1", "status": "bogus", "urgency": "HIGH",
         "type": "bogus", "html_url": "javascript:alert(1)",
         "title": SECRET, "api_key": SECRET,
         "incident_number": True, "service": "evil"},
        "bad-row", None,
        {"id": "P2", "status": "resolved", "title": "real",
         "incident_number": 7,
         "html_url": "https://acme.pagerduty.com/incidents/P2"},
    ], "total": 2, "more": True})
    page = adapter.list_incidents(statuses="triggered")
    incidents = page["incidents"]
    assert [i.id for i in incidents] == ["P1", "P2"]
    assert incidents[0].status.value == "triggered"
    assert incidents[0].urgency.value == "high"
    assert incidents[0].html_url == "" and incidents[0].title == ""
    assert "api_key" not in incidents[0].extra
    assert incidents[0].incident_number == 0
    assert incidents[0].service == {}
    assert incidents[1].title == "real"
    assert page["more"] is True

    adapter, _ = _adapter({"users": [
        {"id": "U1", "name": "a", "billed": "false",
         "role": "admin<script>", "avatar_url": "javascript:x"}]})
    user = adapter.list_users()["users"][0]
    assert user.billed is False and user.role == "user"
    assert user.avatar_url == ""


def test_write_garbage_zero_call_and_bare_strings():
    adapter, calls = _adapter(
        {"incident": {"id": "P3", "status": "triggered"}})
    incident = adapter.trigger_incident(
        "disk full", "SVC1", urgency="low",
        assignments=[{"assignee": {"id": "U1",
                                   "type": "user_reference"}}])
    assert incident.id == "P3"
    sent = calls[-1][2]["incident"]
    assert sent["urgency"] == "low" and sent["title"] == "disk full"

    bad_calls = [
        lambda: adapter.trigger_incident(SECRET, "SVC1"),
        lambda: adapter.trigger_incident("t", ""),
        lambda: adapter.trigger_incident("t", "SVC1",
                                         urgency="urgent"),
        lambda: adapter.trigger_incident(
            "t", "SVC1", assignments="alice"),
        lambda: adapter.trigger_incident(
            "t", "SVC1", body={"details": SECRET}),
        lambda: adapter.trigger_incident(
            "t", "SVC1", **{"service": {"id": "X"}}),
        lambda: adapter.trigger_incident(
            "t", "SVC1", **{"type": "evil"}),
        lambda: adapter.acknowledge_incident(
            "../users", "a@example.com"),
        lambda: adapter.acknowledge_incident(
            "P1", "a@example.com\r\nBcc: evil@example.com"),
        lambda: adapter.resolve_incident(
            "P1", "a@example.com", resolution=SECRET),
        lambda: adapter.create_service(
            "n", "EP1", status="active", alert_creation="bogus"),
        lambda: adapter.update_service("S1"),
        lambda: adapter.create_escalation_policy(
            "n", escalation_rules={"a": 1}, num_loops=True),
        lambda: adapter.create_schedule(
            "n", "Not/AZone", schedule_layers=[{"id": "L1"}]),
        lambda: adapter.create_note("P1", ""),
        lambda: adapter.create_webhook(
            "javascript:alert(1)", ["incident.triggered"]),
        lambda: adapter.create_webhook(
            "https://hooks.example.com/pd", "incident.triggered",
            filter_type="bogus"),
        lambda: adapter.list_incidents(limit=-1),
        lambda: adapter.list_incidents(sort_by="bogus"),
        lambda: adapter.list_incidents(
            **{"api_key": SECRET}),
        lambda: adapter.get_incident(["P1"]),
    ]
    before = len(calls)
    for call in bad_calls:
        with pytest.raises((ValueError, TypeError)):
            call()
    assert len(calls) == before

    adapter, calls = _adapter(
        {"webhook_subscription": {"id": "W1", "active": "false"}})
    webhook = adapter.create_webhook(
        "https://hooks.example.com/pd", "incident.triggered")
    assert webhook.active is False
    assert calls[-1][2]["webhook_subscription"]["events"] == [
        "incident.triggered"]


def test_verify_webhook_multi_signature_only_v1():
    adapter, _ = _adapter()
    sig = hmac.new(b"s3cret", b"body", hashlib.sha256).hexdigest()
    assert adapter.verify_webhook(
        "body", f"v1={'0' * 64},v1={sig}", "s3cret") is True
    assert adapter.verify_webhook("body", f"v1={sig}", "s3cret")
    assert adapter.verify_webhook("body", sig, "s3cret") is False
    assert adapter.verify_webhook(
        "body", f"v2={sig}", "s3cret") is False
    assert adapter.verify_webhook(
        "body", f"v1={sig}", "") is False
    assert adapter.verify_webhook(
        None, f"v1={sig}", "s3cret") is False
