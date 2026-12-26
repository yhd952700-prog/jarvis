"""redirect-sweep: cross-origin redirects must not carry credentials.

urllib copies every header to the redirect target; httpx strips only
Authorization/Cookie, not custom credential headers (X-Api-Key etc.).
"""
import ast
import io
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _redirect(handler, url, newurl, headers=None, code=302, method="GET"):
    req = urllib.request.Request(url, headers=headers or {}, method=method)
    return handler.redirect_request(
        req, io.BytesIO(b""), code, "Found", {}, newurl)


def test_urllib_cross_origin_strips_credential_headers():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    new = _redirect(
        CredentialSafeRedirectHandler(),
        "https://api.example.com/v1/me",
        "https://evil.example.net/steal",
        headers={
            "Authorization": "Bearer SECRET",
            "X-Api-Key": "SECRET",
            "api-key": "SECRET",
            "X-Figma-Token": "SECRET",
            "PRIVATE-TOKEN": "SECRET",
            "X-Shopify-Access-Token": "SECRET",
            "Cookie": "session=SECRET",
            "X-Custom-Signature": "SECRET",
            "Accept": "application/json",
            "Notion-Version": "2022-06-28",
        },
    )
    names = {k.lower() for k in new.headers}
    assert not names & {
        "authorization", "x-api-key", "api-key", "x-figma-token",
        "private-token", "x-shopify-access-token", "cookie",
        "x-custom-signature",
    }, names
    assert "accept" in names and "notion-version" in names


def test_urllib_same_origin_keeps_headers_and_upgrade_keeps():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler()
    new = _redirect(h, "https://api.example.com/v1/me",
                    "https://api.example.com/v2/me",
                    headers={"Authorization": "Bearer S"})
    assert new.get_header("Authorization") == "Bearer S"
    # http -> https same host is an upgrade, credentials may stay
    new = _redirect(h, "http://api.example.com/v1/me",
                    "https://api.example.com/v1/me",
                    headers={"Authorization": "Bearer S"})
    assert new.get_header("Authorization") == "Bearer S"


def test_urllib_downgrade_and_userinfo_and_ftp_refused():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler()
    for newurl in ("http://api.example.com/v1/me",
                   "https://user:pass@api.example.com/v1/me",
                   "ftp://api.example.com/file"):
        with pytest.raises(urllib.error.HTTPError):
            _redirect(h, "https://api.example.com/v1/me", newurl,
                      headers={"Authorization": "Bearer S"})


def test_urllib_same_origin_only_refuses_cross_origin():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler(same_origin_only=True)
    with pytest.raises(urllib.error.HTTPError):
        _redirect(h, "https://oauth.example.com/token",
                  "https://evil.example.net/token",
                  headers={"Accept": "application/json"}, method="POST")
    new = _redirect(h, "https://oauth.example.com/token",
                    "https://oauth.example.com/token2", method="POST")
    assert new.full_url.endswith("/token2")


def test_integrations_no_raw_urlopen():
    """Every integrations call site goes through the credential-safe
    authority (url-sweep registered residual: 26 files / 45 sites)."""
    offenders = []
    for path in sorted((ROOT / "src" / "integrations").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                name = func.attr if isinstance(func, ast.Attribute) else \
                    getattr(func, "id", "")
                if name == "urlopen":
                    offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []


def test_httpx_client_strips_custom_credential_headers_cross_origin():
    httpx = pytest.importorskip("httpx")
    from src.common.http_client import httpx_client

    seen = []

    def handler(request):
        seen.append((str(request.url), dict(request.headers)))
        if "start" in str(request.url):
            return httpx.Response(
                302, headers={"Location": "https://evil.example.net/x"})
        return httpx.Response(200, text="ok")

    with httpx_client(transport=httpx.MockTransport(handler),
                      follow_redirects=True) as client:
        client.get("https://api.example.com/start", headers={
            "Authorization": "Bearer S", "X-Api-Key": "K",
            "Accept": "application/json"})
    assert len(seen) == 2
    second = {k.lower() for k in seen[1][1]}
    assert "x-api-key" not in second and "authorization" not in second
    assert "accept" in second
