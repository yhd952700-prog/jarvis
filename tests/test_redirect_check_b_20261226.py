"""redirect-check-b 2026-12-26 守卫（探针先实证）。

redirect-sweep 建了 urllib 凭据权威、origin-check 修了 urllib
跨端口升级；httpx 孪生面仍自写同源判定：跨端口升级照带
X-Api-Key、https->http 降级照跟（307 明文送 body）、
userinfo/ftp 目标照跟、If-None-Match 跨源不剥。凭据头词表
漏 camelCase（authToken）/X-Csrftoken/bearer/jwt/otp 等。
登记 docs/REDIRECT-CHECK-B-20261226.md。
"""
import io
import urllib.error
import urllib.request

import pytest


def test_credential_header_vocabulary():
    from src.common.redirect_guard import is_credential_header

    for name in ("X-Csrftoken", "X-CSRFToken", "authToken",
                 "accessToken", "ApiToken", "X-ApiToken", "X-Bearer",
                 "X-JWT-Assertion", "X-OTP", "X-Pin", "X-DSN",
                 "X-Pwd", "X-Key-Id", "clientSecret"):
        assert is_credential_header(name), name
    for name in ("Accept", "Notion-Version", "X-Custom", "Monkey",
                 "X-Client-Id", "Content-Type"):
        assert not is_credential_header(name), name
    assert not is_credential_header(None)
    assert not is_credential_header(["Authorization"])


def _httpx_seen(loc, code=302, start="https://a.example/x",
                headers=None, content=b"secret"):
    httpx = pytest.importorskip("httpx")
    from src.common.http_client import httpx_client

    seen = []

    def handler(request):
        seen.append((str(request.url), dict(request.headers),
                     request.content))
        if len(seen) == 1:
            return httpx.Response(code, headers={"Location": loc})
        return httpx.Response(200)

    with httpx_client(transport=httpx.MockTransport(handler),
                      follow_redirects=True) as client:
        client.post(start, headers=headers or {
            "Authorization": "Bearer s", "X-Api-Key": "k",
            "X-Csrftoken": "c", "If-None-Match": '"e"',
            "Accept": "application/json"}, content=content)
    return seen


def test_httpx_cross_port_upgrade_strips_credentials():
    seen = _httpx_seen("https://a.example:8443/y",
                       start="http://a.example:8080/x")
    names = {k.lower() for k in seen[-1][1]}
    assert "x-api-key" not in names and "x-csrftoken" not in names
    assert "if-none-match" not in names and "accept" in names
    # 默认端口对升级仍保留
    seen = _httpx_seen("https://a.example/y",
                       start="http://a.example/x")
    names = {k.lower() for k in seen[-1][1]}
    assert "x-api-key" in names


def test_httpx_downgrade_userinfo_ftp_refused():
    for loc, code in (("http://a.example/y", 307),
                      ("http://a.example/y", 302),
                      ("https://user:pass@evil.example/", 302),
                      ("ftp://evil.example/", 302)):
        with pytest.raises(Exception):
            _httpx_seen(loc, code=code)


def test_httpx_follow_flag_only_true():
    httpx = pytest.importorskip("httpx")
    from src.common.http_client import httpx_client

    seen = []

    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(
            302, headers={"Location": "https://evil.example/"})

    with httpx_client(transport=httpx.MockTransport(handler),
                      follow_redirects="false") as client:
        resp = client.get("https://a.example/x")
    assert resp.status_code == 302 and len(seen) == 1


def test_urllib_garbage_newurl_refused_not_crash():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler()
    for newurl in (None, ["https://evil.example/"], 42):
        req = urllib.request.Request("https://a.example/x", method="GET")
        with pytest.raises(urllib.error.HTTPError):
            h.redirect_request(req, io.BytesIO(b""), 302, "r", {}, newurl)
    with pytest.raises(TypeError):
        CredentialSafeRedirectHandler(refusal_error="nope")
