"""窗口吉祥物图标：启动窗/主窗/首启窗统一蛋形吉祥物 B，不再露默认图标。

核查结论（批1，df22c441）：托盘五状态与快捷方式已换蛋形吉祥物
（467f9402），``assets/jarvis.ico`` 本身即蛋形吉祥物；但 Tk 窗口
（状态窗/缺 WebView2 提示/首启向导）从未调用 ``iconbitmap``，显示
默认 Tk 羽毛图标；pywebview 主窗 ``webview.start`` 未传 ``icon``；
启动窗 splash 页只有文字与 spinner，无吉祥物。本模块是三处共用的
单一落点：找图标、给 Tk 窗口上图标、给 splash 页 data URI。
全部失败静默回退——图标问题绝不挡启动。
"""

from __future__ import annotations

import base64
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

#: 仓库/安装根相对路径：蛋形吉祥物 ICO（安装器/快捷方式同款）。
ICON_RELATIVE = Path("assets") / "jarvis.ico"
#: 回退链（同为白蛋吉祥物）：安装树缺 ``assets/jarvis.ico``（stage 转换
#: 失败/旧包）或开发树未 stage 时，退到随包的吉祥物 ICO，绝不让任务栏
#: 露 pythonw 默认机器人图标。
ICON_FALLBACKS = (
    Path("src") / "desktop" / "assets" / "xiaotie.ico",
    Path("src") / "desktop" / "assets" / "tray" / "idle.ico",
    Path("packaging") / "assets" / "jarvis-app.ico",
)
#: splash 页吉祥物全身像（原图字节一致迁入 desktop assets，不重画
#: 不简化；console 退役步7，docs/console-retirement-20261219.md。
#: src 整树随包，安装树同路径可达，不再依赖旧 console 树）。
MASCOT_PNG_CANDIDATES = (
    Path("src") / "desktop" / "assets" / "jarvis-soft-companion.png",
)


def app_root() -> Path:
    """程序根：src/desktop/window_icon.py -> 上两级。"""
    return Path(__file__).resolve().parents[2]


def mascot_icon_path(root: Optional[Path] = None) -> Optional[Path]:
    """蛋形吉祥物 ICO 路径；找不到返回 None（调用方静默回退）。

    先找安装根 ``assets/jarvis.ico``，再走包内白蛋回退链——任一命中
    都是吉祥物，任务栏/Alt+Tab 在任何布局下都不露旧机器人图标。
    """
    for base in (root, app_root(), Path.cwd()):
        if base is None:
            continue
        for relative in (ICON_RELATIVE, *ICON_FALLBACKS):
            candidate = Path(base) / relative
            if candidate.is_file():
                return candidate
    return None


def mascot_png_path(root: Optional[Path] = None) -> Optional[Path]:
    for base in (root, app_root(), Path.cwd()):
        if base is None:
            continue
        for relative in MASCOT_PNG_CANDIDATES:
            candidate = Path(base) / relative
            if candidate.is_file():
                return candidate
    return None


@lru_cache(maxsize=1)
def mascot_data_uri() -> str:
    """splash 页内嵌吉祥物（data URI，不依赖外部资源）；缺失返回空串。"""
    path = mascot_png_path()
    if path is None:
        return ""
    try:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    except OSError:
        logger.warning("吉祥物图片读取失败，启动窗退回纯文字", exc_info=True)
        return ""
    return f"data:image/png;base64,{encoded}"


def apply_window_icon(root: Any) -> bool:
    """给 Tk 窗口上蛋形吉祥物图标；成功 True，任何失败 False 不抛。"""
    icon = mascot_icon_path()
    if icon is not None:
        try:
            root.iconbitmap(default=str(icon))
            return True
        except Exception:  # noqa: BLE001 - 非 Windows/无显示时走 png 回退
            pass
    png = mascot_png_path()
    if png is not None:
        try:
            import tkinter as tk

            image = tk.PhotoImage(file=str(png))
            root.iconphoto(True, image)
            # PhotoImage 被 GC 后图标会消失，挂在窗口对象上保活。
            root._jarvis_mascot_icon = image  # noqa: SLF001
            return True
        except Exception:  # noqa: BLE001 - 图标失败绝不挡启动
            logger.warning("窗口吉祥物图标设置失败", exc_info=True)
    return False
