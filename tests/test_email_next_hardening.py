"""邮件下一片：IMAP UID 稳定 id / 正文下载上限 / 发信前置校验。

序号（sequence number）会因 expunge 移位，list 后 fetch 可能取错信；
正文全量下载无上限会吃满内存；畸形收件人/主题换行此前在审批门后
才以 ValueError 崩（网关 500）。本片全部 fail-closed 前置。
"""
from __future__ import annotations

import pytest

from src.integrations import mail_imap as mail
from src.integrations.approval_gate import WriteApprovalGate

CFG = mail.MailConfig(host="127.0.0.1", username="u@example.com",
                      imap_port=1143, smtp_port=1025, use_ssl=False)

RAW = (b"From: Alice <alice@example.com>\r\nSubject: Hello\r\n"
       b"Date: Sun, 20 Dec 2026 10:00:00 +0800\r\n"
       b"Content-Type: text/plain; charset=utf-8\r\n\r\nBody text here.\r\n")


class FakeIMAP:
    """只认 UID 命令面；序号 search/fetch 被调用即视为回归。"""

    size = len(RAW)
    commands = []

    def __init__(self, config):
        self.config = config

    def login(self, user, password):
        return "OK", [b"logged in"]

    def select(self, mailbox, readonly=False):
        return "OK", [b"2"]

    def uid(self, command, *args):
        FakeIMAP.commands.append((command, args))
        if command == "SEARCH":
            return "OK", [b"101 102"]
        if command == "FETCH":
            spec = args[1] if len(args) > 1 else ""
            if "RFC822.SIZE" in spec:
                return "OK", [(b"2 (UID 102 RFC822.SIZE %d)"
                               % FakeIMAP.size), b")"]
            return "OK", [(b"2 (UID 102 BODY[] {123}", RAW), b")"]
        return "NO", [b"unknown"]

    def search(self, charset, criterion):  # pragma: no cover - 回归哨兵
        raise AssertionError("sequence-number SEARCH must not be used")

    def fetch(self, mid, spec):  # pragma: no cover - 回归哨兵
        raise AssertionError("sequence-number FETCH must not be used")

    def logout(self):
        return "BYE", [b"bye"]


def setup_function():
    FakeIMAP.commands = []
    FakeIMAP.size = len(RAW)


def test_list_and_fetch_use_stable_uids():
    rows = mail.list_recent(CFG, "pw", limit=10, allow_private=True,
                            imap_factory=FakeIMAP)
    assert [r["id"] for r in rows] == ["102", "101"]
    one = mail.fetch_text(CFG, "pw", "102", allow_private=True,
                          imap_factory=FakeIMAP)
    assert one["id"] == "102" and "Body text here" in one["body"]
    assert all(cmd in ("SEARCH", "FETCH")
               for cmd, _ in FakeIMAP.commands)


def test_fetch_rejects_oversize_before_body_download():
    FakeIMAP.size = mail.MAX_MESSAGE_BYTES + 1
    with pytest.raises(mail.MailError) as ei:
        mail.fetch_text(CFG, "pw", "102", allow_private=True,
                        imap_factory=FakeIMAP)
    assert ei.value.kind == "too_large"
    specs = [args[1] for cmd, args in FakeIMAP.commands if cmd == "FETCH"]
    assert specs and all("BODY.PEEK[]" not in s for s in specs)


def test_fetch_missing_size_fail_closed():
    class NoSizeIMAP(FakeIMAP):
        def uid(self, command, *args):
            if command == "FETCH" and "RFC822.SIZE" in args[1]:
                return "OK", [(b"2 (UID 102)"), b")"]
            return super().uid(command, *args)

    with pytest.raises(mail.MailError) as ei:
        mail.fetch_text(CFG, "pw", "102", allow_private=True,
                        imap_factory=NoSizeIMAP)
    assert ei.value.kind == "protocol_error"


@pytest.mark.parametrize("to", ["@example.com", "a b@example.com",
                                "alice@", "alice@@example.com",
                                "alice@example..com", "alice@-example.com",
                                "alice@example.com\nBcc: x@y.com", ""])
def test_send_rejects_malformed_recipient_before_approval(to):
    checked = []
    gate = WriteApprovalGate(
        checker=lambda aid: checked.append(aid) or "approved")
    with pytest.raises(mail.MailError) as ei:
        mail.send_mail(CFG, "pw", to=to, subject="Hi", body="x",
                       approval_id="a1", gate=gate, allow_private=True,
                       smtp_factory=lambda cfg: pytest.fail("no smtp"))
    assert ei.value.kind == "config_error"
    assert checked == []


@pytest.mark.parametrize("subject", ["Hi\nBcc: x@y.com", "Hi\r\nX: y"])
def test_send_rejects_subject_crlf_before_approval(subject):
    checked = []
    gate = WriteApprovalGate(
        checker=lambda aid: checked.append(aid) or "approved")
    with pytest.raises(mail.MailError) as ei:
        mail.send_mail(CFG, "pw", to="bob@example.com", subject=subject,
                       body="x", approval_id="a1", gate=gate,
                       allow_private=True,
                       smtp_factory=lambda cfg: pytest.fail("no smtp"))
    assert ei.value.kind == "config_error"
    assert checked == []


def test_send_display_name_recipient_still_works():
    sent = []

    class FakeSMTP:
        def __init__(self, config):
            pass

        def login(self, user, password):
            pass

        def send_message(self, msg):
            sent.append(msg)
            return {}

        def quit(self):
            pass

    gate = WriteApprovalGate(checker=lambda aid: "approved")
    out = mail.send_mail(CFG, "pw", to="Bob <bob@example.com>",
                         subject="Hi", body="x", approval_id="a1",
                         gate=gate, allow_private=True,
                         smtp_factory=FakeSMTP)
    assert out["status"] == "sent" and out["to"] == "bob@example.com"
    assert len(sent) == 1


@pytest.mark.parametrize("cfg", [
    mail.MailConfig(host="imap example.com", username="u@example.com"),
    mail.MailConfig(host="https://imap.example.com",
                    username="u@example.com"),
    mail.MailConfig(host="imap.example.com",
                    username="u@example.com\nX: y"),
    mail.MailConfig(host="imap.example.com", username="u@example.com",
                    imap_port=True),
    mail.MailConfig(host="imap.example.com", username="u@example.com",
                    smtp_port="465"),
    mail.MailConfig(host="imap.example.com", username="u@example.com",
                    timeout=-1),
    mail.MailConfig(host="imap.example.com", username="u@example.com",
                    timeout=float("inf")),
])
def test_config_shape_fail_closed(cfg):
    with pytest.raises(mail.MailError) as ei:
        cfg.validate()
    assert ei.value.kind == "config_error"


@pytest.mark.parametrize("limit", ["abc", True, 1.5, None.__class__])
def test_list_limit_type_fail_closed(limit):
    if isinstance(limit, type):
        limit = object()
    with pytest.raises(mail.MailError) as ei:
        mail.list_recent(CFG, "pw", limit=limit, allow_private=True,
                         imap_factory=FakeIMAP)
    assert ei.value.kind == "config_error"
