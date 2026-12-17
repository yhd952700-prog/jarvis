"""技能草稿自动产出触发：真实完成事件 → Hermes 草稿 → 校验 → 审批卡。

接线点（真实漏斗，事件在主任务已落终态之后才发）::

    队员任务完成  src/ai/collaboration.py（store.complete_task 后；
                  模型未配置走 block_task，不触发）
    目标完成      src/gateway/ai_management.py（final_state=completed，
                  落盘 + 台账投影后）
    复盘完成      src/gateway/skill_draft_review.py（目标终态
                  evaluation/子任务成败、队员任务失败终态、工作流
                  运行终态 completed/failed 的步骤成败组装复盘
                  记录后发 retrospective_completed；status 是复盘
                  结局 succeeded/partial/failed，失败不冒充成功；
                  workflow_run_completed 预留事件不直喂，旧草稿
                  经同源同族去重不重复）

安全口径（flag 默认安全）：

* ``JARVIS_SKILL_DRAFT_AUTO_ENABLED`` 默认关，仅 ``1/true/yes/on``
  开。自动产出是新行为，默认不刷待审队列，Hughes 显式开才跑。
* 草稿链 flag（``JARVIS_SKILL_DRAFT_CHAIN_ENABLED``）关时自动触发
  同样跳过：绝不绕过 Hermes 校验/审批卡、回旧直批队列自动塞草稿。
* 去重三道：同一来源事件（event_type+source_id）任一状态不重提；
  同 slug/同名已拒绝或已批准不重提（Hughes 拒过的不自动塞回）；
  待审同名/slug 返回已有草稿。模块锁串行 check+produce 防并发双卡。
* 限频按落盘 metadata ``auto_produced_at`` 计数（重启不丢）：
  每提交者默认 3/小时、全局默认 10/小时，env 可调并钳制。
* blocked（D 级/风险命中）照进待审队列标 blocked、不建审批卡
  （链既有保证）；草稿绝不自动生效，只有 Hughes 审批决定才注册。
* 失败不影响主任务：本入口永不抛异常，校验拒收/库故障/建卡故障
  只记日志与审计，返回 outcome 给调用方（调用方不依赖它）。
"""

from __future__ import annotations

import hashlib
import logging
import os
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

AUTO_ENABLED_ENV = "JARVIS_SKILL_DRAFT_AUTO_ENABLED"
MAX_PER_HOUR_ENV = "JARVIS_SKILL_DRAFT_AUTO_MAX_PER_HOUR"
GLOBAL_MAX_PER_HOUR_ENV = "JARVIS_SKILL_DRAFT_AUTO_GLOBAL_MAX_PER_HOUR"

_ON_VALUES = {"1", "true", "yes", "on"}
#: 可触发自动产出的真实完成事件（点式别名归一后比对）。
ELIGIBLE_EVENTS = {
    "task_completed",
    "team_task_completed",
    "goal_completed",
    "retrospective_completed",
    "review_completed",
    "workflow_run_completed",
}
_COMPLETED_STATUSES = {"completed", "done", "success", "succeeded", ""}
#: 复盘事件的 status 是被复盘工作的结局（复盘本身已完成）：
#: 失败/部分完成的复盘同样可提炼教训，但结局必须如实标注，
#: cancelled 等无结局证据的状态不进漏斗。
REVIEW_EVENTS = {"retrospective_completed", "review_completed"}
# completed/done 是预留事件的旧口径（复盘本身完成、未标结局）；
# 复盘漏斗一律传如实结局 succeeded/partial/failed。
_REVIEW_OUTCOMES = {"succeeded", "success", "partial", "failed",
                    "off_track", "needs_human", "completed", "done"}
#: 同一来源已由同族事件产出过草稿时不重复产出（如旧版
#: goal_completed 草稿已在队列，复盘接线后同一目标不再出第二份）。
_SOURCE_KIND_BY_EVENT = {
    "goal_completed": "goal",
    "team_task_completed": "team_task",
    "workflow_run_completed": "workflow_run",
}
#: 结果文本太薄不编草稿：可提炼行 <2 且总长 <120 字直接跳过。
_MIN_LINES = 2
_MIN_SINGLE_LINE_CHARS = 120
_RATE_WINDOW_SECONDS = 3600

_LOCK = threading.Lock()


def auto_enabled() -> bool:
    return (os.environ.get(AUTO_ENABLED_ENV) or "").strip().lower() in _ON_VALUES


def _limit(env_name: str, default: int) -> int:
    try:
        value = int((os.environ.get(env_name) or "").strip())
    except (TypeError, ValueError):
        return default
    return max(1, min(100, value))


def _audit(event: Dict[str, Any]) -> None:
    try:
        from .skill_runtime import append_audit

        append_audit(event)
    except Exception:  # noqa: BLE001 - 留痕失败只记日志
        logger.warning("skill_draft_auto audit failed: %s", event.get("event"),
                       exc_info=True)


def _normalize_event(event_type: str) -> str:
    return (event_type or "").strip().lower().replace(".", "_").replace("-", "_")


def _source_key(event_type: str, source_id: str) -> str:
    if not source_id:
        return ""
    return hashlib.sha256(
        f"{event_type}|{source_id}".encode("utf-8")
    ).hexdigest()[:24]


def _outcome(status: str, reason: str = "", record: Any = None) -> Dict[str, Any]:
    result: Dict[str, Any] = {"status": status, "reason": reason}
    if isinstance(record, dict):
        result["skill_id"] = str(record.get("id") or "")
        metadata = record.get("metadata") or {}
        result["approval_id"] = str(metadata.get("approval_id") or "")
        result["validation_status"] = str(metadata.get("validation_status") or "")
    return result


def on_skill_draft_event(
    event_type: str,
    *,
    task_title: str,
    result_text: str,
    status: str = "",
    source_id: str = "",
    role: str = "",
    plan_id: str = "",
    submitted_by: str = "",
    owner_account_id: str = "",
    employee_id: str = "",
    store: Any = None,
    approval_store: Any = None,
    now: Optional[float] = None,
    extra_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """真实完成事件入口：永不抛异常，返回 outcome dict。

    outcome.status: disabled / skipped / deduped / rate_limited /
    produced / blocked / failed。produced 表示草稿已进待审队列且
    审批卡已建（或建卡 fail-open 留痕）；blocked 表示草稿进队列
    标 blocked、无卡、永不可批。两者草稿都未生效。
    """
    event = _normalize_event(event_type)
    try:
        if not auto_enabled():
            return _outcome("disabled", "auto flag off")
        from .skill_draft_chain import chain_enabled

        if not chain_enabled():
            return _outcome("skipped", "draft chain off")
        if event not in ELIGIBLE_EVENTS:
            return _outcome("skipped", f"event not eligible: {event or '?'}")
        normalized_status = (status or "").strip().lower()
        if event in REVIEW_EVENTS:
            if normalized_status not in _REVIEW_OUTCOMES:
                return _outcome(
                    "skipped", f"review outcome not eligible: {status}")
        elif normalized_status not in _COMPLETED_STATUSES:
            return _outcome("skipped", f"status not completed: {status}")

        from src.ai.skill_learn import build_skill_draft, scrub_lines

        lines = scrub_lines(result_text)
        if len(lines) < _MIN_LINES and sum(len(x) for x in lines) < _MIN_SINGLE_LINE_CHARS:
            return _outcome("skipped", "result too thin to learn from")

        if store is None:
            from .skill_store import SkillStore

            store = SkillStore()
        draft = build_skill_draft(
            task_title=task_title,
            result_text=result_text,
            role=role,
            plan_id=plan_id,
            task_id=source_id,
        )
        if employee_id:
            draft["employee_id"] = employee_id
        source_key = _source_key(event, source_id)
        current = float(now if now is not None else time.time())

        with _LOCK:
            records = store.list_records()
            # 去重一：同一来源事件任一状态不重提（事件重放/重试）。
            # 去重二：同 slug/同名已拒绝/已批准不重提；待审返回已有。
            for record in records:
                metadata = record.get("metadata") or {}
                if metadata.get("origin") != "skill_learn":
                    continue
                if source_key and metadata.get("auto_source_key") == source_key:
                    return _outcome("deduped", "same source event", record)
                # 去重一之二：同一来源同族事件已产出（如 goal_completed
                # 旧草稿 vs 复盘接线后的 retrospective_completed）。
                if source_id and metadata.get("auto_source_id") == source_id:
                    prior_kind = (
                        metadata.get("review_source_kind")
                        or _SOURCE_KIND_BY_EVENT.get(
                            str(metadata.get("auto_event") or ""), ""))
                    this_kind = (
                        (extra_metadata or {}).get("review_source_kind")
                        or _SOURCE_KIND_BY_EVENT.get(event, ""))
                    if prior_kind and prior_kind == this_kind:
                        return _outcome(
                            "deduped",
                            "same source already drafted via "
                            f"{metadata.get('auto_event')}",
                            record,
                        )
                same = (
                    str(metadata.get("slug") or "") == draft["slug"]
                    or str(record.get("name") or "").casefold()
                    == draft["name"].casefold()
                )
                if same and metadata.get("status") in ("draft", "rejected", "approved"):
                    return _outcome(
                        "deduped",
                        f"existing draft status={metadata.get('status')}",
                        record,
                    )
            # 限频：落盘 auto_produced_at 计数，重启不丢。
            per_limit = _limit(MAX_PER_HOUR_ENV, 3)
            global_limit = _limit(GLOBAL_MAX_PER_HOUR_ENV, 10)
            recent_global = 0
            recent_mine = 0
            for record in records:
                metadata = record.get("metadata") or {}
                if not metadata.get("auto_trigger"):
                    continue
                produced_at = metadata.get("auto_produced_at")
                if not isinstance(produced_at, (int, float)):
                    continue
                if current - float(produced_at) >= _RATE_WINDOW_SECONDS:
                    continue
                recent_global += 1
                if str(metadata.get("submitted_by") or "") == (submitted_by or ""):
                    recent_mine += 1
            if recent_mine >= per_limit or recent_global >= global_limit:
                _audit({
                    "event": "skill_draft_auto_rate_limited",
                    "skill_id": "",
                    "actor": submitted_by,
                    "trigger_event": event,
                    "source_id": source_id,
                    "recent_mine": recent_mine,
                    "recent_global": recent_global,
                })
                return _outcome(
                    "rate_limited",
                    f"mine {recent_mine}/{per_limit} global "
                    f"{recent_global}/{global_limit} per hour",
                )

            from .skill_draft_chain import submit_chain_draft

            record = submit_chain_draft(
                store,
                draft,
                submitted_by=submitted_by,
                owner_account_id=owner_account_id,
                approval_store=approval_store,
                extra_metadata={
                    **(extra_metadata or {}),
                    "auto_trigger": True,
                    "auto_event": event,
                    "auto_source_id": source_id,
                    "auto_source_key": source_key,
                    "auto_produced_at": current,
                },
            )
        metadata = record.get("metadata") or {}
        blocked = metadata.get("validation_status") == "blocked"
        _audit({
            "event": "skill_draft_auto_produced",
            "skill_id": record.get("id"),
            "actor": submitted_by,
            "trigger_event": event,
            "source_id": source_id,
            "validation_status": metadata.get("validation_status"),
            "approval_id": metadata.get("approval_id") or "",
            "review_outcome": metadata.get("review_outcome") or "",
            "review_source_kind": metadata.get("review_source_kind") or "",
        })
        return _outcome("blocked" if blocked else "produced", "", record)
    except Exception as exc:  # noqa: BLE001 - 自动产出失败不影响主任务
        logger.warning(
            "skill_draft_auto failed (event=%s source=%s): %s",
            event, source_id, exc,
        )
        _audit({
            "event": "skill_draft_auto_failed",
            "skill_id": "",
            "actor": submitted_by,
            "trigger_event": event,
            "source_id": source_id,
            "error": f"{type(exc).__name__}: {exc}",
        })
        return _outcome("failed", f"{type(exc).__name__}: {exc}")


__all__ = [
    "AUTO_ENABLED_ENV",
    "ELIGIBLE_EVENTS",
    "REVIEW_EVENTS",
    "GLOBAL_MAX_PER_HOUR_ENV",
    "MAX_PER_HOUR_ENV",
    "auto_enabled",
    "on_skill_draft_event",
]
