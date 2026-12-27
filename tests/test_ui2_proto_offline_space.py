"""原型模式建空间连不上后端回归（Hughes 2026-12-17 实拍）。

根因：adapter 把任意 http(s) 主机当网关同源自动 live；单文件经
预览/静态托管（https://htmlpreview…）打开时同源无后端，建空间
走 JarvisAdapter.createCompany 全部 Failed to fetch，原型本地
路径（else 分支）永远走不到。

定版：单文件构建注入 __JARVIS_STANDALONE__，adapter 见标记永不
自动 live（显式 ?live=1 仍可手动接真后端）；非单文件自动 live
只认回环主机或网关路径（/ 与 /ui2*），普通静态托管保持原型。
真后端不回归：网关根入口 / 与 /ui2 别名仍自动 live。
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text
INDEX = ROOT / "ui2-workbench" / "index.html"
BUILDER = ROOT / "ui2-workbench" / "build-single-file.py"


def _adapter() -> str:
    return _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


def test_standalone_never_auto_live():
    src = _adapter()
    assert "window.__JARVIS_STANDALONE__" in src
    assert "var standalone = !!window.__JARVIS_STANDALONE__;" in src
    # 自动 live 必须被 standalone 挡住
    assert "var servedByGateway = !standalone &&" in src
    # 显式 ?live=1 仍可手动接真后端（不锁死）
    assert 'qs.get("live") === "1"' in src
    assert 'qs.get("live") === "0"' in src


def test_auto_live_only_loopback_or_gateway_path():
    src = _adapter()
    # 旧误判（任意 http(s) 即网关）不得回退
    assert 'var servedByGateway = location.protocol === "http:"' not in src
    assert "isLoopbackHost(location.hostname) || gatewayPath" in src
    assert 'location.pathname === "/"' in src
    assert 'location.pathname.indexOf("/ui2/") === 0' in src


def test_single_file_build_marks_standalone_before_adapter():
    spec = importlib.util.spec_from_file_location("build_single", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    html = mod.build()
    marker = "window.__JARVIS_STANDALONE__=true"
    assert marker in html
    # 标记必须在 adapter 代码之前执行
    assert html.index(marker) < html.index("window.JarvisAdapter")
    # 单文件自包含：无外置脚本残留
    assert '<script src="' not in html


def test_proto_create_space_and_bot_paths_exist():
    src = INDEX.read_text(encoding="utf-8")
    # 等强重定向（清理版入口）：spaceLive 才走后端建空间，演示/
    # 原型走本地分支（不发请求）并明示本地保存；建 Bot 顺带建
    # 空间同走本地 createCompanyByName。
    assert "function spaceLive(){return !!(window.JarvisAdapter&&JarvisAdapter.live)}" in src
    assert "JarvisAdapter.createCompany(name).then(function(rc){" in src
    # ci8: 本地建空间先建空成员再 assignSpaceMembers 真归属
    assert 'var c={id:"co-"+Date.now().toString(36),name:name,members:[],tasks:[]' in src
    assert "companies.push(c);assignSpaceMembers(c,members);" in src
    assert "已创建（本地保存）" in src
    assert "window.createCompanyByName=function(name)" in src
    # 原型标识与本地保存（save 在 live 时 no-op，原型落 localStorage）
    assert 'document.body.dataset.mode = mode.live ? "live" : "prototype";' in src
    assert "function save(){if(LIVE)return;" in src
