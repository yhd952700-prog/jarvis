"""redaction-check guards: docs/REDACTION-CHECK-20261226.md"""
from src.common.redaction import (
    leak_violations,
    log_fingerprint,
    pii_violations,
    redact_log_text,
    redact_pii_obj,
    redact_pii_text,
    redact_secrets,
    redact_text,
)


def test_placeholder_prefix_does_not_hide_real_secret_from_leak_gate():
    for raw in (
        "password=***realSecret12345",
        "password=<realSecret12345>",
        "https://x.test/?key=***realSecret12345",
        "Cookie: ***sessionValue12345",
        "https://user:***realPass123@host.test/",
        "recovery_code=***realCode12345",
    ):
        assert leak_violations(raw), raw
    # exact placeholders stay clean
    assert leak_violations("password=***REDACTED***") == []
    assert leak_violations("GET /v1/health?key=***REDACTED*** HTTP/1.1") == []
    assert leak_violations("Cookie: ***REDACTED***") == []
    assert leak_violations('{"token": "sk-***REDACTED***"}') == []
    assert leak_violations("password=***REDACTED***tail456")


def test_azure_chinese_fullwidth_and_space_header_credentials():
    cases = [
        ("AccountKey=abcDEF1234567890+/xyz==", "abcDEF1234567890"),
        ("密码：myRealPass123", "myRealPass123"),
        ("口令=myRealPass123", "myRealPass123"),
        ("api_key：abcDEF1234567890", "abcDEF1234567890"),
        ("password＝myRealPass123", "myRealPass123"),
        ("x-api-key abcDEF1234567890xyz", "abcDEF1234567890xyz"),
    ]
    for raw, secret in cases:
        assert secret not in redact_text(raw), raw
        assert leak_violations(raw), raw
        assert leak_violations(redact_text(raw)) == [], raw


def test_webhook_and_telegram_tokens():
    slack = (
        "https://hooks." + "slack.com/services/"
        + "T00000000/B00000000/" + "X" * 24
    )
    discord = (
        "https://discord.com/api/" + "webhooks/123456789012345678/"
        + "abcdefghijklmnopqrstuvwxyz" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_abc"
    )
    telegram = "bot " + "123456789:" + "AAE" + "abcdefghijklmnopqrstuvwxyz0123456789"
    for raw, secret in ((slack, "XXXXXXXX"), (discord, "abcdefghijklmnop"),
                        (telegram, "AAEabc")):
        assert secret not in redact_text(raw), raw
        assert leak_violations(raw), raw
        assert leak_violations(redact_text(raw)) == [], raw


def test_redact_secrets_sets_key_names_and_field_vocabulary():
    out = redact_secrets({
        "note": {"sk-abcdefgh12345678", "hello"},
        "frozen": frozenset(["password=realPass123"]),
        "sk-abcdefgh12345678": "x",
        "user@example.com": "y",
        "bearer": "abc123456",
        "otp": "123456",
        "monkey": "banana",
    })
    blob = repr(out)
    for secret in ("abcdefgh12345678", "realPass123", "user@example.com",
                   "abc123456", "123456"):
        assert secret not in blob
    assert out["monkey"] == "banana"
    assert log_fingerprint(bytearray(b"secret")) == log_fingerprint(b"secret")


def test_log_absolute_paths_and_spaced_user():
    out = redact_log_text(
        "fail /etc/shadow /private/tmp/x.log /Volumes/Data/secret.txt")
    for frag in ("/etc/", "/private/", "/Volumes/"):
        assert frag not in out
    assert "Smith" not in redact_text("/Users/John Smith/file.txt")
    assert "zhangsan" not in redact_text(r"\\fileserver\share\zhangsan\doc.txt")


def test_pii_hk_phone_spaced_id_and_int_key():
    assert "9871" not in redact_pii_text("call +852 9871 8421 now")
    assert pii_violations("call +852 9871 8421") == ["电话"]
    # valid-checksum ID in 6-8-4 spaced form
    assert "110101" not in redact_pii_text("id 110101 19900101 1237 end")
    assert "身份证" in pii_violations("id 110101 19900101 1237 end")
    assert "13800138000" not in repr(redact_pii_obj({13800138000: "x"}))
