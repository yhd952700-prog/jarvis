"""托盘状态图标解析：优先用外部资产，缺省退回 Pillow 生成的圆点占位图。

换图接口（资产线只需把文件放到任一处，无需改代码）
----------------------------------------------------
1. 环境变量 ``JARVIS_TRAY_ICON_DIR`` 指向的目录（显式注入，最高优先）；
2. 包内 ``src/desktop/assets/tray``（白蛋吉祥物五状态，定版图标）；
3. ``<DATA_DIR>/desktop/tray-icons``（仅包内缺失时兜底）。

包内必须排在数据目录之前：旧版本/旧安装可能在数据目录留过机器人旧
图标，数据目录优先会让升级后托盘永远顶着旧图标（Hughes 实机反馈）。

文件名约定：``<state>.ico`` 或 ``tray-<state>.ico``，尺寸建议做成多档
（16/20/24/32/48/64/256）的 ICO，Windows 会按 DPI 自动挑最合适的一档。

状态位（与 ``tray.STATE_*`` 一致）：``idle`` / ``working`` / ``waiting`` /
``error`` / ``stopped``。找不到资产时调用 :func:`placeholder` 生成圆点 ICO，
保证托盘在资产到位前也能用，且不同状态仍有颜色区分。

Judgement (candidate-directory priority, per-directory
name order, placeholder fallback, write-only-when-absent)
sole authority is the TS core
``sidecar/src/tray-icons-judgement.ts`` (IPC
``tray.icons``, global_legacy envelope -- this module
does not touch account/Space); the former Python
judgement was deleted (dual-engine 257A). This module
is a thin adapter probing in the old order (environ
lookup/strip, Path construction/expanduser/resolve/
joins, is_file, mkdir, write_state_icon), typed facts
(override presence, candidate existence, placeholder
existence booleans) cross IPC, paths/state text/
environment values/exception text never cross IPC and
are refilled locally, and a core outage fails closed
(the tray caller falls back to a stock icon).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from src.common.icon_value import ico_file_valid
from src.common.tray_value import state_name_or_none

#: 外部资产目录的环境变量名（资产线可据此注入测试/正式图标）。
ICON_DIR_ENV = "JARVIS_TRAY_ICON_DIR"
#: 全部状态（与托盘状态位保持同一份清单）。
STATES: tuple[str, ...] = ("idle", "working", "waiting", "error", "stopped")


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import tray_icons_judgement as contract

    return contract.judge("tray_icons_judgement", params)


def _probe_candidate_dirs(data_dir: Any):
    """Old-order probes; returns (facts, dirs, probe_exc).

    dirs is [override-or-None, packaged, data] as probed;
    probing stops exactly where the old code raised.
    """
    try:
        override = (os.environ.get(ICON_DIR_ENV) or "").strip()
        present = bool(override)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        return {"error_stage": "env"}, None, exc
    facts: dict[str, Any] = {"override_present": present}
    override_dir = None
    if present:
        try:
            override_dir = Path(override).expanduser()
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "override"
            return facts, None, exc
    try:
        packaged = Path(__file__).resolve().parent / "assets" / "tray"
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "packaged"
        return facts, None, exc
    try:
        data = Path(data_dir) / "desktop" / "tray-icons"
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "data"
        return facts, None, exc
    return facts, [override_dir, packaged, data], None


def _select_dirs(facts: dict[str, Any], dirs: Any, include_override: Any):
    if include_override:
        return tuple(dirs)
    return tuple(dirs[1:])


def candidate_dirs(data_dir: Path | str) -> tuple[Path, ...]:
    """按优先级返回可能的图标目录（不保证存在）。"""
    facts, dirs, probe_exc = _probe_candidate_dirs(data_dir)
    verdict = _judge({"op": "candidate_dirs", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "ok":
        return _select_dirs(facts, dirs, verdict.get("include_override"))
    raise RuntimeError("托盘图标判定核心返回无效结果")


def _probe_asset(state: Any, data_dir: Any):
    """Old-order candidate probes.

    Returns (facts, candidates, probe_exc); probing
    stops at the first hit or raise, exactly as the
    old loop returned/raised there. Both names are
    constructed per directory before any is_file
    probe in that directory, as the old tuple did.
    """
    facts, dirs, probe_exc = _probe_candidate_dirs(data_dir)
    if probe_exc is not None:
        return facts, None, probe_exc
    # Directory list shape follows the probed override
    # presence; the TS core re-selects the verdict.
    directories = _select_dirs(
        facts, dirs, facts.get("override_present"))
    candidates: list[Any] = []
    hits: list[bool] = []
    for directory in directories:
        try:
            names = (f"{state}.ico", f"tray-{state}.ico")
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "name"
            facts["hits"] = hits
            return facts, candidates, exc
        for name in names:
            try:
                candidate = directory / name
                # icon-check-c: existence is not a hit -- a
                # corrupt ICO must not stop the fallback
                # chain / placeholder.  Validity verdict is
                # icon_value's; selection stays TS core's.
                hit = ico_file_valid(candidate)
            except BaseException as exc:  # noqa: BLE001 - old-order probe
                facts["error_stage"] = "candidate"
                facts["hits"] = hits
                return facts, candidates, exc
            candidates.append(candidate)
            hits.append(hit)
            if hit:
                facts["hits"] = hits
                return facts, candidates, None
    facts["hits"] = hits
    return facts, candidates, None


def asset_for(state: str, data_dir: Path | str) -> Path | None:
    """查找状态对应的外部 ICO；没有返回 ``None``。"""
    if state_name_or_none(state) is None:
        return None
    facts, candidates, probe_exc = _probe_asset(state, data_dir)
    verdict = _judge({"op": "asset", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "asset":
        return candidates[verdict["index"]]
    if action == "none":
        return None
    raise RuntimeError("托盘图标判定核心返回无效结果")


def placeholder(state: str, rgb: tuple[int, int, int], data_dir: Path | str) -> Path:
    """生成/复用圆点占位 ICO（只含颜色，不含任何用户数据）。"""
    if state_name_or_none(state) is None:
        raise ValueError(f"非法托盘状态名: {state!r}")
    facts: dict[str, Any] = {}
    probe_exc = None
    write_state_icon = None
    target = None
    try:
        from .tray import write_state_icon as _write_state_icon

        write_state_icon = _write_state_icon
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "import"
        probe_exc = exc
    if probe_exc is None:
        try:
            target = Path(data_dir) / "desktop" / "tray-icons" / f"placeholder-{state}.ico"
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "target"
            probe_exc = exc
    if probe_exc is None:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "mkdir"
            probe_exc = exc
    if probe_exc is None:
        try:
            facts["exists"] = ico_file_valid(target)  # corrupt placeholder rewrites
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "is_file"
            probe_exc = exc
    verdict = _judge({"op": "placeholder", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "write":
        write_state_icon(target, rgb)
        return target
    if action == "keep":
        return target
    raise RuntimeError("托盘图标判定核心返回无效结果")


def resolve(state: str, rgb: tuple[int, int, int], data_dir: Path | str) -> Path:
    """返回该状态最终使用的图标路径：外部资产优先，否则占位圆点。"""
    if state_name_or_none(state) is None:
        raise ValueError(f"非法托盘状态名: {state!r}")
    facts, candidates, probe_exc = _probe_asset(state, data_dir)
    if probe_exc is None and candidates and facts.get("hits") and facts["hits"][-1]:
        try:
            facts["asset_truthy"] = bool(candidates[-1])
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "asset_bool"
            probe_exc = exc
    verdict = _judge({"op": "resolve", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "asset":
        return candidates[verdict["index"]]
    if action == "placeholder":
        return placeholder(state, rgb, data_dir)
    raise RuntimeError("托盘图标判定核心返回无效结果")


__all__ = [
    "ICON_DIR_ENV",
    "STATES",
    "asset_for",
    "candidate_dirs",
    "placeholder",
    "resolve",
]
