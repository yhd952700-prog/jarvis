"""连接路线总览（A3 集成与会议组）：七个平台各走哪条路、做到哪一步、
还差 Hughes 哪一步、封号风险高低。

本模块只做**状态聚合**（读各模块的 ``*_status()``，不联网、不读凭证
本身）；每条路线的文字版在 ``docs/connections-routes.md``，两边口径
一致：官方接口 → 官方企业版 → 操作官方客户端 → 人机接力。
红线（Hughes 2026-11-14 08:07）：冒充官方客户端、扒私有协议、
批量自动操作、绕登录和限流，全都不许用；宁可慢一点、绕远一点，
也不用有封号风险的捷径。

状态聚合判定（七平台固定序与来源映射、spread 覆盖序、meet 由
google 派生、jiefuai 预设形、单平台归一查找）唯一权威是 TS 核心
``sidecar/src/connections-status-judgement.ts``（双引擎 223A，
IPC ``connections.status``，global_legacy 信封）；本模块只做
适配：按旧序分阶段探针（google 探针与两次 spread 抽取、github、
whatsapp、slack、meet 重新探 google 且 configured 探三次、本地
回填、lookup 相等探针）提取 typed facts（来源条目计数、meet
真值、相等布尔），状态值/键名/平台文本/凭证邻接内容不进 IPC、
按索引本地回填，常量标签/能力/说明是本地回填数据由 TS 的
entry plan 选定。核心不可用 fail-closed 抛错，不编造连接结论。
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from src.common.connection_value import (
    connection_spread_items,
    connection_text_list,
    platform_key_or_none,
)

from .github_digest import github_status
from .google_workspace import google_status
from .slack_status import slack_status
from .whatsapp_business import whatsapp_status

#: 杰夫AI 预设状态（只做预设、不填 Key、不调真实接口；见 models.py）。
#: 沙箱实测结论写进预设 hint，这里只汇总“还没验证”的状态。
JIEFUAI_BASE_URL = "https://jiefuai.cc/v1"


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.connections_status_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    return judge("connections_status", GLOBAL_SPACE, params)


# 本地回填常量（数据，不是判定）：TS 的 entry plan 以 const_set
# 索引选定每条的 platform/display_name/capabilities/说明。
_ENTRY_CONSTANTS = (
    ("gmail", "Gmail",
     ["读新邮件", "发邮件", "按规则进待办草稿"],
     "没接通：未读邮件列表为空、发邮件会报 409，不编假邮件。"),
    ("calendar", "Google 日历",
     ["读日程", "新建/改期/删日程", "同步进本机日历", "与任务、会议打通"],
     "没接通：只显示本机日历的日程，Google 那边的不显示、不编。"),
    ("github", "GitHub",
     ["仓库动态", "issue 状态", "PR 状态"],
     "没接通：摘要为空、报 not_configured，不编仓库数据。"),
    ("whatsapp", "WhatsApp（Twilio Business）",
     ["收消息回消息", "Owner 说“任务：…”记待办草稿", "审批卡文字版"],
     "没接通：收不到、发不出，webhook 验签直接 401，不假装在线。"),
    ("slack", "Slack",
     ["发消息到频道", "读频道历史", "收 Events API 事件与交互回调"],
     "没接通：发不出、读不到，入站验签直接 409，不假装在线。"),
    ("meet", "视频会议（Google Meet）",
     ["会前提醒+进会入口", "会后决策记录+跟进任务"],
     "没接通 Google 日历时：只用本机日历里的会议，Meet 链接从日程里抠，Bot 仍不进会。"),
    ("jiefuai", "杰夫AI（聚合平台）",
     ["一个 Key 调多家模型（预设，未验证）"],
     "预设而已：没填 Key、没验证可用，不要当成已接通。"),
)

_MEET_CONSTANTS = {
    "route": "official_api",
    "route_label": (
        "Google Calendar API 读会议（含 Meet 链接）+ 会后整理；"
        "Meet 没有官方 Bot 进会聊天的接口，Bot 不进会、不假装进了会"
    ),
    "risk": "low",
    "bot_joins_meeting": False,
    "bot_joins_note": (
        "Google Meet 没有官方 Bot 进会聊天的接口：Bot 进不了会、"
        "不能在会里发言。替代路：会前给 Hughes 提醒 + 进会链接 + 议程；"
        "会后按他给的记录/纪要整理决策、落跟进任务。详见 docs/meeting-platform-limits.md。"
    ),
}

_JIEFUAI_CONSTANTS = {
    "configured": False,
    "status": "preset_only",
    "route": "official_api",
    "route_label": "OpenAI 兼容聚合平台（一个 Key 调多家模型，jiefuai.cc/v1）",
    "risk": "low",
    "missing": ["杰夫AI 的 Key（Hughes 自己在杰夫AI网站上查状态、自己填）"],
    "verified": False,
    "verification_note": (
        "没验证可用：2026-11-14 沙箱实测 jiefuai.cc 返回 401 Invalid token，"
        "jiefuai.vip 连不上（08:52 重测仍断开，连绕开假解析直连真 IP 也被拦）；"
        "两个域名在沙箱都解析到内网段 198.18.x，结论不一定准，"
        "需 Hughes 在真 Windows 电脑上再测一次，或在杰夫AI网站上查 Key 的状态"
        "（余额、是否启用、绑哪个分组）；也可能是 Key 抄错、过期或未启用。"
    ),
    "setup_steps": [
        "在杰夫AI网站上查 Key 的状态（余额、是否启用、绑哪个分组），"
        "确认 Key 本身没问题。",
        "在设置 → 模型与 Key → 预设里选“杰夫AI”，填 Key（不要发给任何人、不要写进代码）。",
        "点“测试连接”：在真 Windows 电脑上测才算数（沙箱测不出）。",
        "一个 Key 可调多家模型（按网站写的 42 个已启用模型，含 DeepSeek/GPT/Claude/Grok/Gemini），"
        "模型名在设置里改。",
    ],
}


def _spread_items(source: Any) -> list[Any]:
    """旧 ``**source`` spread 的探针抽取：键序按旧语义。

    connection-check: garbage source crashed and container /
    secret keys rode into entries; judged spread items only
    (connection_value sole authority), garbage reads empty.
    """
    return connection_spread_items(source)


def _meet_probe() -> Any:
    """meet 派生探针：判定形状 only（connection-check）。

    Tampered google shapes crashed here, the string "false"
    read as configured, and raw missing/setup fields rode into
    the entry. Only a true bool configures; missing/setup are
    judged text lists; garbage reads not-configured.
    """
    google = google_status()
    if not isinstance(google, Mapping):
        google = {}
    configured = google.get("configured") is True
    missing = connection_text_list(google.get("missing"))
    setup_steps = connection_text_list(google.get("setup_steps"))
    facts = {
        "status_configured": configured,
        "missing_configured": configured,
        "missing_truthy": None if configured else bool(missing),
    }
    refill = {
        "configured": configured,
        "missing_first": (
            missing[0] if missing and not configured else None),
        "setup_steps": setup_steps,
    }
    return facts, refill


def _meet_refill(verdict: dict[str, Any], refill: dict[str, Any]) -> dict[str, Any]:
    missing_kind = verdict["missing_kind"]
    if missing_kind == "empty":
        missing: list[Any] = []
    elif missing_kind == "first":
        missing = [refill["missing_first"]]
    else:
        missing = ["JARVIS_GOOGLE_ACCESS_TOKEN"]
    values = {
        **_MEET_CONSTANTS,
        "configured": refill["configured"],
        "status": verdict["status"],
        "missing": missing,
        "setup_steps": refill["setup_steps"],
    }
    return {slot: values[slot] for slot in verdict["slots"]}


def _jiefuai_refill(verdict: dict[str, Any]) -> dict[str, Any]:
    values = {
        key: (list(value) if isinstance(value, list) else value)
        for key, value in _JIEFUAI_CONSTANTS.items()
    }
    return {slot: values[slot] for slot in verdict["slots"]}


def jiefuai_status() -> dict[str, Any]:
    """杰夫AI 聚合平台预设状态：预设已进、Key 没填、**没验证可用**。"""
    return _jiefuai_refill(_judge({"phase": "jiefuai"}))


def meet_status() -> dict[str, Any]:
    """视频会议（默认 Google Meet）的接通状态：会议从日历来，不另配账号。"""
    facts, refill = _meet_probe()
    return _meet_refill(_judge({"phase": "meet", **facts}), refill)


def connection_statuses() -> list[dict[str, Any]]:
    """七个平台的连接状态（固定顺序，供 ``GET /v1/connections`` 用）。"""
    google = google_status()
    sources: dict[str, list[Any]] = {}
    sources["google_gmail"] = _spread_items(google)
    sources["google_calendar"] = _spread_items(google)
    sources["github"] = _spread_items(github_status())
    sources["whatsapp"] = _spread_items(whatsapp_status())
    sources["slack"] = _spread_items(slack_status())
    meet_facts, meet_refill_values = _meet_probe()
    verdict = _judge({
        "phase": "statuses",
        "counts": {name: len(items) for name, items in sources.items()},
        "meet": meet_facts,
    })
    sources["meet"] = list(
        _meet_refill(verdict["meet"], meet_refill_values).items())
    sources["jiefuai"] = list(_jiefuai_refill(verdict["jiefuai"]).items())
    entries: list[dict[str, Any]] = []
    for plan in verdict["entries"]:
        platform, display_name, capabilities, note = \
            _ENTRY_CONSTANTS[plan["const_set"]]
        entry: dict[str, Any] = {}
        for slot in verdict["slot_order"]:
            if slot == "platform":
                entry["platform"] = platform
            elif slot == "display_name":
                entry["display_name"] = display_name
            elif slot == "source":
                for key, value in sources[plan["source"]]:
                    entry[key] = value
            elif slot == "capabilities":
                entry["capabilities"] = list(capabilities)
            elif slot == "not_connected_note":
                entry["not_connected_note"] = note
        entries.append(entry)
    return entries


def connection_status(platform: str) -> dict[str, Any]:
    """单个平台的状态；没有这个平台时抛 KeyError。

    connection-check: garbage platform shapes crashed on
    strip and unknown platforms echoed into the KeyError;
    judged key only, neutral error, nothing echoes.
    """
    key = platform_key_or_none(platform)
    if key is None:
        raise KeyError("没有这个连接平台")
    entries = connection_statuses()
    matches = [
        bool(isinstance(entry, Mapping)
             and entry.get("platform") == key)
        for entry in entries
    ]
    verdict = _judge({"phase": "lookup", "matches": matches})
    if verdict["index"] is None:
        raise KeyError("没有这个连接平台")
    return entries[verdict["index"]]
