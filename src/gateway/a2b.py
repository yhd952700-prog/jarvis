"""A2b：后端第二批（追加十点＋日常十条后端＋规矩＋A1 遗留＋A2a 缺口）。

与 ``a2a.py`` 同款做法：本批新增的小状态统一存在一份 ``a2b_state.json``
（``JARVIS_A2B_STATE_FILE`` 可覆盖），写时用 ``atomic_write_text`` +
文件锁；凡是“没配好、没接通、没数据”的情况一律返回老实空状态，绝不
编数字、绝不把“没检查”写成“通过”。

包含（与任务书一一对应）：
A1. 多人对话理解记录（群聊/多人会话：谁参与了什么、谁说了什么、谁负责哪部分）
A2. 搁置任务/缺失材料主动承接（台账检测＋通知 Hughes，缺材料不瞎猜）
A3. 任意 Bot 协调别的 Bot（向下分派子任务，仍走审批流程）
A4. 人类判断拉人进流程（带着上下文问，等答复再继续；等时标“等你确认”）
A5. 网页/电脑操作更快更可靠（重试上限 3 次、超时、失败说人话、每步留记录）
A6. 动真格前核查审批记录（查了什么、结论是什么，记进核查记录）
A7. 只报结果规矩落到通知逻辑（过程事件不推，只推做完了/卡住了/要他拍板）
B8. 听不清/拿不准先问一句再干（可配置信度阈值，低于阈值走确认问句）
B9. 一句话找东西（跨聊天/文件/任务召回，标明来源，没找到老实说）
B10. 换电脑一键搬家（导出/导入迁移；Key 绝不随包走；冲突重命名或跳过并记一条）
B11. 文件自动归类（规则归类，标明是规则分的；分错了可改）
B12. 到点提醒休息（熬夜、饭点轻声提醒，走现有例程机制，设置里能关，默认开）
B13. 多设备只响一边（选一个在线设备响，别的设备静默记一条）
B14. 晚上今日小结（每天晚上发一条，走现有例程机制；数字只从真实台账出）
C15. 删文件审批人（提交人不是 Owner 时须 Owner 批；Owner 删自己文件可自批）
     —— 落在 ``src/gateway/files.py``＋``decision_approval.py`` 的 approvers 参数
D16. 推送真实发送点接线（总览/小队真实状态＋任务生命周期/审批/提醒/待办/
     Bot 干活状态事件；没接好的事件不发）

持久化：除例程（routines sqlite）、记忆（主线 sqlite）、会话
（conversation store）、审批（workflow store）各自原有存储外，本批
新增的小状态（多人记录、承接记录、分派记录、等人记录、操作日志、
核查记录、置信度阈值、搬家记录、归类覆盖、设备在线、Bot 状态）
统一存在 ``a2b_state.json``。
"""

from __future__ import annotations

import logging
import math
import os
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from fastapi import Depends
from pydantic import BaseModel, Field

from .account_context import require_account_principal, require_write_account_principal
from src.common.iso_time import iso_epoch_or_none
from src.common.query_text import contains_folded, fold_query
from src.common.ratio_value import ratio_or_default, unit_ratio
from src._time import utc_now_iso_aware as _now_iso

logger = logging.getLogger(__name__)


def _visible_space_ids_for(owner: str, context: Any = None):
    """任务腿 Space 可见清单（backend-five20，space_guard 单权威）。

    搜索/迁移导出/总览计数只按 owners 查台账时，被移出成员 owner
    本人仍见 space-bound 任务标题/描述/计数；传 viewer_visible_
    space_ids 后只剩本人 membership 的 Space + legacy 行。无
    context 的内部调用按 owner 本人判定（root 不限域）。"""
    from .space_guard import (viewer_visible_space_ids,
                              viewer_visible_space_ids_for_principal)

    if context is not None:
        return viewer_visible_space_ids(context)
    return viewer_visible_space_ids_for_principal(str(owner))


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

#: 操作重试上限（第 5 项）：失败最多重试 3 次（含第一次），退避 1s/2s/4s。
OP_MAX_ATTEMPTS = 3
#: 本机命令默认超时（秒）：超过就停掉这次尝试、按失败重试，不无限等。
OP_SHELL_TIMEOUT_SECONDS = 60.0
#: 电脑/浏览器操作默认超时（秒）。
OP_COMPUTER_TIMEOUT_SECONDS = 30.0
#: 搁置判定：超过这么久没进展就判搁置（可配，默认 48 小时）。
STALLED_DEFAULT_HOURS = 48.0
#: 语音/文字置信度阈值默认值（第 8 项）：低于它先问一句再干。
CLARIFY_DEFAULT_THRESHOLD = 0.6
#: 搬家导出格式（第 10 项；格式说明见 docs/a2b-migration-format.md）。
MIGRATION_FORMAT = "jarvis-migration"
MIGRATION_VERSION = 1

#: Bot 干活状态（第 16 项；桌宠订阅用）。
BOT_STATUSES = ("thinking", "working", "researching", "waiting_confirmation", "done", "error")
BOT_STATUS_LABELS = {
    "thinking": "思考中",
    "working": "在办",
    "researching": "在研究",
    "waiting_confirmation": "等确认",
    "done": "干完",
    "error": "出错",
}

#: 本批新增的推送事件（第 16 项；合同机器可读版见 GET /v1/a2b/push/events）。
A2B_PUSH_EVENTS = [
    {"name": "task.lifecycle", "when": "任务状态变化时（创建/开始/完成/卡住/接管/等人）",
     "payload": {"type": "task.lifecycle", "at": "ISO 时间",
                 "data": {"task_id": "任务 id", "event": "created|started|done|stuck|taken_over|waiting_human",
                          "status": "任务当前状态", "title": "任务标题（有才给）"}}},
    {"name": "approval.changed", "when": "审批结论变化时（通过/拒绝/过期）",
     "payload": {"type": "approval.changed", "at": "ISO 时间",
                 "data": {"approval_id": "审批 id", "operation": "操作名", "status": "approved|rejected|expired|pending"}}},
    {"name": "reminder.due", "when": "到点提醒（饭点/熬夜）发到聊天时",
     "payload": {"type": "reminder.due", "at": "ISO 时间",
                 "data": {"kind": "lunch|late_night", "text": "提醒内容"}}},
    {"name": "digest.ready", "when": "早上待办汇总 / 晚上今日小结发到聊天时",
     "payload": {"type": "digest.ready", "at": "ISO 时间",
                 "data": {"kind": "morning|evening", "text": "汇总内容"}}},
    {"name": "bot.status", "when": "Bot 干活状态变化时（思考/在办/在研究/等确认/干完/出错＋进度）",
     "payload": {"type": "bot.status", "at": "ISO 时间",
                 "data": {"bot_id": "Bot id", "status": "thinking|working|researching|waiting_confirmation|done|error",
                          "progress": "0-100 的进度，没进度就是 null", "label": "人话状态"}}},
]

#: 动真格的操作清单（第 6 项核查的范围）。
SENSITIVE_OPERATIONS = ("send_message", "delete_file", "spend_money", "modify_code", "system_change")

_STATE_ENV = "JARVIS_A2B_STATE_FILE"
_state_lock = threading.Lock()


# ---------------------------------------------------------------------------
# 状态文件
# ---------------------------------------------------------------------------

def _state_path() -> str:
    from ..common.data_paths import data_store_path

    return data_store_path("a2b_state.json", env_var=_STATE_ENV)


def _default_state() -> Dict[str, Any]:
    return {
        "participants": {},
        "stalled": [],
        "delegations": [],
        "human_waits": {},
        "op_log": [],
        "approval_checks": [],
        "clarify_threshold": CLARIFY_DEFAULT_THRESHOLD,
        "migration_log": [],
        "file_groups": {},
        "devices": {},
        "bot_status": {},
        "rest_reminders_enabled": True,
    }


def load_state() -> Dict[str, Any]:
    """读状态文件；不存在/损坏时返回默认空状态（不编数据）。"""
    from ..common.atomic_write import load_json_state

    return load_json_state(_state_path(), _default_state)


def save_state(state: Dict[str, Any]) -> None:
    from ..common.atomic_write import save_json_state

    save_json_state(
        _state_path(), state, lock=_state_lock, description="A2b 状态"
    )


def _emit(event_type: str, data: Dict[str, Any], *,
          owner: str = "") -> Optional[Dict[str, Any]]:
    """往 A2a 的推送总线发一个事件；没接好就记日志、不让调用方失败。

    owner/bot/space 受众标记随事件打标（backend-five21），
    PushHub 按订阅者可见 Space 过滤，不再全集广播。"""
    try:
        from .a2a import publish_push

        return publish_push(event_type, data=data, owner=owner)
    except Exception:  # noqa: BLE001 - 推送失败不影响业务动作
        logger.warning("a2b push %s failed", event_type, exc_info=True)
        return None


# ---------------------------------------------------------------------------
# A1. 多人对话理解记录
# ---------------------------------------------------------------------------

def _participant_key(mapping: Any, clean: str, judge: Any) -> Any:
    """Stock key spelling (human:/NFD/padded) of ``clean``, else None.

    Participant-check-b: continuation keyed only the exact clean
    name, so a stock "human:alice" row split from "alice" on the
    next turn instead of continuing the same participant.
    """
    if type(mapping) is not dict:
        return None
    if clean in mapping:
        return clean
    from itertools import islice
    for key in islice(mapping, 10000):
        if judge(key) == clean:
            return key
    return None


def record_turn(
    session_id: str,
    speaker: str,
    text: str,
    *,
    responsible: Optional[Sequence[str]] = None,
    owner: str = "",
) -> Dict[str, Any]:
    """记一轮多人对话：谁说了什么、负责哪部分。

    只记调用方传进来的真实内容：没记下来的参与者和分工就是空的，
    绝不反推、绝不编造“谁负责哪部分”。
    """
    # Human-check-b: judge every shape; containers must not
    # stringify into the record, a bare responsible string must
    # not split into characters, text is bounded.
    from src.common.human_value import (
        MAX_PARTICIPANTS, MAX_PARTICIPANT_SESSIONS,
        clean_responsible_rows, judged_id,
        judged_optional_participant_id, judged_participant_id,
        judged_responsible, judged_text)

    session = judged_id(session_id)
    who = judged_participant_id(speaker)
    if not session or not who:
        raise ValueError("会话 id 和说话人不能为空")
    body_raw = judged_text(text, 4000)
    parts = judged_responsible(responsible)
    owner_clean = judged_optional_participant_id(owner)
    if body_raw is None or parts is None or owner_clean is None:
        raise ValueError("这一轮对话的形状不对")
    body = body_raw.strip()
    state = load_state()
    sessions = state.get("participants")
    if type(sessions) is not dict:
        sessions = {}
        state["participants"] = sessions
    session_key = _participant_key(sessions, session, judged_id)
    existing = sessions.get(session_key) if session_key else None
    if type(existing) is dict:
        # 续记门（backend-five21 + participant-check）：有主会话
        # 只有 owner 本人/root 可续记，无 owner 调用不得污染；
        # 无主存量会话不许被具名调用方认领（认领即读到旧发言），
        # 只有进程内无 owner 口径可续。human: 拼写同一人。
        # 中性报错不泄漏会话存在性细节。
        # Participant-check-c: stock owner judged by the same
        # participant authority as owner_clean/viewer; a NBSP
        # shadow owner locked the real owner out, and a
        # principal:/secret stock owner was continuable by name.
        record_owner = judged_optional_participant_id(
            existing.get("owner"))
        if record_owner is None:
            # Tampered reserved/garbage owner: nobody continues
            # it by presenting that name (participant-check-b/c).
            from .space_guard import principal_is_root
            if not owner_clean or not principal_is_root(owner_clean):
                raise ValueError(
                    "这个会话还没记过多人对话，谁参与了什么还没记下来。")
        elif record_owner:
            if owner_clean != record_owner:
                from .space_guard import principal_is_root

                if not owner_clean or not principal_is_root(owner_clean):
                    raise ValueError(
                        "这个会话还没记过多人对话，谁参与了什么还没记下来。")
        elif owner_clean:
            raise ValueError(
                "这个会话还没记过多人对话，谁参与了什么还没记下来。")
    elif session_key is None and len(sessions) >= MAX_PARTICIPANT_SESSIONS:
        raise ValueError("参与者会话记录已满，暂时记不下新会话。")
    if type(existing) is not dict:
        existing = {"session_id": session, "owner": owner_clean,
                    "participants": {}, "updated_at": _now_iso()}
        sessions[session] = existing
    record = existing
    people = record.get("participants")
    if type(people) is not dict:
        people = {}
        record["participants"] = people
    person_key = _participant_key(people, who, judged_participant_id)
    person = people.get(person_key) if person_key else None
    if type(person) is not dict and person_key is None \
            and len(people) >= MAX_PARTICIPANTS:
        raise ValueError("这个会话的参与者已满，暂时记不下新参与者。")
    if type(person) is not dict:
        person = {"name": who, "said": [], "responsible": []}
        people[person_key or who] = person
    if body:
        said = person.get("said")
        if type(said) is not list:
            said = []
            person["said"] = said
        said.append({"text": body, "at": _now_iso()})
        del said[: max(0, len(said) - 50)]  # 每人只留最近 50 句，状态文件不无限长
    current = clean_responsible_rows(person.get("responsible"))
    for part in parts:
        if part not in current:
            current.append(part)
    person["responsible"] = current[:50]
    record["updated_at"] = _now_iso()
    save_state(state)
    said_now = person.get("said")
    return {"session_id": session, "speaker": who,
            "said_count": len(said_now) if type(said_now) is list else 0,
            "responsible": list(person["responsible"])}


def session_participants(session_id: str, viewer: Any = None) -> Dict[str, Any]:
    """某会话的参与者记录：每人说了几句、负责哪部分；没记过就是空列表。

    viewer 给定时（HTTP 面）只认记录 owner 本人/root，祖先非成员
    猜 session id 只得中性空形；参与者名是 space-bound 员工时
    再过 space_guard 名字门，被移出成员 owner 本人也不见其发言。
    viewer=None 为进程内调用，口径不变。"""
    from src.common.human_value import (
        clean_participant_rows, judged_id,
        judged_optional_participant_id, viewer_is_root,
        viewer_principal)
    from ..common.principal_names import normalize_principal

    session = judged_id(session_id)
    empty = {"session_id": session or "", "participants": [],
             "message": "这个会话还没记过多人对话，谁参与了什么还没记下来。"}
    if session is None:
        return empty
    sessions = load_state().get("participants")
    session_key = _participant_key(sessions, session, judged_id)
    record = sessions.get(session_key) if session_key else None
    if type(record) is not dict:
        return empty
    if viewer is not None and not viewer_is_root(viewer):
        # principal-check-f: only real True is root; human: spelling
        # of the owner is the same principal.  Participant-check-b:
        # an unowned record is NOT readable by an empty-principal
        # viewer ("" == "" used to pass); only root/internal reads it.
        record_owner = judged_optional_participant_id(
            record.get("owner"))
        if not record_owner \
                or record_owner != viewer_principal(viewer):
            return empty
    people = clean_participant_rows(record)
    if viewer is not None and not viewer_is_root(viewer):
        from .space_guard import agent_name_space_member_ok

        principal = normalize_principal(viewer_principal(viewer))
        people = [row for row in people
                  if agent_name_space_member_ok(principal, row["name"])]
    return {"session_id": session, "participants": people}


# ---------------------------------------------------------------------------
# A2. 搁置任务 / 缺失材料主动承接
# ---------------------------------------------------------------------------

#: 终态：这些状态的任务不算搁置（已经完了，不用再推）。
_TERMINAL_TASK_STATUSES = ("completed", "cancelled")


def detect_stalled_tasks(
    ledger: Any,
    *,
    stale_hours: float = STALLED_DEFAULT_HOURS,
    owner: str = "",
    now: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """从任务台账里找出被搁置的任务：长时间无进展，或失败了没人处理。

    判定只看台账里的真实字段（状态＋最后更新时间）：没更新时间就
    不判搁置（不猜），只列进 ``unknown`` 备注，不编一个“搁置”结论。
    """
    moment = float(now if now is not None else time.time())
    threshold = float(stale_hours) * 3600.0
    try:
        page = ledger.list_tasks(
            owners=[owner] if owner else None, limit=500,
            visible_space_ids=(_visible_space_ids_for(owner)
                               if owner else None))
    except Exception as exc:  # noqa: BLE001 - 台账读不到时返回空，不编搁置清单
        logger.warning("a2b stalled detection could not read ledger: %s", exc)
        return []
    items = page.get("items", []) if isinstance(page, dict) else list(page or [])
    stalled: List[Dict[str, Any]] = []
    for task in items:
        if not isinstance(task, dict):
            continue
        status = str(task.get("status") or "")
        if status in _TERMINAL_TASK_STATUSES:
            continue
        task_id = str(task.get("task_id") or "")
        title = str(task.get("title") or task_id)
        updated_raw = task.get("updated_at") or ""
        # naive 存量戳按 UTC 读（本仓口径），不按本机时区挪。
        updated_epoch = (iso_epoch_or_none(str(updated_raw))
                         if updated_raw else None)
        if status == "failed":
            stalled.append({"task_id": task_id, "title": title, "status": status,
                            "reason": "任务失败了，还没人处理",
                            "stalled_hours": None})
            continue
        if updated_epoch is None:
            continue  # 没更新时间：不判，别猜
        idle = moment - updated_epoch
        if idle >= threshold:
            stalled.append({"task_id": task_id, "title": title, "status": status,
                            "reason": f"已经 {idle / 3600:.1f} 小时没有进展",
                            "stalled_hours": round(idle / 3600, 1)})
    return stalled


def takeover_stalled(task_id: str, bot_id: str, *, owner: str = "") -> Dict[str, Any]:
    """Bot 主动把搁置任务接过来推进：记一条承接记录，并推一条“卡住了”
    的结果通知给 Hughes（只报结果，不推过程）。

    注意：这里只记“谁接了、什么时候接的”，不碰台账的负责人字段——
    台账接管（``TaskLedger.takeover``）是把任务转给人类操作员用的，
    语义不对，不能借用；真正的推进走派活/小队流程。
    """
    from .a2a import report_stuck

    record = {"task_id": str(task_id), "bot_id": str(bot_id), "owner": str(owner or ""),
              "taken_over_at": _now_iso(), "status": "taken_over"}
    state = load_state()
    state.setdefault("stalled", []).append(record)
    save_state(state)
    emit_task_event(task_id, "taken_over", status="taken_over",
                    bot_id=str(bot_id))
    try:
        report_stuck(f"搁置的任务 {task_id}", f"已经很久没进展，{bot_id} 先接过来推进了，缺材料会再来问你。", owner=str(owner or ""), bot_id=str(bot_id or ""))
    except Exception:  # noqa: BLE001 - 通知失败不影响承接记录
        logger.warning("a2b takeover notice failed", exc_info=True)
    return record


def report_missing_material(task_id: str, missing: str, *, owner: str = "", bot_id: str = "") -> Dict[str, Any]:
    """缺材料先通知 Hughes：缺什么、缺了就停下来等他补，补上了再继续，
    不要闷头瞎猜。走 A2a 的结果通知（卡住了那类，H2 起按
    blocked 通知偏好过滤）。"""
    from .a2a import report_stuck

    what = str(missing or "").strip()
    if not what:
        raise ValueError("请先写清楚缺的是什么材料")
    # H2：缺材料属 blocked 事件，按该员工通知偏好过滤发送。
    notice = report_stuck(
        f"任务 {task_id} 缺材料，停下来等你",
        f"缺的是 {what}。补上之后我再继续，不会自己猜着干。",
        owner=str(owner or ""), bot_id=str(bot_id or ""),
    )
    state = load_state()
    state.setdefault("stalled", []).append({
        "task_id": str(task_id), "missing": what, "owner": str(owner or ""),
        "bot_id": str(bot_id or ""),
        "reported_at": _now_iso(), "status": "waiting_material",
        "notice_id": notice.get("id"),
    })
    save_state(state)
    # 真实受阻事件：带 bot_id 才归属到员工（dependency.blocked），
    # 不带则适配层丢弃计数，绝不猜员工。
    emit_task_event(task_id, "waiting_material", status="waiting_material",
                    bot_id=str(bot_id or ""),
                    extra={"missing": what, "reason": what,
                           "waiting_on": "Hughes"})
    return {"task_id": str(task_id), "missing": what, "notice_id": notice.get("id"),
            "message": "已经告诉 Hughes 缺什么了，等他补上再继续，不会自己猜着干。"}


def resolve_missing_material(task_id: str, *, owner: str = "",
                             bot_id: str = "") -> Dict[str, Any]:
    """材料补齐：把该任务的 waiting_material 记录标已补齐，并发
    task.lifecycle/unblocked（dependency.resolved，同 task_id 解除
    blocked 锁定，带记录里的 bot_id 归属）。

    没有在等材料的记录就老实回 not_waiting、不发事件——解除事件
    只由真实补齐产生，不冒充。bot_id 显式传入时覆盖记录归属
    （记录当时没带 bot_id 的情况）。
    """
    state = load_state()
    resolved = []
    for record in state.get("stalled", []):
        if (str(record.get("task_id")) == str(task_id)
                and record.get("status") == "waiting_material"):
            record["status"] = "material_supplied"
            record["supplied_at"] = _now_iso()
            resolved.append(record)
    if not resolved:
        return {"task_id": str(task_id), "status": "not_waiting",
                "message": "这个任务没有在等材料，不用补。"}
    save_state(state)
    effective_bot = str(bot_id or "").strip() or str(
        resolved[-1].get("bot_id") or "")
    emit_task_event(task_id, "unblocked", status="material_supplied",
                    bot_id=effective_bot,
                    extra={"missing": str(resolved[-1].get("missing") or "")})
    return {"task_id": str(task_id), "status": "material_supplied",
            "bot_id": effective_bot,
            "missing": str(resolved[-1].get("missing") or ""),
            "message": "材料补齐了，任务可以继续。"}


# ---------------------------------------------------------------------------
# A3. 任意 Bot 协调别的 Bot
# ---------------------------------------------------------------------------

def delegate_subtask(
    *,
    from_bot: str,
    to_bot: str,
    title: str,
    reason: str = "",
    submitted_by: str,
    owner: str,
) -> Dict[str, Any]:
    """成员 Bot 协调别的 Bot：向下分派子任务，仍走审批流程。

    队长派活之外，成员 Bot 也能分派——但分派本身要先进审批中心：
    建一条 ``team.subtask`` 审批待办，等 Hughes 点了通过再真正派下去，
    不批不派。执行仍走小队派活，不在这里另起一套执行器。
    """
    from .decision_approval import TEAM_DEF_ID, create_decision_approval
    from src.common.delegate_value import (
        judged_delegate_id, judged_delegate_text, judged_title,
    )

    # delegate-check：容器/隐形/超长标题与容器 id 绝不 repr 进审批。
    title_clean = judged_title(title)
    if not title_clean:
        raise ValueError("子任务标题不能为空")
    from_bot = judged_delegate_id(from_bot)
    to_bot = judged_delegate_id(to_bot)
    submitted_by = judged_delegate_id(submitted_by)
    owner = judged_delegate_id(owner)
    reason = judged_delegate_text(reason, 500).strip()
    if not from_bot or not to_bot or not owner:
        raise ValueError("派活双方与账号归属不能为空")
    if from_bot == to_bot:
        raise ValueError("不能把子任务派给自己")
    # 接管阻断覆盖 delegate：派活方或接活方被 Hughes 接管/ops 暂停
    # 期间不建审批、不派活（423）；释放接管后恢复。
    from ..ai.takeover_gate import assert_dispatch_allowed

    assert_dispatch_allowed(from_bot, to_bot)
    # H2 delegate 协作判定：只允许协作名单内同 Space 员工（双向
    # 最新配置），撤销即失效；不合规在建审批前就拒绝，不派不批。
    from .config_consumption import assert_delegate_allowed

    assert_delegate_allowed(owner, from_bot, to_bot)
    created = create_decision_approval(
        title=f"Bot 分派子任务：{title_clean}",
        operation="team.subtask",
        reason=(
            f"{from_bot} 想把子任务「{title_clean}」派给 {to_bot}。"
            + (f"原因：{reason}" if reason else "（没写原因）")
            + "通过后才真正派下去。"
        ),
        submitted_by=submitted_by or from_bot,
        owner_account_id=owner,
        def_id=TEAM_DEF_ID,
        extra_inputs={"from_bot": from_bot, "to_bot": to_bot,
                      "subtask_title": title_clean},
    )
    record = {"delegation_id": str(uuid.uuid4()), "from_bot": from_bot,
              "to_bot": to_bot, "title": title_clean,
              "approval_id": created["approval_id"], "run_id": created["run_id"],
              "status": "pending_approval", "created_at": _now_iso()}
    state = load_state()
    state.setdefault("delegations", []).append(record)
    save_state(state)
    # 派活者真实进入等待审批（还没真正派下去，不发协作活动）。
    emit_approval_event(created["approval_id"], "team.subtask", "pending",
                        bot_id=from_bot, run_id=created["run_id"])
    # H2：待审批通知按派活员工的 approval 偏好过滤发送。
    try:
        from .config_consumption import notify_bot_event

        notify_bot_event(
            owner, from_bot, "approval",
            f"要你拍板：Bot 分派子任务「{title_clean}」",
            f"{from_bot} 想把子任务派给 {to_bot}，通过后才真正派下去。")
    except Exception:  # noqa: BLE001 - 通知失败不影响分派记录
        logger.warning("a2b delegate notice failed", exc_info=True)
    return record


def delegation_status(approval_id: str, viewer=None) -> Dict[str, Any]:
    """查一条 Bot 分派的审批结论；不存在返回老实的 not_found。

    viewer 给定时（HTTP 面）按审批 owner 子树 + Space/员工成员门
    过滤（backend-five22，space_guard 单权威）：祖先非成员/他人
    猜 approval_id 只得中性 not_found；内部无 viewer 调用不变。"""
    from .decision_approval import decision_status
    from src.common.human_value import (
        judged_id, viewer_is_root, viewer_principal, viewer_subtree)
    from ..common.principal_names import normalize_principal

    # Human-check-c: garbage/secret-shaped ids never echo back.
    approval_clean = judged_id(approval_id)
    if approval_clean is None:
        return {"approval_id": "", "status": "not_found",
                "message": "没有这条分派审批。"}
    approval = decision_status(approval_clean)
    if approval is not None and viewer is not None \
            and not viewer_is_root(viewer):
        from .space_guard import (agent_space_member_ok,
                                  entity_space_member_ok)

        principal = normalize_principal(viewer_principal(viewer))
        subtree = viewer_subtree(viewer)
        owner = normalize_principal(
            dict.get(approval, "owner_account_id")
            if type(approval) is dict else None)
        delegations = load_state().get("delegations")
        from itertools import islice
        record = next(
            (r for r in islice(delegations, 10000)
             if type(r) is dict
             and judged_id(dict.get(r, "approval_id")) == approval_clean),
            {}) if type(delegations) is list else {}
        if owner not in subtree \
                or not entity_space_member_ok(
                    principal, dict.get(approval, "space_id")
                    if type(approval) is dict else None) \
                or not agent_space_member_ok(
                    principal, dict.get(record, "from_bot") or "") \
                or not agent_space_member_ok(
                    principal, dict.get(record, "to_bot") or ""):
            approval = None
    if type(approval) is not dict:
        return {"approval_id": approval_clean, "status": "not_found",
                "message": "没有这条分派审批。"}
    status = judged_id(dict.get(approval, "status")) or ""
    return {"approval_id": approval_clean,
            "status": status,
            "operation": judged_id(dict.get(approval, "operation")) or "",
            "message": {"pending": "还在等 Hughes 点确认，通过了才真正派下去。",
                        "approved": "已经通过，可以派下去了。",
                        "rejected": "被拒绝了，这次不派。",
                        "expired": "过期了，没批就作废了，这次不派。"}.get(
                            status, "状态未知。")}


# ---------------------------------------------------------------------------
# A4. 人类判断拉人进流程
# ---------------------------------------------------------------------------

def request_human_decision(
    *,
    task_id: str,
    question: str,
    context_text: str = "",
    submitted_by: str,
    owner: str,
    person: str = "",
    bot_id: str = "",
) -> Dict[str, Any]:
    """Bot 判断不了、要人拍板时：停下来，带着上下文问，等答复再继续。

    建一条 ``team.decision`` 审批待办（走已有审批机制），任务在等待
    记录里标“等你确认”；不要自己猜着干，也不要无限等——审批本身有
    7 天过期，过期自动失效（见 decision_approval）。
    """
    from .decision_approval import TEAM_DEF_ID, create_decision_approval
    from src.common.human_value import (
        MAX_HUMAN_WAITS, judged_context, judged_id, judged_optional_id,
        judged_optional_participant_id, judged_question)

    # Human-check 20261227: judge every shape before any approval
    # is created; containers must not stringify into it/state.
    task_clean = judged_id(task_id)
    question_clean = judged_question(question)
    context_clean = judged_context(context_text)
    submitted_clean = judged_id(submitted_by)
    owner_clean = judged_optional_participant_id(owner)
    person_clean = judged_optional_participant_id(person)
    bot_clean = judged_optional_id(bot_id)
    if (task_clean is None or question_clean is None
            or context_clean is None or submitted_clean is None
            or owner_clean is None or person_clean is None
            or bot_clean is None):
        raise ValueError("要人拍板的请求形状不对")
    who = person_clean or owner_clean
    if not who:
        raise ValueError("要问谁不能为空")
    existing_waits = load_state().get("human_waits")
    if type(existing_waits) is dict and task_clean not in existing_waits \
            and len(existing_waits) >= MAX_HUMAN_WAITS:
        raise ValueError("等你拍板的任务已满，暂时记不下新的。")
    created = create_decision_approval(
        title=f"要人拍板：{question_clean[:80]}",
        operation="team.decision",
        reason=(
            f"任务 {task_clean} 做到一半，Bot 判断不了，停下来问你：{question_clean}"
            + (f"\n上下文：{context_clean}" if context_clean.strip() else "")
            + "\n等你答复了再继续，不会自己猜着干。"
        ),
        submitted_by=submitted_clean,
        owner_account_id=owner_clean,
        def_id=TEAM_DEF_ID,
        extra_inputs={"task_id": task_clean, "question": question_clean,
                      "context": context_clean, "person": who,
                      # 员工归属写进 run inputs：审批决定时 workflow
                      # 据此发解除事件（无 bot_id 则不写、不猜）。
                      **({"bot_id": bot_clean} if bot_clean else {})},
    )
    approval_id = judged_optional_id(
        dict.get(created, "approval_id") if type(created) is dict else None)
    run_id = judged_optional_id(
        dict.get(created, "run_id") if type(created) is dict else None)
    if not approval_id or not run_id:
        # A wait with no judged approval/run id would read
        # "等你确认" forever with nothing to decide (fake wait).
        raise ValueError("要人拍板的审批没建起来")
    record = {"task_id": task_clean, "question": question_clean,
              "context": context_clean, "person": who,
              "approval_id": approval_id or "", "run_id": run_id or "",
              "status": "等你确认", "created_at": _now_iso()}
    state = load_state()
    waits = state.get("human_waits")
    if type(waits) is not dict:
        waits = {}
        state["human_waits"] = waits
    if task_clean not in waits and len(waits) >= MAX_HUMAN_WAITS:
        raise ValueError("等你拍板的任务已满，暂时记不下新的。")
    waits[task_clean] = record
    save_state(state)
    emit_task_event(task_clean, "waiting_human", status="等你确认",
                    bot_id=bot_clean, run_id=record["run_id"],
                    extra={"prompt": question_clean,
                           "question": question_clean})
    return record


def human_wait_status(task_id: str, viewer: Any = None) -> Dict[str, Any]:
    """查某任务等人的状态：审批结论同步回来——批了就是“已批复，可继续”，
    拒绝/过期都老实说；没问过人就是“没在等”。

    viewer 给定时（HTTP 面）只认等待人本人/root，任务绑 Space
    时再过 space_guard 实体门——祖先非成员/被移出成员猜 task
    id 只得中性 not_waiting，问题/上下文不泄漏。viewer=None
    为进程内调用，口径不变。"""
    from src.common.human_value import (
        clean_wait_record, judged_id, viewer_is_root, viewer_principal)

    task_clean = judged_id(task_id)
    empty = {"task_id": task_clean or "", "status": "not_waiting",
             "message": "这个任务没在等人拍板。"}
    if task_clean is None:
        return empty
    waits = load_state().get("human_waits", {})
    record = clean_wait_record(
        waits.get(task_clean) if type(waits) is dict else None,
        task_clean)
    if record is None:
        return empty
    if viewer is not None and not viewer_is_root(viewer):
        from ..common.principal_names import normalize_principal

        person = normalize_principal(record["person"])
        principal = normalize_principal(viewer_principal(viewer))
        if not person or person != principal:
            return empty
        try:
            from .space_guard import entity_space_member_ok
            from .task_ledger import TaskLedger

            task = TaskLedger().get_task(task_clean) or {}
            if not entity_space_member_ok(principal,
                                          task.get("space_id")):
                return empty
        except Exception:  # noqa: BLE001 - fail-closed
            return empty
    from .decision_approval import decision_status

    approval = decision_status(record.get("approval_id") or "")
    if type(approval) is not dict:
        return {**record, "status": "等你确认",
                "message": "还在等你拍板（审批记录找不到了，先按“在等”算，别自己猜着干）。"}
    raw_status = dict.get(approval, "status")
    status = raw_status if type(raw_status) is str and raw_status in (
        "pending", "approved", "rejected", "expired") else ""
    label = {"pending": "等你确认", "approved": "已批复，可继续",
             "rejected": "被拒绝了", "expired": "过期了，没批就作废了"}.get(
                 status, "等你确认")
    return {**record, "status": label, "approval_status": status,
            "message": {"pending": "还在等你拍板，任务停着，不会自己猜着干。",
                        "approved": "你已经批了，可以继续往下干。",
                        "rejected": "你拒绝了，按拒绝的意思办，别再往下干。",
                        "expired": "等太久过期了，别再按原来的意思干，要干重新问一次。"}.get(status, "")}


def list_human_waits(owner: str = "") -> List[Dict[str, Any]]:
    """所有在等人的任务（只列本账号的；没在等的就是空列表）。"""
    from src.common.human_value import judged_id, judged_optional_participant_id

    owner_clean = judged_optional_participant_id(owner)
    if owner_clean is None:
        return []
    waits = load_state().get("human_waits", {})
    if type(waits) is not dict:
        return []
    viewer = None
    if owner_clean:
        from types import SimpleNamespace

        from .space_guard import principal_is_root

        viewer = SimpleNamespace(
            principal=owner_clean,
            is_root=principal_is_root(owner_clean) is True)
    from ..common.principal_names import normalize_principal

    from itertools import islice
    keys = sorted(k for k in islice(waits, 10000)
                  if judged_id(k) == k)[:1000]
    items = [human_wait_status(task_id, viewer=viewer)
             for task_id in keys]
    if owner_clean:
        owner_norm = normalize_principal(owner_clean)
        items = [w for w in items
                 if w.get("status") != "not_waiting"
                 and normalize_principal(w.get("person")) == owner_norm]
    return items


# ---------------------------------------------------------------------------
# A5. 网页/电脑操作更快更可靠
# ---------------------------------------------------------------------------

def _log_operation(kind: str, label: str, attempt: int, ok: bool, detail: str) -> None:
    """每步操作留一条记录（最近 200 条）：什么时候、哪一步、成没成、为什么。"""
    try:
        # Human-check-c: judge the write face too; containers and
        # secret shapes must not stringify into the state file, and
        # ok="false" must never land as a fake success.
        from src.common.human_value import judged_id, judged_text
        kind_clean = judged_id(kind)
        if kind_clean is None:
            return
        label_clean = judged_text(label, 200)
        detail_clean = judged_text(detail, 500)
        state = load_state()
        log = state.get("op_log")
        if type(log) is not list:
            log = []
            state["op_log"] = log
        log.append({"at": _now_iso(), "kind": kind_clean,
                    "label": label_clean or "",
                    "attempt": attempt if type(attempt) is int
                    and 0 <= attempt <= 1000 else 0,
                    "ok": ok if type(ok) is bool else False,
                    "detail": detail_clean or ""})
        if len(log) > 200:
            del log[: len(log) - 200]
        save_state(state)
    except Exception:  # noqa: BLE001 - 日志写失败不影响操作本身
        logger.warning("a2b op log failed", exc_info=True)


#: I/J v56: process-wide admission for reliable-operation workers.
#: Every attempt used to spawn a fresh one-worker pool and a timeout
#: only abandoned the wait, so repeated timeouts against a hung
#: shell/computer operation accumulated hung threads without limit
#: (probe: 6 timed-out calls = 6 hung workers still running).  A slot
#: is taken before the attempt starts and released only when the
#: worker future truly ends, so a timed-out attempt keeps occupying
#: its slot until the operation actually returns; full admission
#: fails fast retryable instead of spawning another thread.
_reliable_op_inflight_count = 0
_RELIABLE_OP_INFLIGHT_LOCK = threading.Lock()
_RELIABLE_OP_MAX_IN_FLIGHT_DEFAULT = 32


def _reliable_op_max_in_flight() -> int:
    raw = os.environ.get("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return _RELIABLE_OP_MAX_IN_FLIGHT_DEFAULT
    return max(1, min(1024, value))


def _acquire_reliable_op_slot() -> bool:
    global _reliable_op_inflight_count
    cap = _reliable_op_max_in_flight()
    with _RELIABLE_OP_INFLIGHT_LOCK:
        if _reliable_op_inflight_count >= cap:
            return False
        _reliable_op_inflight_count += 1
        return True


def _release_reliable_op_slot(_future: Any = None) -> None:
    global _reliable_op_inflight_count
    with _RELIABLE_OP_INFLIGHT_LOCK:
        _reliable_op_inflight_count = max(
            0, _reliable_op_inflight_count - 1)


def run_reliable_operation(
    kind: str,
    label: str,
    fn: Callable[[], Any],
    *,
    max_attempts: int = OP_MAX_ATTEMPTS,
    timeout_seconds: float = OP_SHELL_TIMEOUT_SECONDS,
    backoff_base_seconds: float = 1.0,
    retry_on_timeout: bool = False,
    sleep: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """带重试/超时/人话失败提示的操作执行器。

    落点：本机命令（``automation._run_shell_command`` 的 LocalEnvironment 执行）
    与电脑操作（``automation_action`` 的 backend.execute，含打开浏览器）。
    只在“没跑成”时重试：抛异常（工作线程已真结束）才重试；命令本身
    跑完了、返回了非零退出码，那是“跑完了但没成”，不重试（重试会把
    副作用跑两遍）。
    超时默认不重试（I/J v51）：超时只是放弃等待，工作线程还在跑，
    结局未知——重试等于同一操作并发跑两遍（探针实测 peak=3）。
    shell 与电脑操作都走这个口子。只有调用方能证明操作幂等、且
    并发重跑无副作用时，才可显式 ``retry_on_timeout=True``。
    安全检查一律在调用方（闸门/审批/allowlist）先过，
    本函数不绕过任何检查。
    """
    from .a2a import humanize_error

    # Bounded/finite (retry sweep 2026-12-26): unbounded attempts or
    # inf/NaN backoff turned a failing operation into a retry storm
    # or a sleep that never returns / raises and masks the failure.
    try:
        attempts = int(max_attempts)
    except (TypeError, ValueError, OverflowError):
        attempts = OP_MAX_ATTEMPTS
    attempts = max(1, min(5, attempts))
    try:
        backoff_base = float(backoff_base_seconds)
    except (TypeError, ValueError):
        backoff_base = 1.0
    if not math.isfinite(backoff_base):
        backoff_base = 1.0
    backoff_base = min(max(backoff_base, 0.0), 60.0)
    from ..common.timeout_value import retry_allowed, timeout_seconds_or_default

    timeout = timeout_seconds_or_default(
        timeout_seconds, OP_SHELL_TIMEOUT_SECONDS, high=3600.0)
    retry_on_timeout = retry_allowed(retry_on_timeout)
    last_error = ""
    attempts_made = 0
    timed_out = False
    for attempt in range(1, attempts + 1):
        if not _acquire_reliable_op_slot():
            # Full admission (incl. timed-out workers still running):
            # fail fast without touching fn -- spawning another
            # thread is exactly the accumulation being capped.
            busy_error = "操作并发已满（在途操作含已超时未返回的）"
            _log_operation(kind, label, attempt, False, busy_error)
            return {"ok": False, "attempts": attempts_made,
                    "error": busy_error, "timed_out": timed_out,
                    "busy": True, "retryable": True,
                    "code": "reliable_op_busy",
                    "message": "现在同时跑的操作太多了，请稍后重试。",
                    "hint": "先检查目标状态，确认没做成再重试。"
                    if timed_out else "稍等片刻再重试一次。"}
        attempts_made = attempt
        try:
            pool = ThreadPoolExecutor(max_workers=1)
        except BaseException:
            _release_reliable_op_slot()
            raise
        try:
            try:
                future = pool.submit(fn)
            except BaseException:
                _release_reliable_op_slot()
                raise
            # Slot frees only when the worker truly ends: a caller
            # timeout abandons the wait, not the operation.
            future.add_done_callback(_release_reliable_op_slot)
            result = future.result(timeout=timeout)
            _log_operation(kind, label, attempt, True, "成功。")
            return {"ok": True, "attempts": attempt, "result": result,
                    "message": "操作成功。"}
        except FuturesTimeoutError:
            timed_out = True
            last_error = f"操作超过 {timeout:g} 秒没回来，超时了"
            _log_operation(kind, label, attempt, False, last_error)
            if not retry_on_timeout:
                break
        except Exception as exc:  # noqa: BLE001 - 失败要记下来再决定要不要重试
            timed_out = False
            # Exception text may carry secret shapes; only judged
            # bounded text rides into the log/result/message.
            from src.common.human_value import judged_text
            raw_error = str(exc) or type(exc).__name__
            last_error = judged_text(raw_error[:500], 500) \
                or f"{type(exc).__name__}（详情已隐藏）"
            _log_operation(kind, label, attempt, False, last_error)
        finally:
            # wait=False: a timed-out attempt must return at the
            # deadline; the context-manager shutdown waited for the
            # hung callable, so the timeout never took effect.
            pool.shutdown(wait=False, cancel_futures=True)
        if attempt < attempts:
            sleep(min(60.0, backoff_base * (2 ** (attempt - 1))))
    human = humanize_error(last_error)
    if timed_out:
        # 结局未知：原操作可能还在跑甚至已经做成，提示先查状态，
        # 绝不引导盲目重试（会把副作用跑第二遍）。
        hint = "原操作可能还在跑、甚至已经做成；先检查目标状态，确认没做成再重试。"
    else:
        hint = f"试了 {attempts_made} 次都没成；先检查网络和目标在不在，再重试一次。"
    return {"ok": False, "attempts": attempts_made, "error": last_error,
            "timed_out": timed_out,
            "message": human.get("message") or f"操作失败：{last_error}。",
            "hint": hint}


def list_operation_log(kind: str = "", limit: int = 50,
                       viewer: Any = None) -> List[Dict[str, Any]]:
    """操作记录（最近的在前）；没操作过就是空列表。

    记录无 owner 字段（系统操作流水，标签/详情可能带任务内容）：
    viewer 给定时（HTTP 面）只给 root，成员得空列表，不再全集
    返回（backend-five21）；viewer=None 为进程内调用。"""
    from src.common.human_value import clean_op_log, viewer_is_root
    if viewer is not None and not viewer_is_root(viewer):
        return []
    return clean_op_log(load_state().get("op_log"), kind, limit)


# ---------------------------------------------------------------------------
# A6. 动真格前核查审批记录
# ---------------------------------------------------------------------------

def verify_approval_before_action(
    approval_id: str,
    operation: str,
    *,
    actor: str = "",
) -> Dict[str, Any]:
    """动真格的动作之前，先查审批记录：这件事在什么时候、被谁批过。

    没批过、批过期、被撤回（拒绝）、所属的 run 已取消，都算没批，就不动。
    查了什么、结论是什么，都记进核查记录（``approval_checks``）并写日志，
    供审计链回查。只在已有审批机制（workflow store 的审批表）上读，
    不重写认证/权限/审计核心。
    """
    from src.workflow.store import get_workflow_store
    from src.common.human_value import (
        judged_id, judged_optional_participant_id, judged_responsible)

    # Human-check-c: containers/secret shapes never stringify
    # into the check record, state file, or log line.
    approval_clean = judged_id(approval_id) or ""
    operation_clean = judged_id(operation) or ""
    actor_clean = judged_optional_participant_id(actor) or ""
    store = get_workflow_store()
    checked = [f"审批表 workflow_approvals：查 approval_id={approval_clean}",
               f"期望操作：{operation_clean}"]
    verdict = "not_approved"
    conclusion = ""
    approval = store.get_approval(approval_clean) if approval_clean else None
    if type(approval) is not dict:
        conclusion = "没有这条审批记录：没批过，不能动。"
    elif judged_id(dict.get(approval, "operation")) != operation_clean \
            or not operation_clean:
        actual = judged_id(dict.get(approval, "operation")) or ""
        checked.append(f"实际操作：{actual}（与期望的不符）")
        conclusion = "这条审批是别的操作，不是这件事：不能动。"
    else:
        status = judged_id(dict.get(approval, "status")) or ""
        checked.append(f"审批状态：{status}")
        submitted = judged_optional_participant_id(
            dict.get(approval, "submitted_by")) or ""
        approvers = judged_responsible(dict.get(approval, "approvers")) or []
        checked.append(f"提交人：{submitted}；"
                       f"审批人：{', '.join(approvers) or '未指定'}")
        # Malformed timestamps fail closed (approval sweep2): a
        # slip whose created/expires cannot be parsed is not proof
        # of a valid approval window.

        def _ts(value: Any) -> Optional[float]:
            # Finite number only: inf/bool/string timestamps are
            # malformed, never a never-expiring approval (and inf
            # must not crash the checked-list rendering below).
            from src.common.expiry_value import epoch_or_none

            return epoch_or_none(value)

        created = _ts(dict.get(approval, "created_at"))
        if dict.get(approval, "created_at") is not None and created is None:
            conclusion = "审批创建时间无法解析：算没批，不能动。"
            expires = None
        else:
            if created:
                checked.append("创建时间："
                               + datetime.fromtimestamp(created, tz=timezone.utc).isoformat())
            expires = _ts(dict.get(approval, "expires_at"))
            if dict.get(approval, "expires_at") is not None and expires is None:
                conclusion = "审批过期时间无法解析：算没批，不能动。"
            elif expires:
                checked.append("过期时间："
                               + datetime.fromtimestamp(expires, tz=timezone.utc).isoformat())
        if conclusion:
            pass  # malformed timestamp already decided fail-closed
        elif status != "approved":
            conclusion = {"pending": "还在等批复：没批，不能动。",
                          "rejected": "已经被拒绝了：算没批，不能动。",
                          "expired": "已经过期失效了：算没批，不能动。"}.get(
                              status, f"审批状态是 {status}：不是“通过”，不能动。")
        elif expires is not None and time.time() > expires:
            conclusion = "审批虽然显示通过，但已经过了有效期：算没批，不能动。"
        else:
            run_id = judged_id(dict.get(approval, "run_id")) or ""
            run = store.get_run(run_id) if run_id else None
            if type(run) is dict \
                    and judged_id(dict.get(run, "status")) == "cancelled":
                checked.append("所属工作流 run 已取消")
                conclusion = "审批所属的流程已经被取消了：算没批，不能动。"
            else:
                verdict = "approved"
                conclusion = "核查通过：这件事批过、在有效期内、流程没取消，可以动。"
    record = {"at": _now_iso(), "approval_id": approval_clean,
              "operation": operation_clean, "actor": actor_clean,
              "verdict": verdict, "checked": checked, "conclusion": conclusion}
    state = load_state()
    checks = state.get("approval_checks")
    if type(checks) is not list:
        checks = []
        state["approval_checks"] = checks
    checks.append(record)
    if len(checks) > 200:
        del checks[: len(checks) - 200]
    save_state(state)
    logger.info("a2b approval check %s %s: %s",
                approval_clean, operation_clean, verdict)
    return record


# ---------------------------------------------------------------------------
# A7. 只报结果规矩落到通知逻辑
# ---------------------------------------------------------------------------

def audit_result_only_notices(viewer: Any = None) -> Dict[str, Any]:
    """查通知收件箱：是不是只推三类结果（做完了/卡住了/要他拍板）。

    ``a2a.push_notice`` 本身只接受这三类、别的直接拒绝，所以正常应
    该是 0 条违规；这里是兜底审计——真有过程事件混进来就列出来、
    由调用方收掉，而不是假装没看见。
    """
    from .a2a import NOTICE_KINDS, load_state as _a2a_load

    state = _a2a_load()
    items = state.get("notifications") if type(state) is dict else None
    from src.common.human_value import (
        clean_notice_audit, viewer_is_root, viewer_principal)
    from ..common.principal_names import normalize_principal
    if viewer is not None and not viewer_is_root(viewer):
        # 审计面同样按 owner 过滤（backend-five21）：成员只审自己
        # 的通知，他人违规标题/计数不泄漏；root/进程内全集。
        principal = normalize_principal(viewer_principal(viewer))
        from itertools import islice
        items = [n for n in islice(items, 10000) if type(n) is dict
                 and normalize_principal(dict.get(n, "owner")) == principal
                 and principal] if type(items) is list else []
    total, by_kind, violations = clean_notice_audit(items, NOTICE_KINDS)
    return {"total": total, "by_kind": by_kind,
            "violations": violations,
            "message": ("通知收件箱干净：只推三类结果，没有过程流水。"
                        if not violations else
                        f"发现 {len(violations)} 条过程事件混进了通知，需要收掉。")}


# ---------------------------------------------------------------------------
# B8. 听不清 / 拿不准先问一句再干
# ---------------------------------------------------------------------------

def get_clarify_threshold() -> float:
    """当前置信度阈值（默认 0.6，可配；存量坏值回默认）。"""
    return ratio_or_default(
        load_state().get("clarify_threshold"), CLARIFY_DEFAULT_THRESHOLD)


def set_clarify_threshold(value: float) -> Dict[str, Any]:
    """改置信度阈值：只能在 0 到 1 之间。"""
    threshold = unit_ratio(value)
    if threshold is None:
        raise ValueError("置信度阈值只能在 0 到 1 之间")
    state = load_state()
    state["clarify_threshold"] = threshold
    save_state(state)
    return {"threshold": threshold,
            "message": f"已设好：置信度低于 {threshold} 就先问一句再干。"}


def should_clarify(
    text: str,
    *,
    confidence: Optional[float] = None,
    threshold: Optional[float] = None,
) -> Dict[str, Any]:
    """听不清/拿不准时先问一句再执行，不要猜错了就干。

    注意：当前语音转写（``src/voice/stt.py`` 的 TranscribeResult）不
    返回置信度分数，所以语音场景下调用方（前端/B 组）要把识别的置信
    度传进来；没传分数时只按文字判断：空指令先问，别的按文字直接执行，
    绝不假装“测过置信度”。
    """
    limit = ratio_or_default(
        threshold if threshold is not None else get_clarify_threshold(),
        CLARIFY_DEFAULT_THRESHOLD)
    from src.common.human_value import judged_text
    judged = judged_text(text, 4000)
    body = judged.strip() if judged else ""
    if not body:
        return {"needs_clarify": True, "threshold": limit, "confidence": confidence,
                "question": "刚才那句我没听清，能再说一遍吗？",
                "reason": "指令是空的，没法猜你要干什么。"}
    if confidence is not None:
        score = unit_ratio(confidence)
        if score is None:
            # NaN/Inf/percent-shaped confidence is not "confident":
            # ask first instead of executing on a broken score.
            return {"needs_clarify": True, "threshold": limit,
                    "confidence": None,
                    "question": f"我没太听清，你是想让我“{body}”吗？是的话说“对”，不是就再说一遍。",
                    "reason": "置信度分数不合法（须为 0 到 1 之间），先问一句再干。"}
        if score < limit:
            return {"needs_clarify": True, "threshold": limit, "confidence": score,
                    "question": f"我没太听清，你是想让我“{body}”吗？是的话说“对”，不是就再说一遍。",
                    "reason": f"置信度 {score} 低于阈值 {limit}，先问一句再干。"}
        return {"needs_clarify": False, "threshold": limit, "confidence": score,
                "question": "", "reason": f"置信度 {score} 够了，直接执行。"}
    return {"needs_clarify": False, "threshold": limit, "confidence": None,
            "question": "",
            "reason": "这次没传置信度分数，按文字直接执行；语音识别的置信度由调用方传入后才参与判断。"}


# ---------------------------------------------------------------------------
# B9. 一句话找东西
# ---------------------------------------------------------------------------

def universal_search(
    owner: str,
    query: str,
    *,
    context: Any = None,
    limit_per_source: int = 5,
) -> Dict[str, Any]:
    """自然语言跨聊天/文件/任务召回：返回结果标明来源，没找到老实说没找到。

    来源：聊天（会话全文搜索）/ 文件（A1 的文件内容搜索）/ 任务（任务台账）/
    记忆（主线记忆关键词召回）。知识库检索走 ``/v1/knowledge`` 的 RAG
    接口，这里不重复接线，知识来源如实标“未接线”。
    """
    from .a2a import recall_memories

    q = str(query or "").strip()
    if not q:
        return {"query": q, "results": [], "by_source": {},
                "message": "请先说要找什么（比如“上次那个报价发我”）。"}
    results: List[Dict[str, Any]] = []
    notes: List[str] = []

    # 聊天：会话全文搜索（只搜本账号的）。
    try:
        from src.ai.conversation_store import get_conversation_store

        found = get_conversation_store().search(
            principal=str(owner), query=q, limit=max(1, int(limit_per_source)),
        )
        for hit in (found.get("results") or [])[: int(limit_per_source)]:
            if not isinstance(hit, dict):
                continue
            content = str(hit.get("content") or hit.get("snippet") or "")
            results.append({"source": "聊天",
                            "title": str(hit.get("session_id") or hit.get("principal_id") or "聊天记录"),
                            "snippet": content[:200],
                            "ref": str(hit.get("session_id") or "")})
    except Exception as exc:  # noqa: BLE001 - 一路查不到不拖垮别的来源
        notes.append(f"聊天记录没查成（{exc}），这一路先空着。")

    # 文件：A1 的文件内容搜索（文件名/路径/内容），需要账号视角。
    if context is not None:
        try:
            from .files import _account_space, _content_snippet, _logical_prefix, _STORAGE_ARTIFACT_RE

            physical_root, file_owner, mode = _account_space(context, None)
            prefix = _logical_prefix(file_owner, mode)
            needle = fold_query(q)
            hits = 0
            if os.path.isdir(physical_root):
                for dirpath, dirnames, filenames in os.walk(physical_root):
                    dirnames.sort()
                    for name in sorted(dirnames) + sorted(filenames):
                        if hits >= int(limit_per_source):
                            break
                        if _STORAGE_ARTIFACT_RE.search(name):
                            continue
                        abs_child = os.path.join(dirpath, name)
                        rel = os.path.relpath(abs_child, physical_root).replace(os.sep, "/")
                        logical = f"{prefix}/{rel}".strip("/") if prefix else rel
                        match = None
                        snippet = None
                        if contains_folded(name, needle):
                            match = "文件名命中"
                        elif contains_folded(logical, needle):
                            match = "路径命中"
                        elif os.path.isfile(abs_child):
                            snippet = _content_snippet(abs_child, needle)
                            if snippet is not None:
                                match = "内容命中"
                        if match is None:
                            continue
                        hits += 1
                        results.append({"source": "文件", "title": logical,
                                        "snippet": (snippet or match)[:200],
                                        "ref": logical})
                    if hits >= int(limit_per_source):
                        break
        except Exception as exc:  # noqa: BLE001
            notes.append(f"文件没查成（{exc}），这一路先空着。")
    else:
        notes.append("文件这一路需要账号视角，本次没传，跳过。")

    # 任务：任务台账按标题/描述匹配。
    try:
        from .task_ledger import TaskLedger

        page = TaskLedger().list_tasks(
            owners=[str(owner)], limit=200,
            visible_space_ids=_visible_space_ids_for(owner, context))
        items = page.get("items", []) if isinstance(page, dict) else []
        tokens = [t for t in re.split(r"\W+", q.lower()) if len(t) > 1]
        found_tasks = 0
        for task in items:
            if found_tasks >= int(limit_per_source):
                break
            if not isinstance(task, dict):
                continue
            hay = f"{task.get('title') or ''} {task.get('description') or ''}".lower()
            if q.lower() in hay or (tokens and any(t in hay for t in tokens)):
                found_tasks += 1
                results.append({"source": "任务",
                                "title": str(task.get("title") or task.get("task_id") or ""),
                                "snippet": f"状态：{task.get('status') or ''}；"
                                f"{str(task.get('description') or '')[:120]}",
                                "ref": str(task.get("task_id") or "")})
    except Exception as exc:  # noqa: BLE001
        notes.append(f"任务台账没查成（{exc}），这一路先空着。")

    # 记忆：主线记忆关键词召回。
    try:
        for entry in recall_memories(str(owner), q, limit=int(limit_per_source)):
            results.append({"source": "记忆",
                            "title": str(entry.get("text") or "")[:60],
                            "snippet": str(entry.get("text") or "")[:200],
                            "ref": str(entry.get("id") or "")})
    except Exception as exc:  # noqa: BLE001
        notes.append(f"记忆没查成（{exc}），这一路先空着。")

    notes.append("知识库检索走 /v1/knowledge 的 RAG 接口，这里不重复接线。")
    by_source: Dict[str, int] = {}
    for hit in results:
        by_source[hit["source"]] = by_source.get(hit["source"], 0) + 1
    return {"query": q, "results": results, "by_source": by_source, "notes": notes,
            "message": ("找到了，分来源列在上面。" if results else
                        "没找到：聊天、文件、任务、记忆里都没有匹配的东西。")}


# ---------------------------------------------------------------------------
# B10. 换电脑一键搬家
# ---------------------------------------------------------------------------

_KEY_LIKE_RE = re.compile(r"(api[_-]?key|secret|token|password|credential)", re.IGNORECASE)


def _scrub_keys(value: Any) -> Any:
    """搬家包里绝不能有 Key：递归删掉名字像 Key/口令/凭证的字段。"""
    if isinstance(value, dict):
        return {k: _scrub_keys(v) for k, v in value.items()
                if not _KEY_LIKE_RE.search(str(k))}
    if isinstance(value, list):
        return [_scrub_keys(v) for v in value]
    return value


def build_migration_export(owner: str, *, context: Any = None) -> Dict[str, Any]:
    """导出迁移包：聊天、Bot、任务、记忆全搬过去。

    Key 出于安全绝不随包走（导出后提醒重新填一次）；包里只有本账号
    自己的东西。任务只导出（台账没有公开的新建接口，导入时如实记
    “未导入”，见 ``import_migration``）。
    """
    from ..common.principal_names import HUMAN_ID_PREFIX, normalize_principal
    from .data_portability import collect_account_settings, collect_memories

    owner = normalize_principal(owner)

    payload: Dict[str, Any] = {
        "format": MIGRATION_FORMAT,
        "version": MIGRATION_VERSION,
        "exported_at": _now_iso(),
        "owner": str(owner),
        "chats": [],
        "bots": [],
        "tasks": [],
        "memories": [],
        "settings": {},
        "notes": [],
    }
    # 聊天：原始轮次（不是 markdown），导入时能原样写回会话库。
    try:
        from src.ai.conversation_store import get_conversation_store

        from .chat import list_sessions

        store = get_conversation_store()
        sessions = list_sessions(str(owner), known_principals=[str(owner)], allow_legacy=False)
        for session_id in sessions:
            key = None
            for candidate in (f"jarvis-{owner}-{session_id}",
                              f"jarvis-{HUMAN_ID_PREFIX}{owner}-{session_id}",
                              f"jarvis-{session_id}"):
                try:
                    if store.has_rows(candidate):
                        key = candidate
                        break
                except Exception:  # noqa: BLE001
                    continue
            if key is None:
                continue
            turns = store.load_turns(key)
            if turns:
                payload["chats"].append({"session_id": str(session_id), "turns": turns})
    except Exception as exc:  # noqa: BLE001
        payload["notes"].append(f"聊天没导出来（{exc}），这一路是空的。")
    # Bot：小队成员（含模型配置 id，不含 Key）。
    try:
        from src.team import get_squad_task_store

        payload["bots"] = [
            {"kind": str(m.get("kind") or ""), "name": str(m.get("name") or ""),
             "model_id": m.get("model_id"), "active": bool(m.get("active"))}
            for m in get_squad_task_store().list_members(str(owner))
        ]
    except Exception as exc:  # noqa: BLE001
        payload["notes"].append(f"Bot 没导出来（{exc}），这一路是空的。")
    # 任务：任务台账。
    try:
        from .task_ledger import TaskLedger

        page = TaskLedger().list_tasks(
            owners=[str(owner)], limit=500,
            visible_space_ids=_visible_space_ids_for(owner, context))
        payload["tasks"] = page.get("items", []) if isinstance(page, dict) else []
    except Exception as exc:  # noqa: BLE001
        payload["notes"].append(f"任务没导出来（{exc}），这一路是空的。")
    # 记忆：主线记忆。
    try:
        payload["memories"] = [
            {"text": str(m.get("text") or ""), "source": str(m.get("source") or "import"),
             "tags": list(m.get("tags") or [])}
            for m in collect_memories(str(owner))
        ]
    except Exception as exc:  # noqa: BLE001
        payload["notes"].append(f"记忆没导出来（{exc}），这一路是空的。")
    # 设置：只有账号标识与服务端设置，不含 Key。
    try:
        payload["settings"] = collect_account_settings(str(owner))
    except Exception as exc:  # noqa: BLE001
        payload["notes"].append(f"设置没导出来（{exc}）。")
    payload = _scrub_keys(payload)
    payload["notes"].append(
        "模型 Key 不在包里：导入后请去设置 → 模型与 Key 里重新填一次 Key。")
    return payload


def import_migration(payload: Dict[str, Any], owner: str) -> Dict[str, Any]:
    """导入迁移包：校验格式，不覆盖现有数据。

    记忆按正文去重（已有的跳过并记数）；Bot 同名冲突时重命名（加“（2）”）；
    聊天写回会话库（已导过的会话跳过）；任务台账没有公开的新建接口，
    本版只记“未导入”，不伪造导入成功。导入全程不碰 Key。
    """
    if not isinstance(payload, dict):
        raise ValueError("迁移包不是一个对象，导不进来")
    from ..common.principal_names import normalize_principal

    owner = normalize_principal(owner)
    if payload.get("format") != MIGRATION_FORMAT:
        raise ValueError(f"这不是 Jarvis 迁移包（format 应为 {MIGRATION_FORMAT}）")
    # version-check d: exact int only (1.9/True/"1" truncated
    # through int()); never echo the presented version value.
    from src.common.version_value import judged_counter_version
    if judged_counter_version(payload.get("version")) != MIGRATION_VERSION:
        raise ValueError(f"迁移包版本不对：要的是 v{MIGRATION_VERSION}")
    result: Dict[str, Any] = {"imported": {}, "skipped": {}, "notes": []}
    # 记忆：去重后写主线记忆。
    try:
        from .a2a import dedup_entries
        from .account_memory import _query_entries, record_entry_for_owner

        entries = payload.get("memories") or []
        existing = [e.get("text", "") for e in _query_entries((str(owner),), "")]
        to_add, duplicates = dedup_entries(
            [{"text": str(e.get("text") or ""), "source": str(e.get("source") or "import"),
              "tags": list(e.get("tags") or []),
              "space_id": str(e.get("space_id") or "")} for e in entries
             if isinstance(e, dict) and str(e.get("text") or "").strip()],
            existing,
        )
        for entry in to_add:
            record_entry_for_owner(str(owner), entry["text"], source=entry.get("source") or "import",
                                   tags=entry.get("tags") or [],
                                   space_id=(str(entry["space_id"]) if entry.get("space_id") else None))
        result["imported"]["memories"] = len(to_add)
        result["skipped"]["memories_duplicates"] = len(duplicates)
    except Exception as exc:  # noqa: BLE001
        result["notes"].append(f"记忆没导进来（{exc}）。")
        result["imported"]["memories"] = 0
    # Bot：小队成员，同名冲突重命名，不覆盖。
    try:
        from src.team import get_squad_task_store

        store = get_squad_task_store()
        existing_names = {(str(m.get("kind") or ""), str(m.get("name") or ""))
                          for m in store.list_members(str(owner))}
        added = 0
        renamed = 0
        for bot in (payload.get("bots") or []):
            if not isinstance(bot, dict):
                continue
            kind = str(bot.get("kind") or "").strip()
            name = str(bot.get("name") or "").strip()
            if not kind or not name:
                continue
            if (kind, name) in existing_names:
                base = name
                suffix = 2
                while (kind, f"{base}（{suffix}）") in existing_names:
                    suffix += 1
                name = f"{base}（{suffix}）"
                renamed += 1
            store.create_member(str(owner), kind, name, bot.get("model_id"))
            existing_names.add((kind, name))
            added += 1
        result["imported"]["bots"] = added
        result["skipped"]["bots_renamed"] = renamed
    except Exception as exc:  # noqa: BLE001
        result["notes"].append(f"Bot 没导进来（{exc}）。")
        result["imported"]["bots"] = 0
    # 聊天：写回会话库，已导过的会话跳过。
    try:
        from src.ai.conversation_store import get_conversation_store

        store = get_conversation_store()
        added_sessions = 0
        skipped_sessions = 0
        for chat in (payload.get("chats") or []):
            if not isinstance(chat, dict):
                continue
            session_id = str(chat.get("session_id") or "").strip()
            turns = chat.get("turns") or []
            if not session_id or not turns:
                continue
            key = f"jarvis-{owner}-migrated-{session_id}"
            try:
                if store.has_rows(key):
                    skipped_sessions += 1
                    continue
            except Exception:  # noqa: BLE001
                pass
            for idx, turn in enumerate(turns):
                if not isinstance(turn, dict):
                    continue
                store.append(key, int(turn.get("turn") or idx + 1),
                             str(turn.get("role") or "user"),
                             str(turn.get("content") or ""),
                             owner_principal=str(owner))
            added_sessions += 1
        result["imported"]["chats"] = added_sessions
        result["skipped"]["chats_already_imported"] = skipped_sessions
    except Exception as exc:  # noqa: BLE001
        result["notes"].append(f"聊天没导进来（{exc}）。")
        result["imported"]["chats"] = 0
    # 任务：本版导不进台账，如实记，不伪造。
    task_count = len(payload.get("tasks") or [])
    result["skipped"]["tasks_not_imported"] = task_count
    if task_count:
        result["notes"].append(
            f"任务 {task_count} 条没有导入：任务台账没有公开的新建接口，本版只导出不导入，"
            "下版接好接口再导；导出的任务内容都在包里，没丢。")
    result["notes"].append("模型 Key 不在包里：请去设置 → 模型与 Key 里重新填一次 Key。")
    state = load_state()
    state.setdefault("migration_log", []).append(
        {"at": _now_iso(), "owner": str(owner), **result})
    save_state(state)
    return result


# ---------------------------------------------------------------------------
# B11. 文件自动归类
# ---------------------------------------------------------------------------

#: 规则归类：先看文件名关键词，再看扩展名。方法永远是“规则”，不假装 AI 识别。
_CLASSIFY_KEYWORDS = [
    ("发票", ("发票", "invoice", "报销")),
    ("合同", ("合同", "协议", "contract", "agreement")),
]
_CLASSIFY_EXTENSIONS = {
    "图片": (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"),
    "表格": (".xls", ".xlsx", ".csv"),
    "文档": (".doc", ".docx", ".pdf", ".txt", ".md", ".ppt", ".pptx"),
    "音频": (".mp3", ".wav", ".m4a"),
    "视频": (".mp4", ".mov", ".mkv"),
    "压缩包": (".zip", ".rar", ".7z", ".tar", ".gz"),
}


#: typed-fact keys for the TS file-classify core, positional
#: against the catalogues above (extraction only, no judgement).
_CLASSIFY_KEYWORD_KEYS = ("invoice", "contract")
_CLASSIFY_EXTENSION_KEYS = (
    "image", "sheet", "document", "audio", "video", "archive")


def classify_file(name: str, path_hint: str = "") -> Dict[str, Any]:
    """按规则给文件分组：发票/合同/图片/表格/文档/音频/视频/压缩包/其他。

    只看文件名关键词、扩展名、路径片段；分组结果明确标 ``method="rule"``，
    不假装是 AI 识别出来的。分错了用户能在前端改（见 ``set_file_group``）。

    判定唯一权威是双引擎 TS 核心 ``sidecar/src/file-classify.ts``
    （IPC ``file.classify``，global_legacy 信封，第一百三十一批 A）；
    本函数只是适配层，不再保留 Python 判定副本——只采 typed facts
    （逐关键词组命中布尔、逐扩展名组命中布尔、lowered 转换错误
    outcome）进 IPC，文件名/路径原文不进 IPC。核心不可用时调用
    抛错 fail-closed，绝不回落本地判定编造分组。
    """
    from src.dual_engine import file_classify as _contract

    text = f"{name} {path_hint}".lower()
    keyword_hits = {
        key: any(kw.lower() in text for kw in keywords)
        for key, (_group, keywords) in zip(
            _CLASSIFY_KEYWORD_KEYS, _CLASSIFY_KEYWORDS, strict=True)
    }
    lowered_error: BaseException | None = None
    try:
        lowered = str(name or "").lower()
    except BaseException as err:  # noqa: BLE001 - error outcome fact
        lowered = ""
        lowered_error = err
    extension_hits = {
        key: bool(lowered_error is None
                  and any(lowered.endswith(ext) for ext in exts))
        for key, (_group, exts) in zip(
            _CLASSIFY_EXTENSION_KEYS, _CLASSIFY_EXTENSIONS.items(), strict=True)
    }
    verdict = _contract.judge("classify", _contract.GLOBAL_SPACE, {
        "keyword_hits": keyword_hits,
        "extension_hits": extension_hits,
        "lowered_error": lowered_error is not None,
    })
    if verdict.get("source") == "error":
        # lowered 转换错误只在 TS 判定链走过关键词组后重放
        # （原异常对象，类型/消息与旧判定一致）；关键词命中
        # 时旧判定根本不算 lowered，故不抛。
        assert lowered_error is not None
        raise lowered_error
    if verdict.get("source") == "judged":
        return {"group": str(verdict["group"]),
                "method": str(verdict["method"]),
                "reason": str(verdict["reason"])}
    raise RuntimeError(f"file classify core verdict drift: {verdict!r}")


def set_file_group(rel_path: str, group: str, *, owner: str = "") -> Dict[str, Any]:
    """用户改分组：人工改的优先于规则（前端改入口调这个）。"""
    path = str(rel_path or "").strip()
    if not path:
        raise ValueError("文件路径不能为空")
    clean = str(group or "").strip()
    if not clean:
        raise ValueError("分组名不能为空")
    state = load_state()
    state.setdefault("file_groups", {})[path] = {
        "group": clean, "method": "user", "owner": str(owner or ""), "at": _now_iso()}
    save_state(state)
    return {"path": path, "group": clean, "method": "user",
            "message": "已按你改的分组记下来了，规则不会再把它分回去。"}


def get_file_group(name: str, rel_path: str = "", *, owner: str = "") -> Dict[str, Any]:
    """某文件的分组：人工改过就用人改的，否则按规则分，并标明方法。"""
    override = load_state().get("file_groups", {}).get(str(rel_path or ""))
    if override:
        return {"path": str(rel_path or ""), "group": str(override.get("group") or ""),
                "method": "user"}
    result = classify_file(name, rel_path)
    return {"path": str(rel_path or ""), **result}


# ---------------------------------------------------------------------------
# B12. 到点提醒休息（走现有例程机制）
# ---------------------------------------------------------------------------

def ensure_rest_reminders(owner: str, *, created_by: Optional[str] = None) -> Dict[str, Any]:
    """确保“到点提醒休息”例程在：午饭 12:00、熬夜 23:00 各一条，默认开。

    走现有例程机制（``src/tasks/routines.py``），设置里关就是把这两条
    例程停用；关了就不提醒。
    """
    from ..tasks.routines import ensure_rest_reminder_routines

    routines = ensure_rest_reminder_routines(
        owner_account_id=owner, created_by=str(created_by or owner))
    return {"routines": [
        {"routine_id": r.get("routine_id"), "name": r.get("name"),
         "schedule": r.get("schedule"), "enabled": bool(r.get("enabled"))}
        for r in routines],
        "message": "到点提醒休息已开着（午饭 12:00、熬夜 23:00，轻声提醒）；"
                   "设置里关掉就能停。", "enabled": True}


def set_rest_reminders_enabled(owner: str, enabled: bool) -> Dict[str, Any]:
    """开关到点提醒休息（默认开）：停用/启用那两条例程。"""
    from ..tasks.routines import get_routine_store

    store = get_routine_store()
    changed = []
    for routine in store.list_routines(owners=[str(owner)], limit=500):
        if str(routine.get("action_kind") or "") == "rest_reminder":
            updated = store.update_routine(
                str(routine.get("routine_id")), enabled=1 if enabled else 0)
            changed.append({"routine_id": updated.get("routine_id"),
                            "name": updated.get("name"),
                            "enabled": bool(updated.get("enabled"))})
    state = load_state()
    state["rest_reminders_enabled"] = bool(enabled)
    save_state(state)
    return {"enabled": bool(enabled), "routines": changed,
            "message": "到点提醒休息已打开。" if enabled else "到点提醒休息已关掉，不会再提醒。"}


# ---------------------------------------------------------------------------
# B13. 多设备只响一边
# ---------------------------------------------------------------------------

def register_device(account: str, device_id: str, *, active: bool = False) -> Dict[str, Any]:
    """登记一台设备在线（电脑/手机/App 调这个报到）：记下最后一次见到
    它、是不是正在用。以后到为准的设备在线协调都读这张表。"""
    device = str(device_id or "").strip()
    if not device:
        raise ValueError("设备 id 不能为空")
    state = load_state()
    devices = state.setdefault("devices", {}).setdefault(str(account), {})
    record = devices.get(device, {})
    record.update({"device_id": device, "active": bool(active),
                   "last_seen": _now_iso()})
    if active:
        record["last_active_at"] = _now_iso()
    devices[device] = record
    save_state(state)
    return record


def route_notification(account: str, title: str, body: str = "") -> Dict[str, Any]:
    """消息只在一个设备上响：选一个在线设备响，别的设备静默记一条。

    优先当前正在用的那台（active 且最近活跃）；没有正在用的，就选
    最近见过的那台；一台都没登记过，就只记进收件箱、哪台都不响。
    两边一起响是不允许的——本函数永远只返回一台 ring 设备。
    """
    from .a2a import push_notice
    from src.common.router_value import device_record, message_text, route_id

    # router-check-d: account/title/body judged (containers never
    # repr into owner/notice), device rows judged by router_value;
    # active="false" never rings, garbage rows never crash the ring.
    account = route_id(account, "account")
    title = message_text(title, "title")
    body = message_text(body, "body")
    if not title:
        raise ValueError("title is required")
    state0 = load_state()
    devices = state0.get("devices", {}) if isinstance(state0, dict) else {}
    devices = devices.get(account, {}) if isinstance(devices, dict) else {}
    online = [d for d in (device_record(v) for v in devices.values())
              if d is not None] if isinstance(devices, dict) else []
    if not online:
        notice = push_notice("done", title, body, owner=account)
        return {"ring_device": None, "silent_devices": [],
                "notice_id": notice.get("id"),
                "message": "没有登记的设备：通知只记进收件箱，哪台都没响。"}

    def _sort_key(device: Dict[str, Any]) -> Tuple[int, str]:
        return (1 if device["active"] else 0,
                device["last_active_at"] or device["last_seen"])

    chosen = max(online, key=_sort_key)
    ring = chosen["device_id"]
    silent = sorted(d["device_id"] for d in online
                    if d["device_id"] != ring)
    notice = push_notice("done", title, body, owner=account)
    state = load_state()
    if isinstance(state, dict):
        devices_state = state.setdefault("devices", {})
        if isinstance(devices_state, dict):
            account_state = devices_state.setdefault(account, {})
            if isinstance(account_state, dict):
                row = account_state.setdefault(ring, {})
                if isinstance(row, dict):
                    row.update({"last_rang_at": _now_iso()})
                    save_state(state)
    save_state(state)
    return {"ring_device": ring, "silent_devices": silent,
            "notice_id": notice.get("id"),
            "message": f"只在 {ring} 上响了；"
            + (f"{'、'.join(silent)} 上静默记了一条，没响。" if silent else "没有别的设备在线。")}


# ---------------------------------------------------------------------------
# B14. 晚上今日小结（走现有例程机制）
# ---------------------------------------------------------------------------

def ensure_evening_digest(owner: str, *, created_by: Optional[str] = None) -> Dict[str, Any]:
    """确保“每天晚上 9 点今日小结”例程存在（走现有例程机制）。"""
    from ..tasks.routines import ensure_evening_digest_routine

    routine = ensure_evening_digest_routine(
        owner_account_id=owner, created_by=str(created_by or owner))
    return {"routine_id": routine.get("routine_id"), "name": routine.get("name"),
            "schedule": routine.get("schedule"), "timezone": routine.get("timezone"),
            "enabled": routine.get("enabled"),
            "message": "每天晚上 9 点的今日小结已开着（走例程机制）；设置里关掉就能停。"}


def evening_digest_text(owner: str) -> Dict[str, Any]:
    """现在算一条晚上小结（预览用）：数字只从真实台账出，没办的就是 0。"""
    from ..tasks.routines import build_evening_digest_text, get_routine_store

    return {"text": build_evening_digest_text(get_routine_store(), str(owner))}


# ---------------------------------------------------------------------------
# D16. 推送真实发送点
# ---------------------------------------------------------------------------

def collect_overview(owner: str) -> Dict[str, Any]:
    """总览真实状态：任务台账聚合＋小队成员＋未处理通知数。

    台账读不到时 ``tasks`` 为 null（不编）；成员没有就是 []。
    """
    tasks: Optional[Dict[str, Any]] = None
    try:
        from .task_ledger import TaskLedger

        page = TaskLedger().list_tasks(
            owners=[str(owner)], limit=500,
            visible_space_ids=_visible_space_ids_for(owner))
        items = page.get("items", []) if isinstance(page, dict) else []
        by_status: Dict[str, int] = {}
        done_today = 0
        stuck = 0
        from ..tasks.routines import _digest_date, _digest_today

        today = _digest_today()
        for task in items:
            if not isinstance(task, dict):
                continue
            status = str(task.get("status") or "")
            by_status[status] = by_status.get(status, 0) + 1
            completed = task.get("completed_at") or ""
            if completed:
                epoch = iso_epoch_or_none(str(completed))
                if epoch is not None and _digest_date(epoch) == today:
                    done_today += 1
            if status == "failed" or task.get("human_hold"):
                stuck += 1
        tasks = {"total": len(items), "by_status": by_status,
                 "done_today": done_today, "stuck": stuck}
    except Exception as exc:  # noqa: BLE001 - 台账读不到就不编总览数字
        logger.warning("a2b overview ledger failed: %s", exc)
    bots = collect_team(owner).get("members", [])
    try:
        from .a2a import list_notices

        pending = len(list_notices(str(owner), only_unacked=True))
    except Exception:  # noqa: BLE001
        pending = 0
    return {"tasks": tasks, "bots": bots, "pending_notices": pending}


def collect_team(owner: str) -> Dict[str, Any]:
    """小队真实状态：小队成员表＋本批记的 Bot 干活状态叠加。"""
    members: List[Dict[str, Any]] = []
    try:
        from src.team import get_squad_task_store

        status_map = load_state().get("bot_status", {})
        for member in get_squad_task_store().list_members(str(owner)):
            member_id = str(member.get("member_id") or "")
            item = {"member_id": member_id, "kind": str(member.get("kind") or ""),
                    "name": str(member.get("name") or ""),
                    "model_id": member.get("model_id"),
                    "active": bool(member.get("active"))}
            live = status_map.get(member_id) or status_map.get(str(member.get("name") or ""))
            if live:
                item["bot_status"] = live.get("status")
                item["bot_status_label"] = live.get("label")
                item["progress"] = live.get("progress")
            members.append(item)
    except Exception as exc:  # noqa: BLE001 - 成员表读不到就返回空列表
        logger.warning("a2b team members failed: %s", exc)
    return {"members": members}


def publish_overview_snapshot(owner: str) -> Dict[str, Any]:
    """把真实总览状态推上 WS（snapshot 版）；推之前先现算，不推缓存旧数。"""
    from .a2a import push_overview

    data = collect_overview(owner)
    return push_overview({**data, "source": "snapshot"}, snapshot=True,
                         owner=str(owner),
                         space_ids=_visible_space_ids_for(owner) or [])


def publish_team_snapshot(owner: str) -> Dict[str, Any]:
    """把真实小队状态推上 WS（snapshot 版）。"""
    from .a2a import push_team

    data = collect_team(owner)
    return push_team({**data, "source": "snapshot"}, snapshot=True,
                     owner=str(owner),
                     space_ids=_visible_space_ids_for(owner) or [])


def publish_push_refresh(owner: str) -> Dict[str, Any]:
    """总览＋小队各推一次真实快照（状态变化处的发送点调这个）。"""
    overview = publish_overview_snapshot(owner)
    team = publish_team_snapshot(owner)
    return {"overview": overview, "team": team,
            "message": "已把真实总览和小队状态推上去了（没变化不推，下次变化再推）。"}


def set_bot_status(bot_id: str, status: str, *, progress: Optional[int] = None,
                   owner: str = "") -> Dict[str, Any]:
    """Bot 干活状态变化：记下来并推 ``bot.status`` 事件（桌宠订阅用）。

    状态只有六种：思考/在办/在研究/等确认/干完/出错；进度 0–100，
    没进度就是 null，不编一个假进度。
    """
    clean = str(status or "").strip()
    if clean not in BOT_STATUSES:
        raise ValueError(f"Bot 状态只认这几种：{', '.join(BOT_STATUSES)}")
    pct: Optional[int] = None
    if progress is not None:
        pct = max(0, min(100, int(progress)))
    record = {"bot_id": str(bot_id), "status": clean,
              "label": BOT_STATUS_LABELS[clean], "progress": pct,
              "owner": str(owner or ""), "at": _now_iso()}
    state = load_state()
    state.setdefault("bot_status", {})[str(bot_id)] = record
    save_state(state)
    _emit("bot.status", {"bot_id": str(bot_id), "status": clean,
                         "progress": pct, "label": BOT_STATUS_LABELS[clean]},
          owner=str(owner or ""))
    return record


def emit_task_event(task_id: str, event: str, *, status: str = "", title: str = "",
                    bot_id: str = "", run_id: str = "",
                    extra: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """任务生命周期事件（创建/开始/完成/卡住/接管/等人）：状态变化处调这个。

    bot_id 是员工归属（吉祥物状态据此归属；不带则适配层丢弃计数）。
    """
    data: Dict[str, Any] = {"task_id": str(task_id), "event": str(event),
                            "status": str(status), "title": str(title)}
    if str(bot_id or "").strip():
        data["bot_id"] = str(bot_id).strip()
    if str(run_id or "").strip():
        data["run_id"] = str(run_id).strip()
    if extra:
        data.update(extra)
    return _emit("task.lifecycle", data)


def emit_approval_event(approval_id: str, operation: str, status: str,
                        *, bot_id: str = "", task_id: str = "",
                        run_id: str = "") -> Optional[Dict[str, Any]]:
    """审批结论变化事件：审批中心批了/拒了/过期了，调这个推一声。

    bot_id 是等待审批的员工归属（不带则适配层丢弃计数，不猜）。
    """
    data: Dict[str, Any] = {"approval_id": str(approval_id),
                            "operation": str(operation),
                            "status": str(status)}
    if str(bot_id or "").strip():
        data["bot_id"] = str(bot_id).strip()
    if str(task_id or "").strip():
        data["task_id"] = str(task_id).strip()
    if str(run_id or "").strip():
        data["run_id"] = str(run_id).strip()
    return _emit("approval.changed", data)


def emit_digest_event(kind: str, text: str) -> Optional[Dict[str, Any]]:
    """待办汇总/今日小结发到聊天时推一声（桌宠订阅用）。"""
    return _emit("digest.ready", {"kind": str(kind), "text": str(text)})


def emit_reminder_event(kind: str, text: str) -> Optional[Dict[str, Any]]:
    """到点提醒发到聊天时推一声（桌宠订阅用）。"""
    return _emit("reminder.due", {"kind": str(kind), "text": str(text)})


# ---------------------------------------------------------------------------
# HTTP 路由（/v1/a2b；挂载见 src/gateway/main.py）
# ---------------------------------------------------------------------------


def _principal(context=Depends(require_account_principal)):
    return context


def _write_principal(context=Depends(require_write_account_principal)):
    """R6 Fix-A (R6-2): shared/global writes -- viewer refused 403 upstream."""
    return context


class RecordTurnBody(BaseModel):
    session_id: str = ""
    speaker: str = ""
    text: str = ""
    responsible: List[str] = Field(default_factory=list)


class TakeoverBody(BaseModel):
    bot_id: str = ""


class MissingMaterialBody(BaseModel):
    missing: str = ""
    bot_id: str = ""


class DelegateBody(BaseModel):
    from_bot: str = ""
    to_bot: str = ""
    title: str = ""
    reason: str = ""


class HumanDecisionBody(BaseModel):
    task_id: str = Field(default="", max_length=256)
    question: str = Field(default="", max_length=4000)
    context: str = Field(default="", max_length=20000)
    person: str = Field(default="", max_length=256)
    bot_id: str = Field(default="", max_length=256)


class VerifyApprovalBody(BaseModel):
    approval_id: str = ""
    operation: str = ""


class ThresholdBody(BaseModel):
    threshold: float = CLARIFY_DEFAULT_THRESHOLD


class ClarifyBody(BaseModel):
    text: str = ""
    confidence: Optional[float] = None


class MigrationImportBody(BaseModel):
    payload: Dict[str, Any] = Field(default_factory=dict)


class ClassifyBody(BaseModel):
    name: str = ""
    path: str = ""


class FileGroupBody(BaseModel):
    path: str = ""
    group: str = ""


class RestEnabledBody(BaseModel):
    enabled: bool = True


class DeviceBody(BaseModel):
    device_id: str = ""
    active: bool = False


class RouteBody(BaseModel):
    title: str = ""
    body: str = ""


class BotStatusBody(BaseModel):
    bot_id: str = ""
    status: str = ""
    progress: Optional[int] = None
