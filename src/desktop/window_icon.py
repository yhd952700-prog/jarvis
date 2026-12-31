"""窗口吉祥物图标：启动窗/主窗/首启窗统一蛋形吉祥物 B，不再露默认图标。

核查结论（批1，df22c441）：托盘五状态与快捷方式已换蛋形吉祥物
（467f9402），``assets/jarvis.ico`` 本身即蛋形吉祥物；但 Tk 窗口
（状态窗/缺 WebView2 提示/首启向导）从未调用 ``iconbitmap``，显示
默认 Tk 羽毛图标；pywebview 主窗 ``webview.start`` 未传 ``icon``；
启动窗 splash 页只有文字与 spinner，无吉祥物。本模块是三处共用的
单一落点：找图标、给 Tk 窗口上图标、给 splash 页 data URI。
全部失败静默回退——图标问题绝不挡启动。

Judgement (ICO root/fallback order, PNG candidate
search, splash data-URI missing/OSError empty
verdict, apply iconbitmap short-circuit with
Exception fallback to PNG iconphoto) sole
authority is the TS core
``sidecar/src/window-icon-judgement.ts`` (IPC
``window.icon``, global_legacy envelope -- this
module does not touch account/Space); the former
Python judgement was deleted (dual-engine 258A).
This module is a thin adapter probing in the old
order (app_root/cwd, Path construction/joins,
is_file, read_bytes/base64, iconbitmap,
PhotoImage/iconphoto), typed facts (candidate
hit, presence and outcome booleans/enums) cross
IPC, paths/icon bytes/base64 text/exception
text never cross IPC and are refilled locally,
and a core outage fails closed.
"""

from __future__ import annotations

import base64
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from src.common.atomic_write import read_bounded_bytes
from src.common.data_paths import repo_root as app_root
from src.common.desktop_value import window_icon_verdict_or_none
from src.common.icon_value import ico_file_valid, png_file_valid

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


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import window_icon_judgement as contract

    return contract.judge("window_icon_judgement", params)


def _probe_path(root: Any, kind: str):
    """Old-order candidate probes.

    Returns (facts, candidates, probe_exc); bases
    are probed up front (app_root/cwd even when an
    explicit root would hit) and probing stops at
    the first hit or raise, exactly as the old
    root-major loop returned/raised there.
    """
    facts: dict[str, Any] = {}
    candidates: list[Any] = []
    hits: list[bool] = []
    try:
        bases = (root, app_root(), Path.cwd())
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "bases"
        facts["hits"] = hits
        return facts, candidates, exc
    try:
        for base in bases:
            if base is None:
                continue
            relatives = (
                (ICON_RELATIVE, *ICON_FALLBACKS)
                if kind == "icon"
                else MASCOT_PNG_CANDIDATES
            )
            for relative in relatives:
                candidate = Path(base) / relative
                # icon-check-c: a corrupt first ICO/PNG must
                # not stop the fallback chain; validity is
                # icon_value's, selection stays TS core's.
                hit = (ico_file_valid(candidate) if kind == "icon"
                       else png_file_valid(candidate))
                candidates.append(candidate)
                hits.append(hit)
                if hit:
                    facts["hits"] = hits
                    return facts, candidates, None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "candidate"
        facts["hits"] = hits
        return facts, candidates, exc
    facts["hits"] = hits
    return facts, candidates, None


def _path_verdict(root: Any, kind: str) -> Path | None:
    facts, candidates, probe_exc = _probe_path(root, kind)
    verdict = window_icon_verdict_or_none(
        _judge({"op": kind, **facts}), kind, facts,
        has_exc=probe_exc is not None)
    if verdict is None:
        raise RuntimeError("窗口图标判定核心返回无效结果")
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "path":
        return candidates[verdict["index"]]
    if action == "none":
        return None
    raise RuntimeError("窗口图标判定核心返回无效结果")


def mascot_icon_path(root: Optional[Path] = None) -> Optional[Path]:
    """蛋形吉祥物 ICO 路径；找不到返回 None（调用方静默回退）。

    先找安装根 ``assets/jarvis.ico``，再走包内白蛋回退链——任一命中
    都是吉祥物，任务栏/Alt+Tab 在任何布局下都不露旧机器人图标。
    """
    return _path_verdict(root, "icon")


def mascot_png_path(root: Optional[Path] = None) -> Optional[Path]:
    return _path_verdict(root, "png")


@lru_cache(maxsize=1)
def mascot_data_uri() -> str:
    """splash 页内嵌吉祥物（data URI，不依赖外部资源）；缺失返回空串。"""
    facts: dict[str, Any] = {}
    probe_exc = None
    encoded = None
    try:
        path = mascot_png_path()
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "png_path"
        probe_exc = exc
        path = None
    facts["present"] = path is not None
    if probe_exc is None and path is not None:
        try:
            encoded = base64.b64encode(
                read_bounded_bytes(path, 16 * 1024 * 1024)).decode("ascii")
            facts["outcome"] = "ok"
        except OSError as exc:
            facts["outcome"] = "oserror"
            probe_exc = exc
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "encode"
            probe_exc = exc
    verdict = window_icon_verdict_or_none(
        _judge({"op": "data_uri", **facts}), "data_uri", facts,
        has_exc=probe_exc is not None)
    if verdict is None:
        raise RuntimeError("窗口图标判定核心返回无效结果")
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "empty":
        return ""
    if action == "warn_empty":
        try:
            raise probe_exc  # type: ignore[misc]
        except BaseException:  # noqa: BLE001 - restore exc_info
            logger.warning(
                "吉祥物图片读取失败，启动窗退回纯文字", exc_info=True)
        return ""
    if action == "uri":
        return f"data:image/png;base64,{encoded}"
    raise RuntimeError("窗口图标判定核心返回无效结果")


def apply_window_icon(root: Any) -> bool:
    """给 Tk 窗口上蛋形吉祥物图标；成功 True，任何失败 False 不抛。"""
    facts: dict[str, Any] = {}
    probe_exc = None
    icon = None
    try:
        icon = mascot_icon_path()
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "icon_path"
        probe_exc = exc
    facts["icon_present"] = icon is not None
    if probe_exc is None and icon is not None:
        try:
            root.iconbitmap(default=str(icon))
            facts["icon_outcome"] = "ok"
        except Exception:  # noqa: BLE001 - 非 Windows/无显示时走 png 回退
            facts["icon_outcome"] = "exception"
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "iconbitmap"
            probe_exc = exc
    if probe_exc is None and facts.get("icon_outcome") != "ok":
        png = None
        try:
            png = mascot_png_path()
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "png_path"
            probe_exc = exc
        facts["png_present"] = png is not None
        if probe_exc is None and png is not None:
            try:
                import tkinter as tk

                image = tk.PhotoImage(file=str(png))
                root.iconphoto(True, image)
                # PhotoImage 被 GC 后图标会消失，挂在窗口对象上保活。
                root._jarvis_mascot_icon = image  # noqa: SLF001
                facts["png_outcome"] = "ok"
            except Exception as exc:  # noqa: BLE001 - 图标失败绝不挡启动
                facts["png_outcome"] = "exception"
                probe_exc = exc
            except BaseException as exc:  # noqa: BLE001 - old-order probe
                facts["error_stage"] = "png_apply"
                probe_exc = exc
    verdict = window_icon_verdict_or_none(
        _judge({"op": "apply", **facts}), "apply", facts,
        has_exc=probe_exc is not None)
    if verdict is None:
        raise RuntimeError("窗口图标判定核心返回无效结果")
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "true":
        return True
    if action == "warn_false":
        try:
            raise probe_exc  # type: ignore[misc]
        except BaseException:  # noqa: BLE001 - restore exc_info
            logger.warning("窗口吉祥物图标设置失败", exc_info=True)
        return False
    if action == "false":
        return False
    raise RuntimeError("窗口图标判定核心返回无效结果")
