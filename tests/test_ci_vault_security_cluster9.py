"""Joined/camel/single-word credential labels + CN token labels.

Cluster8 covered two-word space labels (``api key <v>``), but the
joined forms (``api_key`` / ``apikey`` / ``secret-key`` / ``apiKey``),
single-word labels (``passphrase`` / ``pwd`` / ``otp`` / ``cookie`` /
``authorization`` / ``credential``), separator/bracket forms
(``api key - <v>``, ``[api key] <v>``) and Chinese ``令牌``/``凭证``
space values rode redact_text, leak_violations and leak_scan
untouched.  All three mirrors now judge the same shape; value must
look like a credential (digit or mixed case, >=12) so prose keeps.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    REDACTION_VERSION, contains_secret, leak_violations, redact_text)

VALUE = "abcdef123456"
BAD = (
    f"api_key {VALUE}", f"apikey {VALUE}", f"apiKey {VALUE}",
    f"secret-key {VALUE}", f"secret_key {VALUE}",
    f"access_token {VALUE}", f"client_secret {VALUE}",
    f"session_id {VALUE}", f"magic_link {VALUE}",
    f"passphrase {VALUE}", f"pass phrase {VALUE}", f"pwd {VALUE}",
    f"otp {VALUE}", f"recovery code {VALUE}", f"backup code {VALUE}",
    f"cookie {VALUE}", f"authorization {VALUE}",
    f"credential {VALUE}", f"credentials {VALUE}",
    f"令牌 {VALUE}", f"访问令牌 {VALUE}", f"刷新令牌 {VALUE}",
    f"凭证 {VALUE}",
    f"api key - {VALUE}", f"api key | {VALUE}", f"[api key] {VALUE}",
    f"(api key) {VALUE}", f"'api key' {VALUE}", f"api  key  {VALUE}",
    f"api key: {VALUE}", f"authorization: {VALUE}",
)
GOOD = (
    "api key rotation scheduled", "cookie policy explained",
    "cookie consent banner", "authorization header required",
    "authorization required here", "credentials management guide",
    "credential helper configured", "passphrase policy notes",
    "pwd shows current directory", "otp required for login",
    "recovery code explained", "backup code generation",
    "令牌 轮换说明", "凭证 管理说明",
    "api key - rotation scheduled", "token | expired yesterday",
    "public key fingerprint shown", "session id explained here",
)


def test_joined_credential_labels_redacted_and_scanned():
    assert REDACTION_VERSION == "58"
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
