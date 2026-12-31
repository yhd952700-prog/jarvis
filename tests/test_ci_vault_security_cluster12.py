"""Session/auth/code/store label remainder family.

Cluster8-11 covered token/key/secret/phrase/code labels, but the
bare session/csrf/oauth/pin/captcha labels, registration/invitation
code (invite code was covered, invitation was not), seed/wallet
(seed phrase/wallet seed were covered, bare forms were not) and
keystore/truststore still leaked credential-like space values on all
three mirrors, as did Chinese 注册码/恢复码/备用码/卡密/凭据/
连接串/连接字符串/会话.  Values must look like credentials, prose
keeps, public-key material stays unmasked.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    REDACTION_VERSION, contains_secret, leak_violations, redact_text)

VALUE = "Abcdef123456"
BAD = (
    f"session {VALUE}", f"csrf {VALUE}", f"oauth {VALUE}",
    f"pin {VALUE}", f"captcha {VALUE}",
    f"registration code {VALUE}", f"invitation code {VALUE}",
    f"registration_code={VALUE}", f"invitation-code: {VALUE}",
    f"seed {VALUE}", f"wallet {VALUE}",
    f"keystore {VALUE}", f"truststore {VALUE}",
    f"注册码 {VALUE}", f"恢复码 {VALUE}", f"备用码 {VALUE}",
    f"卡密 {VALUE}", f"凭据 {VALUE}", f"凭据：{VALUE}",
    f"连接串 {VALUE}", f"连接串={VALUE}",
    f"连接字符串 {VALUE}", f"会话 {VALUE}",
    "注册码 123456", "恢复码 123456", "备用码 123456", "卡密 123456",
)
GOOD = (
    "session notes from today",
    "session=active",
    "csrf protection enabled",
    "oauth flow diagram",
    "pin board in office",
    "captcha challenge failed",
    "registration code required",
    "invitation code expired",
    "seed round funding",
    "wallet address book",
    "keystore file path",
    "truststore configuration",
    "public key fingerprint",
    "注册码使用说明",
    "恢复码保管须知",
    "凭据管理规范",
    "连接串格式说明",
    "会话记录归档",
)


def test_label_remainder_redacted_and_scanned():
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
