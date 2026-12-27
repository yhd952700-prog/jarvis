"""enterprise-check-b 守卫：企业邮箱面形状判定（20261226）。"""
import pytest

from src.integrations import mail_imap as mail

CFG = mail.MailConfig(host="imap.example.com", username="u@example.com")


class FakeIMAP:
    def __init__(self, config):
        pass

    def login(self, user, password):
        return "OK", [b"in"]

    def select(self, mailbox, readonly=False):
        return "OK", [b"2"]

    def uid(self, command, *args):
        if command == "SEARCH":
            return "OK", [b"1 2"]
        return "OK", [(b"1 (RFC822.SIZE 100)", b"From: a@b.com\r\nSubject: hi\r\n\r\nbody")]

    def logout(self):
        return "OK", [b"bye"]


def test_config_shape_garbage_refused():
    for kw in ({"username": ["a"]}, {"username": "u\u202e@example.com"},
               {"username": "u\u200b@example.com"}, {"use_ssl": "false"},
               {"use_ssl": 1}, {"host": "imap_server.example.com"},
               {"host": "-imap.example.com"}, {"host": ".example.com"},
               {"host": "imap..example.com"}, {"host": "a" * 64 + ".com"}):
        base = {"host": "imap.example.com", "username": "u@example.com"}
        base.update(kw)
        with pytest.raises(mail.MailError):
            mail.MailConfig(**base).validate()


def test_password_shape_refused_before_connect():
    for pw in (["pw"], "", None, 123, "x" * 5000):
        with pytest.raises(mail.MailError):
            mail.test_connection(CFG, pw, allow_private=True,
                                 imap_factory=FakeIMAP)


def test_message_id_shape_refused_before_connect():
    for mid in (" 123 ", "١٢٣", "9" * 5000, "0", "+123", "12 3", ["123"]):
        with pytest.raises(mail.MailError):
            mail.fetch_text(CFG, "pw", mid, allow_private=True,
                            imap_factory=FakeIMAP)


def test_send_fields_container_refused():
    for args in (("a@b.com", ["s"], "b"), ("a@b.com", "s", ["b"]),
                 (["a@b.com"], "s", "b")):
        with pytest.raises(mail.MailError):
            mail.validate_send_fields(*args)


def test_limit_negative_refused():
    with pytest.raises(mail.MailError):
        mail.list_recent(CFG, "pw", limit=-5, allow_private=True,
                         imap_factory=FakeIMAP)
    with pytest.raises(mail.MailError):
        mail.list_recent(CFG, "pw", limit=0, allow_private=True,
                         imap_factory=FakeIMAP)


def test_subject_not_silently_truncated():
    sent = {}

    class FakeSMTP:
        def login(self, u, p):
            pass

        def send_message(self, msg):
            sent["subject"] = msg["Subject"]
            return {}

        def quit(self):
            pass

    class Gate:
        def require(self, *a, **k):
            pass

    out = mail.send_mail(CFG, "pw", to="a@b.com", subject="x" * 500,
                         body="b", approval_id="ap1", gate=Gate(),
                         allow_private=True,
                         smtp_factory=lambda c: FakeSMTP())
    assert sent["subject"] == "x" * 500
    assert out["subject"] == "x" * 500
