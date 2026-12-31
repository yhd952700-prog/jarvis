"""后台派活结束后的用户通知适配层：判定唯一权威在 TS 核心。

为什么需要它
------------
``POST /v1/goals/assign`` 默认 ``background=true``：接口立刻返回 running，任务
在网关线程里跑。用户关掉页面去做别的事，过去**没有任何通道**会告诉他"跑完了"
或"失败了" —— 只有下次打开「目标与任务」才发现。

这里补上两条真实通道（复用提醒那套，不另造基础设施）：

* Windows 托盘气泡（从网关进程弹，页面关掉也能看到）；
* 落地出站队列 ``reminders_outbox.jsonl`` + 控制台横幅（无桌面时兜底、可追溯）。

文案必须是**中性中文**：只说"完成/没有完成"和下一步去哪看，不出现
``failed`` / 异常类名 / 内部任务名。重复抑制用 ``goal:<id>:<state>`` 幂等键。

判定（失败子任务计数、真实产物计数、state 归一与五分支选择）已真移植到
``sidecar/src/goal-notify.ts``（Paperclip MIT validator 判定形式，目录级
许可核见 sidecar/NOTICE.md），Python 判定已删除。本模块保留 goal 原文、
产物路径、needs-artifact 文本扫描（用户原文不进 IPC，只进其布尔结论）、
通知文案与投递，经 ``src/dual_engine/goal_notify.py`` 调 TS 核心；只把
typed facts（值类型/数值/系统 state-status 枚举串/存在性布尔）送进 IPC，
goal_id/goal 原文/产物路径/凭证不进。核心不可用时 fail-closed 抛错：
绝不编造通知结论（notify 面随之不发，与其既有契约一致）。
"""

from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Optional, Tuple

from .notify_text import shorten_text
from .reminder_notify import Notifier, NotifyResult, build_default_notifier

logger = logging.getLogger(__name__)

#: 与提醒共用同一套出口；标题保持产品口径，不带内部术语。
GOAL_NOTIFY_TITLE = "贾维斯任务通知"
_GOAL_TEXT_LIMIT = 60

_MISSING = object()


def _shorten(text: str, limit: int = _GOAL_TEXT_LIMIT) -> str:
    return shorten_text(text, limit)


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.goal_notify import default_client

    return default_client()


def _fact(value: Any) -> Dict[str, Any]:
    """形状转换：Python 值 -> typed fact（类型 + 载荷），不做判定。"""
    if value is _MISSING:
        return {"kind": "missing", "value": None, "truthy": False,
                "strip_nonempty": False}
    if value is None:
        return {"kind": "null", "value": None, "truthy": False,
                "strip_nonempty": False}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value, "truthy": value,
                "strip_nonempty": False}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value), "truthy": value != 0,
                "strip_nonempty": False}
    if isinstance(value, float):
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload,
                "truthy": value != 0.0, "strip_nonempty": False}
    if isinstance(value, str):
        from src.common.goal_value import MAX_FACT_TEXT_CHARS
        # state/status enum strings only: bounded, never huge text IPC
        bounded = value if len(value) <= MAX_FACT_TEXT_CHARS else ""
        return {"kind": "string", "value": bounded,
                "truthy": bool(value),
                "strip_nonempty": bool(value.strip())}
    return {"kind": "other", "value": None, "truthy": bool(value),
            "strip_nonempty": False}


def _tasks_fact(entry: Dict[str, Any]) -> Dict[str, Any]:
    tasks = entry.get("tasks", _MISSING)
    if not isinstance(tasks, list):
        return {"kind": "missing" if tasks is _MISSING else "other",
                "items": []}
    from src.common.goal_value import MAX_FACT_ITEMS
    items = []
    for item in tasks[:MAX_FACT_ITEMS]:
        if isinstance(item, dict):
            items.append({
                "is_dict": True,
                "status": _fact(item.get("status", _MISSING)),
            })
        else:
            items.append({"is_dict": False, "status": _fact(_MISSING)})
    return {"kind": "list", "items": items}


def _artifacts_fact(entry: Dict[str, Any]) -> Dict[str, Any]:
    artifacts = entry.get("artifacts", _MISSING)
    if not isinstance(artifacts, list):
        return {"kind": "missing" if artifacts is _MISSING else "other",
                "items": []}
    from src.common.goal_value import MAX_FACT_ITEMS
    items = []
    for item in artifacts[:MAX_FACT_ITEMS]:
        if isinstance(item, str):
            items.append({"kind": "string",
                          "strip_nonempty": bool(item.strip())})
        elif isinstance(item, dict):
            path = _fact(item.get("path", _MISSING))
            # 路径原文不进 IPC：只留类型/真值/非空布尔。
            path["value"] = None
            items.append({
                "kind": "dict",
                "path": path,
                "exists": _fact(item.get("exists", _MISSING)),
            })
        else:
            items.append({"kind": "other"})
    return {"kind": "list", "items": items}


def _classify(entry: Dict[str, Any], *, client: Any = None) -> Dict[str, Any]:
    """终态分类裁定（TS 唯一权威）。"""
    from src.dual_engine.goal_notify import GLOBAL_SPACE

    try:
        from src.ai.llm_support import goal_requires_artifact

        from src.common.goal_value import goal_text_or_none
        needs_artifact = goal_requires_artifact(
            goal_text_or_none(entry.get("natural_language")) or ""
        )
    except Exception:  # noqa: BLE001 - 通知不能因导入失败而消失
        needs_artifact = False
    verdict = _client(client).call("classify", GLOBAL_SPACE, {
        "state": _fact(entry.get("state", _MISSING)),
        "failed_raw": _fact(entry.get("failed_tasks", _MISSING)),
        "tasks": _tasks_fact(entry),
        "artifacts": _artifacts_fact(entry),
        "needs_artifact": bool(needs_artifact),
    })
    if not isinstance(verdict, dict):
        raise RuntimeError("goal notify core unavailable: bad verdict")
    if verdict.get("error") == "overflow":
        # 旧判定 int(float('inf')) 的 OverflowError 未被捕获，逐字保留。
        raise OverflowError("cannot convert float infinity to integer")
    return verdict


def goal_notification_text(
    entry: Dict[str, Any], *, client: Any = None
) -> Tuple[str, str]:
    """把一条 goal 终态记录翻译成用户看得懂的一句话通知。

    没有内部状态码、异常文本或任务 id；失败时只给下一步动作。
    ``completed`` 不等于「交付」：目标要求文件却没有任何产物时，不能说
    「可以查看结果」。分支选择在 TS 核心，文案在此本地回填。
    """
    from src.common.goal_value import goal_entry_or_empty, goal_text_or_none
    # Overflow quirk: the plain-copy entry judgement drops a
    # non-finite failed_tasks before the TS core can verdict
    # overflow; the old int(float('inf')) OverflowError is the
    # contract, so judge it on the raw exact-dict face.
    if type(entry) is dict:
        raw_failed = dict.get(entry, "failed_tasks")
        if type(raw_failed) is float and math.isinf(raw_failed):
            raise OverflowError(
                "cannot convert float infinity to integer")
    entry = goal_entry_or_empty(entry)
    goal_text = _shorten(
        goal_text_or_none(entry.get("natural_language")) or "你派出的任务")
    verdict = _classify(entry, client=client)
    outcome = verdict.get("outcome")
    # 计数以十进制串回填：超 4300 位的汇总整数不经 int() 往返
    # （旧判定 int(int) 本身不受位数限，只有格式化时才受限）。
    from src.common.goal_value import goal_count_text
    failed_tasks = goal_count_text(verdict.get("failed_tasks"))
    failed_positive = not failed_tasks.startswith("-") and any(
        ch != "0" for ch in failed_tasks)
    if outcome == "completed_with_failures":
        return GOAL_NOTIFY_TITLE, (
            f"「{goal_text}」跑完了，但其中 {failed_tasks} 项没有成功。"
            "打开「目标与任务」可以查看原因并重试。"
        )
    if outcome == "completed_no_artifact":
        return GOAL_NOTIFY_TITLE, (
            f"「{goal_text}」跑完了，但没有产出任何文件，不算完成。"
            "打开「目标与任务」可以查看原因并重试。"
        )
    if outcome == "completed":
        body = f"「{goal_text}」已完成。打开「目标与任务」可以查看结果。"
    elif outcome == "stopped":
        body = f"「{goal_text}」已停止，没有继续执行。"
    else:
        hint = f"其中 {failed_tasks} 项任务没有成功。" if failed_positive else ""
        body = (
            f"「{goal_text}」没有完成。{hint}"
            "打开「目标与任务」可以查看原因并重试。"
        )
    return GOAL_NOTIFY_TITLE, body


def notify_goal_outcome(
    entry: Dict[str, Any],
    *,
    notifier: Optional[Notifier] = None,
    client: Any = None,
) -> List[NotifyResult]:
    """后台任务结束时发一条通知；任何失败都只记日志，绝不影响任务结果。"""
    from src.common.goal_value import (
        goal_entry_or_empty, goal_id_or_none, goal_space_or_none)
    entry = goal_entry_or_empty(entry)
    try:
        goal_id = goal_id_or_none(entry.get("goal_id"))
        state = goal_space_or_none(entry.get("state")) or ""
        key = f"goal:{goal_id or ''}:{state}"
        if not goal_id:
            return []
        title, body = goal_notification_text(entry, client=client)
        results = list(
            (notifier or build_default_notifier()).notify(
                title, body, idempotency_key=key
            )
        )
        if not any(item.ok for item in results):
            logger.warning(
                "任务结束通知全部通道失败（goal=%s）：%s",
                goal_id,
                "; ".join(
                    f"{item.channel}: {item.detail}"
                    for item in results
                    if not item.ok
                ),
            )
        return results
    except Exception:  # noqa: BLE001 - 通知是增强，不能拖垮任务线程
        logger.exception("任务结束通知失败")
        return []


__all__ = [
    "GOAL_NOTIFY_TITLE",
    "goal_notification_text",
    "notify_goal_outcome",
]
