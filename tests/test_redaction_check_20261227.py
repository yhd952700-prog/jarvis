"""redaction-check 20261227 守卫：厂商令牌/标注凭据/编码规避/evil 形状。

探针假值、临时目录；脱敏、自检、导出闸三面同判，良性文本不误伤。
"""
import os

from src.common.leak_scan import scan_text
from src.common.redaction import (
    leak_violations,
    log_fingerprint,
    pii_violations,
    redact_pii_obj,
    redact_pii_text,
    redact_secrets,
    redact_text,
)

VENDOR_TOKENS = [
    "lin_api_0123456789abcdefghijklmnopqrstuv",
    "ntn_0123456789abcdefghijklmnopqrstuv0123456789",
    "secret_0123456789abcdefghijklmnopqrstuv01234567",
    "pat0123456789abcd."
    "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcd",
    "dp.st.heroku.0123456789abcdefghijklmnopqrstuv",
    "hvs.CAESIJ0123456789abcdefghijklmnopqrstuv",
    "glrt-" "0123456789abcdefghij",
    "dop_v1_0123456789abcdef0123456789abcdef"
    "0123456789abcdef0123456789abcdef",
    "HRKU-" "01234567-89ab-cdef-0123-456789abcdef",
    "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA.Gabcde."
    "0123456789abcdefghijklmnopqrstuvwx",
    "xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi",
]


def test_vendor_tokens_three_surfaces():
    for token in VENDOR_TOKENS:
        assert token not in redact_text(f"tok {token} end"), token
        assert leak_violations(f"tok {token} end"), token
        assert scan_text(f"tok {token} end"), token
    # 良性近形不误伤
    assert redact_text("linear algebra notes") == "linear algebra notes"
    assert not leak_violations("pattern matching is fun")
    assert not scan_text("pattern matching is fun")


def test_labeled_otp_pin_seed_mnemonic_ssn():
    text = ("otp_code=123456 pin_code=9876 totp_secret=JBSWY3DPEHPK3PXP "
            "seed_phrase: abandon ability able about above absent absorb "
            "abstract absurd abuse access accident")
    out = redact_text(text)
    assert "123456" not in out and "9876" not in out
    assert "abandon" not in out and "accident" not in out
    assert leak_violations(text)
    assert scan_text(text)
    assert redact_secrets({"totp": "JBSWY3DP", "seed_phrase": "abandon ability",
                           "mnemonic": "abandon ability"}) == {
        "totp": "[REDACTED]", "seed_phrase": "[REDACTED]",
        "mnemonic": "[REDACTED]"}
    ssn = "SSN: 123-45-6789 social_security_number=123-45-6789"
    assert "123-45-6789" not in redact_pii_text(ssn)
    assert "123-45-6789" not in redact_text(ssn)
    assert pii_violations(ssn)
    assert redact_pii_obj({"social_security_number": "123-45-6789"}) == {
        "social_security_number": "***REDACTED***"}
    # 无标注九位串不冒充 SSN
    assert redact_pii_text("order 123-45-6789 shipped") == \
        "order 123-45-6789 shipped"


def test_encoded_fullwidth_zwsp_evasion():
    for text in ("password%3DFAKESECRETVALUE123",
                 r"password\u003dFAKESECRETVALUE123",
                 "password%3AFAKESECRETVALUE123",
                 "ｐａｓｓｗｏｒｄ＝ＦＡＫＥＳＥＣＲＥＴ１２３",
                 "sk-\u200b0123456789abcdefghijklmnopqrstuv",
                 "api_key\u200b=FAKESECRETVALUE123"):
        assert "FAKESECRET" not in redact_text(text), text
        assert "0123456789abcdefghij" not in redact_text(text), text
        assert leak_violations(text), text
        assert scan_text(text), text


class _EvilDict(dict):
    def items(self):
        raise RuntimeError("SECRETLEAK123")


class _EvilList(list):
    def __iter__(self):
        raise RuntimeError("SECRETLEAK123")


class _EvilStr(str):
    def __str__(self):
        raise RuntimeError("SECRETLEAK123")


class _EvilPath(os.PathLike):
    def __fspath__(self):
        raise RuntimeError("SECRETLEAK123")


def test_evil_shapes_fail_closed_no_echo():
    assert redact_secrets(_EvilDict(a=1)) == {}
    assert redact_secrets({"a": _EvilList([1])}) == {"a": "[REDACTED]"}
    assert redact_secrets({"a": _EvilStr("x")}) == {"a": "[REDACTED]"}
    assert redact_pii_obj(_EvilDict(a=1)) == "***REDACTED***"
    assert redact_pii_obj({"a": _EvilList([1])}) == {"a": "***REDACTED***"}
    assert redact_text(_EvilPath()) == ""
    assert leak_violations(_EvilPath()) == ["不可扫描"]
    assert "SECRETLEAK" not in log_fingerprint(_EvilStr("x"))
    # 合法形状保活
    assert redact_secrets({"note": "hello", "n": 3}) == {"note": "hello", "n": 3}
    assert redact_pii_obj({"note": "hello", "n": 3}) == {"note": "hello", "n": 3}
