"""Desktop platform flags sole authority (backend-five16).

The Windows ``CREATE_NO_WINDOW`` creation flag was copied verbatim in
about / firewall / service / desktop_shortcut. One implementation;
callers keep the ``_no_window_flags`` name as an alias.

Judgement (only when os.name equals "nt" return
subprocess.CREATE_NO_WINDOW, or 0 when the attribute
is missing; on any other platform return 0 without
probing subprocess; the flag value is returned
as-is and probe exceptions propagate unchanged)
sole authority is the TS core
``sidecar/src/no-window-flags-judgement.ts``
(IPC ``desktop.no_window_flags``, global_legacy
envelope -- this module does not touch
account/Space); the former Python judgement was
deleted (dual-engine 262A). This module is a thin
adapter probing in the old order (os.name
attribute, equality with "nt", truthiness, then
the CREATE_NO_WINDOW getattr probe only on the nt
branch), typed facts (is_nt boolean, outcome enum
and probe error stage) cross IPC, the flag value
and exception text never cross IPC and are
refilled locally, and a core outage fails closed
(no flag verdict is fabricated locally).
"""

from __future__ import annotations

import os
import subprocess
from typing import Any

from src.common.desktop_value import (
    judged_creation_flag,
    platform_verdict_or_none,
)


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import no_window_flags_judgement as contract

    return contract.judge("no_window_flags_judgement", params)


def no_window_flags() -> int:
    """Windows 下运行子进程时避免闪出控制台窗口；非 Windows 为 0。"""
    facts: dict[str, Any] = {"op": "platform"}
    probe_exc = None
    try:
        name = os.name
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["outcome"] = "error"
        facts["error_stage"] = "os_name"
        probe_exc = exc
    else:
        try:
            equal = name == "nt"
        except BaseException as exc:  # noqa: BLE001 - probe
            facts["outcome"] = "error"
            facts["error_stage"] = "name_eq"
            probe_exc = exc
        else:
            try:
                facts["is_nt"] = bool(equal)
            except BaseException as exc:  # noqa: BLE001 - probe
                facts["outcome"] = "error"
                facts["error_stage"] = "name_bool"
                probe_exc = exc
    verdict = platform_verdict_or_none(
        _judge(facts), "platform", facts,
        has_exc=probe_exc is not None)
    if verdict is None:
        raise RuntimeError("窗口标志判定核心返回无效结果")
    action = verdict.get("action")
    if action == "return_zero":
        return 0
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action != "probe_flag":
        raise RuntimeError("窗口标志判定核心返回无效结果")
    flag_facts: dict[str, Any] = {"op": "flag"}
    flag = 0
    flag_exc = None
    try:
        flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    except BaseException as exc:  # noqa: BLE001 - probe
        flag_facts["outcome"] = "error"
        flag_facts["error_stage"] = "flag_probe"
        flag_exc = exc
    else:
        flag_facts["outcome"] = "flag"
    flag_verdict = platform_verdict_or_none(
        _judge(flag_facts), "flag", flag_facts,
        has_exc=flag_exc is not None)
    if flag_verdict is None:
        raise RuntimeError("窗口标志判定核心返回无效结果")
    flag_action = flag_verdict.get("action")
    if flag_action == "return_flag":
        judged_flag = judged_creation_flag(flag)
        if judged_flag is None:
            raise RuntimeError("窗口标志判定核心返回无效结果")
        return judged_flag
    if flag_action == "raise_probe" and flag_exc is not None:
        raise flag_exc
    raise RuntimeError("窗口标志判定核心返回无效结果")
