"""Space-value label remainder family.

Cluster8-10 covered two-word/joined/phrase/code/key labels, but
labels whose kv form was already credential (``auth=``/``secret=``/
``key=``/``passcode=``/``signature=``/``psk=``) still leaked in
space form (``auth <v>``, ``gift card <v>``, ``jwt <v>``,
``connection string <v>`` ...), as did Chinese ``兑换码/确认码/
礼品卡``.  All three mirrors now judge the same shapes; prose keeps.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    REDACTION_VERSION, contains_secret, leak_violations, redact_text)

VALUE = "Abcdef123456"
BAD = (
    f"auth {VALUE}", f"secret {VALUE}", f"key {VALUE}",
    f"passcode {VALUE}", f"pass code {VALUE}",
    f"confirm code {VALUE}", f"confirmation code {VALUE}",
    f"referral code {VALUE}", f"gift card {VALUE}",
    f"voucher code {VALUE}", f"coupon code {VALUE}",
    f"jwt {VALUE}", f"signature {VALUE}",
    f"webhook secret {VALUE}", f"app secret {VALUE}",
    f"api secret {VALUE}", f"network key {VALUE}",
    f"preshared key {VALUE}", f"pre-shared key {VALUE}",
    f"psk {VALUE}", f"two factor code {VALUE}",
    f"two-factor code {VALUE}", f"2fa code {VALUE}",
    f"mfa code {VALUE}", f"totp {VALUE}", f"hotp {VALUE}",
    f"authenticator code {VALUE}", f"account key {VALUE}",
    f"storage key {VALUE}", f"connection string {VALUE}",
    f"deploy key {VALUE}",
    f"兑换码 {VALUE}", f"确认码 {VALUE}", f"礼品卡 {VALUE}",
    "兑换码 123456", "确认码 123456",
)
GOOD = (
    "key rotation is scheduled",
    "secret sauce recipe",
    "auth flow diagram",
    "signature dish of the house",
    "gift card balance check",
    "connection string format docs",
    "key management service",
    "public key fingerprint",
    "兑换码使用说明",
)


def test_space_label_remainder_redacted_and_scanned():
    assert REDACTION_VERSION == "45"
    for bad in BAD:
        assert VALUE not in redact_text(bad), bad
        assert scan_text(bad), bad
        assert leak_violations(bad), bad
        assert contains_secret(bad), bad


def test_redacted_output_scans_clean():
    for bad in BAD:
        out = redact_text(bad)
        assert scan_text(out) == {}, (bad, out)
        assert leak_violations(out) == [], (bad, out)


def test_prose_keeps():
    for good in GOOD:
        assert redact_text(good) == good, good
        assert scan_text(good) == {}, good
        assert leak_violations(good) == [], good
