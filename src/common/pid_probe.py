"""进程存活探测（判断"某个 pid 是否仍然在场"，判定 TS、探测 Python）。

为什么独立成模块
================
迁移临时文件的孤儿清理（``src/tasks/_queue_paths.py``）与启动时的有界清扫
（``src/common/temp_sweep.py``）都需要同一个判定：**只有能证明已经退出的 pid
才允许被当作垃圾**。两边各写一份很容易漂移成"一边严格、一边宽松"，而宽松
那一边会删掉正在运行的实例的临时文件。

探测语义（fail-closed）
----------------------
* Windows：``OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)`` + ``GetExitCodeProcess``；
  ``ERROR_INVALID_PARAMETER``（87）才判定"不存在"；权限不足等一律按存活处理。
* POSIX：``os.kill(pid, 0)``；只有 ``ProcessLookupError`` 判定"不存在"。
* 任何探测异常、pid 非法、pid 等于自身：一律按**存活**处理（宁可不删）。

双引擎 244A 把判定束搬 TS 唯一权威
``sidecar/src/pid-probe-judgement.ts``（IPC
``process.pid_probe``，global_legacy 信封，Paperclip MIT
validator 判定形，上游不复制，enterprise/ee 不碰）：非正门、
自身门、平台分支、Windows 87/259 解读、POSIX
ProcessLookupError/OSError 解读，旧序短路——非正 pid 绝不
探 os.getpid、自身 pid 绝不探操作系统。此前 Python 判定已删，
本模块只做旧序分阶段探针薄适配：typed facts 进 IPC（精确
整数十进制文本、非精确形态的比较结果布尔、探针错误源），
异常原文/repr 不进 IPC 本地回填；ctypes Win32 调用与
os.kill 留 Python 探针。核心不可用 fail-closed 上抛，绝不
本地编造判定。生产调用方：common/temp_sweep、
tasks/_queue_paths。
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.pid_probe_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    from src.common.probe_value import pid_probe_verdict_or_none

    verdict = pid_probe_verdict_or_none(
        judge("pid_probe", GLOBAL_SPACE, params), params)
    if verdict is None:
        raise TypeError("pid_probe verdict unexpected: malformed")
    if verdict["action"] == "raise":
        source = verdict["source"]
        if source in errors:
            raise errors[source]
        raise TypeError(
            "pid_probe probe failed without a captured error")
    return verdict


def _unexpected(phase: str, verdict: dict[str, Any]) -> TypeError:
    action = verdict.get("action") if isinstance(verdict, dict) \
        else None
    if type(action) is not str or len(action) > 32:
        action = "malformed"
    return TypeError(
        f"pid_probe {phase} verdict unexpected: {action}")


def _int_text(value: int) -> str:
    # Exact decimal text without invoking a subclass
    # __str__/__repr__ override.
    return int.__repr__(value)


def _windows_alive(pid: int) -> bool:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "windows",
        "outcome": "exception",
        "value_is_exact_int": False,
        "value_text": None,
        "cmp_result": False,
    }
    # nosemgrep: jarvis-swallow-exception-return-success
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = (
            wintypes.DWORD,
            wintypes.BOOL,
            wintypes.DWORD,
        )
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.GetExitCodeProcess.argtypes = (
            wintypes.HANDLE,
            ctypes.POINTER(wintypes.DWORD),
        )
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        # PROCESS_QUERY_LIMITED_INFORMATION：权限要求最低的查询权限。
        handle = kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            # 87 = ERROR_INVALID_PARAMETER：pid 不存在；其余错误
            # （如权限不足）无法证明已退出，TS 按存活裁定。
            value = ctypes.get_last_error()
            params["outcome"] = "no_handle"
            if type(value) is int:
                params["value_is_exact_int"] = True
                params["value_text"] = _int_text(value)
            else:
                params["cmp_result"] = bool(value != 87)
        else:
            code = wintypes.DWORD(0)
            try:
                if not kernel32.GetExitCodeProcess(
                        handle, ctypes.byref(code)):
                    params["outcome"] = "exit_query_failed"
                else:
                    value = code.value
                    params["outcome"] = "exit_code"
                    if type(value) is int:
                        params["value_is_exact_int"] = True
                        params["value_text"] = _int_text(value)
                    else:
                        # 259 = STILL_ACTIVE。
                        params["cmp_result"] = bool(value == 259)
            finally:
                kernel32.CloseHandle(handle)
    except Exception as exc:  # noqa: BLE001 - TS 裁定按存活处理
        errors["probe"] = exc
        params["outcome"] = "exception"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "alive_log":
        # 结辩：这里 return True 不是谎报成功——本函数的 True
        # 语义是「按存活处理（宁可不删）」的 fail-closed
        # 保守默认，只有能证明退出才允许把 pid 当垃圾。
        logger.debug("进程存活探测失败（pid=%s）：%s",
                     pid, errors.get("probe"))
        return True
    if action == "alive":
        return True
    if action == "dead":
        return False
    raise _unexpected("windows", verdict)


def _posix_alive(pid: int) -> bool:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "posix",
        "outcome": "ok",
        "is_lookup": False,
        "is_os_error": False,
        "error_source": None,
    }
    # nosemgrep: jarvis-swallow-exception-return-success
    try:
        os.kill(pid, 0)
    except BaseException as exc:  # noqa: BLE001 - TS 按旧序裁定
        errors["probe"] = exc
        params["outcome"] = "error"
        params["is_lookup"] = isinstance(exc, ProcessLookupError)
        params["is_os_error"] = isinstance(exc, OSError)
        params["error_source"] = "probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "alive":
        # 结辩：POSIX 探测失败（权限等）无法证明已退出，
        # 按存活处理（宁可不删），不是谎报成功。
        return True
    if action == "dead":
        return False
    raise _unexpected("posix", verdict)


def pid_is_alive(pid: int) -> bool:
    """判断 ``pid`` 是否仍存活；探测不确定时按存活处理（宁可不删）。"""
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "le",
        "is_exact_int": type(pid) is int,
        "pid_text": _int_text(pid) if type(pid) is int else None,
        "le_result": False,
        "error_source": None,
    }
    if type(pid) is not int:
        try:
            params["le_result"] = bool(pid <= 0)
        except BaseException as exc:  # noqa: BLE001 - TS 裁定
            errors["probe"] = exc
            params["error_source"] = "probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "dead":
        return False
    if action != "continue":
        raise _unexpected("le", verdict)

    errors = {}
    params = {
        "phase": "self",
        "both_exact_int": False,
        "pid_text": None,
        "self_text": None,
        "eq_result": False,
        "error_source": None,
    }
    try:
        self_pid = os.getpid()
    except BaseException as exc:  # noqa: BLE001 - TS 裁定
        errors["probe"] = exc
        params["error_source"] = "probe"
    else:
        if type(pid) is int and type(self_pid) is int:
            params["both_exact_int"] = True
            params["pid_text"] = _int_text(pid)
            params["self_text"] = _int_text(self_pid)
        else:
            try:
                params["eq_result"] = bool(pid == self_pid)
            except BaseException as exc:  # noqa: BLE001
                errors["probe"] = exc
                params["error_source"] = "probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "alive":
        return True
    if action != "continue":
        raise _unexpected("self", verdict)

    errors = {}
    params = {
        "phase": "platform",
        "name_is_exact_str": False,
        "name_text": None,
        "eq_result": False,
        "error_source": None,
    }
    try:
        name = os.name
    except BaseException as exc:  # noqa: BLE001 - TS 裁定
        errors["probe"] = exc
        params["error_source"] = "probe"
    else:
        if type(name) is str:
            params["name_is_exact_str"] = True
            params["name_text"] = name
        else:
            try:
                params["eq_result"] = bool(name == "nt")
            except BaseException as exc:  # noqa: BLE001
                errors["probe"] = exc
                params["error_source"] = "probe"
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "windows":
        return _windows_alive(pid)
    if action == "posix":
        return _posix_alive(pid)
    raise _unexpected("platform", verdict)


__all__ = ["pid_is_alive"]
