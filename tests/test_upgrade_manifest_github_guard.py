"""热更新 manifest 指向 + 私网守卫误拒 github.com 回归锁（2026-12-25）。

实测缺陷（先红后绿）：
* ``DEFAULT_MANIFEST_URL`` 指向已删除的 ``yhd952700-prog/YHD`` 仓，
  唯一仓是 ``yhd952700-prog/jarvis``；
* 代理 / fake-IP DNS 环境把 ``github.com`` 解析进 198.18.0.0/15
  （net_guard B 类保留段），升级源校验用粗 ``is_private`` 标志一律
  按私网拒绝，且不看请求实际走不走代理——候选往返实盘
  ``更新清单指向私网/回环/链路本地地址，拒绝访问（github.com）``；
* GitHub release 资产下载必 302 到
  ``release-assets.githubusercontent.com``，升级流量一律禁重定向
  使默认 manifest 即使改对仓也永远取不到。

修法口径（不放宽私网防护）：升级源校验复用 net_guard 唯一分类
（A 类永远拒、B 类只对可信主机放行、C 类放行）+ 第 3 层代理判断
（走代理时本地 fake-IP 不是连接目标）；重定向只许有界 https→https
且逐跳复检，降级 / 私网目标一律拒。
"""

from __future__ import annotations

import socket
import urllib.request

import pytest

from src.ai import net_guard as ng
from src.upgrade import sources
from src.upgrade.errors import ManifestError
from src.upgrade.sources import validate_remote_url
from src.upgrade.update_check import DEFAULT_MANIFEST_URL, effective_manifest_url

PROXY_ENV = (
    "http_proxy", "https_proxy", "all_proxy", "no_proxy",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
)

MANIFEST_URL = (
    "https://github.com/yhd952700-prog/jarvis/releases/latest/download/"
    "release-manifest.json"
)


class _Resolver:
    """进程内解析器：按表应答，未登记主机默认公网 1.1.1.1。"""

    def __init__(self, real):
        self._real = real
        self.answers = {}

    def answer(self, host, port, family=0, type=0, proto=0, flags=0):  # noqa: A002
        name = ng.normalize_host(str(host))
        if name in self.answers or name.endswith(".test") or name in (
            "github.com",
            "objects.githubusercontent.com",
            "release-assets.githubusercontent.com",
        ):
            address = self.answers.get(name, "1.1.1.1")
            fam = socket.AF_INET6 if ":" in address else socket.AF_INET
            sockaddr = (
                (address, port, 0, 0) if fam == socket.AF_INET6
                else (address, port)
            )
            return [(fam, type or socket.SOCK_STREAM,
                     proto or socket.IPPROTO_TCP, "", sockaddr)]
        return self._real(host, port, family, type, proto, flags)


@pytest.fixture()
def resolver(monkeypatch, tmp_path):
    for name in PROXY_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(
        "JARVIS_NET_GUARD_ALLOWLIST_FILE", str(tmp_path / "allowlist.json")
    )
    ng.refresh_owner_allowlist()
    auth = _Resolver(ng._REAL_GETADDRINFO)
    saved_real = ng._REAL_GETADDRINFO
    saved_gai = socket.getaddrinfo
    saved_pins = getattr(ng._PIN_STATE, "pins", None)
    ng._REAL_GETADDRINFO = auth.answer
    socket.getaddrinfo = ng._pinned_getaddrinfo
    if hasattr(ng._PIN_STATE, "pins"):
        del ng._PIN_STATE.pins
    try:
        yield auth
    finally:
        ng._REAL_GETADDRINFO = saved_real
        socket.getaddrinfo = saved_gai
        if saved_pins is None:
            if hasattr(ng._PIN_STATE, "pins"):
                del ng._PIN_STATE.pins
        else:
            ng._PIN_STATE.pins = saved_pins
        ng.refresh_owner_allowlist()


def test_default_manifest_url_points_at_jarvis_repo(monkeypatch):
    monkeypatch.delenv("JARVIS_UPGRADE_MANIFEST_URL", raising=False)
    monkeypatch.delenv("JARVIS_UPGRADE_NO_DEFAULT_SOURCE", raising=False)
    assert DEFAULT_MANIFEST_URL == MANIFEST_URL
    assert effective_manifest_url() == MANIFEST_URL


def test_github_fake_ip_b_class_allowed_without_proxy(resolver):
    resolver.answers["github.com"] = "198.18.205.8"
    assert validate_remote_url(MANIFEST_URL, context="更新清单") == MANIFEST_URL


def test_github_redirect_hosts_fake_ip_b_class_allowed(resolver):
    resolver.answers["release-assets.githubusercontent.com"] = "198.18.205.10"
    resolver.answers["objects.githubusercontent.com"] = "198.18.205.9"
    for host in (
        "release-assets.githubusercontent.com",
        "objects.githubusercontent.com",
    ):
        url = f"https://{host}/release-manifest.json"
        assert validate_remote_url(url, context="更新清单") == url


def test_proxied_request_skips_local_fake_ip_dns(resolver, monkeypatch):
    monkeypatch.setenv("https_proxy", "http://127.0.0.1:3128")
    resolver.answers["updates.example.test"] = "198.18.9.9"
    url = "https://updates.example.test/release-manifest.json"
    assert validate_remote_url(url, context="更新清单") == url


@pytest.mark.parametrize(
    "address",
    ["10.0.0.5", "172.16.0.5", "192.168.1.5", "169.254.169.254",
     "127.0.0.1", "::1", "fe80::1"],
)
def test_github_resolving_to_class_a_still_rejected(resolver, address):
    resolver.answers["github.com"] = address
    with pytest.raises(ManifestError):
        validate_remote_url(MANIFEST_URL, context="更新清单")


def test_untrusted_host_b_class_rejected_without_proxy(resolver):
    resolver.answers["updates.example.test"] = "198.18.9.9"
    with pytest.raises(ManifestError):
        validate_remote_url(
            "https://updates.example.test/release-manifest.json",
            context="更新清单",
        )


@pytest.mark.parametrize(
    "url",
    [
        "https://192.168.1.5/release-manifest.json",
        "https://169.254.169.254/release-manifest.json",
        "https://198.18.1.1/release-manifest.json",
        "https://100.64.1.1/release-manifest.json",
        "http://github.com/yhd952700-prog/jarvis/releases/latest/download/"
        "release-manifest.json",
        "https://user:pass@github.com/release-manifest.json",
    ],
)
def test_literal_private_and_shape_violations_rejected(resolver, url):
    with pytest.raises(ManifestError):
        validate_remote_url(url, context="更新清单")


def test_public_host_allowed(resolver):
    resolver.answers["updates.example.test"] = "93.184.216.34"
    url = "https://updates.example.test/release-manifest.json"
    assert validate_remote_url(url, context="更新清单") == url


def _redirect(handler, from_url, code, new_url):
    req = urllib.request.Request(from_url)
    return handler.redirect_request(
        req, None, code, "Found", {"Location": new_url}, new_url
    )


def test_github_release_redirect_to_asset_host_allowed(resolver):
    resolver.answers["github.com"] = "198.18.205.8"
    resolver.answers["release-assets.githubusercontent.com"] = "198.18.205.10"
    handler = sources._ValidatedRedirectHandler()
    new_req = _redirect(
        handler, MANIFEST_URL, 302,
        "https://release-assets.githubusercontent.com/release-manifest.json",
    )
    assert new_req is not None
    assert new_req.full_url.startswith(
        "https://release-assets.githubusercontent.com/"
    )


@pytest.mark.parametrize(
    "new_url,answers",
    [
        ("http://release-assets.githubusercontent.com/m.json", {}),
        ("https://169.254.169.254/latest/meta-data/", {}),
        ("https://evil.example.test/m.json",
         {"evil.example.test": "10.0.0.5"}),
        ("https://evil.example.test/m.json",
         {"evil.example.test": "198.18.9.9"}),
        ("https://user:pass@release-assets.githubusercontent.com/m.json", {}),
    ],
)
def test_redirect_to_unsafe_target_rejected(resolver, new_url, answers):
    resolver.answers.update(answers)
    handler = sources._ValidatedRedirectHandler()
    with pytest.raises(ManifestError):
        _redirect(handler, MANIFEST_URL, 302, new_url)


def test_doc_and_ua_do_not_point_at_deleted_repo():
    """配套面同口径：文档默认源与代码一致，UA 不指已删仓（2026-12-26）。"""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    doc = (root / "docs" / "self-upgrade.md").read_text(encoding="utf-8")
    assert DEFAULT_MANIFEST_URL in doc
    assert "yhd952700-prog/YHD" not in doc
    radar = (root / "oss-ecosystem" / "pipeline" / "oss_radar.py").read_text(
        encoding="utf-8"
    )
    assert "yhd952700-prog/YHD" not in radar
