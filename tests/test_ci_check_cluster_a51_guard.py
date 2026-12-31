"""ci-check-cluster-a51: evil str len/iter/bool hooks never run.

Probe (440 *_value modules, single-arg faces, evil str/list
subclasses): 84 hit faces. This batch is the mail/sms family:
isinstance(value, str) followed by len()/strip()/iteration let
an evil str subclass raise RuntimeError out of *_or_raise faces
(house contract: garbage raises ValueError) and their sms
delegates. Exact-type judgement keeps plain values identical;
subclasses read as garbage.
"""
import pytest

from src.common.mail_value import (
    mail_body_or_raise, mail_date_or_raise, mail_headers_or_raise,
    mail_name_or_raise, mail_phone_or_raise, mail_scheduled_or_raise,
    mail_str_list_or_raise, mail_str_list_value,
    mail_subject_or_raise, mail_text_or_raise, mail_url_or_raise)
from src.common.sms_value import (
    sms_content_or_raise, sms_recipient_or_raise,
    sms_scheduled_or_raise, sms_sender_or_raise, sms_tag_or_raise,
    sms_web_url_or_raise)


class EvilStr(str):
    def __len__(self):
        raise RuntimeError("len")

    def __iter__(self):
        raise RuntimeError("iter")

    def __bool__(self):
        raise RuntimeError("bool")


EVIL = EvilStr("hello")


def test_mail_evil_str_raises_value_error_not_hook():
    assert mail_subject_or_raise("hi") == "hi"
    assert mail_body_or_raise("hi") == "hi"
    assert mail_name_or_raise(" Hughes ") == "Hughes"
    assert mail_text_or_raise(" hi ", "x") == "hi"
    assert mail_url_or_raise("https://example.com") == \
        "https://example.com"
    assert mail_date_or_raise("2026-12-31") == "2026-12-31"
    assert mail_phone_or_raise("+12345678") == "+12345678"
    for fn in (mail_subject_or_raise, mail_body_or_raise,
               mail_name_or_raise, mail_url_or_raise,
               mail_date_or_raise, mail_scheduled_or_raise,
               mail_phone_or_raise):
        with pytest.raises(ValueError):
            fn(EVIL)
    with pytest.raises(ValueError):
        mail_text_or_raise(EVIL, "x")
    with pytest.raises(ValueError):
        mail_str_list_or_raise([EVIL], "x")
    with pytest.raises(ValueError):
        mail_headers_or_raise({EVIL: "v"})
    with pytest.raises(ValueError):
        mail_headers_or_raise({"k": EVIL})
    assert mail_headers_or_raise({"k": "v"}) == {"k": "v"}
    assert mail_str_list_value(["a", EVIL, 1]) == ["a"]


def test_sms_evil_str_raises_value_error_not_hook():
    assert sms_sender_or_raise("Jarvis") == "Jarvis"
    assert sms_recipient_or_raise("+12345678") == "+12345678"
    assert sms_content_or_raise("hi") == "hi"
    assert sms_tag_or_raise("t") == "t"
    assert sms_web_url_or_raise("https://example.com") == \
        "https://example.com"
    for fn in (sms_sender_or_raise, sms_recipient_or_raise,
               sms_content_or_raise, sms_tag_or_raise,
               sms_web_url_or_raise, sms_scheduled_or_raise):
        with pytest.raises(ValueError):
            fn(EVIL)
