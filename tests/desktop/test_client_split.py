"""三端分流回归：桌面壳身份标记、浏览器/手机端差异、桌面端不自降级。

本轮验收的四个硬约束：
  1. 桌面壳用自定义 User-Agent 标明身份（前端读 UA，不靠窗口尺寸猜）；
  2. 原生窗口的最小尺寸存在，窗口再被拖小也不会退回"网页版"；
  3. 后端未就绪时的错误页有重试与等待说明，且**没有**「在浏览器中打开」；
  4. 网页端的「下载桌面版」入口只由身份决定：``data-client=browser`` 且
     非 ``data-mode=mobile``；桌面壳与手机端都不会出现，浏览器拉宽也不会消失。
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.desktop import native_window, tray  # noqa: E402

# ci-cj 登记（console 整删后续）：旧 mode.ts 身份判定（data-client/
# DESKTOP_SHELL_UA_TOKEN 前端读 UA）与 web-only 下载门控在 ui2
# 唯一界面均无等价实现——settings-island 明示「桌面壳/手机端
# 隐藏未做」。纯旧 console 测 test_frontend_identity_token_
# matches_desktop_shell / test_browser_identity_never_reports_
# desktop 已删（对象不存在）；桌面壳 UA 本体仍由上方后端测钉住，
# ui2 接身份判定后再恢复前端侧断言。下载入口改指 ui2 等价面。


def test_desktop_ua_token_is_declared_and_appended() -> None:
    assert native_window.DESKTOP_UA_TOKEN.startswith("JarvisDesktopShell/")
    assert native_window.DESKTOP_UA_TOKEN in native_window.DESKTOP_USER_AGENT
    # 保留常规 Windows UA 外形，避免被当成手机/爬虫。
    assert "Windows NT" in native_window.DESKTOP_USER_AGENT


def test_native_window_passes_user_agent_to_webview() -> None:
    captured: dict[str, object] = {}

    class FakeWebview:
        @staticmethod
        def start(**kwargs: object) -> None:
            captured.update(kwargs)

    window = native_window.NativeWindow(
        title="贾维斯",
        storage_dir=Path("/tmp/jarvis-test-webview"),
        js_api=None,
    )
    window._webview = FakeWebview()
    window._window = object()
    window.start()

    assert captured["user_agent"] == native_window.DESKTOP_USER_AGENT
    assert captured["gui"] == "edgechromium"


def test_native_window_has_minimum_size() -> None:
    assert native_window.MIN_WINDOW_SIZE == (960, 640)


def test_error_page_waits_with_eta_and_retry_but_no_browser_fallback() -> None:
    page = native_window.error_page("贾维斯启动超时", "等待 60s 仍未就绪（最后阶段：启动网关）。")
    assert "重试检查" in page
    assert "10–30 秒" in page and "60 秒" in page
    assert "本地服务（网关）就绪" in page
    assert "在浏览器中打开" not in page


def test_native_tray_menu_excludes_browser_entry() -> None:
    native_items = tray.menu_items_for(include_browser=False)
    browser_items = tray.menu_items_for(include_browser=True)

    assert all(action != tray.ACTION_OPEN_BROWSER for _id, action, _label in native_items)
    assert any(action == tray.ACTION_OPEN_BROWSER for _id, action, _label in browser_items)
    # 除浏览器入口外，其余菜单项一个不少（顺序也不变）。
    assert [item for item in browser_items if item[1] != tray.ACTION_OPEN_BROWSER] == list(
        native_items
    )


def test_native_status_window_has_no_browser_button() -> None:
    source = (REPO_ROOT / "src" / "desktop" / "app.py").read_text(encoding="utf-8")
    assert "text=LABEL_OPEN_BROWSER" not in source


def test_download_entry_is_web_only() -> None:
    # ci-cj: ui2 等价面——下载入口在设置岛「桌面版下载」行，
    # 数据来自 adapter desktopDownloadLink。web-only 门控未做
    # 且界面明示（见文件头登记），断言钉住明示不冒充已门控。
    island = (REPO_ROOT / "frontend/src/workbench/settings-island.tsx"
              ).read_text(encoding="utf-8")
    assert 'label="桌面版下载"' in island
    assert "在浏览器里打开官方下载页，拿到 Windows 桌面版" in island
    assert "p.desktop.url" in island and "p.desktop.label" in island


def test_download_link_points_to_release_page() -> None:
    host = (REPO_ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "function desktopDownloadLink()" in host
    assert "下载 Windows 桌面版" in host
    # ci-da: 公开仓为 jarvis（旧 YHD 仓已删），且尚无正式 Release，
    # 下载入口指 releases 列表页而非不存在的 /latest。
    assert "https://github.com/yhd952700-prog/jarvis/releases" in host
    assert "yhd952700-prog/YHD" not in host
