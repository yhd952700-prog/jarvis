"""Space-separated credential labels redacted + scanned in all mirrors.

``api token <value>`` was redacted/scanned, but the two-word key
labels (``api key`` / ``secret key`` / ``private key`` / ``client
secret`` ...) and ``password is <value>`` / ``密码 <value>`` rode
redact_text, leak_violations and leak_scan untouched, while the
judgement layer already refused ``api key abcdef123456`` as
secret-shaped.  All three mirrors now judge the same shape; value
must look like a credential (digit or mixed case, >=12) so prose
(``api key rotation``) keeps.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    contains_secret, leak_violations, redact_text)

VALUE = "abcdef123456"
BAD = (
    f"api key {VALUE}", f"secret key {VALUE}",
    f"private key {VALUE}", f"access key {VALUE}",
    f"signing key {VALUE}", f"encryption key {VALUE}",
    f"master key {VALUE}", f"client secret {VALUE}",
    f"session id {VALUE}", f"magic link {VALUE}",
    f"token {VALUE}", f"api key is {VALUE}",
    "password is hunter2secret", "密码 hunter2secret",
    "口令 hunter2secret", f"密钥 {VALUE}", f"私钥 {VALUE}",
)
GOOD = (
    "token expired yesterday", "api key rotation scheduled",
    "access token expired", "secret key management guide",
    "private key infrastructure", "client secret rotation policy",
    "session id explained here", "magic link sign in flow",
    "password is incorrect", "password manager notes",
    "密码 管理员", "密钥 轮换说明", "api key is required",
    "secret key is missing",
)


def test_space_credential_labels_redacted_and_scanned():
    for bad in BAD:
        assert VALUE not in redact_text(bad), bad
        assert "hunter2secret" not in redact_text(bad), bad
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
