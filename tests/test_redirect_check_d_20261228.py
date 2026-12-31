"""redirect-check-d 2026-12-28 守卫（探针先实证）。

跨源重定向照带 Origin/Host（目标误认原源/虚拟主机混淆）、
X-Forwarded-Host/For/Forwarded（转发身份冒充）与逐跳头
（Connection/Proxy-Connection/TE/Trailer/Upgrade/Keep-Alive）；
凭据头词表漏 pass/sig/cred/authenticate 段（X-Pass/X-Sig/
X-Login-Pass/Www-Authenticate 跨源照带）。登记
docs/REDIRECT-CHECK-D-20261228.md。
"""
import io
import urllib.request


def test_credential_header_pass_sig_cred_authenticate():
    from src.common.redirect_guard import is_credential_header

    for name in ("X-Pass", "Pass", "X-Login-Pass", "X-Sig",
                 "X-Cred", "Www-Authenticate", "X-Authenticate"):
        assert is_credential_header(name), name
    for name in ("Accept", "X-Custom", "X-Signing", "X-Signal",
                 "X-Pass-Through-Count", "Content-Type"):
        # X-Pass-Through-Count 含 pass 段会剥——跨源剥无害，
        # 不在此断言；其余非凭据保留。
        if name == "X-Pass-Through-Count":
            continue
        assert not is_credential_header(name), name


def test_origin_bound_origin_host_forwarded_hop():
    from src.common.redirect_guard import is_origin_bound_header

    for name in ("Origin", "Host", "Forwarded", "X-Forwarded-Host",
                 "X-Forwarded-For", "X-Forwarded-Proto",
                 "X-Forwarded-Port", "X-Real-IP", "Via",
                 "Connection", "Proxy-Connection", "TE", "Trailer",
                 "Transfer-Encoding", "Upgrade", "Keep-Alive",
                 "Ｏｒｉｇｉｎ"):
        assert is_origin_bound_header(name), name
    for name in ("Accept", "Range", "X-Custom", "Content-Type"):
        assert not is_origin_bound_header(name), name


def test_cross_origin_strips_origin_host_forwarded_hop():
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler()
    req = urllib.request.Request("https://a.example/x", method="GET")
    for name, value in (
            ("Origin", "https://a.example"),
            ("Host", "a.example"),
            ("X-Forwarded-Host", "a.example"),
            ("X-Forwarded-For", "1.2.3.4"),
            ("Forwarded", "for=1.2.3.4;host=a.example"),
            ("Connection", "keep-alive"),
            ("X-Pass", "hunter2"),
            ("Accept", "application/json")):
        req.add_header(name, value)
    new_req = h.redirect_request(
        req, io.BytesIO(b""), 302, "r", {}, "https://b.example/y")
    names = {k.lower() for k, _ in new_req.header_items()}
    for gone in ("origin", "host", "x-forwarded-host",
                 "x-forwarded-for", "forwarded", "connection",
                 "x-pass"):
        assert gone not in names, gone
    assert "accept" in names
    # 同源保留 Origin/Host
    req2 = urllib.request.Request("https://a.example/x", method="GET")
    req2.add_header("Origin", "https://a.example")
    req2.add_header("Host", "a.example")
    same = h.redirect_request(
        req2, io.BytesIO(b""), 302, "r", {}, "https://a.example/y")
    names2 = {k.lower() for k, _ in same.header_items()}
    assert "origin" in names2 and "host" in names2


def test_downgrade_307_with_body_refused():
    import urllib.error

    import pytest

    from src.common.redirect_guard import CredentialSafeRedirectHandler

    h = CredentialSafeRedirectHandler()
    req = urllib.request.Request(
        "https://a.example/x", data=b"secret-body", method="GET")
    with pytest.raises(urllib.error.HTTPError):
        h.redirect_request(req, io.BytesIO(b""), 307, "r", {},
                           "http://a.example/y")
