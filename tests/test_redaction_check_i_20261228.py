"""redaction-check-i: path tokens, SQL/ACL creds, quoted Bearer, space codes,
invite/magic kv, csrf/session, vendor prefixes, encoded/b64 evasion.
All three faces: redact_text, leak_violations, leak_scan.scan_text."""
from src.common.leak_scan import scan_text
from src.common.redaction import REDACTION_VERSION, contains_secret, leak_violations, redact_text

TOK = "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"
LEAKS = [
    f"open https://app.example.com/magic-link/{TOK} now",
    f"open https://app.example.com/reset-password/{TOK} now",
    f"open https://app.example.com/invite/{TOK} now",
    f"open https://app.example.com/verify-email/{TOK} now",
    f"key nvapi-{TOK}abcd end",
    f"key nfp_{TOK} end",
    f"key as-{TOK} end",
    f"key sk_car_{TOK} end",
    "CREATE USER app WITH PASSWORD 'hunter2secret';",
    "CREATE USER app IDENTIFIED BY 'hunter2secret';",
    "ACL SETUSER app on >hunter2secret ~* &* +@all",
    f'Authorization: Bearer "{TOK}"',
    "验证码 123456 请勿泄露",
    "Your verification code is 123456",
    "reset code 123456",
    "magic code: AbCdEfGhIjKlMnOp",
    "invite_code=AbCdEfGhIjKlMnOpQrSt",
    "magic_link=AbCdEfGhIjKlMnOpQrSt",
    f"X-CSRFToken: {TOK}",
    f"session={TOK}; Path=/",
    f"key sk%2D{TOK} end",
    f"key \\u0073k-{TOK} end",
    "key c2stQWJDZEVmR2hJaktM end",
    "cGFzc3dvcmQ6IGh1bnRlcjI=",
]
BENIGN = [
    "invite your team from settings page",
    "magic link login is enabled for this workspace",
    "open https://app.example.com/invite/team-settings now",
    "verification code is required to continue",
    "session=active; Path=/",
    "reset password instructions are in the help centre",
]


def test_version_bumped():
    assert REDACTION_VERSION == "53"


def test_redact_masks_all():
    for text in LEAKS:
        out = redact_text(text)
        assert TOK not in out and "hunter2secret" not in out, text
        assert "123456" not in out or "code" not in text.lower() and "验证码" not in text, text


def test_violations_flag_all():
    for text in LEAKS:
        assert contains_secret(text), text
        assert leak_violations(text), text


def test_scan_flags_all():
    for text in LEAKS:
        assert scan_text(text), text


def test_benign_kept():
    for text in BENIGN:
        assert redact_text(text) == text, text
        assert not contains_secret(text), text
        assert not scan_text(text), text


def test_idempotent():
    for text in LEAKS:
        once = redact_text(text)
        assert redact_text(once) == once, text
