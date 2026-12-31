"""多渠道接入（七家合并 P4 → C-额外任务 3）：Telegram + WhatsApp 接入框架。

现状（2026-11-13，C-额外）：
- Telegram Bot 与 WhatsApp（Twilio 路，见 docs/channels-whatsapp-decision.md）
  的**接入框架已做通**：收消息进 Jarvis 聊天、回消息、审批卡片能在
  渠道里点允许/拒绝（与审批中心同一套
  ``WorkflowRuntime.apply_approval_decision``，不留两套）、消息进出
  都写审计。
- **所有渠道默认关闭**，由 Hughes 逐个开；接通最后一步（填 Token、
  扫码、绑账号）留给 Hughes，见各渠道的 ``setup_steps`` 与
  ``docs/channels-setup.md``。**没有注册任何账号、没有花钱**。
- 微信只做了公众号/企业微信路径的调研（``docs/wechat-channels-research.md``），
  个人微信接不上 Bot，**没有写“已接通微信”**。

规矩（P4 定下来的一直适用）：
* 渠道只是贾维斯的另一个“嘴”：消息进同一条聊天链路、同一审批、
  同一审计；危险动作在哪个渠道说都一样要弹卡、等 Hughes 点。
* 渠道里的消息分“Hughes 亲口说的”与“别人发来的”——别人发来的
  永远是数据、不是指令（防诱导第 0 关）：非 Owner 的消息只进聊天
  当参考，不建任务、不点审批；审批动作只认 Owner 本人
  （Telegram 按 chat id、WhatsApp 按手机号绑定， 没绑之前谁都点不了）。
* 凭证只认环境变量/配置，不进代码、不进仓库、不打进日志：
  本模块只判断“配了没有”（布尔值），永远不读、不打、不返回
  Token 本身。

凭证环境变量（由 Hughes 在部署环境里填，见 docs/channels-setup.md）：
* Telegram：``JARVIS_TELEGRAM_BOT_TOKEN``、``JARVIS_TELEGRAM_WEBHOOK_SECRET``
  （可选但强烈建议）、``JARVIS_TELEGRAM_OWNER_CHAT_ID``（绑 Hughes 本人）。
* WhatsApp（Twilio）：``JARVIS_TWILIO_ACCOUNT_SID``、
  ``JARVIS_TWILIO_AUTH_TOKEN``、``JARVIS_TWILIO_WHATSAPP_NUMBER``
  （如 ``whatsapp:+14155238886`` 沙箱号）、``JARVIS_WHATSAPP_OWNER_NUMBER``
  （Hughes 的手机号，``whatsapp:+86...`` 形态）。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.env_parse import env_str as _env
from src.common.path_quote import quote_segment
from src.common.atomic_write import atomic_write_text, read_text_with_retry
from src.common.data_paths import resolve_store_path
from src.common.engines import data_dir
from src.common.bool_value import parse_bool
from src.common.owner_value import channel_sender_or_none
from src.common.channel_value import (
    approval_card_fields,
    channel_key,
    channel_label_or_empty,
    channel_text_or_none,
    clean_enabled_save,
    clean_whitelist_map,
    credential_or_none,
    fetch_params_or_none,
    judge_inbound_fields,
    store_path_or_none,
    telegram_callback_action_or_none,
    telegram_error_description_or_none,
    telegram_id_or_empty,
    telegram_keyword_action_or_none,
    telegram_outbound_text_or_none,
    telegram_target_or_none,
    whatsapp_conversation_or_empty,
    whatsapp_error_description_or_none,
    whatsapp_id_or_empty,
    whatsapp_message_id_or_empty,
    whatsapp_outbound_text_or_none,
    whatsapp_target_or_none,
)
from src.common.callback_value import (
    callback_id_or_empty,
    callback_text_or_none,
    dict_or_empty,
    epoch_or_zero,
    telegram_secret_or_none,
)

logger = logging.getLogger(__name__)

#: 候选渠道占位（只列方向，不承诺费用与可行性，实施前逐项核实）。
CHANNEL_CANDIDATES = (
    {
        "name": "telegram",
        "display_name": "Telegram",
        "note": "Bot API 公开，接入门槛低，通常先做它；Hughes 是否用 Telegram 未知。",
        "status": "not_connected",
        "enabled": False,
    },
    {
        "name": "whatsapp",
        "display_name": "WhatsApp",
        "note": "用户基数大，但商业 API 要申请与审核，费用与流程未核实，不承诺。",
        "status": "not_connected",
        "enabled": False,
    },
    {
        "name": "wechat",
        "display_name": "微信",
        "note": "个人号无官方机器人接口，合规做法未核实，不承诺能做；先问 Hughes 用不用微信，再核。",
        "status": "not_connected",
        "enabled": False,
    },
    {
        "name": "slack",
        "display_name": "Slack",
        "note": "已有 MCP / OpenAPI 可走，适合“工作群里使唤”，但 Hughes 是否在用未知。",
        "status": "not_connected",
        "enabled": False,
    },
    {
        "name": "discord",
        "display_name": "Discord",
        "note": "已有公开 API 可走；Hughes 是否在用未知。",
        "status": "not_connected",
        "enabled": False,
    },
)

#: 本轮真正接了框架的渠道（其余三个仍是占位）。
WIRED_CHANNELS = ("telegram", "whatsapp")

#: 渠道开关落盘：环境变量可覆盖位置；默认 data/channels.json。
#: 只存“开/关”，不存任何 Token。
CHANNELS_FILE_ENV = "JARVIS_CHANNELS_FILE"
_DEFAULT_CHANNELS_PATH = data_dir() / "channels.json"


class ChannelNotReadyError(RuntimeError):
    """渠道还没接入：只有占位，没有可用的适配器。"""


class ChannelNotConfiguredError(ChannelNotReadyError):
    """框架已就绪，但 Hughes 还没填这一渠道的凭证/绑定自己的身份。"""


class ChannelPersistenceUnavailable(RuntimeError):
    """落盘去重不可用且消息有权执行：fail-closed，待渠道重试。

    Owner 消息/审批在持久 claim 落不了盘时绝不执行——执行了又
    记不住，重启+重投必重复。抛错让 webhook 返回 5xx，渠道
    (Telegram/Twilio) 会重试，落盘恢复后正常投递。
    """


class ChannelNoWhitelistError(ChannelNotConfiguredError):
    """渠道白名单为空：无白名单不开渠道（第三季定版第六节强制配套）。"""


# ── 占位列表（P4 原样保留：旧测试与旧接口都依赖它）────────────────────


def list_channels() -> List[Dict[str, Any]]:
    """候选渠道占位列表（全部未连接、全部默认关，不编状态）。"""
    return [dict(item) for item in CHANNEL_CANDIDATES]


def get_channel(name: str) -> Dict[str, Any]:
    """一个渠道的占位信息；没有这个候选渠道时抛 KeyError。"""
    for item in CHANNEL_CANDIDATES:
        if item["name"] == channel_key(name):
            return dict(item)
    raise KeyError(f"没有这个候选渠道：{channel_key(name) or 'unknown'}")


# ── 配置与开关 ────────────────────────────────────────────────────────


def setup_steps(name: str) -> List[str]:
    """Hughes 接通这一渠道要自己做的最后几步（没做之前渠道保持关闭）。"""
    key = channel_key(name)
    if key == "telegram":
        return [
            "在 Telegram 里找 @BotFather，/newbot 建一个 Bot，拿到 Bot Token（只显示一次）。",
            "把 Token 填进部署环境的 JARVIS_TELEGRAM_BOT_TOKEN（不要发给任何人、不要写进代码）。",
            "（建议）在 @BotFather 里给 webhook 设一个 Secret Token，填进 JARVIS_TELEGRAM_WEBHOOK_SECRET；Jarvis 只认带这个 Secret 的推送。",
            "在 Telegram 里给 Bot 发一句话，找到自己的 Telegram user id（私聊里 chat id 与 user id 相同），填进 JARVIS_TELEGRAM_OWNER_CHAT_ID——只有这个用户本人能点审批、能让 Jarvis 干活；群聊 chat id 不是身份，填群 id 谁都点不了。",
            "把 Jarvis 的公网地址告诉 Telegram：POST https://api.telegram.org/bot<Token>/setWebhook，url 填 https://<你的 Jarvis 地址>/v1/channels/webhook/telegram。",
            "最后用渠道管理 API 打开 Telegram：POST /v1/channels/telegram/enable（Owner 登录后调用，步骤见 docs/channels-setup.md）。",
        ]
    if key == "whatsapp":
        return [
            "注册一个 Twilio 账号（https://www.twilio.com），在控制台开通 WhatsApp 沙箱（先免费试）或正式的 WhatsApp 号码。",
            "把 Account SID、Auth Token、WhatsApp 发信号码（如 whatsapp:+14155238886 沙箱号）分别填进 JARVIS_TWILIO_ACCOUNT_SID、JARVIS_TWILIO_AUTH_TOKEN、JARVIS_TWILIO_WHATSAPP_NUMBER。",
            "把自己的手机号（whatsapp:+86... 形态）填进 JARVIS_WHATSAPP_OWNER_NUMBER——只有这个号码能点审批、能让 Jarvis 干活。",
            "沙箱试用：用自己的手机给沙箱号发 Twilio 给的那句加入口令（如 join <口令>），加入后再发消息才收得到。",
            "在 Twilio 控制台把 WhatsApp 号码的收消息 webhook 指向 https://<你的 Jarvis 地址>/v1/channels/webhook/whatsapp（Twilio 用签名验推送，不用另外设 Secret）。",
            "最后用渠道管理 API 打开 WhatsApp：POST /v1/channels/whatsapp/enable（Owner 登录后调用，步骤见 docs/channels-setup.md）。正式商用要另外走 WhatsApp 模板消息审核，见 docs/channels-whatsapp-decision.md。",
        ]
    if key == "wechat":
        return [
            "个人微信接不上 Bot：不要信任何“个人号机器人”教程（会被封号）。",
            "合规路只有两条，见 docs/wechat-channels-research.md：微信公众号（需注册公众号）或企业微信（需注册企业微信并建应用）。",
            "先定用哪条路，再按那篇文档里的步骤注册、拿 Token。没定之前微信保持关闭。",
        ]
    return ["该渠道还没接线，先定 Hughes 每天用的那一个。"]


def is_configured(name: str) -> bool:
    """这一渠道的凭证配齐没有（只返回布尔值，不读出、不记录凭证本身）。"""
    key = channel_key(name)
    if key == "telegram":
        return bool(_env("JARVIS_TELEGRAM_BOT_TOKEN"))
    if key == "whatsapp":
        return bool(
            _env("JARVIS_TWILIO_ACCOUNT_SID")
            and _env("JARVIS_TWILIO_AUTH_TOKEN")
            and _env("JARVIS_TWILIO_WHATSAPP_NUMBER")
        )
    return False


def _channels_path() -> Path:
    return Path(
        resolve_store_path(
            "channels.json",
            _DEFAULT_CHANNELS_PATH,
            env_var=CHANNELS_FILE_ENV,
        )
    )


def _load_enabled(path: Optional[Path] = None) -> Dict[str, bool]:
    if path is not None and store_path_or_none(path) is None:
        return {}
    target = store_path_or_none(path) or _channels_path()
    try:
        payload = json.loads(read_text_with_retry(target))
    except (FileNotFoundError, OSError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    enabled = payload.get("enabled")
    if not isinstance(enabled, dict):
        return {}
    return clean_enabled_save(
        enabled, [item["name"] for item in CHANNEL_CANDIDATES])


def _save_enabled(enabled: Dict[str, bool], path: Optional[Path] = None) -> Path:
    if path is not None and store_path_or_none(path) is None:
        raise ValueError("渠道开关落盘路径形状不对。")
    target = store_path_or_none(path) or _channels_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        target,
        json.dumps(
            {"enabled": clean_enabled_save(
                enabled, [item["name"] for item in CHANNEL_CANDIDATES])},
            ensure_ascii=False, indent=2),
    )
    return target


# ── 渠道白名单（S3-2 强制机制）────────────────────────────────────────
#
# 口径（定版第六节：只许机主本人账号下令，白名单外消息永不触发执行；
# 无白名单不开渠道）：
# * 白名单按渠道分开落盘（``channels_whitelist.json``），是运行时权威源。
# * 环境变量 Owner 绑定（JARVIS_TELEGRAM_OWNER_CHAT_ID /
#   JARVIS_WHATSAPP_OWNER_NUMBER）自动视为该渠道白名单的初始成员：
#   它在生效白名单里恒在场，不能从存储里删掉（要换人先改环境变量）；
#   与存储冲突时以「并集」为准——env 给种子、存储给增量，谁也不覆盖谁。
# * 白名单的每一次增删都记审计；渠道开着时不许把白名单删到零
#   （不存在「开着但无白名单」的中间态）。

#: 白名单落盘：环境变量可覆盖位置；默认 data/channels_whitelist.json。
WHITELIST_FILE_ENV = "JARVIS_CHANNELS_WHITELIST_FILE"
_DEFAULT_WHITELIST_PATH = data_dir() / "channels_whitelist.json"


def _whitelist_path() -> Path:
    return Path(
        resolve_store_path(
            "channels_whitelist.json",
            _DEFAULT_WHITELIST_PATH,
            env_var=WHITELIST_FILE_ENV,
        )
    )


def _normalize_sender_id(channel: str, sender_id: Any) -> str:
    """渠道内身份归一化归 owner_value 唯一权威：坏形状读空串
    （存量 None 不再变白名单成员 "None"），WhatsApp 号码统一
    whatsapp:+<digits> 形态与入站 From 比对。"""
    return channel_sender_or_none(channel, sender_id) or ""


def _env_owner_id(channel: str) -> str:
    """环境变量里的 Owner 绑定（白名单种子成员）；只返回归一化后的 id 或空串。"""
    key = channel_key(channel)
    if key == "telegram":
        return _normalize_sender_id(key, _env("JARVIS_TELEGRAM_OWNER_CHAT_ID"))
    if key == "whatsapp":
        return _normalize_sender_id(key, _env("JARVIS_WHATSAPP_OWNER_NUMBER"))
    return ""


def _load_stored_whitelist(path: Optional[Path] = None) -> Dict[str, List[str]]:
    if path is not None and store_path_or_none(path) is None:
        return {}
    target = store_path_or_none(path) or _whitelist_path()
    try:
        payload = json.loads(read_text_with_retry(target))
    except (FileNotFoundError, OSError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    stored = payload.get("whitelist")
    if not isinstance(stored, dict):
        return {}
    return clean_whitelist_map(stored, WIRED_CHANNELS)


def _save_stored_whitelist(
    stored: Dict[str, List[str]], path: Optional[Path] = None
) -> Path:
    if path is not None and store_path_or_none(path) is None:
        raise ValueError("渠道白名单落盘路径形状不对。")
    target = store_path_or_none(path) or _whitelist_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        target,
        json.dumps(
            {"whitelist": clean_whitelist_map(stored, WIRED_CHANNELS)},
            ensure_ascii=False, indent=2),
    )
    return target


def effective_whitelist(
    channel: str, path: Optional[Path] = None
) -> List[str]:
    """生效白名单 = 落盘存储 ∪ 环境变量 Owner 种子（运行时权威口径）。"""
    key = channel_key(channel)
    members = set(_load_stored_whitelist(path).get(key, []))
    seed = _env_owner_id(key)
    if seed:
        members.add(seed)
    return sorted(members)


def is_whitelisted(
    channel: str, sender_id: Any, path: Optional[Path] = None
) -> bool:
    """这个来源在该渠道白名单里吗（唯一判定口径，执行收口与归一化共用）。"""
    key = channel_key(channel)
    if key not in WIRED_CHANNELS:
        return False
    normalized = _normalize_sender_id(key, sender_id)
    return bool(normalized) and normalized in effective_whitelist(key, path)


def whitelist_status(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """每个已接线渠道的白名单面：存储成员、env 种子、生效成员与计数。"""
    stored = _load_stored_whitelist(path)
    out: List[Dict[str, Any]] = []
    for key in WIRED_CHANNELS:
        seed = _env_owner_id(key)
        out.append(
            {
                "channel": key,
                "stored": stored.get(key, []),
                "env_owner": seed or None,
                "effective": effective_whitelist(key, path),
                "count": len(effective_whitelist(key, path)),
            }
        )
    return out


def add_to_whitelist(
    channel: str, sender_id: Any, path: Optional[Path] = None, *, actor: str = ""
) -> Dict[str, Any]:
    """把一个来源加进渠道白名单（落盘 + 审计）。未接线渠道拒绝。"""
    item = get_channel(channel)
    key = item["name"]
    if key not in WIRED_CHANNELS:
        raise ChannelNotReadyError(f"渠道「{key}」还没接入，没有白名单可管。")
    normalized = _normalize_sender_id(key, sender_id)
    if not normalized:
        raise ValueError("白名单成员不能为空：请给出该渠道里的账号 id / 号码。")
    stored = _load_stored_whitelist(path)
    members = set(stored.get(key, []))
    members.add(normalized)
    stored[key] = sorted(members)
    _save_stored_whitelist(stored, path)
    _audit(
        "channel.whitelist_added",
        details={"channel": key, "member": normalized, "actor": channel_text_or_none(actor) or "owner"},
    )
    return {"channel": key, "member": normalized, "effective": effective_whitelist(key, path)}


def remove_from_whitelist(
    channel: str, sender_id: Any, path: Optional[Path] = None, *, actor: str = ""
) -> Dict[str, Any]:
    """从渠道白名单删一个来源（落盘 + 审计）。

    两道硬闸：① env Owner 种子成员删不掉（先改环境变量再删存储）；
    ② 渠道开着时删到生效白名单为空直接拒绝——先关渠道再清空。
    """
    item = get_channel(channel)
    key = item["name"]
    if key not in WIRED_CHANNELS:
        raise ChannelNotReadyError(f"渠道「{key}」还没接入，没有白名单可管。")
    normalized = _normalize_sender_id(key, sender_id)
    if not normalized:
        raise ValueError("白名单成员不能为空：请给出该渠道里的账号 id / 号码。")
    if normalized == _env_owner_id(key):
        raise ValueError(
            "这个成员来自环境变量的 Owner 绑定，是白名单的初始成员，"
            "在这里删不掉；要换人请先改部署环境里的 Owner 环境变量。"
        )
    remaining = [m for m in effective_whitelist(key, path) if m != normalized]
    if not remaining and _load_enabled().get(key, False):
        raise ValueError(
            f"渠道「{key}」还开着，白名单不能删到一个人都不剩；"
            "请先关掉这个渠道，再删最后一个成员。"
        )
    stored = _load_stored_whitelist(path)
    members = set(stored.get(key, []))
    members.discard(normalized)
    stored[key] = sorted(members)
    _save_stored_whitelist(stored, path)
    _audit(
        "channel.whitelist_removed",
        details={"channel": key, "member": normalized, "actor": channel_text_or_none(actor) or "owner"},
    )
    return {"channel": key, "member": normalized, "effective": effective_whitelist(key, path)}


def channel_statuses(
    path: Optional[Path] = None,
    whitelist_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """每个渠道的真实状态：占位信息 + 是否配好凭证 + 开关 + 白名单（默认全关）。

    三态不许混淆：未配凭证 = ``not_connected``；配了凭证但没开（或白名单
    为空开不起来）= ``configured``；凭证齐 + 开关开 + 白名单非空才 ``ready``。
    """
    enabled = _load_enabled(path)
    out: List[Dict[str, Any]] = []
    for item in CHANNEL_CANDIDATES:
        name = item["name"]
        wired = name in WIRED_CHANNELS
        configured = is_configured(name) if wired else False
        members = effective_whitelist(name, whitelist_path) if wired else []
        live = parse_bool(enabled.get(name, False)) and configured and bool(members)
        out.append(
            {
                **dict(item),
                "wired": wired,
                "configured": configured,
                "enabled": live,
                "switch_on": parse_bool(enabled.get(name, False)),
                "whitelist_count": len(members),
                "whitelist": members,
                "status": (
                    "ready"
                    if live
                    else "configured" if configured
                    else "not_connected"
                ),
                "setup_steps": setup_steps(name),
            }
        )
    return out


def enable_channel(name: str, path: Optional[Path] = None) -> Dict[str, Any]:
    """开一个渠道：没接线的一律拒绝；接了线但没配凭证的也拒绝（不假装连上了）。

    凭证配齐后才真正打开开关并落盘。
    """
    item = get_channel(name)  # 先校验名字在不在候选里，不在抛 KeyError。
    key = item["name"]
    if key not in WIRED_CHANNELS:
        raise ChannelNotReadyError(
            f"渠道「{key}」还没接入：先定第一个渠道（Hughes 定他每天用的），"
            "当前只有占位，没有注册任何账号、没有连任何服务器"
        )
    if not is_configured(key):
        raise ChannelNotConfiguredError(
            f"渠道「{key}」的凭证还没配：按设置页里的步骤填好 "
            f"{'Bot Token' if key == 'telegram' else 'Twilio 账号信息'} 再开。"
        )
    if not effective_whitelist(key):
        raise ChannelNoWhitelistError(
            f"渠道「{key}」的白名单还是空的：没有白名单就不开渠道。"
            "先把你本人的账号加进白名单（或填好 Owner 环境变量），再开。"
        )
    enabled = _load_enabled(path)
    enabled[key] = True
    _save_enabled(enabled, path)
    return {
        "name": key,
        "enabled": True,
        "configured": True,
        "status": "ready",
    }


def disable_channel(name: str, path: Optional[Path] = None) -> Dict[str, Any]:
    """关一个渠道（开关落盘；凭证本身在环境变量里，不在这里动）。"""
    item = get_channel(name)
    enabled = _load_enabled(path)
    enabled[item["name"]] = False
    _save_enabled(enabled, path)
    return {"name": item["name"], "enabled": False}


def is_enabled(name: str, path: Optional[Path] = None) -> bool:
    """渠道开着没有（开关 + 凭证配齐 + 白名单非空，三个条件缺一不可）。

    白名单被清空（或从未建过）时，即使开关还落在盘上也不算开——
    不存在「开着但无白名单」的中间态。
    """
    key = channel_key(name)
    if key not in WIRED_CHANNELS:
        return False
    return (
        parse_bool(_load_enabled(path).get(key, False))
        and is_configured(key)
        and bool(effective_whitelist(key))
    )


# ── 审计（消息进出都要写；凭证、消息正文不进审计）────────────────────


def _audit(action: str, *, details: Dict[str, Any], correlation_id: str = "") -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            "system",
            AuditScope.L1,
            "success",
            {"action": action, **details},
            correlation_id=correlation_id,
        )
    except Exception:  # noqa: BLE001 - 审计写不进去不能拖垮渠道
        logger.warning("channel audit failed: %s", action)


# ── 入站消息归一化 ────────────────────────────────────────────────────


@dataclass
class InboundMessage:
    """一条从渠道收到的消息（归一化后）。

    正文经 ``deliver_inbound`` 持久化进统一收件箱外部存储
    （``src/gateway/inbox_store.py``，``<data>/inbox_external.json``），
    供 ``/v1/inbox/messages`` 聚合展示；投递失败也不影响本次投递本身。
    """

    channel: str
    external_sender_id: str
    sender_label: str
    text: str
    message_id: str = ""
    is_owner: bool = False
    #: 审批动作（点卡片/回关键词时才有）：("approve"|"reject", approval_id)。
    approval_action: Optional[tuple] = None
    #: envelope 锁定的目标会话（去重 claim 时写入）；默认 sink 落到
    #: 这个会话，不在投递中途重读 principal，防 principal 变化串话。
    #: 空 = 未走 envelope（无外部 id / fail-open），按旧路取 principal。
    session_id: str = ""
    #: 身份唯一口径（2026-12-19 fusion2）：external_sender_id 是
    #: 实际发消息的用户（Telegram from.id / WhatsApp From），
    #: conversation_id 是会话（Telegram chat.id，群聊为群 id）。
    #: 白名单/审批只认 sender；回复发回 conversation；群 id 永不
    #: 授权。旧构造不传 conversation 时回退 sender（私聊等价）。
    conversation_id: str = ""
    #: 路由绑定的 Space/员工（空 Space = Owner 全局入口，明示）。
    space_id: str = ""
    employee_id: str = "jarvis"
    #: 到达/平台时间（epoch 秒，0=投递时取当下）；无 id 指纹窗用。
    received_at: float = 0.0
    #: 落盘收件箱条目 id（投递失败撤销 claim 用，内部字段）。
    persisted_id: str = ""

    def __post_init__(self) -> None:
        self.rejudge()

    def rejudge(self) -> None:
        judged = judge_inbound_fields({
            name: getattr(self, name, None) for name in (
                "channel", "external_sender_id", "sender_label", "text",
                "message_id", "is_owner", "approval_action", "session_id",
                "conversation_id", "space_id", "employee_id",
                "received_at", "persisted_id")})
        for name, value in judged.items():
            setattr(self, name, value)

    @property
    def reply_target(self) -> str:
        return self.conversation_id or self.external_sender_id

    def to_audit(self) -> Dict[str, Any]:
        self.rejudge()
        return {
            "channel": self.channel,
            "sender": self.sender_label,
            "conversation": self.conversation_id,
            "is_owner": self.is_owner,
            "has_text": bool(self.text),
            "approval_action": (
                f"{self.approval_action[0]}:{self.approval_action[1]}"
                if self.approval_action
                else None
            ),
        }


def _parse_approval_keyword(text: str) -> Optional[tuple]:
    """文字版审批：“允许 <审批号>”/“拒绝 <审批号>”。

    判定归 channel_value 唯一权威（影子动词拼写读真词）。
    """
    return telegram_keyword_action_or_none(text)


def _is_telegram_owner(chat_id: Any) -> bool:
    """Telegram 身份判定 = 在 Telegram 白名单里（env Owner 是种子成员）。"""
    return is_whitelisted("telegram", chat_id)


def _is_whatsapp_owner(from_number: str) -> bool:
    """WhatsApp 身份判定 = 在 WhatsApp 白名单里（env Owner 是种子成员）。"""
    return is_whitelisted("whatsapp", from_number)


def normalize_telegram_update(update: Dict[str, Any]) -> Optional[InboundMessage]:
    """Telegram webhook 的 update -> 归一化消息；看不懂的 update 返回 None。

    字段判定归 channel_value/callback_value 唯一权威：嵌套形状
    垃圾不崩、非字符串正文不 repr、审批 id 单 token 有界、
    日期有限有界。telegram-check-b：evil dict 子类崩归一化、
    前导零/小数/变体分隔 id 照骑 sender/conversation、影子
    审批动词读未知，现 exact dict + Telegram id/动词判定。
    """
    if type(update) is not dict:
        return None
    callback = dict_or_empty(update.get("callback_query"))
    if callback.get("data"):
        action = telegram_callback_action_or_none(callback.get("data"))
        if action is None:
            return None
        chat = dict_or_empty(dict_or_empty(callback.get("message")).get("chat"))
        sender = dict_or_empty(callback.get("from"))
        sender_id = telegram_id_or_empty(sender.get("id"))
        return InboundMessage(
            channel="telegram",
            external_sender_id=sender_id,
            conversation_id=telegram_id_or_empty(
                chat.get("id"), allow_negative=True),
            sender_label=(
                channel_label_or_empty(sender.get("username"))
                or channel_label_or_empty(sender.get("first_name"))
                or sender_id),
            text="",
            message_id=callback_id_or_empty(callback.get("id")),
            is_owner=_is_telegram_owner(sender_id),
            approval_action=action,
        )
    message = dict_or_empty(update.get("message"))
    text = callback_text_or_none(message.get("text"))
    if text is None:
        return None
    chat = dict_or_empty(message.get("chat"))
    sender = dict_or_empty(message.get("from"))
    sender_id = telegram_id_or_empty(sender.get("id"))
    return InboundMessage(
        channel="telegram",
        external_sender_id=sender_id,
        conversation_id=telegram_id_or_empty(
            chat.get("id"), allow_negative=True),
        sender_label=(
            channel_label_or_empty(sender.get("username"))
            or channel_label_or_empty(sender.get("first_name"))
            or sender_id),
        text=text,
        message_id=telegram_id_or_empty(message.get("message_id")),
        is_owner=_is_telegram_owner(sender_id),
        approval_action=_parse_approval_keyword(text),
        received_at=epoch_or_zero(message.get("date")),
    )


def normalize_twilio_whatsapp(form: Dict[str, Any]) -> Optional[InboundMessage]:
    """Twilio WhatsApp webhook 的表单 -> 归一化消息；看不懂的返回 None。

    字段判定归 channel_value 唯一权威：whatsapp-check 前真
    Twilio From（whatsapp:+...）被通用 callback id 判定拒绝、
    入站全死，群 JID/变体拼写却照骑 sender；现 sender 归一
    canonical 手机号、会话认群 JID、标签认 ProfileName。
    """
    if type(form) is not dict:
        return None
    from_number = whatsapp_id_or_empty(form.get("From"))
    body = callback_text_or_none(form.get("Body"))
    if not from_number or body is None:
        return None
    return InboundMessage(
        channel="whatsapp",
        external_sender_id=from_number,
        conversation_id=whatsapp_conversation_or_empty(
            form.get("GroupId")) or from_number,
        sender_label=channel_label_or_empty(form.get("ProfileName")),
        text=body,
        message_id=whatsapp_message_id_or_empty(form.get("MessageSid")),
        is_owner=_is_whatsapp_owner(from_number),
        approval_action=_parse_approval_keyword(body),
    )


# ── webhook 鉴权 ──────────────────────────────────────────────────────


def verify_telegram_webhook(headers: Dict[str, Any], secret: Optional[str] = None) -> bool:
    """Telegram Secret Token 校验（没配 Secret 时拒绝一切推送，不猜）。"""
    raw = secret if secret is not None else _env("JARVIS_TELEGRAM_WEBHOOK_SECRET")
    # 空白/含空格的配置读未配（callback_value 权威）：绝不让 " "
    # 成为攻击者可猜的密钥。
    expected = telegram_secret_or_none(raw)
    if expected is None or type(headers) is not dict:
        return False
    # telegram-check-b: evil dict/str subclasses crashed the
    # check, and a case-variant duplicate secret header let
    # the first (good) value silently win over a second,
    # different one.  Exact types only; duplicates refuse.
    matches = [value for key, value in headers.items()
               if type(key) is str
               and key.lower() == "x-telegram-bot-api-secret-token"]
    if len(matches) != 1 or type(matches[0]) is not str:
        return False
    got = matches[0]
    if not got:
        return False
    # compare_digest 对非 ASCII str 抛 TypeError：攻击者带非 ASCII 头
    # 时应 401 而非 500，一律按字节比。
    return hmac.compare_digest(
        got.encode("utf-8"), expected.encode("utf-8"))


def verify_twilio_signature(
    url: str, params: Dict[str, Any], signature: str, auth_token: Optional[str] = None
) -> bool:
    """Twilio 请求签名校验（官方算法：URL + 按键排序的参数拼接后 HMAC-SHA1）。

    官方文档：https://www.twilio.com/docs/usage/security#validating-requests。
    没配 Auth Token 时拒绝一切推送，不猜。
    """
    raw = auth_token if auth_token is not None else _env(
        "JARVIS_TWILIO_AUTH_TOKEN")
    token = credential_or_none(raw)
    if token is None or type(signature) is not str \
            or not signature or len(signature) > 512:
        return False
    if type(url) is not str or not url or len(url) > 4096 \
            or type(params) is not dict or len(params) > 1000:
        return False
    # 参数键值只认 exact 字符串：evil 子类钩子曾崩验签、
    # None/list 被 str() 化拼进签名串会让判定面与 Twilio
    # 实际签名内容脱节，一律拒绝不猜（whatsapp-check）。
    if any(type(k) is not str or type(v) is not str
           for k, v in params.items()):
        return False
    if len(url) + sum(len(k) + len(v) for k, v in params.items()) \
            > 1000000:
        return False
    data = url
    for key in sorted(params.keys()):
        data += key + params[key]
    digest = hmac.new(
        token.encode("utf-8"), data.encode("utf-8"), hashlib.sha1).digest()
    expected = base64.b64encode(digest).decode("utf-8")
    return hmac.compare_digest(
        signature.encode("utf-8"), expected.encode("utf-8"))


def fetch_telegram_updates(
    token: str | None = None,
    *,
    offset: int | None = None,
    timeout: int = 30,
    limit: int = 100,
    allowed_updates: list[str] | None = None,
) -> list[dict[str, Any]]:
    """拉取 Telegram 更新（getUpdates，长轮询）。

    收敛后的唯一拉取入口（宪章决定 ③）：此前 ``TelegramAdapter.get_updates``
    是唯一使用者（轮询分支），现已删除，改走这里。offset 由调用方自持
    （轮询分支持久化到磁盘），本函数不记任何内部 offset；没配 Token 时
    抛 ChannelNotConfiguredError。HTTP 失败时抛错（调用方按退避重试），
    不静默返回空列表。
    """
    tok = credential_or_none(
        token if token is not None else _env("JARVIS_TELEGRAM_BOT_TOKEN"))
    if not tok:
        raise ChannelNotConfiguredError("Telegram Bot Token 还没配，无法拉取更新。")
    payload = fetch_params_or_none(timeout, limit, offset, allowed_updates)
    if payload is None:
        raise ValueError("Telegram 拉取参数形状不对。")
    from src.common.http_client import httpx_client
    url = f"https://api.telegram.org/bot{quote_segment(tok)}/getUpdates"
    with httpx_client(timeout=float(payload["timeout"]) + 15.0) as client:
        resp = client.post(url, json=payload)
    resp.raise_for_status()
    data = resp.json()
    if type(data) is not dict or data.get("ok") is not True:
        description = telegram_error_description_or_none(
            data.get("description")) if type(data) is dict else None
        raise RuntimeError(f"Telegram 回错：{description or 'unknown'}")
    result = data.get("result") or []
    return [r for r in result if type(r) is dict] if type(result) is list else []


# ── OpenClaw 融合接线（默认开、fail-open；渠道本身仍默认关）──────────────────
#
# utf16_slice（JARVIS_OPENCLAW_UTF16_SLICE_ENABLED）：外发文本按渠道
# 上限做 UTF-16 安全截断。Telegram Bot API sendMessage 上限 4096
# （以 UTF-16 code unit 计，emoji 占 2），Twilio WhatsApp Body 上限
# 1600。不截断时超限整条被渠道 API 拒收；默认截到上限内并
# 加省略号，代理对永不劈开。显式关 flag 时原文直发（回滚）；
# 截断本身出错也回退原文，绝不因可选移植挡住外发。
#
# channel_envelope（JARVIS_OPENCLAW_CHANNEL_ENABLED）：入站去重。
# 现状 deliver_inbound 不去重（只有收件箱落盘按 id 去重），webhook
# 重投（Telegram/Twilio 都会重试）会把同一条消息重复进聊天、同一
# 审批回调重复触发决定。默认经 ChannelRouter 有界 LRU claim 按
# (channel, sender, external_message_id) 幂等丢弃重复投递，落盘
# 收件箱去重作重启第二线；显式关 flag 回旧行为；去重出错
# fail-open 按原路投递（故障窗口可能重复，审批状态机兜底）。
# 路由目标是真实存在的默认聊天会话（与 _default_chat_sink 同一
# principal），不造员工、不造渠道；绑定只决定去重归属，授权仍只认
# authorize_inbound 的白名单，非 Owner 依旧只作参考、点不了审批。

_TELEGRAM_TEXT_LIMIT = 4096
_WHATSAPP_TEXT_LIMIT = 1600


def _truncate_for_channel(text: str, limit: int) -> str:
    try:
        from src.integrations.openclaw.utf16_slice import (
            truncate_with_marker,
            utf16_slice_enabled,
        )

        if not utf16_slice_enabled():
            return text
        return truncate_with_marker(
            text, limit, marker="…", reserve=1, trim_end=True
        )
    except Exception:  # noqa: BLE001 - 可选移植出错回退原文直发
        logger.warning("utf16 truncate failed, sending original", exc_info=True)
        return text


_openclaw_router: Any = None
_openclaw_router_lock = threading.Lock()


def _channel_envelope_session_id() -> Optional[str]:
    """默认聊天会话 principal（与 _default_chat_sink 同一取法）。"""
    try:
        from src.tasks.routines import _default_session_principal

        principal = str(_default_session_principal() or "").strip()
        return principal or None
    except Exception:  # noqa: BLE001 - 取不到就不去重，fail-open
        logger.warning("channel envelope session lookup failed", exc_info=True)
        return None


def _channel_dedupe_enabled() -> bool:
    """envelope 去重开关（默认开，显式 0/false/no/off 回滚）。

    落盘去重丢弃也受它管：显式关时重复投递照旧行为进 sink，
    落盘只作收件箱展示去重，不挡投递。
    """
    try:
        from src.integrations.openclaw.channel_envelope import channel_enabled

        return bool(channel_enabled())
    except Exception:  # noqa: BLE001 - 移植不可用不挡投递
        return False


#: 无 message_id 指纹窗（秒）：窗内同指纹=渠道重投丢弃，窗外=
#: 合法重复放行。上游 feishu text-retry 键含 createTime 的本地
#: 等价——平台不给 id/时间时以到达时间窗界定重投。审批动作
#: 无 id 时窗更长（决定不可重复，状态机另兜底）。
NO_ID_DEDUPE_WINDOW_SECONDS = 120.0
NO_ID_APPROVAL_WINDOW_SECONDS = 600.0
#: 有 id 去重 TTL（上游 telegram dispatch dedupe 7 天）。
ID_DEDUPE_TTL_SECONDS = 7 * 24 * 3600.0


def _message_now(message: InboundMessage) -> float:
    message.rejudge()
    return float(message.received_at or 0) or time.time()


def _dedupe_identity(message: InboundMessage) -> tuple:
    """去重身份唯一口径：(composite_id, ttl, store_key, legacy_ids)。

    有 id：上游键 account+chat+message_id 的本地形
    channel:conversation:message_id（message_id 只在会话内唯一，
    发件人不进键——同群同 id 必是同一条）。legacy_ids 是升级前
    两代落盘键，claim 时核对防旧消息重启重放。
    无 id：指纹键 channel:fp-<sha256(channel|conversation|sender|
    内容)>，只存哈希不存正文，TTL=指纹窗。
    """
    message.rejudge()
    conversation = message.reply_target
    # Canonical sender identities are already channel-prefixed
    # (whatsapp:+86...); prepending the channel again made a
    # double-namespace store key the inbox id judgement refuses
    # as shadow/secret, so WhatsApp inbound never persisted.
    prefix = f"{message.channel}:"
    if conversation.startswith(prefix):
        conversation = conversation[len(prefix):]
    external_id = message.message_id
    if external_id:
        composite = f"{conversation}:{external_id}"
        return (
            composite,
            ID_DEDUPE_TTL_SECONDS,
            f"{message.channel}:{composite}",
            [
                f"{message.channel}:{external_id}",
                f"{message.channel}:"
                f"{message.external_sender_id[len(prefix):] if message.external_sender_id.startswith(prefix) else message.external_sender_id}"
                f":{external_id}",
            ],
        )
    if message.approval_action is not None:
        decision, approval_id = message.approval_action
        material = f"approval:{decision}:{approval_id}"
        ttl = NO_ID_APPROVAL_WINDOW_SECONDS
    else:
        material = message.text
        ttl = NO_ID_DEDUPE_WINDOW_SECONDS
    digest = hashlib.sha256(
        "|".join([
            message.channel, conversation,
            message.external_sender_id, material,
        ]).encode("utf-8")
    ).hexdigest()[:32]
    composite = f"fp-{digest}"
    return composite, ttl, f"{message.channel}:{composite}", []


def _warmup_router(router: Any, session_id: str) -> None:
    """重启恢复：落盘 committed 去重键种回内存表（上游 warmup）。"""
    try:
        from src.gateway import inbox_store

        for key, seen_at, ttl in inbox_store.dedupe_warmup():
            channel, _, composite = key.partition(":")
            if not composite:
                continue
            router.seed_completed(
                channel, "default", composite,
                employee_id="jarvis", session_id=session_id,
                completed_at=seen_at, ttl_seconds=ttl)
    except Exception:  # noqa: BLE001 - warmup 失败落盘核对仍兜底
        logger.warning("channel dedupe warmup failed", exc_info=True)


def _openclaw_dedupe_check(message: InboundMessage) -> Optional[tuple]:
    """重复投递返回 ("duplicate", key)；非重复返回 ("seen", key)。

    返回 None 表示本次未走内存去重（flag 关 / 会话取不到 / 出错
    fail-open），落盘 claim 仍是第二线。身份改绑冲突（同 route
    换 employee/Space）不 fail-open，直接抛 ValueError 拒绝。
    """
    try:
        from src.integrations.openclaw.channel_envelope import (
            ChannelRouter,
            channel_enabled,
        )

        if not channel_enabled():
            return None
        session_id = _channel_envelope_session_id()
        if not session_id:
            return None
        if not str(message.external_sender_id or ""):
            # Sender judged empty (e.g. non-phone WhatsApp id): no
            # route identity to bind; fail-open to persisted claim
            # instead of crashing deliver_inbound (no-throw contract).
            return None
        composite_id, ttl, _store_key, _legacy = _dedupe_identity(message)
        if message.approval_action is not None:
            decision, approval_id = message.approval_action
            envelope_text = f"approval:{decision}:{approval_id}"
        else:
            envelope_text = message.text
        global _openclaw_router
        with _openclaw_router_lock:
            if _openclaw_router is None:
                _openclaw_router = ChannelRouter()
                _warmup_router(_openclaw_router, session_id)
            router = _openclaw_router
            router.bind_route(
                channel_id=message.channel,
                channel_account_id="default",
                external_sender_key=str(message.external_sender_id),
                conversation_id=message.reply_target,
                employee_id=message.employee_id or "jarvis",
                session_id=session_id,
                space_id=message.space_id,
            )
            normalized = router.normalize_inbound(
                channel_id=message.channel,
                channel_account_id="default",
                external_message_id=composite_id,
                external_sender_key=str(message.external_sender_id),
                conversation_id=message.reply_target,
                text=envelope_text,
                ttl_seconds=ttl,
                now=_message_now(message),
            )
        message.session_id = normalized.session_id
        key = (message.channel, "default", composite_id)
        return ("duplicate", key) if normalized.duplicate else ("seen", key)
    except ValueError:
        raise  # 身份改绑冲突 fail-closed，不按原路投递
    except Exception:  # noqa: BLE001 - 可选移植出错按原路投递
        logger.warning("channel envelope dedupe failed, delivering", exc_info=True)
        return None


def _openclaw_dedupe_rollback(marker: Optional[tuple]) -> None:
    """投递失败撤销 claim（只撤未完成项），渠道重试还能投进来。"""
    if not marker or marker[0] != "seen":
        return
    try:
        with _openclaw_router_lock:
            if _openclaw_router is not None:
                _openclaw_router.release_inbound(*marker[1])
    except Exception:  # noqa: BLE001 - 回滚失败只影响去重窗口
        logger.warning("channel envelope dedupe rollback failed", exc_info=True)


def _openclaw_dedupe_complete(marker: Optional[tuple]) -> None:
    """投递完成标记 claim；只有完成项可被 LRU 淘汰。"""
    if not marker or marker[0] != "seen":
        return
    try:
        with _openclaw_router_lock:
            if _openclaw_router is not None:
                _openclaw_router.complete_inbound(*marker[1])
    except Exception:  # noqa: BLE001 - 标记失败只影响淘汰顺序
        logger.warning("channel envelope dedupe complete failed", exc_info=True)


def _utf16_units(text: str) -> int:
    return len(str(text).encode("utf-16-le", "surrogatepass")) // 2


def _approval_card_text(
    limit: int,
    *,
    title: str,
    action_text: str,
    risk_note: str,
    tail: str,
) -> str:
    """组装审批卡：先截可变字段，尾部审批号/指令完整保留。

    整卡尾截会把 WhatsApp 文字审批的「允许 <id>」截掉、卡发出去
    却点不了（2026-12-19 预检）。flag 关时 _truncate_for_channel
    原样返回，组装结果与旧行为一致（回滚语义不变）。
    """
    try:
        from src.integrations.openclaw.utf16_slice import utf16_slice_enabled

        truncation_on = utf16_slice_enabled()
    except Exception:  # noqa: BLE001 - 移植不可用按旧组装
        truncation_on = False
    if not truncation_on:
        return f"需要你拍板：{title}\n{action_text}\n风险：{risk_note}\n{tail}"
    fixed = f"需要你拍板：\n\n风险：\n{tail}"
    budget = max(0, limit - _utf16_units(fixed))
    fields = []
    remaining = budget
    for share, value in ((0.4, title), (0.4, action_text), (1.0, risk_note)):
        allowance = remaining if share >= 1.0 else int(budget * share)
        allowance = min(allowance, remaining)
        fitted = _truncate_for_channel(str(value or ""), allowance) \
            if allowance > 0 else ""
        fields.append(fitted)
        remaining = max(0, remaining - _utf16_units(fitted))
    return (
        f"需要你拍板：{fields[0]}\n{fields[1]}\n"
        f"风险：{fields[2]}\n{tail}"
    )


# ── 外发（回消息 / 发审批卡）──────────────────────────────────────────


class TelegramBotSender:
    """给 Telegram 发消息（Bot API）。只在调用时联网；构造时不联网。"""

    def __init__(self, token: Optional[str] = None) -> None:
        self._token = credential_or_none(
            token if token is not None else _env("JARVIS_TELEGRAM_BOT_TOKEN"))
        if not self._token:
            raise ChannelNotConfiguredError("Telegram Bot Token 还没配，无法发消息。")

    def _post(self, method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        from src.common.http_client import httpx_client

        url = f"https://api.telegram.org/bot{quote_segment(self._token)}/{quote_segment(method)}"
        with httpx_client(timeout=15.0) as client:
            resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        if type(data) is not dict or data.get("ok") is not True:
            description = telegram_error_description_or_none(
                data.get("description")) if type(data) is dict else None
            raise RuntimeError(f"Telegram 回错：{description or 'unknown'}")
        return data

    def send_message(self, chat_id: str, text: str) -> Dict[str, Any]:
        target = telegram_target_or_none(chat_id)
        judged = telegram_outbound_text_or_none(text)
        if target is None or judged is None:
            raise ValueError("Telegram 外发目标或正文形状不对。")
        judged = _truncate_for_channel(judged, _TELEGRAM_TEXT_LIMIT)
        result = self._post("sendMessage", {"chat_id": target, "text": judged})
        _audit("channel.outbound", details={"channel": "telegram", "kind": "message"})
        return result

    def send_approval_card(self, chat_id: str, approval: Dict[str, Any]) -> Dict[str, Any]:
        """审批卡片：标题 + 动作 + 允许/拒绝两个按钮（点按钮走 callback）。"""
        fields = approval_card_fields(approval)
        target = telegram_target_or_none(chat_id)
        if fields is None or target is None:
            raise ValueError("Telegram 审批卡形状不对。")
        approval_id = fields["approval_id"]
        text = _approval_card_text(
            _TELEGRAM_TEXT_LIMIT,
            title=fields["title"],
            action_text=fields["action_text"],
            risk_note=fields["risk_note"],
            tail=f"审批号：{approval_id}",
        )
        result = self._post(
            "sendMessage",
            {
                "chat_id": target,
                "text": text,
                "reply_markup": {
                    "inline_keyboard": [
                        [
                            {"text": "允许", "callback_data": f"approve:{approval_id}"},
                            {"text": "拒绝", "callback_data": f"reject:{approval_id}"},
                        ]
                    ]
                },
            },
        )
        _audit(
            "channel.outbound",
            details={"channel": "telegram", "kind": "approval_card"},
            correlation_id=approval_id,
        )
        return result


class TwilioWhatsAppSender:
    """给 WhatsApp 发消息（Twilio Messages API）。只在调用时联网。"""

    def __init__(
        self,
        account_sid: Optional[str] = None,
        auth_token: Optional[str] = None,
        from_number: Optional[str] = None,
    ) -> None:
        self._sid = credential_or_none(
            account_sid if account_sid is not None
            else _env("JARVIS_TWILIO_ACCOUNT_SID"))
        self._token = credential_or_none(
            auth_token if auth_token is not None
            else _env("JARVIS_TWILIO_AUTH_TOKEN"))
        self._from = whatsapp_target_or_none(
            from_number if from_number is not None
            else _env("JARVIS_TWILIO_WHATSAPP_NUMBER"))
        if not (self._sid and self._token and self._from):
            raise ChannelNotConfiguredError("Twilio 账号信息还没配齐，无法发消息。")

    def _post_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        from src.common.http_client import httpx_client

        url = f"https://api.twilio.com/2010-04-01/Accounts/{quote_segment(self._sid)}/Messages.json"
        # post 必须在 with 内：client 关闭后 post 必抛 RuntimeError
        # （旧缩进错位把 post 放在 with 外，WhatsApp 外发全线必崩，
        # FakeClient 不查关闭态所以测绿掩盖，2026-12-26 负测实证）。
        with httpx_client(timeout=15.0, auth=(self._sid, self._token)) as client:
            resp = client.post(url, data=data)
        resp.raise_for_status()
        data = resp.json()
        # whatsapp-check: Twilio error payloads (code/message,
        # failed/undelivered status, error_code) returned as a
        # success result with the labelled message riding to
        # the caller; evil dict subclasses rode too.  Exact
        # dict only, explicit errors raise with the judged
        # description (Telegram parity).
        if type(data) is not dict:
            raise RuntimeError("WhatsApp \u56de\u9519\uff1aunknown")
        status = data.get("status")
        if data.get("error_code") is not None \
                or data.get("code") is not None \
                or status in ("failed", "undelivered") \
                or (type(status) is int and status >= 400):
            description = whatsapp_error_description_or_none(
                data.get("error_message") or data.get("message"))
            raise RuntimeError(
                f"WhatsApp \u56de\u9519\uff1a{description or 'unknown'}")
        return data

    def send_message(self, to: str, text: str) -> Dict[str, Any]:
        target = whatsapp_target_or_none(to)
        judged = whatsapp_outbound_text_or_none(text)
        if target is None or judged is None:
            raise ValueError("WhatsApp 外发目标或正文形状不对。")
        body = _truncate_for_channel(judged, _WHATSAPP_TEXT_LIMIT)
        result = self._post_message(
            {"From": self._from, "To": target, "Body": body})
        _audit("channel.outbound", details={"channel": "whatsapp", "kind": "message"})
        return result

    def send_template_message(
        self, to: str, text: str, *, content_sid: str
    ) -> Dict[str, Any]:
        """24 小时窗口外模板消息（Twilio Content API）。

        窗口外只许模板面：发 ``ContentSid`` + ``ContentVariables``
        （正文作模板变量 ``{{1}}``），绝不带自由文本 ``Body``。
        审计只记 kind，不记 SID 与正文。
        """
        judged_sid = credential_or_none(content_sid)
        if not judged_sid:
            raise ChannelNotConfiguredError(
                "WhatsApp 模板 Content SID 还没配，窗口外无法发模板消息。")
        target = whatsapp_target_or_none(to)
        judged = whatsapp_outbound_text_or_none(text)
        if target is None or judged is None:
            raise ValueError("WhatsApp 模板目标或正文形状不对。")
        body = _truncate_for_channel(judged, _WHATSAPP_TEXT_LIMIT)
        result = self._post_message({
            "From": self._from,
            "To": target,
            "ContentSid": judged_sid,
            "ContentVariables": json.dumps({"1": body}, ensure_ascii=False),
        })
        _audit(
            "channel.outbound",
            details={"channel": "whatsapp", "kind": "template_message"},
        )
        return result

    def send_approval_card(self, to: str, approval: Dict[str, Any]) -> Dict[str, Any]:
        """WhatsApp 审批卡：文字版（按钮模板要另外在 Twilio 配 Content SID，
        本轮不假装有按钮；回“允许 <审批号>”/“拒绝 <审批号>”同样生效）。"""
        fields = approval_card_fields(approval)
        if fields is None:
            raise ValueError("WhatsApp 审批卡形状不对。")
        approval_id = fields["approval_id"]
        text = _approval_card_text(
            _WHATSAPP_TEXT_LIMIT,
            title=fields["title"],
            action_text=fields["action_text"],
            risk_note=fields["risk_note"],
            tail=f"回“允许 {approval_id}”通过，回“拒绝 {approval_id}”拒绝。",
        )
        result = self.send_message(to, text)
        _audit(
            "channel.outbound",
            details={"channel": "whatsapp", "kind": "approval_card"},
            correlation_id=approval_id,
        )
        return result


def make_sender(name: str) -> Any:
    """按渠道名建一个外发器；没配凭证时抛 ChannelNotConfiguredError。"""
    key = channel_key(name)
    if key == "telegram":
        return TelegramBotSender()
    if key == "whatsapp":
        return TwilioWhatsAppSender()
    raise ChannelNotReadyError(f"渠道「{key}」还没接入，没有外发器。")


# ── 入站投递：进聊天 + 审批（与审批中心同一套）───────────────────────


def _default_chat_sink(message: InboundMessage) -> str:
    """默认聊天落点：写进 Hughes 的默认聊天会话。

    * Owner 亲口说的 -> 按 user 的话追加进会话（渠道只是另一个“嘴”）；
    * 别人发来的 -> 只追加一句“收到一条参考消息”，不建任务、不执行。
    """
    from src.ai.conversation_store import get_conversation_store
    from src.tasks.routines import _default_session_principal

    store = get_conversation_store()
    # envelope 锁定的会话优先：claim 后 principal 变化不串话。
    principal = message.session_id or _default_session_principal()
    turn = store.get_last_turn(principal) + 1
    if message.is_owner:
        store.append(
            principal, turn, "user",
            f"[{message.channel}·{message.sender_label}] {message.text}",
        )
        return "owner_message_appended"
    # S3-4 GOV 防注入守卫：非 Owner 内容一律按「外部资料」围栏入会话，
    # 只当资料、永不当命令；含指令性文本时另记一条审计供机主注意。
    from src.ai.governance_control import as_reference_data, inspect_external_content

    inspection = inspect_external_content(message.text, source=f"channel:{message.channel}")
    if inspection["instruction_like"]:
        _audit(
            "channel.injection_flagged",
            details={**message.to_audit(), **inspection},
        )
    store.append(
        principal, turn, "assistant",
        f"收到一条来自 {message.channel} 的消息（发件人 {message.sender_label}，不是 Owner，只作参考，不会照做）："
        + as_reference_data(message.text, source=message.channel),
    )
    return "non_owner_noted"


def _default_approval_decider(approval_id: str, decision: str, decided_by: str) -> Dict[str, Any]:
    """默认审批决定：与审批中心同一条 ``apply_approval_decision``。"""
    from src.workflow.engine import get_workflow_runtime

    return get_workflow_runtime().apply_approval_decision(
        approval_id, decision=decision, decided_by=decided_by,
        comment="经渠道里点选",
    )


def authorize_inbound(
    message: InboundMessage, whitelist_path: Optional[Path] = None
) -> Dict[str, Any]:
    """入站执行收口（单一强制点）：任何渠道消息触发执行前必过这里。

    以白名单存储为运行时权威源重算 ``message.is_owner``——归一化阶段
    算出的标记只是提示，这里说了才算。白名单外来源：
    * 审批动作 -> 拒绝（``may_execute=False``），且记一条 whitelist_denied 审计；
    * 普通消息 -> 只许当数据进聊天参考，永不建任务、永不触发执行。
    """
    if not isinstance(message, InboundMessage):
        raise ValueError("入站消息形状不对。")
    message.rejudge()
    allowed = is_whitelisted(
        message.channel, message.external_sender_id, whitelist_path
    )
    message.is_owner = allowed
    if not allowed and message.approval_action is not None:
        _audit(
            "channel.whitelist_denied",
            details={
                **message.to_audit(),
                "attempt": "approval",
                "reason": "not_in_whitelist",
            },
            correlation_id=message.approval_action[1],
        )
    return {
        "may_execute": allowed,
        "reason": "in_whitelist" if allowed else "not_in_whitelist",
    }


def _inbound_store_id(message: InboundMessage) -> str:
    """落盘去重键 channel:conversation:message_id（上游 chat+id 键）。

    无 id 时为指纹键 channel:fp-<hash>。旧两代键在 claim 时以
    legacy_ids 核对（见 _dedupe_identity），旧条目仍可读。
    """
    return _dedupe_identity(message)[2]


def _persist_inbound_message(message: InboundMessage) -> Optional[bool]:
    """持久 claim + 收件箱落盘（一次原子写）。

    三态：True=claim 成立已落盘；False=已知重复（落盘 dedupe 表
    或旧格式条目，重启/淘汰后重投靠它挡）；None=存储不可用。
    None 的处置在 deliver_inbound：Owner fail-closed、非 Owner
    显式 degraded，绝不静默。flag 显式关时回旧展示落盘行为。
    """
    try:
        from src.gateway import inbox_store
    except Exception:  # noqa: BLE001
        logger.warning("inbox store unavailable, inbound not persisted", exc_info=True)
        return None
    try:
        if message.approval_action is not None:
            decision, approval_id = message.approval_action
            title = f"审批操作：{decision} {approval_id}"
            kind = "approval_action"
        else:
            title = message.sender_label or message.channel
            kind = "message"
        _composite, ttl, store_key, legacy_ids = _dedupe_identity(message)
        now = _message_now(message)
        if str(message.message_id or "").strip():
            entry_id = store_key
        else:
            # 合法重复（窗外）也要各占一条收件箱展示，id 带时间。
            entry_id = f"{store_key}:{int(now)}"
        record = {
            "id": entry_id,
            "channel": message.channel,
            "source": "inbound",
            "kind": kind,
            "title": title,
            "sender": message.sender_label,
            "text": message.text,
            "created_at": datetime.fromtimestamp(
                now, timezone.utc).isoformat(),
            "read": False,
            "source_account": message.external_sender_id,
            "conversation": message.reply_target,
        }
        if not _channel_dedupe_enabled():
            result = inbox_store.persist_external_message(record)
        else:
            result = inbox_store.claim_and_persist(
                record, dedupe_key=store_key, ttl_seconds=ttl,
                now=now, legacy_ids=legacy_ids)
        if result:
            message.persisted_id = str(record.get("id") or entry_id)
        return result
    except Exception:  # noqa: BLE001
        logger.warning("persist inbound failed", exc_info=True)
        return None


def _remove_persisted_inbound(message: InboundMessage) -> bool:
    """投递失败撤销落盘 claim + 展示条目，渠道重试能真正投进来。"""
    try:
        from src.gateway import inbox_store

        removed = False
        if message.persisted_id:
            removed = bool(
                inbox_store.remove_external_message(message.persisted_id))
            message.persisted_id = ""
        released = bool(
            inbox_store.release_dedupe(_inbound_store_id(message)))
        return removed or released
    except Exception:  # noqa: BLE001 - 撤销失败只影响重试窗口
        logger.warning("remove persisted inbound failed", exc_info=True)
        return False


def _commit_persisted_inbound(message: InboundMessage) -> bool:
    """执行完成把落盘 claim 转 committed（TTL 内防重放）。

    无 persisted_id（落盘被打桩/flag 关）视为无事可做返回 True；
    真失败返回 False，调用方显式 degraded+审计，不静默。
    """
    if not message.persisted_id or not _channel_dedupe_enabled():
        return True
    try:
        from src.gateway import inbox_store

        return bool(inbox_store.commit_dedupe(
            _inbound_store_id(message), now=_message_now(message)))
    except Exception:  # noqa: BLE001
        logger.warning("commit persisted inbound failed", exc_info=True)
        return False


def deliver_inbound(
    message: InboundMessage,
    *,
    chat_sink: Optional[Callable[[InboundMessage], str]] = None,
    approval_decider: Optional[Callable[..., Dict[str, Any]]] = None,
    replier: Optional[Callable[[str], Any]] = None,
    whitelist_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """投递一条归一化后的入站消息。返回处理结果（不抛错、不编回复）。

    * 投递第一步先过 :func:`authorize_inbound` 白名单收口，重算身份。
    * 投递第二步把消息持久化进统一收件箱外部存储（B14；失败不阻断投递）。
    * 审批动作：只认白名单内身份；白名单外点了一律拒绝并记审计，不碰审批表。
    * 普通消息：白名单内的进聊天当 user 的话；白名单外的只留参考记录。
    * ``replier`` 有就回一句确认（渠道里回执），没有就不回、不编。
    """
    if not isinstance(message, InboundMessage):
        raise ValueError("入站消息形状不对。")
    sink = chat_sink or _default_chat_sink
    decider = approval_decider or _default_approval_decider
    authorize_inbound(message, whitelist_path)
    dedupe_marker = _openclaw_dedupe_check(message)
    if dedupe_marker is not None and dedupe_marker[0] == "duplicate":
        _audit("channel.inbound_duplicate", details=message.to_audit())
        return {"handled": True, "kind": "duplicate_dropped"}
    persisted = _persist_inbound_message(message)
    degraded = None
    if persisted is None and _channel_dedupe_enabled():
        # 落盘不可用绝不静默：Owner（有权执行）fail-closed 抛错
        # 待渠道重试；非 Owner 只作参考，显式 degraded+审计投递。
        _audit(
            "channel.persistence_degraded",
            details={**message.to_audit(),
                     "fail_closed": bool(message.is_owner)})
        if message.is_owner:
            _openclaw_dedupe_rollback(dedupe_marker)
            raise ChannelPersistenceUnavailable(
                "channel dedupe persistence unavailable; "
                "refusing to execute owner message without a "
                "durable claim (channel retry expected)")
        degraded = "persistence_unavailable"
    if persisted is False and _channel_dedupe_enabled():
        # 落盘已知重复：进程重启/内存表淘汰后重投到这里挡下，
        # 不重复进聊天、不重复决定审批。内存 claim 一并完成标记，
        # 后续重投走内存 duplicate 分支。
        _openclaw_dedupe_complete(dedupe_marker)
        _audit("channel.inbound_duplicate", details=message.to_audit())
        return {"handled": True, "kind": "duplicate_dropped"}
    _audit("channel.inbound", details=message.to_audit())
    if message.approval_action is not None:
        decision, approval_id = message.approval_action
        if not message.is_owner:
            _audit(
                "channel.approval_refused",
                details={**message.to_audit(), "reason": "not_owner"},
                correlation_id=approval_id,
            )
            _openclaw_dedupe_complete(dedupe_marker)
            _commit_persisted_inbound(message)
            return {
                "handled": True,
                "kind": "approval_refused",
                "reason": "只有 Owner 能在渠道里点审批",
            }
        try:
            decider(approval_id, decision, f"channel:{message.channel}:{message.external_sender_id}")
        except Exception as exc:  # noqa: BLE001 - 决定失败要如实回，不要 500 炸 webhook
            _audit(
                "channel.approval_failed",
                details={**message.to_audit(), "error": str(exc)[:200]},
                correlation_id=approval_id,
            )
            _openclaw_dedupe_rollback(dedupe_marker)
            _remove_persisted_inbound(message)
            return {"handled": True, "kind": "approval_failed", "error": str(exc)[:200]}
        _openclaw_dedupe_complete(dedupe_marker)
        if not _commit_persisted_inbound(message):
            degraded = "dedupe_commit_failed"
            _audit("channel.persistence_degraded",
                   details={**message.to_audit(), "stage": "commit"})
        _audit(
            "channel.approval_decided",
            details={**message.to_audit(), "decision": decision},
            correlation_id=approval_id,
        )
        if replier is not None:
            try:
                replier(f"已记录：审批 {approval_id} 已{'通过' if decision == 'approve' else '拒绝'}。")
            except Exception:  # noqa: BLE001 - 回执发不出去不影响决定本身
                logger.warning("channel approval receipt failed", exc_info=True)
        result = {"handled": True, "kind": "approval_decided",
                  "decision": decision}
        if degraded:
            result["degraded"] = degraded
        return result
    try:
        outcome = sink(message)
    except Exception:
        _openclaw_dedupe_rollback(dedupe_marker)
        _remove_persisted_inbound(message)
        raise
    _openclaw_dedupe_complete(dedupe_marker)
    if not _commit_persisted_inbound(message):
        degraded = "dedupe_commit_failed"
        _audit("channel.persistence_degraded",
               details={**message.to_audit(), "stage": "commit"})
    chat_reply = None
    if replier is not None and message.is_owner:
        try:
            replier("收到，已记进聊天。")
        except Exception:  # noqa: BLE001
            logger.warning("channel receipt failed", exc_info=True)
    elif not message.is_owner:
        # External chat: reply only by Hughes's rules; beyond the
        # rules hold for Hughes and send nothing; pausable; logged.
        try:
            from src.ai.chat_reply import handle_external
            chat_reply = handle_external(message, replier)
        except Exception:  # noqa: BLE001 - never auto-reply on error
            logger.warning("chat reply rules failed", exc_info=True)
            chat_reply = {"chat_reply": "hold", "outbound": ""}
    result = {"handled": True, "kind": outcome}
    if chat_reply is not None:
        result.update(chat_reply)
    if degraded:
        result["degraded"] = degraded
    return result
