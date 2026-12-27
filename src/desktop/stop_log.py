"""网关停止归因：一条事件说清"谁让网关停的"。

桌面壳按钮、托盘菜单与外部 ``python -m src.desktop stop`` 共用同一格式，
事后只查 ``logs/desktop.log`` 就能区分三者，不必再猜。
只写来源、调用进程 PID、时间与 graceful/forced，不写任何凭据。

Judgement (source empty fallback, caller_pid
None fallback else int coercion, at/time moment,
graceful/forced tri-state, append
describe-then-stamp with mkdir/open/write
success True and OSError False) sole authority
is the TS core ``sidecar/src/stop-log-judgement.ts``
(IPC ``gateway.stop_log``, global_legacy envelope
-- this module does not touch account/Space); the
former Python judgement was deleted (dual-engine
259A). This module is a thin adapter probing in
the old order (int coercion, time/localtime/
strftime, source/flag truthiness and formatting,
Path parent/mkdir/open/write), typed facts
(presence booleans and outcome enums) cross IPC,
source/pid/moment/stamp text, log paths, log line
text and exception text never cross IPC and are
refilled locally, and a core outage fails closed.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from src.common.desktop_value import (
    judged_caller_pid,
    judged_stop_at,
    judged_stop_flag_state,
    judged_stop_source,
    stop_log_verdict_or_none,
)

#: 唯一事件名；测试与其他日志检索都按它匹配。
STOP_EVENT = "evt=gateway.stop"

#: 与 desktop.log 的 formatter 保持一致，外部写入的行看起来是同一种日志。
_STAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import stop_log_judgement as contract

    return contract.judge("stop_log_judgement", params)


def _flag_state(value: Any) -> str:
    # desktop-check-b: only exact bool / legacy int 0-1;
    # "false" no longer reads True.
    return judged_stop_flag_state(value)


def describe_stop_attribution(
    source: str,
    *,
    caller_pid: int | None = None,
    graceful: bool | None = None,
    forced: bool | None = None,
    at: float | None = None,
) -> str:
    """生成归因字段串：``source`` / ``caller_pid`` / 时间 / ``graceful`` / ``forced``。

    PID 拿不到时写 ``unknown(caller_pid_unavailable)``，把原因一并写出来，
    不留下一个无法解释的空值。
    """
    facts: dict[str, Any] = {}
    probe_exc = None
    # desktop-check-b: inputs judged before any formatting;
    # container/newline source, bool/float pid, "false" flag
    # and inf/nan at never ride the log line or crash it.
    judged_pid = judged_caller_pid(caller_pid)
    pid_text = str(judged_pid) if judged_pid is not None else None
    judged_source = judged_stop_source(source)
    source_text = judged_source
    judged_at = judged_stop_at(at)
    try:
        moment = time.strftime(
            "%Y-%m-%dT%H:%M:%S",
            time.localtime(
                judged_at if judged_at is not None else time.time()),
        )
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "moment"
        probe_exc = exc
        moment = None
    event_text = STOP_EVENT
    moment_text = moment
    facts["pid_present"] = pid_text is not None
    facts["source_present"] = source_text is not None
    if probe_exc is None:
        facts["graceful_state"] = _flag_state(graceful)
        facts["forced_state"] = _flag_state(forced)
    verdict = stop_log_verdict_or_none(
        _judge({"op": "describe", **facts}), "describe", facts,
        has_exc=probe_exc is not None)
    if verdict is None:
        raise RuntimeError("停止归因判定核心返回无效结果")
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "line":
        source_label = (
            source_text if verdict.get("source") == "value" else "unknown")
        pid_label = (
            pid_text if verdict.get("pid") == "value"
            else "unknown(caller_pid_unavailable)")
        return "".join((
            event_text, " source=", source_label,
            " caller_pid=", pid_label, " at=", moment_text,
            " graceful=", verdict["graceful"],
            " forced=", verdict["forced"],
        ))
    raise RuntimeError("停止归因判定核心返回无效结果")


def append_stop_attribution(
    log_path: Path,
    source: str,
    *,
    caller_pid: int | None = None,
    graceful: bool | None = None,
    forced: bool | None = None,
) -> bool:
    """外部停止进程把归因行追加进桌面日志。

    写失败不抛异常：停止/卸载流程不能因为日志目录不可写而中断，
    返回值只用于调用方决定是否降级。
    """
    line = describe_stop_attribution(
        source,
        caller_pid=caller_pid,
        graceful=graceful,
        forced=forced,
    )
    facts: dict[str, Any] = {}
    probe_exc = None
    stamp = None
    try:
        stamp = time.strftime(_STAMP_FORMAT)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["error_stage"] = "stamp"
        probe_exc = exc
    if probe_exc is None:
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(f"{stamp} [INFO] src.desktop.stop: {line}\n")
            facts["outcome"] = "ok"
        except OSError:
            facts["outcome"] = "oserror"
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["error_stage"] = "append"
            probe_exc = exc
    verdict = stop_log_verdict_or_none(
        _judge({"op": "append", **facts}), "append", facts,
        has_exc=probe_exc is not None)
    if verdict is None:
        raise RuntimeError("停止归因判定核心返回无效结果")
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "true":
        return True
    if action == "false":
        return False
    raise RuntimeError("停止归因判定核心返回无效结果")
