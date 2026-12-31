"""attachment-check-b 20261227: residual exact/secret/mail shapes."""
import pytest

from src.common.attachment_value import (
    attachment_display_name, attachment_name_or_none,
    attachment_path_or_none, chat_attachment_paths,
    email_attachment_facts, judged_email_verdict,
)
from src.common.mail_value import mail_attachments_or_raise

SECRET = "sk-" + "a" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([{"content": "QUJD", "name": "a.txt"}] * 5000)


class EvilDict(dict):
    def get(self, key, default=None):
        raise RuntimeError(SECRET)


def test_path_name_display_secret_traversal():
    assert attachment_path_or_none("../../etc/passwd") is None
    assert attachment_path_or_none("/etc/passwd") is None
    assert attachment_path_or_none("C:/windows/win.ini") is None
    assert attachment_path_or_none(f"accounts/alice/{SECRET}.txt") is None
    assert attachment_path_or_none("accounts/alice/real.txt") == \
        "accounts/alice/real.txt"
    assert attachment_name_or_none("../" + SECRET) is None
    assert attachment_name_or_none("..") is None
    assert attachment_name_or_none("a/b.txt") is None
    assert attachment_display_name(SECRET + ".txt") == "attachment"
    assert attachment_display_name("..") == "attachment"
    assert chat_attachment_paths(
        [{"path": "a.txt"}, {"path": "a.txt"}]) is None


def test_email_cap_and_secret_filename():
    facts = email_attachment_facts({"attachments": [
        {"filename": SECRET + ".pdf", "size": 1}] * 101})
    assert len(facts["items"]) == 100
    assert SECRET not in str(facts)
    facts = email_attachment_facts({"attachments": [
        {"filename": "ok.pdf", "mime": "application/pdf", "size": 1}]})
    assert facts["refill"][0]["filename"] == "ok.pdf"


def test_verdict_evil_eq_rejected():
    facts = email_attachment_facts({"attachments": [
        {"filename": "a.pdf", "size": 1}]})
    with pytest.raises(TypeError):
        judged_email_verdict(
            {"error_source": EvilEq(), "selected": EvilEq()}, facts)
    good = {"error_source": None, "selected": [{
        "index": 0, "filename_take": 5,
        "mime_source": "empty", "size": "1"}]}
    assert judged_email_verdict(good, facts) == good


def test_mail_evil_shapes_no_crash_no_fake_empty():
    with pytest.raises(ValueError):
        mail_attachments_or_raise(EvilList())
    with pytest.raises(ValueError):
        mail_attachments_or_raise(
            [EvilDict(content="QUJD", name="a.txt")])
    with pytest.raises(ValueError):
        mail_attachments_or_raise(
            [{"content": "QUJD", "name": SECRET + ".txt"}])
    with pytest.raises(ValueError):
        mail_attachments_or_raise(
            [{"content": "QUJD", "name": ".."}])


def test_mail_url_numeric_ip_and_fragment():
    for url in ("https://2130706433/x", "https://0177.0.0.1/x",
                "https://0x7f000001/x", "https://localhost./x",
                "https://example.com/x#" + SECRET):
        with pytest.raises(ValueError):
            mail_attachments_or_raise([{"url": url, "name": "a.txt"}])
    ok = mail_attachments_or_raise(
        [{"url": "https://8.8.8.8/x", "name": "a.txt"}])
    assert ok[0]["url"] == "https://8.8.8.8/x"


def test_mail_aggregate_content_cap():
    big = "QUJD" * 3_000_000  # 12M chars valid b64, under per-item cap
    with pytest.raises(ValueError):
        mail_attachments_or_raise([
            {"content": big, "name": "a.txt"},
            {"content": big, "name": "b.txt"}])
