"""Email sweep2: Gmail send header injection / pre-approval validation."""
import base64
import json

import httpx
import pytest

from src.integrations.google_workspace import GmailClient
from src.integrations.mail_imap import MailError


def _client(handler):
    return GmailClient(token="t", transport=httpx.MockTransport(handler))


def _ok(request):
    return httpx.Response(200, json={"id": "sent1"})


@pytest.mark.parametrize("to,subject", [
    ("a@b.com\r\nBcc: evil@x.com", "hi"),
    ("a@b.com", "hi\r\nBcc: evil@x.com"),
    ("not-an-address", "hi"),
    ("@b.com", "hi"),
    ("a b@c.com", "hi"),
    ("a@b.com, c@d.com", "hi"),
])
def test_gmail_send_rejects_header_injection_before_network(to, subject):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"id": "x"})
    with pytest.raises(MailError):
        _client(handler).send_message(to, subject, "body")
    assert calls == []


def test_gmail_send_body_cap_and_subject_cap():
    with pytest.raises(MailError):
        _client(_ok).send_message("a@b.com", "hi", "x" * 200001)
    with pytest.raises(MailError):
        _client(_ok).send_message("a@b.com", "s" * 999, "body")


def test_gmail_send_encodes_non_ascii_subject():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"id": "sent1"})
    out = _client(handler).send_message("a@b.com", "发票确认", "正文")
    assert out == {"id": "sent1", "sent": True}
    raw = base64.urlsafe_b64decode(seen["raw"]).decode("utf-8", "replace")
    assert "To: a@b.com" in raw
    assert "发票确认" not in raw.split("\r\n\r\n")[0]  # header RFC2047 encoded
    assert "=?utf-8?" in raw.lower()


def test_gmail_get_message_quotes_id_and_rejects_control():
    seen = {}

    def handler(request):
        seen["path"] = request.url.raw_path.decode()
        return httpx.Response(200, json={"id": "m1", "payload": {"headers": [
            {"name": "From", "value": "a@b.com"}, "junk", {"name": 1}]},
            "snippet": "s"})
    out = _client(handler).get_message("../../users/me/profile")
    assert "%2F" in seen["path"] or "..%2F" in seen["path"]
    assert out["from"] == "a@b.com"
    with pytest.raises(ValueError):
        _client(handler).get_message("a\r\nb")
    with pytest.raises(ValueError):
        _client(handler).get_message("  ")


def test_gmail_list_type_and_shape_fail_closed():

    def handler(request):
        return httpx.Response(200, json={"messages": [{"id": "m1"}, "junk", {}]})
    assert _client(handler).list_messages(max_results=10) == [{"id": "m1"}, {}]
    for bad in ("10", True, 1.5, None):
        with pytest.raises(ValueError):
            _client(handler).list_messages(max_results=bad)

    def bad_shape(request):
        return httpx.Response(200, json={"messages": "nope"})
    assert _client(bad_shape).list_messages() == []

    def bad_json(request):
        return httpx.Response(200, json=["nope"])
    assert _client(bad_json).list_messages() == []
    assert _client(bad_json).get_message("m1")["id"] == "m1"
