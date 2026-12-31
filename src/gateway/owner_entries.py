"""F2（第三季修复线）：机主视图条目注册表 —— 唯一数据源。

背景（深走排名 #2，126 人）：同一功能双门、内部黑话条目混入机主
视图。此前条目清单散落在双主题 overlay（Boss 面板 DAILY/ALL）与壳
侧栏/设置目录（dist）三处，没有后端单一数据源，V1.5 收口过一轮后
回潮。本模块把条目集收口为后端注册表：

* 每条带 ``internal`` 标记：内部条目（主机命令白名单、生产预检、
  自改确认等）只供诊断/API，机主视图默认过滤；
* 同功能双门带 ``merged_into``：被合并的门不再单独下发，唯一门
  见 W1 判定表（留日常高频者，另一个降为聊天可达）；
* ``GET /v1/owner-entries`` 是机主视图（工作台条目接口）的下发面：
  默认只返回机主可见条目；``?include_internal=1`` 仅供诊断核对。

overlay（console/theme 双主题）保留同口径的隐藏/合并兜底规则，防
壳侧（dist）漏网；面板定版（S3-1）以本注册表为唯一数据源。

Dual-engine split (123rd A): the visibility *judgement*
(internal entries and merged double doors hidden from the
owner view, include_internal returns all, filtered counts)
lives ONLY in the TS core ``sidecar/src/owner-entries.ts``
(IPC ``owner.entries``, global_legacy envelope,
fail-closed). This module is a thin adapter: it extracts
typed facts (include_internal boolean, per-entry
internal/merged booleans) and refills entry dicts locally
by index. Entry ids, labels, targets and chat hints never
cross IPC. Core unavailable raises; no visibility verdict
is fabricated.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends

from .account_context import AccountContext, require_account_principal

router = APIRouter(prefix="/v1/owner-entries", tags=["owner-entries"])


def _e(entry_id: str, label: str, *, target: Optional[str] = None,
       kind: str = "nav", group: Optional[str] = None,
       internal: bool = False, merged_into: Optional[str] = None,
       chat_hint: Optional[str] = None,
       alias: Optional[str] = None) -> Dict[str, Any]:
    return {
        "id": entry_id,
        "label": label,
        "target": target or label,
        "kind": kind,
        "group": group,
        "internal": internal,
        "merged_into": merged_into,
        "chat_hint": chat_hint,
        # Fix-A (R4, G6): 面板显示别名（label 不改名）。digest 的面板项
        # 显示为「晨间简报」，skill 目标文本仍为「今日小结」。
        "alias": alias,
    }


# ---------------------------------------------------------------------------
# 注册表正文。label = 机主显示名；target = 壳导航锚点原文（不许改，
# panel navTo 按原文寻址）。顺序即面板「全部」面顺序。
# ---------------------------------------------------------------------------
ENTRIES: List[Dict[str, Any]] = [
    # ---- 干活 ----
    # Fix-A (R4, G7): 首页 = 工作台（默认落地页）；面板新增 首页 项。
    _e("home", "首页", group="干活"),
    _e("ops", "操作台", group="干活"),
    _e("tasks", "任务中心", group="干活"),
    _e("approvals", "待办审批", group="干活"),
    _e("reminders", "提醒", target="提醒", group="干活",
       chat_hint="记下来：明天早上提醒我开会"),
    _e("files", "我的文件", target="工作区文件", group="干活"),
    _e("office", "办公室", group="干活"),
    # ---- 本事 ----
    _e("capability", "能力中心", group="本事"),
    _e("search", "查资料", kind="skill", group="本事",
       chat_hint="帮我查一下今天的天气"),
    _e("mail", "写邮件", kind="skill", group="本事",
       chat_hint="帮我写一封邮件"),
    _e("bot", "建 Bot", kind="skill", group="本事",
       chat_hint="建一个帮我管账的 Bot"),
    # ---- 管理 ----
    _e("knowledge", "知识中心", group="管理"),
    _e("overview", "运行总览", target="企业总览", group="管理"),
    _e("digest", "今日小结", kind="skill", group="管理",
       chat_hint="今日小结", alias="晨间简报"),
    _e("settings", "系统设置", group="管理"),
    # Fix-A (R4, G5): 用量与成本——面板新增项 → #/p/settings，
    # 落点后滚到用量小节（Settings.tsx #settings-usage 锚点）。
    _e("usage", "用量与成本", target="用量与成本", group="管理",
       chat_hint="我这个月用了多少，成本是多少？"),
    _e("account_security", "我的账号与安全", group="管理"),
    _e("backup", "数据与备份", target="备份与迁移", group="管理",
       chat_hint="我想备份数据并迁移到新设备，怎么做？"),
    _e("about", "关于与隐私", group="管理"),
    _e("diagnostics", "系统状态", target="系统状态与诊断", group="管理"),
    # ---- 高级（藏深，机主可见） ----
    _e("tasks_audit", "全部任务与审计", group="高级"),
    _e("members", "成员与权限", group="高级"),
    _e("approval_grant", "审批授权", target="审批签发", group="高级"),
    # ---- 内部条目：internal，机主视图默认过滤 ----
    _e("host_allowlist", "主机命令白名单", group="高级", internal=True,
       chat_hint="贾维斯能直接跑哪些主机命令"),
    _e("preflight", "生产预检", group="高级", internal=True),
    _e("preflight_alias", "安装自检", target="生产预检", group="高级",
       internal=True, merged_into="preflight"),
    _e("selfmod", "自改确认", group="高级", internal=True),
    # ---- 被合并的双门：不再单独下发，唯一门见 merged_into ----
    _e("remind_quick", "记提醒", merged_into="reminders",
       chat_hint="记下来：明天早上提醒我开会"),
    _e("remind_phrase", "记下来：明天早上提醒我开会", kind="skill",
       merged_into="reminders"),
    _e("notifications_page", "通知中心", merged_into="bell",
       chat_hint="我有几件待办"),
    _e("bell", "铃铛（通知）", kind="chrome"),
    _e("ops_legacy", "旧版操作台", merged_into="ops"),
    _e("employees", "我的员工", merged_into="office"),
    _e("my_data", "我的数据", merged_into="backup"),
]

_BY_ID = {e["id"]: e for e in ENTRIES}


def resolve_owner_entries(
        include_internal: bool) -> dict[str, Any]:
    """Visibility plan from the TS core (123rd A).

    The judgement itself is the TS core's; Python only
    extracts typed facts and refills entries locally by
    index. Core unavailable fails closed (raises).
    """
    from src.dual_engine.owner_entries import GLOBAL_SPACE, judge

    return judge(
        "resolve",
        GLOBAL_SPACE,
        {
            "include_internal": bool(include_internal),
            "entry_facts": [
                {
                    "internal": bool(e["internal"]),
                    "merged": bool(e["merged_into"]),
                }
                for e in ENTRIES
            ],
        },
    )


def owner_visible_entries() -> List[Dict[str, Any]]:
    """机主视图口径：过滤 internal 与被合并的双门（TS 唯一权威）。"""
    plan = resolve_owner_entries(False)
    return [dict(ENTRIES[i]) for i in plan["visible_indices"]]


def all_entries() -> List[Dict[str, Any]]:
    plan = resolve_owner_entries(True)
    return [dict(ENTRIES[i]) for i in plan["visible_indices"]]


@router.get("")
def list_owner_entries(
    include_internal: bool = False,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    plan = resolve_owner_entries(include_internal)
    items = [dict(ENTRIES[i]) for i in plan["visible_indices"]]
    return {
        "entries": items,
        "count": plan["count"],
        "total_registered": plan["total_registered"],
        "internal_filtered": plan["internal_filtered"],
        "merged_filtered": plan["merged_filtered"],
    }
