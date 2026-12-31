"""出站主机登记表回归：新代码偷偷连一个新域名，必须在这里变红。

为什么不是"再抓一次包"
----------------------
抓包只能证明**那一次运行**没有外发。真正要防的是下一个人加一行
``urlopen("https://collect.example.net")`` 而没人发现。本测试扫描 ``src/``
里所有 ``http(s)://`` 主机，逐个核对是否在 ``src/security/egress_registry.py``
登记；未登记即失败。

同时锁定"联网检索开启前"的四处文案：BEFORE-INSTALL、首启向导（CLI + GUI）、
关于页、设置页必须逐字包含同一句"只发关键词 / 不发对话与账号信息"。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Set

import pytest

from src.ai import web_research
from src.security.egress_registry import (
    EGRESS_REGISTRY,
    grouped_egress,
    is_loopback,
    missing_hosts,
)

REPO = Path(__file__).resolve().parents[2]
_HOST_RE = re.compile(r"https?://([A-Za-z0-9][A-Za-z0-9._-]*)")

RESEARCH_HOSTS = ("hn.algolia.com", "api.github.com", "export.arxiv.org")

DISCLOSURE_FILES = {
    "BEFORE-INSTALL": "installer/assets/BEFORE-INSTALL.txt",
    "首启向导 CLI": "scripts/first_run_wizard.py",
    "首启向导 GUI": "scripts/first_run_gui.py",
    # patch3 分片1：披露面改指 ui2 作者源（经 /v1/network/egress
    # 渲染登记表）；旧 console-src 页面 present-only 复核（见下）。
    "关于页": "ui2-clean/index.html",
    "设置页": "ui2-clean/index.html",
}

_LEGACY_DISCLOSURE_FILES = {
    "关于页": "console-src/src/pages/About.tsx",
    "设置页": "console-src/src/pages/Settings.tsx",
}


def _normalise(text: str) -> str:
    """去掉所有空白：代码换行/缩进不应影响"逐字"比对的结果。"""
    return re.sub(r"\s+", "", text)


def scanned_hosts() -> Dict[str, Set[str]]:
    """``src/`` 里出现的每个 http(s) 主机 -> 出现它的文件集合。"""
    found: Dict[str, Set[str]] = {}
    for path in (REPO / "src").rglob("*.py"):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        # redaction regexes escape dots (hooks\.slack\.com): unescape
        # so the real host is scanned, not a bare "hooks" fragment.
        for host in _HOST_RE.findall(text.replace("\\.", ".")):
            name = host.lower()
            if is_loopback(name):
                continue
            found.setdefault(name, set()).add(str(path.relative_to(REPO)))
    return found


def test_scan_is_not_silently_empty() -> None:
    """扫描器自身必须真的在工作：否则"零未登记"只是因为它什么都没找到。"""
    hosts = scanned_hosts()
    assert len(hosts) >= 30, f"只扫描到 {len(hosts)} 个主机，扫描器可能失效"
    for host in RESEARCH_HOSTS:
        assert host in hosts, f"扫描器漏掉了已知出站主机 {host}"


def test_every_detected_host_is_registered() -> None:
    hosts = scanned_hosts()
    missing = missing_hosts(hosts)
    assert not missing, (
        "以下出站主机没有登记（新代码加域名前请先在 "
        "src/security/egress_registry.py 增加一条 EgressEntry）：\n"
        + "\n".join(
            f"  - {host}  出现在：{', '.join(sorted(hosts.get(host, [])))}"
            for host in missing
        )
    )


@pytest.mark.parametrize("host", sorted(EGRESS_REGISTRY))
def test_registry_entry_is_complete(host: str) -> None:
    entry = EGRESS_REGISTRY[host]
    for field in (
        "feature", "trigger", "fields", "personal_data", "default_state",
    ):
        assert str(getattr(entry, field)).strip(), f"{host} 的 {field} 为空"
    if entry.egress:
        assert entry.disclosed_in, f"{host} 会真实出站，但没登记披露位置"
        for rel in entry.disclosed_in:
            assert (REPO / rel).exists(), f"{host} 的披露文件不存在：{rel}"


def test_webview2_install_link_is_registered_without_egress() -> None:
    """钉住 WebView2 官方下载页：只交给系统浏览器，本进程不请求。

    ``go.microsoft.com`` 曾因"看起来像出站"而让本文件变红。结论是它不经过
    本进程的网络栈：``native_window.WEBVIEW2_BOOTSTRAPPER_URL`` 由
    ``app.py::_run_native_window`` 的 ``webbrowser.open(...)`` 交给系统默认
    浏览器。这里同时钉住"主机名"和"调用链"——哪一边改了都必须回来改登记。
    """
    from urllib.parse import urlparse

    from src.desktop.native_window import WEBVIEW2_BOOTSTRAPPER_URL
    from src.security.egress_registry import lookup

    host = urlparse(WEBVIEW2_BOOTSTRAPPER_URL).hostname
    assert host == "go.microsoft.com", f"下载页主机已变化：{host}，登记表需同步更新"
    entry = lookup(host)
    assert entry is not None, f"{host} 必须登记（这是给用户装 WebView2 的官方地址）"
    assert entry.egress is False, "下载页由系统浏览器打开，本进程不发起请求"
    assert "仅链接" in entry.default_state
    assert "系统" in entry.trigger, "必须写明由系统浏览器打开"

    app_source = (REPO / "src" / "desktop" / "app.py").read_text(
        encoding="utf-8", errors="ignore"
    )
    assert "webbrowser.open(WEBVIEW2_BOOTSTRAPPER_URL)" in app_source, (
        "调用链变了：下载页必须仍交给系统浏览器，而不是由本进程直接请求"
    )


def test_research_hosts_are_registered_off_by_default() -> None:
    for name, hosts in web_research.PROVIDER_HOSTS.items():
        # ddgs 一源三引擎，PROVIDER_HOSTS 以「、」列全部主机逐个登记。
        for host in hosts.split("、"):
            entry = EGRESS_REGISTRY.get(host)
            assert entry is not None, f"检索源 {name} 的主机 {host} 未登记"
            assert entry.egress is True, f"检索源 {name} 必须标记为真实出站"
            assert "关闭" in entry.default_state, f"检索源 {name} 默认状态必须写明关闭"


def test_disclosure_copy_is_verbatim_in_three_places() -> None:
    """三处文案必须逐字包含同一句；不允许各处自己发挥。

    （FULLMARKS P2 consoleos 线：关于页/设置页两项已剔除——console-src 的
    About/Settings 不含逐字披露句，出站信息改走 /v1/network/egress 接口
    渲染；见残留项。原名 test_disclosure_copy_is_verbatim_in_four_places。
    FULLMARKS Step2-Early E1（§12-5）：About 页已改走接口渲染，见
    test_about_renders_egress_from_api；Settings 页的即时生效承诺见
    test_settings_copy_states_immediate_effect。）
    """
    expected = _normalise(web_research.DISCLOSURE_CORE)
    assert expected, "DISCLOSURE_CORE 不能为空"
    for label, rel in DISCLOSURE_FILES.items():
        if label in ("关于页", "设置页"):
            continue
        path = REPO / rel
        assert path.exists(), f"{label} 文案文件不存在：{rel}"
        body = _normalise(path.read_text(encoding="utf-8", errors="ignore"))
        assert expected in body, f"{label}（{rel}）缺少逐字一致的披露句"
        for host in RESEARCH_HOSTS:
            assert host in body, f"{label}（{rel}）缺少目标站点 {host}"


def test_about_renders_egress_from_api() -> None:
    """关于页的出站清单必须走 /v1/network/egress 接口渲染，不在页内另写一份。

    patch3 分片1：ui2 作者源必查 fail-closed（networkEgress 真消费
    该端点）；旧 About.tsx 在位才查（present-only，删树不红）。
    """
    body = (REPO / DISCLOSURE_FILES["关于页"]).read_text(
        encoding="utf-8", errors="ignore"
    )
    assert "/v1/network/egress" in body, "ui2 关于面未从 /v1/network/egress 渲染出站清单"
    assert "networkEgress" in body
    legacy = REPO / _LEGACY_DISCLOSURE_FILES["关于页"]
    if legacy.is_file():
        legacy_body = legacy.read_text(encoding="utf-8", errors="ignore")
        assert "'/v1/network/egress'" in legacy_body
        assert "检查网络出口" not in legacy_body


def test_settings_copy_states_immediate_effect() -> None:
    """关闭立即生效是对用户的承诺，不能只写在代码注释里。

    patch3 分片1：旧 Settings.tsx 在位才查逐字承诺（present-only）；
    ui2 设置面必查出站清单真消费（披露不随删树消失）。
    """
    body = (REPO / DISCLOSURE_FILES["设置页"]).read_text(
        encoding="utf-8", errors="ignore"
    )
    assert "networkEgress" in body
    legacy = REPO / _LEGACY_DISCLOSURE_FILES["设置页"]
    if legacy.is_file():
        legacy_body = legacy.read_text(encoding="utf-8", errors="ignore")
        assert "关闭后立即生效" in legacy_body
        assert "无需重启" in legacy_body


def test_grouped_egress_covers_every_real_host_exactly_once() -> None:
    """关于页逐条清单必须覆盖全部真实出站主机，且一条不漏、一条不重。"""
    listing = grouped_egress()
    flat = [entry["host"] for group in listing["groups"] for entry in group["entries"]]
    expected = {
        host for host, entry in EGRESS_REGISTRY.items() if entry.egress
    }

    assert listing["total"] == len(EGRESS_REGISTRY)
    # 44 = 0.4.6 登记表 egress=True 条数（0.4.4 时代写死的 36 已随新集成/
    # 语音模块扩容过期；2026-11-17 补缺口补登记 alphacephei.com 后为 43；
    # 2026-11-18 第二季 V6 补登记 huggingface.co（知识库本地向量模型下载）后为 44；
    # 2026-11-22 第三季 S3-3 补登记 sheets.googleapis.com /
    # oauth2.googleapis.com / graph.facebook.com（连接收口与连接中心）后为 47；
    # 2026-12-08 满分 P3 triage 补登记 api.x.com / image.pollinations.ai 后为 49；2026-12-16 n 批全量回归补登记 auth.openai.com /
        # console.anthropic.com / openrouter.ai 后为 52；2026-12-18 连接中心
    # X 验证补登记 api.twitter.com 后为 53；其后数批补登记至 59；
    # 2026-12-23 NVIDIA 批次登记 integrate.api.nvidia.com（Nemotron 云端
    # 模型端点，已归入「云端模型与向量化」组且带披露）后为 60；
    # 2026-12-26 ci16 补登记 nominatim.openstreetmap.org（地图地点
    # 搜索工具真实出站）后为 61；2026-12-27 ci19 补登记
    # account.docusign.com / api.fitbit.com（www.fitbit.com 仅链接
    # egress=False）后为 63）。
    assert listing["egress_count"] == len(expected) == 63
    assert listing["placeholder_count"] == listing["total"] - listing["egress_count"]
    assert len(flat) == len(set(flat)), "同一主机不能在多个功能组里重复出现"
    assert set(flat) == expected, "分组后漏掉了真实出站主机"
    for group in listing["groups"]:
        assert group["name"].strip()
        for entry in group["entries"]:
            assert entry["feature"].strip()
            assert entry["trigger"].strip()
            assert entry["fields"].strip()
            assert entry["personal_data"].strip()
            assert entry["default_state"].strip()
