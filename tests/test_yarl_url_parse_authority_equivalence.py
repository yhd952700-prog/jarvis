"""yarl URL 校验解析唯一权威等价/负测（全球扩展第二十批分片 A）。

旧面四处各写一套 ``urllib.parse.urlparse`` 校验（security
InputValidator.validate_url、model_hub oauth 端点、tasks webpush
endpoint、upgrade 更新源）。探针实测旧缺陷（基线 e8063160）：

* validate_url 收坏端口（:99999 / :abc）、空格主机、换行注入、
  反斜杠 authority 混淆、999.999.999.999、端口 0、空标签域名；
* oauth 端点从不访问 ``parsed.port``，坏端口/空格主机照收；
* webpush/upgrade 同样收空格/控制字符/非法百分号转义，靠后续
  白名单/DNS 偶然拦截，校验层本身不 fail-closed。

yarl 1.25.1 已在锁（requirements:1018、uv.lock）、oss-registry
原 used:no、Apache-2.0。本批收 src/common/url_parse.py 单出口为
HTTP(S) 等 authority URL 校验解析唯一权威（yarl 解析/归一 + 外壳
fail-closed 门 + idna_host 既有 IDN 权威），四处调用方全委托、
删 urlparse 手写校验；各调用方策略（scheme/userinfo/fragment/
白名单/私网/DNS）与错误文案契约不变。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.url_parse import UrlParseError, parse_absolute_url
from src.model_hub.oauth import OAuthError, _validate_endpoint, is_loopback_url
from src.security.input_sanitizer import InputValidator
from src.tasks.webpush import validate_push_endpoint
from src.upgrade.errors import ManifestError
from src.upgrade.sources import validate_remote_url

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_yarl_is_sole_url_validation_parse_authority() -> None:
    common = (REPO_ROOT / "src/common/url_parse.py").read_text(encoding="utf-8")
    assert "from yarl import URL" in common
    for rel in (
        "src/security/input_sanitizer.py",
        "src/model_hub/oauth.py",
        "src/tasks/webpush.py",
        "src/upgrade/sources.py",
    ):
        source = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "src.common.url_parse" in source, rel
        assert "urlparse" not in source, rel
    sanitizer = (REPO_ROOT / "src/security/input_sanitizer.py").read_text(
        encoding="utf-8"
    )
    assert "_URL_PATTERN" not in sanitizer


@pytest.mark.parametrize(
    "raw,scheme,host,host_ascii,port,explicit",
    [
        ("https://example.com/path", "https", "example.com", "example.com", 443, None),
        ("HTTPS://EXAMPLE.COM/Path", "https", "example.com", "example.com", 443, None),
        ("http://localhost:8080/x", "http", "localhost", "localhost", 8080, 8080),
        ("https://127.0.0.1/admin", "https", "127.0.0.1", "127.0.0.1", 443, None),
        ("https://[::1]:8443/x", "https", "::1", "::1", 8443, 8443),
        ("https://münchen.de/", "https", "münchen.de", "xn--mnchen-3ya.de", 443, None),
        ("https://faß.de/", "https", "faß.de", "xn--fa-hia.de", 443, None),
        ("https://example.com./", "https", "example.com", "example.com", 443, None),
        ("ftp://example.com:21/x", "ftp", "example.com", "example.com", 21, 21),
    ],
)
def test_parse_absolute_url_equivalence(raw, scheme, host, host_ascii, port, explicit):
    parsed = parse_absolute_url(raw)
    assert parsed.scheme == scheme
    assert parsed.host == host
    assert parsed.host_ascii == host_ascii
    assert parsed.port == port
    assert parsed.explicit_port == explicit
    assert parsed.raw == raw


def test_parse_userinfo_fragment_query_origin() -> None:
    parsed = parse_absolute_url("https://user:pass@example.com:8443/a?b=c#frag")
    assert parsed.username == "user"
    assert parsed.password == "pass"
    assert parsed.has_userinfo is True
    assert parsed.has_fragment is True
    assert parsed.fragment == "frag"
    assert parsed.query_string == "b=c"
    assert parsed.origin == "https://example.com:8443"
    assert parse_absolute_url("https://example.com:443/").origin == (
        "https://example.com"
    )
    assert parse_absolute_url("https://[::1]/").origin == "https://[::1]"
    # 空 userinfo / 空 fragment 也算在场（yarl 归一会抹掉，外壳须识别）。
    assert parse_absolute_url("https://@example.com/").has_userinfo is True
    assert parse_absolute_url("https://example.com/#").has_fragment is True


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "example.com/path",
        "//example.com/path",
        "https:example.com",
        "javascript:alert(1)",
        "https://example.com:99999/",
        "https://example.com:abc/",
        "https://example.com:0/",
        "https://example.com:/",
        "https://exa mple.com/",
        "https://example.com/\nSet-Cookie: x",
        "https://example.com\t.evil.com/",
        "https://example.com\\@evil.com/",
        "https://[::1/",
        "https://[fe80::1%25eth0]/",
        "https://999.999.999.999/",
        "https://127.1/",
        "https://0x7f.1/",
        "https://2130706433/",
        "https://0177.0.0.1/",
        "https://.example.com/",
        "https://example..com/",
        "https://-bad.com/",
        "https://bad-.com/",
        "https://%65xample.com/",
        "https://example.com/%zz",
        "https://example.com/%2",
        " https://example.com/",
        "https://example.com/ ",
        "https:///path",
        "https://:pass@example.com/",
    ],
)
def test_parse_absolute_url_fail_closed(raw: str) -> None:
    with pytest.raises(UrlParseError):
        parse_absolute_url(raw)


def test_parse_scheme_allowlist_reason() -> None:
    with pytest.raises(UrlParseError) as excinfo:
        parse_absolute_url("ftp://example.com/", allowed_schemes=("https",))
    assert excinfo.value.reason == "scheme_not_allowed"
    assert excinfo.value.scheme == "ftp"


def test_validate_url_contract_and_tightening() -> None:
    validator = InputValidator()
    assert validator.validate_url("https://example.com/path").is_valid
    assert validator.validate_url("http://localhost:8080/x").is_valid
    assert validator.validate_url("https://user:pass@example.com/").is_valid
    result = validator.validate_url("javascript:alert(1)")
    assert not result.is_valid
    assert "javascript: URLs are not allowed" in result.errors
    for bad in (
        "https://example.com:99999/",
        "https://exa mple.com/",
        "https://example.com/\nSet-Cookie: x",
        "https://999.999.999.999/",
    ):
        assert not validator.validate_url(bad).is_valid, bad


def test_oauth_endpoint_contract_and_tightening() -> None:
    _validate_endpoint(
        "https://idp.example.com/token", "token_url", allow_http_loopback=True
    )
    _validate_endpoint(
        "http://127.0.0.1:8080/callback", "redirect_uri", allow_http_loopback=True
    )
    assert is_loopback_url("http://localhost.:8080/")
    assert is_loopback_url("http://[::1]/")
    assert not is_loopback_url("https://127.1/")
    for bad in (
        "https://idp.example.com:99999/token",
        "https://exa mple.com/token",
        "https://user:pass@idp.example.com/token",
        "https://idp.example.com/token#frag",
        "http://idp.example.com/token",
    ):
        with pytest.raises(OAuthError):
            _validate_endpoint(bad, "token_url", allow_http_loopback=True)


def test_webpush_endpoint_contract_and_tightening(monkeypatch) -> None:
    import src.tasks.webpush as webpush

    monkeypatch.setattr(
        webpush, "_resolve_host_ips", lambda host: ["93.184.216.34"]
    )
    good = "https://fcm.googleapis.com/fcm/send/abc"
    assert validate_push_endpoint(good) == good
    for bad in (
        "https://fcm.googleapis.com:99999/fcm/send/abc",
        "https://fcm.googleapis.com:8443/fcm/send/abc",
        "https://user@fcm.googleapis.com/fcm/send/abc",
        "https://fcm.googleapis.com/fcm/send/abc#frag",
        "https://fcm.googleapis.com/fcm/send/%zz",
        "http://fcm.googleapis.com/fcm/send/abc",
    ):
        with pytest.raises(ValueError):
            validate_push_endpoint(bad)


def test_upgrade_remote_url_contract_and_tightening() -> None:
    good = "https://updates.example.com/manifest.json"
    assert validate_remote_url(good, resolve=False) == good
    for bad in (
        "https://updates.example.com:99999/manifest.json",
        "https://exa mple.com/manifest.json",
        "https://user:pass@updates.example.com/manifest.json",
        "http://updates.example.com/manifest.json",
        "https://127.0.0.1/manifest.json",
        "https://2130706433/manifest.json",
    ):
        with pytest.raises(ManifestError):
            validate_remote_url(bad, resolve=False)
