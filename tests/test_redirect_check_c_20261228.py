"""redirect-check-c 2026-12-28 守卫（探针先实证）。

凭据头词表漏同义词（passphrase/passcode/totp/hmac/
authentication/authorisation/recovery-code 等）、粘连拼写
（authtoken/sessionid/secretkey）、复数/数字后缀
（tokens/token2）、分隔符变体（X.Auth.Token）与影子拼写
（全角/同形/零宽），跨源重定向照带。原源校验器只剥
If-None-Match/If-Modified-Since，If-Match/If-Unmodified-Since/
If-Range/Referer 跨源照带。登记 docs/REDIRECT-CHECK-C-20261228.md。
"""
import io
import urllib.request


def test_credential_header_synonyms_glued_shadow():
    from src.common.redirect_guard import is_credential_header

    for name in (
            "X-Passphrase", "X-Passcode", "X-Passkey", "X-TOTP",
            "X-HOTP", "X-MFA", "X-2FA-Code", "X-HMAC", "X-PAT",
            "X-Authentication", "X-Authorisation",
            "X-Recovery-Code", "X-Backup-Code",
            "X-Verification-Code", "X-One-Time-Code",
            "X-Invite-Code", "X-Mnemonic", "X-Seed-Phrase",
            "authtoken", "accesstoken", "refreshtoken", "sessionid",
            "secretkey", "privatekey", "clientsecret",
            "sharedaccesssignature", "recoverycode",
            "tokens", "keys", "secrets", "cookies", "sessions",
            "passwords", "token2", "auth2",
            "X.Auth.Token", "X Auth Token", "X/Auth",
            "Ｘ-Ａｕｔｈ", "Аuthorization", "Au\u200bth",
            "X-Passphrases", "X-TOTPs"):
        assert is_credential_header(name), name
    for name in ("Accept", "Notion-Version", "X-Custom", "Monkey",
                 "Keyboard", "Author", "X-Client-Id",
                 "X-Country-Code", "X-Language-Code",
                 "Content-Type", "X-Signing", "X-Encryption"):
        assert not is_credential_header(name), name


def test_origin_bound_headers():
    from src.common.redirect_guard import is_origin_bound_header

    for name in ("If-None-Match", "If-Modified-Since", "If-Match",
                 "If-Unmodified-Since", "If-Range", "Referer",
                 "Referrer", "Ｉｆ-Ｍａｔｃｈ"):
        assert is_origin_bound_header(name), name
    for name in ("Accept", "Range", "X-Custom"):
        assert not is_origin_bound_header(name), name


def test_cross_origin_strips_synonym_and_origin_bound():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler()
    req = urllib.request.Request("https://a.example/x", method="GET")
    req.add_header("X-Passphrase", "hunter2")
    req.add_header("If-Match", '"etag1"')
    req.add_header("Referer", "https://a.example/private?x=1")
    req.add_header("Accept", "application/json")
    new_req = h.redirect_request(
        req, io.BytesIO(b""), 302, "r", {}, "https://b.example/y")
    names = {k.lower() for k, _ in new_req.header_items()}
    assert "x-passphrase" not in names
    assert "if-match" not in names
    assert "referer" not in names
    assert "accept" in names
    # 同源保留
    req2 = urllib.request.Request("https://a.example/x", method="GET")
    req2.add_header("X-Passphrase", "hunter2")
    req2.add_header("Referer", "https://a.example/private?x=1")
    same = h.redirect_request(
        req2, io.BytesIO(b""), 302, "r", {}, "https://a.example/y")
    names2 = {k.lower() for k, _ in same.header_items()}
    assert "x-passphrase" in names2 and "referer" in names2
