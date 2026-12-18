"""H2：advanced_config 配置消费层（配置真参与运行判定）。

G2 把六组配置落了后端；本模块让四组配置真被消费：
- Memory scope：共享检索按 source 员工配置 + 部门/Space/公司归属
  过滤，越权条目不进结果（chat 注入与跨 Bot 检索共用）。
- 通知偏好：completed/blocked/approval/budget 四类开关在发送点
  过滤（a2a.push_notice 带 bot_id 时走 notification_allowed）。
- 预算主动推送：用量记账后/状态端点评估 budget_status，超阈值
  主动推事件 + 通知；软提醒不中断，同月同级同上限去重。
- delegate 协作判定：只允许协作名单内同 Space 员工（双向配置
  都放行），每次读最新配置，撤销即失效。

判定纯函数在 workbench.advanced_config；本模块只做查库与发送。
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

#: 通知事件 -> a2a 通知 kind（budget 为 H2 新增 kind，软提醒）。
EVENT_NOTICE_KIND = {
    "completed": "done",
    "blocked": "stuck",
    "approval": "needs_decision",
    "budget": "budget",
}


def _bots_of(owner: str) -> List[Dict[str, Any]]:
    from ..workbench.store import get_workbench_store

    return get_workbench_store().list_bots([str(owner)], include_archived=True)


def _bot_of(owner: str, bot_id: str) -> Optional[Dict[str, Any]]:
    from ..workbench.store import get_workbench_store

    return get_workbench_store().get_bot([str(owner)], str(bot_id))


# ---------------------------------------------------------------------------
# Memory 共享检索
# ---------------------------------------------------------------------------

def retrieve_shared_memories(
    owner: str,
    reader_bot: Dict[str, Any],
    *,
    query: str = "",
    limit: int = 5,
    include_self: bool = False,
) -> List[Dict[str, Any]]:
    """reader 能检索到的其他员工共享记忆（越权条目绝不返回）。

    按每个 source 员工的最新配置判定（bot_memory_visible）；有
    query 时按确定性词项打分排序，无 query 按最近优先。每条带
    source_bot_id/source_bot_name/scope 标注来源。
    """
    from ..workbench.advanced_config import bot_memory_visible, derive_memory_scope
    from .account_memory import _match_score, list_bot_entries

    reader_id = str((reader_bot or {}).get("id") or "")
    results: List[Dict[str, Any]] = []
    for source in _bots_of(owner):
        source_id = str(source.get("id") or "")
        if not source_id or (source_id == reader_id and not include_self):
            continue
        if not bot_memory_visible(reader_bot, source):
            continue
        mem = ((source.get("advanced_config") or {}).get("model_memory")
               or {}).get("memory") or {}
        scope = derive_memory_scope(mem)
        for entry in list_bot_entries(str(owner), source_id):
            # P0 条目 Space 校验：条目写入时 Space 与 reader 当前
            # Space 不一致（迁 Space 的旧记忆/global_legacy）不共享。
            if not _entry_space_ok(reader_bot, entry, source):
                continue
            score = _match_score(query, entry.get("text") or "") if query else 0
            if query and score < 2:
                continue
            results.append({
                **entry,
                "source_bot_id": source_id,
                "source_bot_name": str(source.get("name") or ""),
                "scope": scope,
                "score": score,
            })
    # 同分时最近优先：先按时间降序稳定排，再按分数降序。
    results.sort(key=lambda e: str(e.get("created_at") or ""), reverse=True)
    results.sort(key=lambda e: -e["score"])
    return results[: max(1, int(limit))]


def _entry_space_ok(reader_bot: Dict[str, Any], entry: Dict[str, Any],
                    source_bot: Optional[Dict[str, Any]] = None) -> bool:
    """条目 space_id 与 reader 当前 Space 相容才共享（P0）。

    两边都未绑 Space = 旧口径放行；global_legacy 条目不进 Space、
    Space 条目不给未绑 reader。唯一跨 Space 例外是既有批准的
    公司知识语义：source 配置 company_knowledge、同公司、且条目
    属 source 当前 Space（非迁 Space 前的旧条目）才放行——
    global 绝不跨公司。自己条目不走这里（私有读另路）。
    """
    reader_space = str((reader_bot or {}).get("space_id") or "").strip()
    entry_space = str((entry or {}).get("space_id") or "").strip()
    if reader_space == entry_space:
        return True
    source = source_bot or {}
    mem = ((source.get("advanced_config") or {}).get("model_memory")
           or {}).get("memory") or {}
    reader_company = str((reader_bot or {}).get("company_id") or "").strip()
    source_company = str(source.get("company_id") or "").strip()
    source_space = str(source.get("space_id") or "").strip()
    return bool(
        mem.get("company_knowledge")
        and reader_company and reader_company == source_company
        and entry_space and entry_space == source_space
    )


def memory_entry_visible_to_reader(
    owner: str, reader_bot_id: str, source_bot_id: str,
    entry_space_id: Optional[str] = None,
) -> bool:
    """单条归属判定（跨 Bot 检索过滤用）：查不到员工一律不可见，
    自己恒可见；无归属（bot_id 空）的账号级条目不归任何员工，
    reader 检索时不返回（账号本人检索走无 reader 的原路径）。

    ``entry_space_id`` 给定时再校验条目 Space 与 reader 当前
    Space 相容（P0：迁 Space 旧记忆/global_legacy 不串读）；
    省略保持旧调用口径。
    """
    if not source_bot_id:
        return False
    if str(reader_bot_id) == str(source_bot_id):
        return True
    reader = _bot_of(owner, reader_bot_id)
    source = _bot_of(owner, source_bot_id)
    if reader is None or source is None:
        return False
    if entry_space_id is not None and not _entry_space_ok(
            reader, {"space_id": entry_space_id}, source):
        return False
    from ..workbench.advanced_config import bot_memory_visible

    return bot_memory_visible(reader, source)


# ---------------------------------------------------------------------------
# 通知偏好过滤发送
# ---------------------------------------------------------------------------

def notify_bot_event(
    owner: str,
    bot_id: str,
    event: str,
    title: str,
    body: str,
) -> Dict[str, Any]:
    """按员工通知偏好发送：关掉的事件不记通知、不推送，返回
    suppressed 标记（调用方据此知道被偏好过滤，不是发送失败）。"""
    from .a2a import push_notice

    return push_notice(
        EVENT_NOTICE_KIND.get(event, "done"), title, body,
        owner=str(owner or ""), bot_id=str(bot_id or ""), event=event,
    )


# ---------------------------------------------------------------------------
# 预算主动推送（软提醒不中断 + 同月去重）
# ---------------------------------------------------------------------------

def check_budget_alert(
    owner: str,
    bot: Dict[str, Any],
    *,
    month: Optional[str] = None,
    usage: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """评估员工预算并在超阈值时主动推送（事件 + 通知）。

    - 只提醒不中断：返回 blocks_work 恒 False，聊天热路径不因
      本函数拦截（硬上限是 a2a caps 的独立机制）。
    - 去重：同员工同月同级别同上限只推一次（a2a state 记账）；
      near -> over 升级再推一次；改上限后重新评估可再推。
    - 通知偏好 budget 关掉时不发通知（事件仍推给工作台状态面，
      前端据此显示软提醒条；通知过滤只管打扰 Hughes 的那条）。
    """
    from ..workbench.advanced_config import budget_status, notification_allowed
    from .a2a import bot_usage_summary, load_state, publish_push, save_state

    bot_id = str((bot or {}).get("id") or "")
    target_month = month or datetime.now(timezone.utc).strftime("%Y-%m")
    if usage is None:
        usage = bot_usage_summary(bot_id, month=target_month)
    status = budget_status(
        (bot or {}).get("advanced_config"),
        spent_usd=usage.get("cost"),
        tokens_used=usage.get("total_tokens"),
    )
    result: Dict[str, Any] = {
        "bot_id": bot_id,
        "month": target_month,
        **status,
        "usage": usage,
        "alert_pushed": False,
        "alert_deduplicated": False,
        "notice_suppressed": False,
    }
    if status["level"] == "ok" or not bot_id:
        return result
    dedup_key = (
        f"{bot_id}:{target_month}:{status['level']}:"
        f"{status.get('soft_limit_usd')}"
    )
    state = load_state()
    alerts = state.setdefault("budget_alerts", {})
    if dedup_key in alerts:
        result["alert_deduplicated"] = True
        return result
    name = str((bot or {}).get("name") or bot_id)
    spent = status.get("spent_usd")
    soft = status.get("soft_limit_usd")
    if status["level"] == "over_soft_limit":
        title = f"预算软提醒：{name} 本月已超过软上限"
        body = (f"本月已花 ${spent}，软上限 ${soft}。只是提醒，"
                "员工继续工作不受影响；要调整去高级设置改预算。")
    else:
        title = f"预算软提醒：{name} 本月花费接近软上限"
        body = (f"本月已花 ${spent}，软上限 ${soft}。只是提醒，"
                "员工继续工作不受影响。")
    publish_push("budget.alert", data={
        "bot_id": bot_id, "month": target_month, "level": status["level"],
        "spent_usd": spent, "soft_limit_usd": soft,
        "blocks_work": False, "title": title, "body": body,
    })
    notice = notify_bot_event(owner, bot_id, "budget", title, body)
    result["notice_suppressed"] = bool(notice.get("suppressed"))
    # 通知写入改了同一份 a2a state：重读再记去重，防旧快照覆盖通知。
    state = load_state()
    alerts = state.setdefault("budget_alerts", {})
    alerts[dedup_key] = {
        "pushed_at": datetime.now(timezone.utc).isoformat(),
        "level": status["level"],
        "notice_suppressed": result["notice_suppressed"],
    }
    save_state(state)
    result["alert_pushed"] = True
    return result


def check_budget_alert_for_session(
    owner: str, session_id: str
) -> Optional[Dict[str, Any]]:
    """用量记账后的主动检查钩子：workbench-<bot> 会话才评估，
    失败只记日志绝不拖垮聊天（软提醒语义）。"""
    sid = str(session_id or "")
    if not sid.startswith("workbench-"):
        return None
    bot_id = sid[len("workbench-"):]
    try:
        bot = _bot_of(owner, bot_id)
        if bot is None:
            return None
        return check_budget_alert(owner, bot)
    except Exception:  # noqa: BLE001 - 预算提醒失败不拖垮聊天
        logger.warning("budget alert check failed: %s", bot_id, exc_info=True)
        return None


# ---------------------------------------------------------------------------
# delegate 协作判定
# ---------------------------------------------------------------------------

class DelegateNotAllowed(ValueError):
    """delegate 被协作配置拒绝（网关转 422，code 定位原因）。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def assert_delegate_allowed(owner: str, from_bot_id: str, to_bot_id: str) -> None:
    """delegate 只允许协作名单内同 Space 员工，撤销即失效。

    双向判定：派活方与接活方的最新配置都须放行对方（与群聊
    _assert_group_members 同口径）；跨 Space 恒拒绝，配置不可
    放宽。员工不存在/不属于该账号一律拒绝（不泄露存在性细节
    之外的原因分开报 code，方便前端提示）。
    """
    from ..workbench.advanced_config import collaboration_allowed

    sender = _bot_of(owner, from_bot_id)
    receiver = _bot_of(owner, to_bot_id)
    if sender is None or receiver is None:
        raise DelegateNotAllowed(
            "delegate_bot_not_found", "派活双方须是本账号下的员工。")
    # 无归属（space_id 空）不是一个 Space：双方都无归属不算
    # 同 Space，fail-closed 不可协作（正式包门2；无归属员工
    # 处置口径待裁定前不放宽）。
    _s_space = str(sender.get("space_id") or "").strip()
    same_space = bool(_s_space) and _s_space == str(
        receiver.get("space_id") or "").strip()
    if not same_space:
        raise DelegateNotAllowed(
            "delegate_cross_space",
            "协作对象须为同公司 Space 员工，禁止跨公司派活。")
    if not collaboration_allowed(
            sender.get("advanced_config"), str(to_bot_id), same_space=True):
        raise DelegateNotAllowed(
            "delegate_not_in_collaboration_list",
            "接活员工不在派活员工的协作名单内（撤销后即时失效）。")
    if not collaboration_allowed(
            receiver.get("advanced_config"), str(from_bot_id), same_space=True):
        raise DelegateNotAllowed(
            "delegate_not_in_collaboration_list",
            "派活员工不在接活员工的协作名单内（撤销后即时失效）。")
