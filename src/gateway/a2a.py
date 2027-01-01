"""A2a：后端第二批（已批准项）的实现。

本模块集中实现 0.4.6-big 第二批后端能力，避免把 19 项改动散落到
19 个文件里。每一项都只在已有机制上接线，不重写认证/审计/备份恢复
核心；凡是“没配好、没接通、没数据”的情况一律返回老实空状态，绝不
编数字、绝不把“没检查”写成“通过”。

包含（与交卷清单一一对应）：
1.  记忆导入（JSON/Markdown）→ 主线记忆（``src/gateway/account_memory.py``）
2.  Muse Wonder 预设（在 ``src/gateway/models.py`` 里加预设，本模块只给价目说明）
3.  备份可见性＋一键恢复＋恢复演练＋异地入口（接线 ``BackupManager``）
4.  语义搜索空壳决定（旧知识脚手架空壳端点已删、脚手架本身 backend-five11 删除，见 docs）
5.  总览/小队状态推送 WebSocket 事件合同
6.  设置：语言＋时区（默认中文 / America/Tijuana）
7.  文件两人同改排队（文件级写锁）
8.  定时任务错过规则（实现在 ``src/tasks/routines.py``，本模块给规则文本）
9.  邀请链接有效期＋一次性
10. 模型失败自动换下一个＋按真实 token 的用量统计＋每月上限
11. 插件按需加载（注册表状态层）
12. 知识库/记忆主线（文档＋废弃标记）
13. 派活排队＋限流
14. 失败主动报（只推三类：做完了 / 卡住了 / 要他拍板）
15. 启动自检接口
16. 报错说人话（映射层；owner_data.py 与 local_proof.py:161 的 403 文案不动）
17. 恢复码提醒＋恢复入口（接线已有恢复码机制，不重写认证核心）
18. 多设备同步一套数据（同一账号一份数据，后到为准＋冲突留记录）
19. 每天早上 8 点推今天待办（走现有例程机制，见 ``src/tasks/routines.py``）

持久化：除记忆（主线 sqlite）、例程（routines sqlite）、用量
（account_usage sqlite）、备份（BackupManager）各自原有存储外，
本批新增的小状态（设置/通知/邀请/异地/演练记录/同步记录/上限/
插件加载状态/派活溢出队列）统一存在一份 ``a2a_state.json``
（``JARVIS_A2A_STATE_FILE`` 可覆盖，默认走数据根目录），写时用
``atomic_write_text`` + 文件锁，与 ``account_settings.py`` 同款做法。
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import queue
import re
import secrets
import shutil
import socket
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket
from pydantic import BaseModel, Field, StrictInt

from src.common.data_paths import data_dir_or_default as _data_dir
from src.common.sqlite_connection import connect_sqlite_readonly

from .account_context import deny, require_account_principal, require_write_account_principal

from src.common.markdown_structure import categorized_bullet_items
from src.common import semaphore_value as _sv
from src.common.token_value import (
    invite_role_or_raise, invite_row_clean, invite_ttl_days_or_raise,
    subject_or_none)
from src.common.mutex_value import mutex_path_key_or_none
from src.common.queue_value import (
    clean_queue_audience, judged_queue_id, judged_queue_maxsize,
    judged_queue_space_ids, judged_queue_text,
    judged_queue_timeout)
from src.common.dispatch_value import (
    clean_dispatch_item, clean_overflow, judged_cap,
    judged_dispatch_id, judged_now)
from src.common.memory_value import (
    judged_identity, judged_recall_limit, judged_recall_query,
    judged_str_list, recall_fold)
from src.common.version_value import judged_counter_version
from src.common.task_priority import (
    DEFAULT_PRIORITY, normalize_priority, priority_sort_key)
from src._time import utc_now_iso_aware as _now_iso

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

DEFAULT_LANGUAGE = "zh"
DEFAULT_TIMEZONE = "America/Tijuana"
DEFAULT_INVITE_TTL_DAYS = 7
FILE_WRITE_TIMEOUT_SECONDS = 60.0
DISPATCH_MAX_CONCURRENCY = 3
DISPATCH_MAX_QUEUE = 50

#: Muse Wonder 价目（任务书给定，写进预设提示；不是实测价目）。
WONDER_PRICING = {
    "input_per_million_tokens_usd": 4.0,
    "output_per_million_tokens_usd": 20.0,
    "cached_input_per_million_tokens_usd": 0.20,
    "note": "比 DeepSeek 贵不少；Key 由 Hughes 自己去 dev.meta.ai 申请来填。",
}

#: 推送事件合同（第 5 项；前端订阅由 B 组接线）。
PUSH_CONTRACT = {
    "endpoint": None,  # /v1/a2a/ws/status 已于 legacy 批5 删除（Hughes 批准），无 WS 推送口
    "transport": "WebSocket",
    "auth": (
        "握手必须带登录令牌：X-Jarvis-Token / X-Liuhao-Token / "
        "Authorization: Bearer 任一（浏览器端可用 ?token= 兜底）；"
        "带 Origin 时必须与 Host 同源。无令牌/跨站来源 close 1008。"
        "轮询回落口 GET /v1/dashboard/summary 同样要登录令牌（旧 /v1/a2a/overview 已于 legacy 批5 删除）。"
    ),
    "events": [
        {
            "name": "overview.snapshot",
            "when": "连接建立后立即发一次；重连后也发一次",
            "payload": {
                "type": "overview.snapshot",
                "at": "ISO 时间",
                "data": {"tasks": "对象或 null（未配好就是 null，不编）",
                         "bots": "列表（没数据就是 []）",
                         "source": "snapshot"},
            },
        },
        {
            "name": "overview.updated",
            "when": "总览状态变化时（任务/ Bot 状态变了才推，不变不推）",
            "payload": {"type": "overview.updated", "at": "ISO 时间",
                        "data": {"changed": ["变了的字段名"], "tasks": "对象或 null",
                                 "bots": "列表"}},
        },
        {
            "name": "team.snapshot",
            "when": "连接建立后立即发一次；重连后也发一次",
            "payload": {"type": "team.snapshot", "at": "ISO 时间",
                        "data": {"members": "列表（没数据就是 []）"}},
        },
        {
            "name": "team.updated",
            "when": "小队成员状态变化时",
            "payload": {"type": "team.updated", "at": "ISO 时间",
                        "data": {"changed": ["变了的字段名"], "members": "列表"}},
        },
        {
            "name": "notice",
            "when": "第 14 项的三类通知之一产生时（做完了/卡住了/要他拍板）",
            "payload": {"type": "notice", "at": "ISO 时间",
                        "data": {"kind": "done|stuck|needs_decision",
                                 "title": "人话标题", "body": "人话内容"}},
        },
    ],
    "fallback": (
        "推送断了回落轮询：客户端收到 close/error 后等 5 秒重连；"
        "重连 3 次还不通就改回每 30 秒轮询 GET /v1/dashboard/summary（摘要接口），"
        "轮询时同样只拿快照、不编数据；WebSocket 一旦恢复，停掉轮询、"
        "重新订阅并先拿一次 snapshot 再继续。心跳：客户端每 30 秒发 "
        '{"ping": true}，服务端回 {"pong": true}。'
    ),
}

# A2b 第 16 项：本批新增的推送事件（任务生命周期/审批/提醒/待办/
# Bot 干活状态；定义见 src/gateway/a2b.py 的 A2B_PUSH_EVENTS）。
# 没接好的事件不发：这里只扩合同，发送点在 a2b 里按真实状态接线。
try:
    from .a2b import A2B_PUSH_EVENTS as _A2B_PUSH_EVENTS

    PUSH_CONTRACT["events"].extend(_A2B_PUSH_EVENTS)
except Exception:  # noqa: BLE001 - a2b 未就绪时合同只含原有事件，不阻断启动
    logger.warning("a2a push contract could not extend with a2b events", exc_info=True)

#: 人话报错映射（第 16 项；只做文案映射，不改任何鉴权/网关逻辑）。
HUMAN_ERROR_MAP: List[Tuple[str, str]] = [
    ("ssrf", "连不上模型服务：先检查网络能不能上网，再检查模型 Key 填得对不对；都对还不行就换一个模型试试。"),
    ("403", "模型那边拒绝了这次请求：一般是 Key 不对、没权限或被服务方拦了，先检查 Key，再看模型服务的状态页。"),
    ("401", "模型 Key 没通过验证：请检查 Key 是不是填错了、过期了，或者复制时多带了空格。"),
    ("429", "模型那边说请求太频繁了：等一会儿再试；一直这样就是用量到了上限，去设置里看看用量。"),
    ("timeout", "模型那边响应太慢、超时了：先检查网络，网络没问题就等一下再试，或者换一个模型。"),
    ("timed out", "模型那边响应太慢、超时了：先检查网络，网络没问题就等一下再试，或者换一个模型。"),
    ("dns", "域名解析失败：网络可能断了，先检查能不能上网，再试一次。"),
    ("connection refused", "连不上模型服务：服务可能没启动或地址填错了，先检查地址和网络。"),
    ("certificate", "网络证书校验失败：可能是时间不对或网络被拦截，先检查电脑时间，再检查网络。"),
    ("empty_response", "模型回了一个空回复：再试一次；一直空就换一个模型。"),
    ("not_configured", "这个功能还没配好：先去设置里配好再用，没配好的不会假装能用。"),
    ("rate_limit", "请求太频繁了：等一会儿再试。"),
]

_MISSED_RULE_TEXT = (
    "定时任务错过规则：错过一次、且还没过下一次到点，就补做一次，运行记录里注明“补做”；"
    "过期了（已过下一次到点）或连续错过多次的，跳过并记一条“已跳过，不补做”，"
    "绝不悄悄攒一堆补做；全局暂停期间到点的也记跳过、不补跑。"
)

_STATE_ENV = "JARVIS_A2A_STATE_FILE"
_state_lock = threading.Lock()
# Invite create/status/redeem hold this across load-modify-save
# (invite-c); save_state also holds it while merging invites so a
# stale whole-state writer cannot race a redeem/create either
# (invite-check-d).  RLock: invite paths call save_state inside.
_invite_lock = threading.RLock()


# ---------------------------------------------------------------------------
# 状态文件
# ---------------------------------------------------------------------------

def _state_path() -> str:
    from ..common.data_paths import data_store_path

    return data_store_path("a2a_state.json", env_var=_STATE_ENV)


def _default_state() -> Dict[str, Any]:
    return {
        "settings": {},
        "notifications": [],
        "invites": {},
        "offsite": {"target": None, "last_triggered_at": None,
                    "last_result": None, "automatic": False},
        "drills": [],
        "sync": {},
        "caps": {},
        "plugin_load": {},
        "dispatch_overflow": [],
        "import_log": [],
        "recovery_ack": {},
    }


def load_state() -> Dict[str, Any]:
    """读状态文件；不存在/损坏时返回默认空状态（不编数据）。"""
    from ..common.atomic_write import load_json_state

    return load_json_state(_state_path(), _default_state)


def _merged_invites(caller: Any, disk: Any) -> Dict[str, Any]:
    """Invite table for a whole-state save (invite-check-d).

    Every a2a writer load-modify-saves one file; only invite
    paths held the invite lock, so a settings save loaded before
    a redeem/create resurrected the redeemed one-time link and
    deleted the new one.  Invites therefore merge with disk on
    every save: union of keys, a used row always wins, expired
    judged rows drop (create already prunes them), a legacy
    plaintext key whose digest row exists stays migrated, and
    garbage rows are preserved (stock deletion is a listed
    batch), never silently wiped by a stale/garbage caller.
    """
    caller_map = caller if type(caller) is dict else {}
    disk_map = disk if type(disk) is dict else {}

    def digest_of(key: Any) -> Optional[str]:
        if type(key) is str and 0 < len(key) <= 512:
            return hashlib.sha256(key.encode("utf-8")).hexdigest()
        return None

    def judged(row: Any) -> Optional[Dict[str, Any]]:
        clean = invite_row_clean(row)
        if clean is None:
            return None
        from src.common.expiry_value import iso_expiry_or_none
        parsed = iso_expiry_or_none(clean.get("expires_at"), 90 * 86400.0)
        if parsed is not None and time.time() > parsed.timestamp():
            return None  # expired: never valid again, prune
        return clean

    merged: Dict[str, Any] = {}
    for source, other in ((disk_map, caller_map), (caller_map, disk_map)):
        for key, row in source.items():
            if type(key) is not str:
                continue
            digest = digest_of(key)
            if digest is not None and digest != key and digest in other:
                continue  # legacy plaintext key already migrated
            clean = judged(row)
            if clean is None and invite_row_clean(row) is not None:
                merged.pop(key, None)  # judged-expired row
                continue
            existing = merged.get(key)
            if existing is None:
                merged[key] = clean if clean is not None else row
                continue
            existing_clean = judged(existing)
            if clean is not None and clean.get("used") is True:
                merged[key] = clean  # used always wins
            elif existing_clean is not None \
                    and existing_clean.get("used") is True:
                continue
            elif source is caller_map and existing_clean is not None:
                continue  # disk row is newer than a stale caller
            elif clean is not None:
                merged[key] = clean
    return merged


def save_state(state: Dict[str, Any]) -> None:
    from ..common.atomic_write import save_json_state

    with _invite_lock:
        if type(state) is dict:
            try:
                disk = load_state()
            except Exception:
                disk = {}
            disk_invites = disk.get("invites") if type(disk) is dict else None
            state = {**state, "invites": _merged_invites(
                state.get("invites"), disk_invites)}
        save_json_state(
            _state_path(), state, lock=_state_lock, description="A2a 状态"
        )


_ORIGINAL_LOAD_STATE = load_state


class NoticeStateCorruptError(RuntimeError):
    """通知状态文件损坏：读数必须报故障，绝不装成未读 0。"""


def _load_notice_state() -> Dict[str, Any]:
    """通知面严格读：文件不存在=空；存在但损坏/形状不对=抛错。

    通用 ``load_state`` 损坏回默认空状态（设置类可重建），但通知
    未读数回 0 会把故障伪装成「没事」，且 push/ack 随后 save 还
    会把损坏文件整份覆盖、真通知全丢。故通知读写一律走本严格
    读：损坏时先停、先报，不读不写。
    """
    if load_state is not _ORIGINAL_LOAD_STATE:
        # load_state 接缝被替换（测试内存态/备用后端）：以它为准，
        # 只做形状校验，不绕过它直读文件。
        raw = load_state()
        if type(raw) is not dict:
            raise NoticeStateCorruptError("通知状态格式不对，拒绝读写")
        merged = _default_state()
        merged.update(raw)
        notices = merged.get("notifications")
        if type(notices) is not list or len(notices) > 10000 or not all(
                type(item) is dict for item in notices):
            raise NoticeStateCorruptError("通知记录格式不对，拒绝读写")
        return merged
    path = Path(_state_path())
    if path.is_symlink():
        raise NoticeStateCorruptError("通知状态文件是符号链接，拒绝读写")
    if not path.is_file():
        return _default_state()
    try:
        # Bounded strict read: duplicate keys must not swap the
        # notifications list last-wins, NaN must not ride, and an
        # oversized file must not be read whole into memory
        # (notification-check 2026-12-27).
        with path.open("rb") as handle:
            blob = handle.read(16 * 1024 * 1024 + 1)
        if len(blob) > 16 * 1024 * 1024:
            raise NoticeStateCorruptError("通知状态文件过大，拒绝读写")
        from src.common.atomic_value import strict_json_loads

        ok, raw = strict_json_loads(blob.decode("utf-8"))
        if not ok:
            raise NoticeStateCorruptError("通知状态文件损坏，拒绝读写")
    except NoticeStateCorruptError:
        raise
    except (OSError, UnicodeDecodeError) as exc:
        raise NoticeStateCorruptError(
            f"通知状态文件损坏，拒绝读写：{type(exc).__name__}") from exc
    if type(raw) is not dict:
        raise NoticeStateCorruptError("通知状态文件格式不对，拒绝读写")
    merged = _default_state()
    merged.update(raw)
    notices = merged.get("notifications")
    if type(notices) is not list or len(notices) > 10000 or not all(
            type(item) is dict for item in notices):
        raise NoticeStateCorruptError("通知记录格式不对，拒绝读写")
    return merged


# ---------------------------------------------------------------------------
# 第 6 项：语言＋时区设置
# ---------------------------------------------------------------------------
# 通知已读 + 主题多设备同步（2026-11-15）：已读键与主题按账号存在
# settings 里，换设备拉 GET 就能看到同一份；localStorage 只留作离线缓存。
# 每个账号一份，子账号各存各的；读/写都走 _principal，不改任何权限。
_READ_KEYS_LIMIT = 800
_READ_KEY_MAX_LEN = 512


class SettingsConflictError(ValueError):
    """乐观锁冲突：调用方带的 expected_version 已不是最新，这次没写进去。

    调用方不要谎报“已同步”：拿回 current（最新的一份）合并/重做一次。
    """

    def __init__(self, current: Dict[str, Any]):
        super().__init__("设置已被另一台设备改过（版本变了），这次没写进去")
        self.current = current


def _clean_read_keys(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    keys = [str(k) for k in value if isinstance(k, str) and str(k).strip()]
    return [k[:_READ_KEY_MAX_LEN] for k in keys[-_READ_KEYS_LIMIT:]]


def _valid_timezone(name: str) -> bool:
    """时区名合法性归 stdlib ``zoneinfo`` 唯一判定（与 routines
    ``resolve_timezone`` 同权威、tzdata 已在锁）；手写白名单/正则
    判 IANA 名必漏必错，不再另写一套。"""
    try:
        from zoneinfo import ZoneInfo

        ZoneInfo(name)
    except Exception:  # noqa: BLE001 - 不认识的时区名一律不合法
        return False
    return True


def _ui_language(value: Any) -> str:
    from src.common.locale_value import ui_language_or_default

    return ui_language_or_default(value)


def _settings_bool(value: Any) -> bool:
    """Stored settings flag via bool_value sole authority.

    bool-check-b: bool("false") read daily-digest/cost-routing
    ON after the owner turned them off.
    """
    from src.common.bool_value import parse_bool

    return parse_bool(value, True)


def _settings_bool_write(value: Any) -> bool:
    from src.common.bool_value import parse_bool_or_none

    parsed = parse_bool_or_none(value)
    if parsed is None:
        raise ValueError("开关必须是真假值")
    return parsed


def get_account_settings(account_id: str) -> Dict[str, Any]:
    """账号设置；没存过就返回默认值（语言中文、时区 America/Tijuana）。

    theme 没设过返回 None（前端按设备形态默认，不谎称用户选过）；
    version/updated_at 是同步用的版本号与最后写入时间。
    """
    stored = load_state().get("settings", {}).get(str(account_id) or "", {})
    theme = stored.get("theme")
    stored_tz = str(stored.get("timezone") or DEFAULT_TIMEZONE)
    return {
        # 存量坏语言（任意字符串/非字符串）回落默认，与时区/主题同口径
        # （locale-sweep 2026-12-26，locale_value 唯一判定）。
        "language": _ui_language(stored.get("language")),
        # 存量坏时区（写入校验上线前落盘的任意字符串）回落默认，
        # 不把会让下游 ZoneInfo 崩掉的值继续往外递。
        "timezone": stored_tz if _valid_timezone(stored_tz) else DEFAULT_TIMEZONE,
        "daily_digest_enabled": _settings_bool(stored.get("daily_digest_enabled", True)),
        "cost_routing_enabled": _settings_bool(stored.get("cost_routing_enabled", True)),
        "theme": theme if theme in ("light", "dark") else None,
        "notifications_read": _clean_read_keys(stored.get("notifications_read")),
        "version": judged_counter_version(
            stored.get("version")) or 0,
        "updated_at": stored.get("updated_at"),
    }


def set_account_settings(account_id: str, **fields: Any) -> Dict[str, Any]:
    state = load_state()
    current = dict(state.get("settings", {}).get(str(account_id) or "", {}))
    # 乐观锁：带了 expected_version 且对不上，说明另一台设备先写了——
    # 这次一个字段都不写，调用方拿 current 回去合并/重做，别谎报已同步。
    expected = fields.get("expected_version")
    if expected is not None:
        # version-check-c: 垃圾 expected（0.9 截断/bool/串）绝不
        # 强转放行乐观锁；存量垃圾版本同样冲突，不静默覆盖。
        judged_expected = judged_counter_version(expected)
        if judged_expected is None:
            raise ValueError("expected_version 必须是整数版本号")
        if judged_counter_version(current.get("version")) != judged_expected \
                and not (current.get("version") is None
                         and judged_expected == 0):
            raise SettingsConflictError(get_account_settings(account_id))
    if "language" in fields and fields["language"] is not None:
        from src.common.locale_value import ui_language_or_none

        lang = ui_language_or_none(fields["language"])
        if lang is None:
            raise ValueError("语言只支持 zh（中文）或 en（英文）")
        current["language"] = lang
    if "timezone" in fields and fields["timezone"] is not None:
        tz_name = str(fields["timezone"]).strip() or DEFAULT_TIMEZONE
        if not _valid_timezone(tz_name):
            raise ValueError(
                "时区看不懂：请用 IANA 时区名（例如 Asia/Shanghai、America/Tijuana）"
            )
        current["timezone"] = tz_name
    if "daily_digest_enabled" in fields and fields["daily_digest_enabled"] is not None:
        current["daily_digest_enabled"] = _settings_bool_write(
            fields["daily_digest_enabled"])
    if "cost_routing_enabled" in fields and fields["cost_routing_enabled"] is not None:
        # 第二季 V9 成本智能路由开关；第三季 S3-1 起默认开（未设置时
        # get_account_settings 返回 True）。这里只写机主显式传入的值：
        # 显式关（False）存量必须被尊重，不得被默认开覆盖。
        current["cost_routing_enabled"] = _settings_bool_write(
            fields["cost_routing_enabled"])
    if "theme" in fields:
        # None = 清掉手动主题（回到跟随形态）；其它值只认 light/dark。
        if fields["theme"] is None:
            current.pop("theme", None)
        elif str(fields["theme"]) in ("light", "dark"):
            current["theme"] = str(fields["theme"])
        else:
            raise ValueError("主题只支持 light（浅色）或 dark（深色）")
    if "notifications_read" in fields and fields["notifications_read"] is not None:
        if not isinstance(fields["notifications_read"], list):
            raise ValueError("notifications_read 必须是一个列表")
        current["notifications_read"] = _clean_read_keys(fields["notifications_read"])
    current["version"] = (
        judged_counter_version(current.get("version")) or 0) + 1
    current["updated_at"] = _now_iso()
    state.setdefault("settings", {})[str(account_id)] = current
    save_state(state)
    return get_account_settings(account_id)


# ---------------------------------------------------------------------------
# 第 1 项：记忆导入
# ---------------------------------------------------------------------------

def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def parse_memory_import(content: bytes, filename: str = "") -> Tuple[List[Dict[str, Any]], str, List[str]]:
    """解析记忆导入文件，支持 JSON 与 Markdown 两种格式。

    JSON：``[{"text": "...", "source": "...", "tags": [...]}]``，
    或 ``{"entries": [...]}`` / ``{"memories": [...]}``；``content`` 可作
    ``text`` 的别名。Markdown：``# 标题`` / ``- 条目`` / ``* 条目`` 每行
    一条记忆，标题行记为分类标签。返回 (条目, 格式, 错误)。
    """
    errors: List[str] = []
    text = content.decode("utf-8", errors="replace")
    name = (filename or "").lower()
    if name.endswith(".json") or text.lstrip().startswith(("{", "[")):
        try:
            data = json.loads(text)
        except ValueError as exc:
            return [], "json", [f"JSON 解析失败：{exc}"]
        items = data.get("entries", data.get("memories", data)) if isinstance(data, dict) else data
        if not isinstance(items, list):
            return [], "json", ["JSON 里没有找到条目列表（要的是一个列表，或带 entries/memories 的对象）"]
        if len(items) > 10000:
            errors.append("条目超过 10000 条上限，只导入前 10000 条")
            items = items[:10000]
        entries: List[Dict[str, Any]] = []
        for idx, item in enumerate(items):
            if isinstance(item, str):
                if len(item.strip()) > 100000:
                    errors.append(f"第 {idx + 1} 条正文过长，已跳过")
                    continue
                entries.append({"text": item, "source": "import", "tags": []})
                continue
            if not isinstance(item, dict):
                errors.append(f"第 {idx + 1} 条不是对象，已跳过")
                continue
            body = str(item.get("text") or item.get("content") or "").strip()
            if not body:
                errors.append(f"第 {idx + 1} 条没有内容，已跳过")
                continue
            if len(body) > 100000:
                errors.append(f"第 {idx + 1} 条正文过长，已跳过")
                continue
            raw_tags = item.get("tags") if isinstance(
                item.get("tags"), list) else []
            entries.append({
                "text": body,
                "source": str(item.get("source") or "import")[:64],
                "tags": [str(t)[:256] for t in raw_tags[:50]
                         if str(t).strip()],
                # memory-sweep2: 此前 parse 丢弃 space_id，导入侧
                # Space 成员门在 a2a 路径恒不触发、只能靠标签推导。
                "space_id": str(item.get("space_id") or "").strip()[:128],
            })
        return entries, "json", errors
    # Markdown 结构（标题分类/无序条目）唯一权威：
    # src.common.markdown_structure（markdown-it-py CommonMark），
    # 围栏内 #/- 不冒充、行内标记去净。
    entries = [
        {"text": body, "source": "import",
         "tags": [category[:256]] if category else []}
        for category, body in categorized_bullet_items(text)
        if len(body) <= 100000
    ][:10000]
    if not entries:
        errors.append("Markdown 里没有找到可导入的条目（用“- 内容”每行一条，# 标题可作分类）")
    return entries, "markdown", errors


def dedup_entries(
    new_entries: Sequence[Dict[str, Any]],
    existing_texts: Sequence[str],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """按正文归一化去重：已有的跳过并记为重复，不静默丢弃（调用方会报数）。"""
    seen = {_normalize_text(t) for t in existing_texts if _normalize_text(t)}
    to_add, duplicates = [], []
    for entry in new_entries:
        key = _normalize_text(entry.get("text", ""))
        if not key:
            continue
        if key in seen:
            duplicates.append(entry)
        else:
            seen.add(key)
            to_add.append(entry)
    return to_add, duplicates


def import_memories(
    content: bytes,
    filename: str,
    owner: str,
    *,
    existing_texts: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """导入记忆到主线记忆（account_memory sqlite），返回真实计数。

    去重依据是主线记忆里已有的正文；导入的条目 ``source="import"``。
    """
    from .account_memory import _query_entries  # 内部查询：只读已有正文做去重

    entries, fmt, errors = parse_memory_import(content, filename)
    if existing_texts is None:
        try:
            existing_texts = [e.get("text", "") for e in _query_entries((str(owner),), "")]
        except Exception:  # noqa: BLE001 - 读不到已有记忆时按“无重复”处理并如实记错
            existing_texts = []
            errors.append("读已有记忆失败，本次未做去重（导入仍继续）")
    to_add, duplicates = dedup_entries(entries, list(existing_texts))
    from .account_memory import record_entry_for_owner
    from .space_guard import entity_space_member_ok, principal_is_root

    # Space 门（memory-system-next）：导入文件自报 space_id 不作数，
    # owner 是该 Space 成员（或 root）才落回该 Space；否则降
    # global_legacy 并计数，绝不把记忆种进他人 Space。
    is_root = principal_is_root(str(owner))
    space_downgraded = 0
    added_ids: List[str] = []
    for entry in to_add:
        claimed_space = str(entry.get("space_id") or "").strip()[:128]
        space_id = claimed_space or None
        if claimed_space and not entity_space_member_ok(
                str(owner), claimed_space, is_root=is_root):
            # 显式 '' 阻断 bot:/employee: 标签再推导回该 Space。
            space_id = ""
            space_downgraded += 1
        record = record_entry_for_owner(
            str(owner), entry["text"], source=entry.get("source") or "import",
            tags=entry.get("tags") or [],
            space_id=space_id,
        )
        added_ids.append(str(record["id"]))
    result = {
        "format": fmt,
        "found": len(entries),
        "imported": len(added_ids),
        "duplicates_skipped": len(duplicates),
        "space_downgraded": space_downgraded,
        "errors": errors,
        "imported_ids": added_ids,
    }
    state = load_state()
    state.setdefault("import_log", []).append(
        {"at": _now_iso(), "owner": str(owner), "filename": filename, **{k: v for k, v in result.items() if k != "imported_ids"}}
    )
    save_state(state)
    return result


def recall_memories(owner: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """聊天时调记忆：主线记忆里按关键词命中计分，返回最相关的几条。

    没命中就是空列表，不编内容；调用方（聊天）把结果拼进上下文时要标明
    来源是“记忆”，不要假装是模型现想的。
    """
    from .account_memory import _query_entries

    # recall-check 20261228: garbage owner/query/limit never
    # crash or str()-ify into an identity; shadow spellings of
    # the query match the bare text; duplicate query tokens
    # never inflate the score.
    judged_owner = judged_identity(owner)
    judged_query = judged_recall_query(query)
    limit = judged_recall_limit(limit, default=5, cap=1000)
    if judged_owner is None or judged_query is None or limit == 0:
        return []
    folded_query = recall_fold(judged_query)
    tokens = {t for t in re.split(r"\W+", folded_query) if len(t) > 1}
    try:
        entries = _query_entries((judged_owner,), "")
    except Exception:  # noqa: BLE001
        return []
    scored: List[Tuple[int, Dict[str, Any]]] = []
    seen_ids = set()
    for entry in entries[:10000]:
        if type(entry) is not dict or entry.get("id") in seen_ids:
            continue
        seen_ids.add(entry.get("id"))
        hay = recall_fold(
            (entry.get("text") if type(entry.get("text")) is str else "")
            + " " + " ".join(judged_str_list(entry.get("tags")))
        )
        score = sum(1 for t in tokens if t in hay)
        if folded_query and folded_query in hay:
            score += 2
        if score:
            scored.append((score, entry))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [entry for _, entry in scored[:limit]]


# ---------------------------------------------------------------------------
# 第 14 项：只报三类结果的通知
# ---------------------------------------------------------------------------

NOTICE_KINDS = ("done", "stuck", "needs_decision", "budget")

#: H2：通知 kind -> 高级设置通知偏好事件名（发送过滤口径）。
_NOTICE_KIND_EVENT = {
    "done": "completed",
    "stuck": "blocked",
    "needs_decision": "approval",
    "budget": "budget",
}


def _notice_filtered_by_preference(owner: str, bot_id: str, event: str) -> bool:
    """员工通知偏好关掉该事件时过滤发送。查不到员工/读配置失败
    时放行（通知宁可多发不可因配置读不到而丢）。"""
    if not bot_id or not event:
        return False
    try:
        from ..workbench.advanced_config import notification_allowed
        from ..workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot([str(owner)], str(bot_id))
        if bot is None:
            return False
        return not notification_allowed(bot.get("advanced_config"), event)
    except Exception:  # noqa: BLE001 - 偏好读不到不丢通知
        logger.warning("notice preference lookup failed: %s", bot_id, exc_info=True)
        return False


def push_notice(kind: str, title: str, body: str, *, owner: str = "",
                bot_id: str = "", event: str = "") -> Dict[str, Any]:
    """记一条结果级通知。只允许四类：做完了 / 卡住了 / 要他拍板 /
    预算软提醒（H2）。

    带 bot_id 时按该员工高级设置的通知偏好过滤：关掉的事件不记
    通知、不推送，返回 suppressed 标记（不是发送失败）。
    """
    if type(kind) is not str or kind not in NOTICE_KINDS:
        raise ValueError(f"通知只分四类：{', '.join(NOTICE_KINDS)}，不推过程流水")
    from src.common.notify_value import (
        NOTICE_STORE_MAX,
        notice_body_or_none,
        notice_owner_or_none,
        notice_title_or_none,
    )

    clean_title = notice_title_or_none(title)
    clean_body = notice_body_or_none(body)
    clean_owner = notice_owner_or_none(owner)
    clean_bot = notice_owner_or_none(bot_id)
    if clean_title is None or clean_body is None \
            or clean_owner is None or clean_bot is None:
        raise ValueError("通知标题/正文/归属格式不对，拒绝记录")
    # 未知事件不原样落盘：读作 kind 的事件（偏好过滤口径不变）。
    resolved_event = event if type(event) is str \
        and event in _NOTICE_KIND_EVENT.values() \
        else _NOTICE_KIND_EVENT.get(kind, "")
    if _notice_filtered_by_preference(clean_owner, clean_bot, resolved_event):
        return {
            "id": None, "kind": kind, "title": clean_title,
            "body": clean_body, "owner": clean_owner, "bot_id": clean_bot,
            "event": resolved_event, "suppressed": True,
            "suppressed_reason": "notification_preference_off",
        }
    notice = {
        "id": str(uuid.uuid4()),
        "kind": kind,
        "title": clean_title,
        "body": clean_body,
        "owner": clean_owner,
        "bot_id": clean_bot,
        "event": resolved_event,
        "created_at": _now_iso(),
        "acked": False,
    }
    state = _load_notice_state()
    items = state.setdefault("notifications", [])
    items.append(notice)
    # 存量封顶：已确认的最旧先走，仍超才走最旧未确认，状态文件
    # 不无限涨（notify-check）。
    while len(items) > NOTICE_STORE_MAX:
        drop = next((i for i, n in enumerate(items)
                     if n.get("acked") is True), 0)
        items.pop(drop)
    save_state(state)
    try:
        publish_push("notice", {"type": "notice", "at": notice["created_at"], "data": notice})
    except Exception:  # noqa: BLE001 - 推送失败不影响记通知
        logger.warning("push notice failed", exc_info=True)
    return notice


def report_done(what: str, where: str, *, owner: str = "",
                bot_id: str = "") -> Dict[str, Any]:
    if type(what) is not str or type(where) is not str:
        raise ValueError("通知文案格式不对，拒绝记录")
    return push_notice("done", f"搞定了：{what}", f"结果在{where}。",
                       owner=owner, bot_id=bot_id)


def report_stuck(where: str, missing: str, *, owner: str = "",
                 bot_id: str = "") -> Dict[str, Any]:
    if type(where) is not str or type(missing) is not str:
        raise ValueError("通知文案格式不对，拒绝记录")
    return push_notice("stuck", f"卡住了：{where}", f"缺的是：{missing}。",
                       owner=owner, bot_id=bot_id)


def report_needs_decision(what: str, *, owner: str = "",
                          bot_id: str = "") -> Dict[str, Any]:
    if type(what) is not str:
        raise ValueError("通知文案格式不对，拒绝记录")
    return push_notice("needs_decision", "要你拍板", what,
                       owner=owner, bot_id=bot_id)


def _judged_notice_id(notice: Any) -> Any:
    """Canonical stored notice id, else None (notify-check b)."""
    if type(notice) is not dict:
        return None
    from src.common.notify_value import notice_id_or_none

    return notice_id_or_none(notice.get("id"))


def _notice_belongs_to(notice: Dict[str, Any], owner: str,
                       is_root: bool) -> bool:
    """通知归属唯一判定：有主只归本人；无主旧通知只归 root。

    无主通知此前对所有人可见、ack-all 还会被任何人顺手确认——
    共享即泄漏+抹除。root 也只见自己+无主，不见他人通知。
    """
    if type(notice) is not dict:
        return False
    # Judged identity both sides: a shadow-spelled stored
    # owner was invisible to its real owner, and a garbage
    # stored owner belongs to nobody -- never root by
    # falling through to ownerless (notify-check b).
    from src.common.notify_value import notice_owner_or_none

    raw_owner = notice.get("owner")
    notice_owner = notice_owner_or_none(raw_owner)
    if notice_owner:
        return notice_owner_or_none(owner) == notice_owner
    if notice_owner is None and type(raw_owner) is str \
            and raw_owner.strip():
        # Garbage string identity: nobody's, not ownerless.
        # Non-string/blank stays ownerless legacy (root only,
        # notify-check 20261226 contract).
        return False
    return is_root is True


def _notice_out(notice: Dict[str, Any]) -> Dict[str, Any]:
    """对外形状：存量坏类型读空/未确认，不把容器原样送出。"""
    from src.common.notify_value import notice_acked, notice_text_or_empty

    # Whitelist only: tampered extra fields (api_key etc.) must
    # never ride outward (notification-check 2026-12-27).
    if type(notice) is not dict:
        notice = {}
    out = {}
    for field in ("id", "kind", "title", "body", "owner", "bot_id",
                  "event", "created_at"):
        out[field] = notice_text_or_empty(notice.get(field))
    out["acked"] = notice_acked(notice.get("acked"))
    return out


def list_notices(owner: str = "", *, only_unacked: bool = False,
                 is_root: bool = False) -> List[Dict[str, Any]]:
    from src.common.notify_value import notice_acked

    stored = _load_notice_state().get("notifications", [])
    # Latest 1000 belonging, not latest 1000 stored: a garbage
    # newest prefix hid older real notices (notify-check b).
    items = []
    for notice in reversed(stored):
        if _notice_belongs_to(notice, owner, is_root):
            items.append(notice)
            if len(items) >= 1000:
                break
    if only_unacked:
        items = [n for n in items if not notice_acked(n.get("acked"))]
    # 存量通知 created_at 可能混型（数值 epoch vs ISO 串），str 归一
    # 防 sorted 混型崩；id 作同刻 tiebreaker 保确定序。
    ordered = sorted(
        items,
        key=lambda n: (
            n.get("created_at") if type(n.get("created_at")) is str
            and len(n.get("created_at")) <= 128 else "",
            n.get("id") if type(n.get("id")) is str else ""),
        reverse=True)
    return [_notice_out(n) for n in ordered]


def ack_notice(notice_id: str) -> bool:
    from src.common.notify_value import notice_id_or_none

    wanted = notice_id_or_none(notice_id)
    if wanted is None:
        return False
    state = _load_notice_state()
    for notice in state.get("notifications", []):
        if notice_id_or_none(notice.get("id")) == wanted:
            notice["acked"] = True
            save_state(state)
            return True
    return False


def delete_notice(notice_id: str) -> bool:
    """E6 568 通知删除：从通知记录中移除一条（不存在返回 False）。

    只删第一条同 id：存量重复 id 时不顺手删掉他人同 id 通知
    （端点归属判定看的也是第一条，两口径一致）。
    """
    from src.common.notify_value import notice_id_or_none

    wanted = notice_id_or_none(notice_id)
    if wanted is None:
        return False
    state = _load_notice_state()
    items = state.get("notifications", [])
    for index, notice in enumerate(items):
        if notice_id_or_none(notice.get("id")) == wanted:
            items.pop(index)
            save_state(state)
            return True
    return False


def ack_all_notices(owner: str = "", *, is_root: bool = False) -> int:
    """E6 569 通知全部已读：只确认自己的（root 另含无主），返回条数。

    绝不顺手确认他人通知；owner 为空且非 root 时一条不动。
    """
    from src.common.notify_value import notice_acked

    state = _load_notice_state()
    count = 0
    for notice in state.get("notifications", []):
        if not _notice_belongs_to(notice, owner, is_root):
            continue
        if not notice_acked(notice.get("acked")):
            notice["acked"] = True
            count += 1
    if count:
        save_state(state)
    return count


# ---------------------------------------------------------------------------
# 第 5 项：推送（WebSocket 事件合同）
# ---------------------------------------------------------------------------

#: 每个订阅者的队列上限。状态推送是「最新为准」语义：慢/恶意订阅者
#: 积压到上限后丢最旧的、保最新的，内存有界，绝不无限涨。
PUSH_QUEUE_MAXSIZE = 100


class PushHubBusyError(RuntimeError):
    """订阅者已满：快速失败可重试，不向总线注册新订阅者。"""

    retryable = True
    code = "push_subscribers_busy"


def _push_max_subscribers() -> int:
    # I/J v75 探针：200 个订阅者全准入，每条发布扇出走全部
    # handler 且各占一条有界队列，订阅面本身无界。env 垃圾回默认。
    raw = (os.environ.get("JARVIS_PUSH_MAX_SUBSCRIBERS") or "").strip()
    try:
        value = int(raw) if raw else 256
    except ValueError:
        value = 256
    return max(1, min(8192, value))


def _file_write_max_waiters() -> int:
    # I/J v75 探针：同文件 20 个写等待者全准入各占一线程等满
    # 超时。全局等待者有界，满员快速失败不执行 writer。
    raw = (os.environ.get("JARVIS_FILE_WRITE_MAX_WAITERS") or "").strip()
    try:
        value = int(raw) if raw else 64
    except ValueError:
        value = 64
    return max(1, min(4096, value))


class PushHub:
    """推送门面（B22 单传输）：发布/订阅/快照全走内核 EventBus，
    本类不再自持订阅注册表与快照槽——事件以 ``push.<type>`` 进
    唯一总线（历史/死信/生命周期门同源），快照 pin 在总线槽位，
    每连接的有界队列只是投递缓冲。``bus`` 可注入（测试隔离），
    生产默认全局总线。

    进程内推送：总览/小队状态变化时发布，WS 连接订阅。

    只有“状态变了”才推；没变化不推空心跳之外的东西。断线后客户端按
    ``PUSH_CONTRACT["fallback"]`` 回落轮询，再连上先拿 snapshot。

    受众过滤（backend-five21）：事件打 owner/Space 标记
    （``_audience``，只在进程内队列/快照槽里，外发前剥除），
    投递/重放/轮询按订阅者可见 Space 过滤——判定收敛
    ``space_guard.viewer_visible_space_ids`` /
    ``agent_space_member_ok`` 单权威，不造第二判定：

    - owner 标记事件（总览/小队快照、通知、Bot 状态、预算）只给
      owner 本人（且其标记 Space 仍在本人可见清单内，被移出后
      旧快照不回放）与 root；祖先非成员、同 Space 另一成员都
      拿不到他人的计数/成员名，快照按 owner 分槽不互相覆盖。
    - 只有 Space/Bot 标记的事件（任务/审批生命周期）只给该
      Space 成员与 root；未绑 Space 的 Bot 事件不广播给成员。
    - 无标记事件只给 root 与进程内订阅者（``viewer=None``；
      avatar 适配层已收为内核 push.* 单订阅，不再订本队列），
      任一已认证成员不再全集接收。
    """

    def __init__(self, maxsize: int = PUSH_QUEUE_MAXSIZE,
                 bus: Any = None) -> None:
        # 上限判定归 queue_value 唯一权威：垃圾读默认 100，
        # 10^9 钳 10000，绝不崩构造/无界积压。
        self._maxsize = judged_queue_maxsize(maxsize)
        # 注入 bus（测试隔离）固定用注入的；默认 hub 不在 import 时
        # 绑死当时的全局 bus——网关 lifespan shutdown 会停掉内核
        # 单例、重启后 get_event_bus() 是新实例，绑死旧实例的 hub
        # 之后每次 publish 都撞 "event bus is stopped"（CI shard
        # paperclip budget 6 例同根）。默认形态每次现取当前单例。
        self._injected_bus = bus
        self._lock = threading.Lock()
        # queue -> bus subscription id (delivery buffers only; the
        # subscriber registry itself is the bus's).
        self._subs: Dict[int, Tuple["queue.Queue[Dict[str, Any]]", str, Any]] = {}

    @property
    def _bus(self) -> Any:
        if self._injected_bus is not None:
            return self._injected_bus
        from src.kernels.event import get_event_bus

        return get_event_bus()

    @staticmethod
    def _stripped(event: Dict[str, Any]) -> Dict[str, Any]:
        """外发形状：剥除进程内受众标记。"""
        return {k: v for k, v in event.items() if k != "_audience"}

    def event_visible(self, event: Dict[str, Any], viewer: Any) -> bool:
        """事件对订阅者是否可见（投递/重放/轮询/发送时共用）。

        viewer=None 是进程内可信订阅者；root
        不限域；其余按受众标记 + space_guard 单权威判定，判定
        故障 fail-closed。成员资格每次现查：连接期间被移出
        Space 后，排队中的旧事件发送时复核同样被拦。"""
        if not isinstance(event, dict):
            return False
        if viewer is None or getattr(viewer, "is_root", False) is True:
            return True
        # 受众清洗归 queue_value：容器身份绝不 repr、裸串
        # space_ids 绝不逐字拆，篡改受众 fail-closed。
        audience = clean_queue_audience(event.get("_audience"))
        owner = audience["owner"]
        space_ids = audience["space_ids"]
        bot_id = audience["bot_id"]
        if not owner and not space_ids and not bot_id:
            return False
        principal = judged_queue_id(getattr(viewer, "principal", ""))
        if not principal:
            return False
        try:
            from .space_guard import (agent_space_member_ok,
                                      viewer_visible_space_ids)

            if owner:
                if principal != owner:
                    return False
            elif space_ids:
                visible = viewer_visible_space_ids(viewer)
                if visible is None:
                    return True
                if not set(space_ids) <= set(visible):
                    return False
            elif bot_id:
                # 只有 Bot 标记：须是该 Bot 绑定 Space 的成员；
                # 未绑 Space 的 legacy Bot 事件不广播给成员。
                from ..company_space import get_company_space_store

                binding = get_company_space_store().bot_binding(bot_id)
                if not binding:
                    return False
                if not agent_space_member_ok(principal, bot_id):
                    return False
                return True
            else:
                return False
            if space_ids:
                visible = viewer_visible_space_ids(viewer)
                if visible is not None and not set(space_ids) <= set(visible):
                    return False
            if bot_id and not agent_space_member_ok(principal, bot_id):
                return False
            return True
        except Exception:  # noqa: BLE001 - fail-closed
            return False

    @staticmethod
    def _to_push_event(bus_event: Any) -> Optional[Dict[str, Any]]:
        """Kernel Event -> push dict; non-push channel events -> None."""
        metadata = getattr(bus_event, "metadata", None)
        if not isinstance(metadata, dict):
            return None
        push_type = judged_queue_text(metadata.get("push_type"), 128)
        if not push_type:
            return None
        data = getattr(bus_event, "data", None)
        event: Dict[str, Any] = {
            "type": push_type,
            "at": judged_queue_text(metadata.get("push_at"), 64),
            "data": data if isinstance(data, dict) else {},
        }
        audience = clean_queue_audience(metadata.get("audience"))
        if audience["owner"] or audience["space_ids"] or audience["bot_id"]:
            event["_audience"] = audience
        return event

    def subscribe(self, viewer: Any = None) -> "queue.Queue[Dict[str, Any]]":
        # 篡改后的上限订阅时复判，NaN 绝不解绑队列。
        self._maxsize = judged_queue_maxsize(self._maxsize)
        q: queue.Queue[Dict[str, Any]] = queue.Queue(maxsize=self._maxsize)

        def _handler(bus_event: Any) -> None:
            event = self._to_push_event(bus_event)
            if event is None or not self.event_visible(event, viewer):
                return
            try:
                q.put_nowait(event)
            except queue.Full:
                # 满了丢最旧的一条再放新的：状态以最新为准，慢订阅者
                # 只会跳过中间态，不会把内存拖到无界。
                try:
                    q.get_nowait()
                except queue.Empty:
                    pass
                try:
                    q.put_nowait(event)
                except queue.Full:
                    pass

        bus = self._bus
        # 准入先于向总线注册：锁内预留槽位防并发订阅竞过上限，
        # 满员快速失败且总线不留半截订阅；注册失败回滚预留。
        with self._lock:
            if _push_max_subscribers() <= len(self._subs):
                raise PushHubBusyError(
                    "推送订阅者已满，稍后再连。")
            self._subs[id(q)] = (q, "", bus)
        try:
            sub_id = bus.subscribe("*", _handler)
        except BaseException:
            with self._lock:
                self._subs.pop(id(q), None)
            raise
        with self._lock:
            if id(q) in self._subs:
                self._subs[id(q)] = (q, sub_id, bus)
            else:
                # 预留期间被退订：不复活订阅，立即向总线注销。
                import contextlib

                with contextlib.suppress(Exception):
                    bus.unsubscribe(sub_id)
                raise PushHubBusyError("推送订阅已取消，稍后再连。")
        # 只重放快照（overview/team snapshot）：刚连上要先知道当前状态。
        # notice / updated 是瞬时事件，重放旧的会让客户端看到过时的提醒。
        # 重放按订阅者受众过滤且每类只给最新可见一份（与轮询同
        # 口径），他人快照不进本连接队列，root 也不收全部分槽。
        for event in self._last_visible(viewer).values():
            if judged_queue_text(event.get("type"), 128).endswith(".snapshot"):
                # 重放同样有界：满了丢最旧保最新，绝不 Full 崩订阅。
                try:
                    q.put_nowait(event)
                except queue.Full:
                    try:
                        q.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        q.put_nowait(event)
                    except queue.Full:
                        pass
        return q

    def unsubscribe(self, q: "queue.Queue[Dict[str, Any]]") -> None:
        with self._lock:
            entry = self._subs.pop(id(q), None)
        if entry is not None:
            # 在订阅发生的那个 bus 上退订（默认 hub 跨重启换单例后
            # 当前 bus 上没有这条订阅）。篡改条目退订失败不崩调用方。
            try:
                entry[2].unsubscribe(entry[1])
            except Exception:  # noqa: BLE001 - 退订 best-effort
                pass

    def publish(self, event_type: str, data: Dict[str, Any],
                audience: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from src.kernels.event import Event

        # 形状判定归 queue_value：容器 type/data/audience 绝不
        # repr 进总线/快照槽，垃圾 type 读中性事件名。
        clean_type = judged_queue_text(event_type, 128) or "event"
        clean_data = data if isinstance(data, dict) else {}
        clean_audience = clean_queue_audience(audience)
        has_audience = bool(clean_audience["owner"]
                            or clean_audience["space_ids"]
                            or clean_audience["bot_id"])
        event: Dict[str, Any] = {"type": clean_type, "at": _now_iso(),
                                 "data": clean_data}
        if has_audience:
            event["_audience"] = clean_audience
        bus_event = Event(
            type=f"push.{clean_type}",
            source="gateway.push",
            data=clean_data,
            metadata={
                "push_type": clean_type,
                "push_at": event["at"],
                "audience": clean_audience if has_audience else {},
            },
        )
        # Pin before publish: a subscriber created mid-publish replays
        # the snapshot instead of missing it. Slot key keeps the old
        # (type, owner) separation on the bus itself.
        owner_key = clean_audience["owner"] if has_audience else ""
        self._bus.pin_event(f"push\x00{clean_type}\x00{owner_key}", bus_event)
        self._bus.publish(bus_event)
        return self._stripped(event)

    def _last_visible(self, viewer: Any) -> Dict[str, Dict[str, Any]]:
        """每类事件对该订阅者可见的最新一条（进程内形状，带标记）。"""
        out: Dict[str, Dict[str, Any]] = {}
        for bus_event in self._bus.pinned_events():
            event = self._to_push_event(bus_event)
            if event is not None and self.event_visible(event, viewer):
                out[str(event.get("type") or "")] = event
        return out

    def last_events(self, viewer: Any = None) -> Dict[str, Dict[str, Any]]:
        """每类事件对该订阅者可见的最新一条（外发形状，已剥标记）。

        viewer=None 为进程内/root 视角；HTTP/WS 端点必须传真实
        订阅者，否则他人快照会经轮询/重放泄漏。"""
        return {kind: self._stripped(event)
                for kind, event in self._last_visible(viewer).items()}


_HUB = PushHub()


def _push_audience(data: Dict[str, Any], *, owner: str = "",
                   space_ids: Optional[Sequence[str]] = None,
                   bot_id: str = "") -> Optional[Dict[str, Any]]:
    """受众标记：显式参数优先，缺省从生产者 payload 的
    owner/space_id/bot_id 字段取（notice/budget/task 事件自带）；
    全空即无标记事件（只给 root/进程内）。"""
    clean_data = data if isinstance(data, dict) else {}
    resolved_owner = (judged_queue_id(owner)
                      or judged_queue_id(clean_data.get("owner")))
    resolved_spaces = judged_queue_space_ids(space_ids)
    if not resolved_spaces and isinstance(clean_data.get("space_id"), str):
        # payload 单个 space_id 只认文本，容器绝不拆成名单。
        resolved_spaces = judged_queue_space_ids(clean_data.get("space_id"))
    resolved_bot = (judged_queue_id(bot_id)
                    or judged_queue_id(clean_data.get("bot_id")))
    if not resolved_owner and not resolved_spaces and not resolved_bot:
        return None
    return {"owner": resolved_owner, "space_ids": resolved_spaces,
            "bot_id": resolved_bot}


def publish_push(event_type: str, event: Optional[Dict[str, Any]] = None,
                 data: Optional[Dict[str, Any]] = None, *,
                 owner: str = "",
                 space_ids: Optional[Sequence[str]] = None,
                 bot_id: str = "") -> Dict[str, Any]:
    if isinstance(event, dict) and data is None:
        raw_payload = event.get("data")
        payload = raw_payload if isinstance(raw_payload, dict) else {}
        return _HUB.publish(
            judged_queue_text(event.get("type"), 128) or event_type,
            payload,
            audience=_push_audience(payload, owner=owner,
                                    space_ids=space_ids, bot_id=bot_id))
    payload = data if isinstance(data, dict) else {}
    return _HUB.publish(
        event_type, payload,
        audience=_push_audience(payload, owner=owner,
                                space_ids=space_ids, bot_id=bot_id))


def _push_topic(topic: str, data: Dict[str, Any], *, snapshot: bool = False,
                owner: str = "",
                space_ids: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """topic 推送唯一判定（backend-five25）：overview/team 此前逐字
    复制 snapshot/updated 事件名+audience 组装。"""
    return _HUB.publish(
        f"{topic}.snapshot" if snapshot else f"{topic}.updated", data,
        audience=_push_audience(data, owner=owner, space_ids=space_ids))


def push_overview(data: Dict[str, Any], *, snapshot: bool = False,
                  owner: str = "",
                  space_ids: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    return _push_topic("overview", data, snapshot=snapshot, owner=owner,
                       space_ids=space_ids)


def push_team(data: Dict[str, Any], *, snapshot: bool = False,
              owner: str = "",
              space_ids: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    return _push_topic("team", data, snapshot=snapshot, owner=owner,
                       space_ids=space_ids)


# ---------------------------------------------------------------------------
# 第 7 项：文件级写锁/排队
# ---------------------------------------------------------------------------

class FileWriteQueue:
    """两个 Bot 同时改一个文件时排队：后到的等前一个写完再写。

    同一路径一把锁；超时（默认 60 秒）与死锁都有上限：等不到就报人话
    “有人正在改这个文件，等了 60 秒还没轮到你，先别改，稍后再试”，
    绝不无限等、绝不互相覆盖。写完后下一个自动接手。
    """

    def __init__(self, timeout_seconds: float = FILE_WRITE_TIMEOUT_SECONDS) -> None:
        self.timeout_seconds = judged_queue_timeout(
            timeout_seconds, FILE_WRITE_TIMEOUT_SECONDS)
        self._guard = threading.Lock()
        # mutex-check-c: entries are [lock, refs].  Evicting an
        # unlocked entry while a new writer had fetched the lock
        # but not yet waited on it split one file into two locks
        # and both wrote at once; a reference is taken under the
        # guard before the lock is ever waited on, and the entry
        # dies only when the last reference leaves.
        self._locks: Dict[str, list] = {}
        self._waiting: Dict[str, int] = {}
        self._waiting_total = 0

    def _lock_for(self, path: str) -> threading.Lock:
        judged = mutex_path_key_or_none(path)
        if judged is None:
            raise ValueError("invalid file lock path")
        with self._guard:
            entry = self._locks.get(judged)
            if not (type(entry) is list and len(entry) == 2
                    and type(entry[0]) is type(threading.Lock())
                    and type(entry[1]) is int and entry[1] >= 0):
                entry = [threading.Lock(), 0]
                self._locks[judged] = entry
            entry[1] += 1
            return entry[0]

    def _release_ref(self, path: str, lock: threading.Lock) -> None:
        judged = mutex_path_key_or_none(path)
        if judged is None:
            return
        with self._guard:
            entry = self._locks.get(judged)
            if type(entry) is list and len(entry) == 2 \
                    and entry[0] is lock and type(entry[1]) is int:
                entry[1] -= 1
                if entry[1] <= 0:
                    self._locks.pop(judged, None)
                    self._waiting.pop(judged, None)

    def waiting_count(self, path: str) -> int:
        judged = mutex_path_key_or_none(path)
        if not judged:
            return 0
        with self._guard:
            return int(self._waiting.get(judged, 0))

    def write_queued(self, path: str, writer: Callable[[], Any], *,
                     owner: str = "") -> Dict[str, Any]:
        """排队写一次。返回 {ok, waited_seconds, message}；超时返回 ok=False。"""
        # mutex-check-c: spelling variants of one file are one
        # lock (mutex authority canonicalises), overlong paths
        # refuse instead of truncating into another file's lock.
        judged_path = mutex_path_key_or_none(path)
        if not judged_path or not callable(writer):
            return {"ok": False, "waited_seconds": 0.0,
                    "message": "文件路径或写入动作不合法，没有写入。"}
        lock = self._lock_for(judged_path)
        admitted = False
        try:
            with self._guard:
                if _file_write_max_waiters() <= self._waiting_total:
                    return {
                        "ok": False,
                        "waited_seconds": 0.0,
                        "code": "file_write_busy",
                        "retryable": True,
                        "message": (
                            "同时改文件的人太多了，先别改，稍后再试"
                            "——你的改动没有被覆盖，也没有丢。"
                        ),
                    }
                self._waiting_total += 1
                admitted = True
                self._waiting[judged_path] = \
                    self._waiting.get(judged_path, 0) + 1
            started = time.monotonic()
            try:
                acquired = lock.acquire(timeout=self.timeout_seconds)
            finally:
                with self._guard:
                    remaining = self._waiting.get(judged_path, 0) - 1
                    if remaining > 0:
                        self._waiting[judged_path] = remaining
                    else:
                        self._waiting.pop(judged_path, None)
            if not acquired:
                return {
                    "ok": False,
                    "waited_seconds": round(time.monotonic() - started, 1),
                    "message": (
                        f"有人正在改这个文件，等了 {int(self.timeout_seconds)} 秒还没轮到你，"
                        "先别改，稍后再试——你的改动没有被覆盖，也没有丢。"
                    ),
                }
            try:
                result = writer()
                return {
                    "ok": True,
                    "waited_seconds": round(time.monotonic() - started, 1),
                    "result": result,
                    "message": "写好了，排在你后面的已经可以接着写了。",
                }
            finally:
                lock.release()
        finally:
            # 槽位只在 writer 真结束（或等待超时）后释放：
            # 持锁写者同样占槽，挂死 writer 不能被新写者绕过上限。
            if admitted:
                with self._guard:
                    self._waiting_total = max(
                        0, self._waiting_total - 1)
            self._release_ref(judged_path, lock)


FILE_WRITE_QUEUE = FileWriteQueue()


# ---------------------------------------------------------------------------
# 第 9 项：邀请链接（有效期＋一次性）
# ---------------------------------------------------------------------------

# Invite create/status/redeem are load-modify-save over one state
# file; without one lock concurrent redeems of a one-time link all
# succeeded and concurrent creates lost most invites (invite-c).
# The lock itself lives with the state file above so save_state
# merges invites under the same lock (invite-check-d).
_MAX_INVITES = 10000


def _invite_digest(token: str) -> str:
    """邀请 token 落盘只存 sha256 摘要（与 cross_device 配对码/
    device_secret 同口径：明文永不落盘，状态文件泄露也换不回链接）。"""
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def _find_invite(state: Dict[str, Any], token: str) -> Optional[Dict[str, Any]]:
    """按摘要找邀请；存量明文键记录就地迁移为摘要键并抹掉明文字段。

    迁移只在持有人出示 token 时发生（查/核销路径），迁移后明文
    不再出现在状态文件里；返回的记录不含 token 字段。
    """
    invites = state.get("invites")
    if not isinstance(invites, dict):
        return None
    # Invite-check-g: an encoded presented token never
    # matched its digest, and a stored uppercase/padded
    # digest key row was unreachable beside the canonical key.
    from src.common.invite_value import invite_token_or_none
    judged = invite_token_or_none(token)
    if judged is None:
        return None
    digest = _invite_digest(judged)
    invite = invite_row_clean(invites.get(digest))
    if invite is not None:
        return invite
    for key in list(invites)[:100000]:
        if type(key) is str and len(key) <= 80 \
                and key.strip(" \t").lower() == digest \
                and key != digest:
            shadow = invite_row_clean(invites.get(key))
            if shadow is not None:
                invites.pop(key, None)
                invites[digest] = shadow
                save_state(state)
                return shadow
    # Invite-check-e: a garbage digest-key row must not shadow
    # a valid legacy plaintext-key row for the same presented
    # token; migration below overwrites the garbage row.
    legacy = invites.pop(judged, None)
    cleaned = invite_row_clean(legacy)
    if cleaned is None:
        if legacy is not None:
            invites[judged] = legacy
        return None
    invites[digest] = cleaned
    save_state(state)
    return cleaned


def _invite_expiry_ts(invite: Dict[str, Any]) -> Optional[float]:
    # Expiry-check-e: create caps ttl_days at 90, so a stored
    # stamp further ahead is malformed, never a never-expiring
    # invite; exact-str judgement in expiry_value also stops an
    # evil str subclass forging the stamp via __str__.
    from src.common.expiry_value import iso_expiry_or_none
    parsed = iso_expiry_or_none(invite.get("expires_at"), 90 * 86400.0)
    return parsed.timestamp() if parsed is not None else None


def _invite_verdict(invite: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """One judgement for status and redeem, from one loaded row."""
    if invite is None:
        return {"ok": False, "state": "not_found",
                "message": "这个邀请链接不存在，可能是链接复制错了，请让 Owner 重新发一个。"}
    if invite.get("used"):
        return {"ok": False, "state": "used",
                "message": "这个邀请链接已经用过了，用一次就失效，请让 Owner 重新发一个。"}
    expires = _invite_expiry_ts(invite)
    if expires is None:
        return {"ok": False, "state": "invalid",
                "message": "这个邀请链接坏了，请让 Owner 重新发一个。"}
    if time.time() > expires:
        return {"ok": False, "state": "expired",
                "message": "这个邀请链接已经过期了，请让 Owner 重新发一个。"}
    return {"ok": True, "state": "valid", "invite": invite,
            "message": "邀请链接有效，可以继续。", "expires_at": invite["expires_at"]}


def create_invite(principal: str, *, created_by: str, ttl_days: int = DEFAULT_INVITE_TTL_DAYS,
                  role: str = "viewer") -> Dict[str, Any]:
    """建一条邀请链接记录：默认 7 天有效，可配；用过即失效。

    token 明文只在本次返回值里出现一次（给调用方拼链接），落盘
    只存 sha256 摘要键，记录本身不含 token。
    """
    days = invite_ttl_days_or_raise(ttl_days)
    # Invite-check-f: entity/injection/filler identities and
    # encoded secrets refuse at create, same as the stored row.
    from src.common.invite_value import invite_identity_or_none
    judged_principal = invite_identity_or_none(
        subject_or_none(principal))
    judged_creator = invite_identity_or_none(
        subject_or_none(created_by))
    if judged_principal is None or judged_creator is None:
        raise ValueError("invite principal/created_by must be bounded labels")
    judged_role = invite_role_or_raise(role)
    now = time.time()
    token = secrets.token_urlsafe(32)
    invite = {
        "principal": judged_principal,
        "role": judged_role,
        "created_by": judged_creator,
        "created_at": _now_iso(),
        "expires_at": datetime.fromtimestamp(now + days * 86400, tz=timezone.utc).isoformat(),
        "used": False,
        "used_at": None,
    }
    with _invite_lock:
        state = load_state()
        if not isinstance(state.get("invites"), dict):
            state["invites"] = {}
        invites = state["invites"]
        # Expired rows never become valid again; prune on create so
        # the table cannot grow without bound.  Garbage rows stay
        # (read faces fail closed; deletion is a listed batch).
        for key in list(invites):
            row = invite_row_clean(invites.get(key))
            if row is not None:
                expires = _invite_expiry_ts(row)
                if expires is not None and now > expires:
                    invites.pop(key, None)
        if len(invites) >= _MAX_INVITES:
            raise ValueError("too many outstanding invites")
        invites[_invite_digest(token)] = invite
        save_state(state)
    return {**invite, "token": token}


def invite_status(token: str) -> Dict[str, Any]:
    """查一条邀请链接：过期/用过都给人话，不返回“能用”的假象。

    返回的 invite 不回吐 token（出示者本就持有，凭证不二次外发）。
    """
    with _invite_lock:
        return _invite_verdict(_find_invite(load_state(), token))


def redeem_invite(token: str) -> Dict[str, Any]:
    """核销邀请链接：只在有效时核销一次；核销后立即失效。

    注意：核销只管“链接本身一次性”，账号创建仍走 Owner 邀请
    （``owner_invite``）的激活码流程，不在这里另写一份认证。
    判定与标记在同一把锁、同一份载入状态里完成：并发核销只有
    一个成功，旧实现先查后载入，20 并发 8 个都报成功。
    """
    with _invite_lock:
        state = load_state()
        invite = _find_invite(state, token)
        verdict = _invite_verdict(invite)
        if not verdict["ok"]:
            return verdict
        invite["used"] = True
        invite["used_at"] = _now_iso()
        invites = state.get("invites")
        if isinstance(invites, dict):
            from src.common.invite_value import invite_token_or_none
            invites[_invite_digest(
                invite_token_or_none(token) or "")] = invite
        save_state(state)
        return {"ok": True, "state": "redeemed", "invite": invite,
                "message": "邀请链接已核销（用过即失效）；接下来请 Owner 用激活码给你开账号。"}

# ---------------------------------------------------------------------------
# 第 10 项：模型 fallback＋用量统计＋每月上限
# ---------------------------------------------------------------------------

#: 用量预警阈值（B 组）：到上限的 80% 就提前说一声。


WARNING_RATIO = 0.8


def try_models_in_order(
    candidates: Sequence[str],
    call_fn: Callable[[str], Any],
) -> Tuple[Any, List[Dict[str, Any]]]:
    """按顺序试模型：失败就记一条、换下一个；全失败就把最后一次失败原样抛出。

    绝不编造成功：返回的 attempts 里每一次失败都有真实原因。
    """
    attempts: List[Dict[str, Any]] = []
    last_error: Optional[BaseException] = None
    for model in candidates:
        try:
            result = call_fn(str(model))
        except Exception as exc:  # noqa: BLE001 - 失败要记下来再换下一个
            last_error = exc
            attempts.append({"model": str(model), "ok": False, "error": str(exc) or type(exc).__name__})
            logger.warning("model %s failed, trying next: %s", model, exc)
            continue
        attempts.append({"model": str(model), "ok": True})
        return result, attempts
    if last_error is not None:
        raise last_error
    raise RuntimeError("没有可用的模型（候选列表是空的）")


def resolve_provider_with_fallback(
    *,
    model_id: Optional[str] = None,
    key_scope: Any = None,
    extra_model_ids: Optional[Sequence[str]] = None,
    resolver: Optional[Callable[..., Any]] = None,
):
    """聊天用的 provider 解析：指定模型失败时，按“默认→其余已配模型”的
    顺序换下一个；每次失败都记日志，全部失败才把原始错误抛回。

    ``resolver`` 是调用方的 provider 解析函数（默认直连
    ``model_router.provider_for_task``）；``src/gateway/chat.py`` 会传自己
    的 ``provider_for_task`` 包装器进来，这样 Key 归属视角与测试接缝都
    不会被绕过——解析失败仍按原样 409，不留空会话。
    """
    from ..ai.model_router import provider_for_task as _router

    def _call(mid: Optional[str]):
        if resolver is not None:
            return resolver("chat", model_id=mid, key_scope=key_scope)
        if key_scope is None:
            return _router("chat", model_id=mid)
        return _router(
            "chat",
            model_id=mid,
            visible_to=list(key_scope.visible_to),
            allow_unowned=key_scope.allow_unowned,
            allow_owners=list(key_scope.allow_owners),
        )

    candidates: List[Optional[str]] = []
    for mid in [model_id, None, *(extra_model_ids or [])]:
        if mid not in candidates:
            candidates.append(mid)
    result, attempts = try_models_in_order(
        [c or "" for c in candidates],
        lambda mid: _call(mid or None),
    )
    logger.info("model fallback attempts: %s", attempts)
    return result


def _usage_db_path() -> str:
    from .account_usage import db_path

    return db_path()


def bot_usage_summary(bot_id: str, *, month: Optional[str] = None,
                      space_id: Optional[str] = None) -> Dict[str, Any]:
    """某 Bot 的真实用量：按实际 token 与厂商价目算；没调用就是 0。

    未定价的模型 ``cost`` 为 null 且明确列出，绝不按 0 元充数。
    ``month`` 为 ``YYYY-MM``，默认本月（UTC）。``space_id`` 给定时
    只算该 Space 的行（软预算评估用，员工迁 Space 后旧 Space
    用量不计入新 Space，legacy 不进）；不给保持旧口径（硬 cap
    核算不漏算）。
    """
    from .account_usage import _billing_report, _price_table

    bot = str(bot_id or "").strip()
    target_month = month or datetime.now(timezone.utc).strftime("%Y-%m")
    path = _usage_db_path()
    rows: List[Tuple[str, int, int]] = []
    calls = 0
    if bot and Path(path).exists():
        with connect_sqlite_readonly(path) as conn:
            # 归属按两条算：actor = Bot 本人，或会话是这个 Bot 的工作台会话
            # （``chat.py`` 记账时 actor 是聊天的那个人、session_id 才是
            # ``workbench-<bot_id>``；只按 actor 算，Bot 聊天的用量永远是 0，
            # 上限也就永远拦不住 —— 本轮 item 6 的归属修复）。
            # 老库可能还没补 space 列（本函数直连 sqlite 不走
            # account_usage._connect）：缺列时 Space 过滤无行可算，
            # 不报错、不把无归属行算进 Space。
            columns = {str(r[1]) for r in conn.execute(
                "PRAGMA table_info(account_usage_events)")}
            space_clause = ""
            params = [bot, f"workbench-{bot}", target_month]
            if space_id is not None:
                if "space_id" in columns:
                    space_clause = " AND space_id = ?"
                    params.append(str(space_id or ""))
                else:
                    space_clause = " AND 0"
            cur = conn.execute(
                "SELECT model, tokens_in, tokens_out FROM account_usage_events "
                "WHERE (actor = ? OR session_id = ?) "
                f"AND substr(created_at, 1, 7) = ?{space_clause}",
                tuple(params),
            )
            rows = [(str(r[0] or "unknown"), int(r[1] or 0), int(r[2] or 0)) for r in cur.fetchall()]
            calls = len(rows)
    models = sorted({model for model, _, _ in rows})
    _price_table(models)  # 与用量页同一口径；未知模型不进表
    report = _billing_report(models, rows)
    return {
        "bot_id": bot,
        "month": target_month,
        "space_id": (str(space_id or "") if space_id is not None else None),
        "calls": calls,
        "tokens_in": sum(t[1] for t in rows),
        "tokens_out": sum(t[2] for t in rows),
        "total_tokens": sum(t[1] + t[2] for t in rows),
        "cost": report.get("total_cost"),
        "cost_complete": report.get("total_cost_complete"),
        "unknown_models": report.get("unknown_models", []),
        "message": report.get("message", ""),
        "by_model": report.get("models", {}),
        "note": "没调用就是 0；没定价的模型费用显示为 null，不按 0 元算。",
    }


def set_monthly_cap(bot_id: str, cap_usd: Optional[float], *, owner: str = "") -> Dict[str, Any]:
    """设某 Bot 每月花费上限（美元）；None 表示不设上限。"""
    state = load_state()
    caps = state.setdefault("caps", {})
    if cap_usd is None:
        caps.pop(str(bot_id), None)
    else:
        from src.common.money_amount import finite_nonnegative
        value = finite_nonnegative(cap_usd)
        if value is None:
            raise ValueError("每月上限须为有限非负数字，不限请传空")
        caps[str(bot_id)] = {"cap_usd": value, "owner": str(owner), "updated_at": _now_iso()}
    save_state(state)
    value = caps.get(str(bot_id), {}).get("cap_usd")
    return {"bot_id": str(bot_id), "cap_usd": value}


def bot_cap_status(bot_id: str, *, month: Optional[str] = None) -> Dict[str, Any]:
    """查某 Bot 本月是否到上限：纯计算，**不发任何通知**。

    聊天热路径的门禁专用（``chat.py`` 每通聊天都调一次）：``check_monthly_cap``
    到了上限会调 ``report_stuck`` 发一条“到上限停了”的通知，热路径里调它，
    被拦住的每一通聊天都会往收件箱里再塞一条，刷爆。通知只由设置 / 用量页
    的显式检查（``check_monthly_cap``）发一次；热路径里 429 本身就是告诉
    用户的那句话。返回结构与 ``check_monthly_cap`` 完全一致。
    """
    cap = load_state().get("caps", {}).get(str(bot_id))
    summary = bot_usage_summary(bot_id, month=month)
    if cap is None:
        return {"bot_id": str(bot_id), "capped": False, "cap_usd": None,
                "warning": False, "usage_ratio": None, "warning_ratio": WARNING_RATIO, **summary}
    # 判定唯一引擎 Paperclip budget_policy（batch2 B，旧自研
    # reached/ratio 比较已删）：用户自设月上限 hard_stop 语义，
    # 未定价以 unpriced_event_count 进引擎产软警告、绝不因缺价
    # 硬拦；capped 只由已知费用达限决定。软预算通知/审批仍走
    # config_consumption.check_budget_alert（blocks_work 恒 False）。
    from ..integrations.paperclip.budget_policy import (
        BudgetScopeType, evaluation_view, evaluate_usd_budget)
    from .account_usage import _default_space_resolver

    cost = summary.get("cost")
    from src.common.money_amount import finite_nonnegative
    if finite_nonnegative(cap.get("cap_usd")) is None:
        # Stored NaN/Inf/negative cap (hand-edited/legacy):
        # fail closed as capped, never silently unlimited.
        return {"bot_id": str(bot_id), "capped": True,
                "cap_usd": cap.get("cap_usd"), "warning": False,
                "usage_ratio": None, "warning_ratio": WARNING_RATIO,
                "evaluation": None, **summary}
    result = evaluate_usd_budget(
        limit_usd=float(cap["cap_usd"]),
        observed_usd=float(cost) if cost is not None else 0.0,
        scope_type=BudgetScopeType.AGENT, scope_id=str(bot_id),
        space_id=_default_space_resolver(str(bot_id)),
        warn_percent=max(1, min(99, round(WARNING_RATIO * 100))),
        hard_stop_enabled=True,
        unpriced_event_count=len(summary.get("unknown_models") or []))
    # cap 0 at zero spend is reached (legacy), upstream zero idle stays ok
    reached = cost is not None and result.remaining_amount <= 0
    ratio = (result.utilization_percent / 100.0
             if cost is not None and result.utilization_percent is not None
             else None)
    warning = bool(result.status.value == "warning" and not reached)
    return {"bot_id": str(bot_id), "capped": bool(reached), "cap_usd": cap["cap_usd"],
            "warning": warning, "usage_ratio": ratio, "warning_ratio": WARNING_RATIO,
            "evaluation": evaluation_view(result), **summary}


def check_monthly_cap(bot_id: str, *, month: Optional[str] = None) -> Dict[str, Any]:
    """查某 Bot 本月是否到上限：到了就停，并给 Hughes 一条“到上限停了”的通知。

    B 组补预警：到上限 80% 就提前说一声（``warning=True`` + ``usage_ratio``），
    别等月底才吓一跳。预警阈值 ``WARNING_RATIO = 0.8``。

    判断复用无副作用的 ``bot_cap_status``；本函数只在“到了”时多发一次通知。
    显式检查（设置 / 用量页）调本函数；聊天热路径调 ``bot_cap_status``。
    """
    status = bot_cap_status(bot_id, month=month)
    if status.get("capped"):
        cap_usd = status.get("cap_usd")
        cost = status.get("cost")
        report_stuck(
            f"Bot {bot_id} 本月花费",
            f"已经到了你设的每月上限 ${cap_usd}（本月已花 ${cost}），我先帮它停了，"
            "要继续用就去设置里调高上限。",
            owner=str(load_state().get("caps", {}).get(str(bot_id), {}).get("owner") or ""),
        )
    return status


# ---------------------------------------------------------------------------
# 第 11 项：插件按需加载
# ---------------------------------------------------------------------------

CORE_PLUGINS = ("core",)


def plugin_lazy_status(plugin_id: str) -> Dict[str, Any]:
    """某插件的加载状态：核心常驻，其余默认未加载、用时再加载。"""
    record = load_state().get("plugin_load", {}).get(str(plugin_id), {})
    if str(plugin_id) in CORE_PLUGINS:
        return {"plugin_id": str(plugin_id), "state": "loaded", "core": True,
                "message": "核心插件，启动时已加载。"}
    return {
        "plugin_id": str(plugin_id),
        "state": str(record.get("state") or "not_loaded"),
        "core": False,
        "last_error": record.get("last_error"),
        "loaded_at": record.get("loaded_at"),
        "message": {
            "loaded": "已加载。",
            "not_loaded": "还没加载，用到时才加载，不占启动时间。",
            "failed": f"加载失败，没有拖垮启动：{record.get('last_error') or '原因未知'}。",
        }.get(str(record.get("state") or "not_loaded"), "还没加载。"),
    }


def ensure_plugin_loaded(plugin_id: str, loader: Callable[[], Any]) -> Dict[str, Any]:
    """用时加载一个插件：失败只记一条、界面老实显示未加载，绝不拖垮启动。"""
    current = plugin_lazy_status(plugin_id)
    if current["state"] == "loaded":
        return current
    try:
        loader()
    except Exception as exc:  # noqa: BLE001 - 加载失败是预期内的分支
        state = load_state()
        state.setdefault("plugin_load", {})[str(plugin_id)] = {
            "state": "failed", "last_error": str(exc) or type(exc).__name__,
            "loaded_at": None,
        }
        save_state(state)
        logger.warning("plugin %s failed to load on demand: %s", plugin_id, exc)
        return plugin_lazy_status(plugin_id)
    state = load_state()
    state.setdefault("plugin_load", {})[str(plugin_id)] = {
        "state": "loaded", "last_error": None, "loaded_at": _now_iso(),
    }
    save_state(state)
    return plugin_lazy_status(plugin_id)


def list_plugin_lazy_status(plugin_ids: Sequence[str]) -> List[Dict[str, Any]]:
    return [plugin_lazy_status(pid) for pid in plugin_ids]


# ---------------------------------------------------------------------------
# 第 13 项：派活排队＋限流
# ---------------------------------------------------------------------------

def _governance_dispatch_blocked() -> bool:
    """S3-4 GOV: 派活前必查正式暂停/总急停（src.ai.governance_control）。

    治理状态读不到时回退基线行为（返回 False）；可读到的全局暂停或
    急停一律拦停派活，直到机主显式恢复/解除。
    """
    try:
        from src.ai.governance_control import execution_blocked

        return execution_blocked() is not None
    except Exception:  # noqa: BLE001 - 治理检查异常不拖垮派活基线
        return False


class DispatchQueue:
    """派活排队＋限流：并发上限 3，队列上限 50。

    队列满了也不丢任务：多出来的进“溢出区”（落盘在 a2a 状态里），
    前面空出位置就接着派；状态页如实显示排队数与溢出数，并给人话提示。
    调度序 = 有效优先级（含 aging，task_priority 唯一口径）
    降序、同档 FIFO：resident_pump 经 start_next 真消费此序，
    不是展示排序。溢出区补位同样按调度序挑下一件。
    """

    def __init__(self, max_concurrency: int = DISPATCH_MAX_CONCURRENCY,
                 max_queue: int = DISPATCH_MAX_QUEUE) -> None:
        self.max_concurrency = judged_cap(
            max_concurrency, DISPATCH_MAX_CONCURRENCY)
        self.max_queue = judged_cap(max_queue, DISPATCH_MAX_QUEUE)
        self._built_max_concurrency = self.max_concurrency
        self._built_max_queue = self.max_queue
        self._lock = threading.Lock()
        self._running: Dict[str, Dict[str, Any]] = {}
        self._queued: "deque[Dict[str, Any]]" = deque()

    def _concurrency_cap(self) -> int:
        # Tampered caps never widen/crash (semaphore-check-b).
        return _sv.cap_read(
            self.max_concurrency,
            built_cap=getattr(self, "_built_max_concurrency", None),
            maximum=100000, minimum=0)

    def _queue_cap(self) -> int:
        return _sv.cap_read(
            self.max_queue,
            built_cap=getattr(self, "_built_max_queue", None),
            maximum=100000, minimum=0)

    def submit(self, task: Dict[str, Any]) -> Dict[str, Any]:
        item = clean_dispatch_item(task)
        item["id"] = judged_dispatch_id(item.get("id")) or str(uuid.uuid4())
        item["priority"] = (normalize_priority(item.get("priority"))
                            or DEFAULT_PRIORITY)
        item["submitted_at"] = _now_iso()
        # aging 计时锚：调用方给了 created_at_epoch（真任务创建时间）
        # 就沿用，否则以提交时刻计。内部字段不改对外 id/状态口径。
        item["_submitted_epoch"] = judged_now(
            item.get("created_at_epoch"))
        with self._lock:
            # 同 id 已排队/在跑：不重复派，回报既有位置。
            if item["id"] in self._running:
                return {"id": item["id"], "state": "running",
                        "duplicate": True,
                        "message": "这个任务已经在跑了，不重复派。"}
            ordered0 = sorted(self._queued, key=self._sort_key)
            for idx, existing in enumerate(ordered0):
                if existing.get("id") == item["id"]:
                    return {"id": item["id"], "state": "queued",
                            "position": idx + 1, "duplicate": True,
                            "message": "这个任务已经在排队了，不重复派。"}
            if len(self._queued) >= self._queue_cap():
                state = load_state()
                overflow = clean_overflow(
                    state.get("dispatch_overflow", []))
                if any(x.get("id") == item["id"] for x in overflow):
                    return {"id": item["id"], "state": "overflow",
                            "duplicate": True,
                            "message": "这个任务已在溢出区等着，不重复派。"}
                overflow.append(item)
                state["dispatch_overflow"] = overflow
                save_state(state)
                return {
                    "id": item["id"], "state": "overflow",
                    "message": "派活太多了，你的任务已排进溢出区等着，不会丢；前面空出来就接着派。",
                }
            self._queued.append(item)
            ordered = sorted(self._queued, key=self._sort_key)
            position = [x.get("id") for x in ordered].index(
                item["id"]) + 1
        return {"id": item["id"], "state": "queued", "position": position,
                "message": f"已排队，前面还有 {position - 1} 个任务。" if position > 1 else "已排队，马上就派。"}

    @staticmethod
    def _sort_key(item: Dict[str, Any]) -> tuple:
        epoch = item.get("_submitted_epoch")
        if epoch is None:
            epoch = item.get("created_at_epoch")
        from src.common.delegate_value import judged_timestamp
        return priority_sort_key(
            item.get("priority"), judged_timestamp(epoch),
            judged_dispatch_id(item.get("id")))

    def start_next(self) -> Optional[Dict[str, Any]]:
        """按调度序取下一件开始跑（有效优先级降序、同档 FIFO；
        调用方执行完要调 finish）。并发满了返回 None。"""
        if _governance_dispatch_blocked():
            return None
        with self._lock:
            if len(self._running) >= self._concurrency_cap() or not self._queued:
                return None
            item = min(self._queued, key=self._sort_key)
            self._queued.remove(item)
            self._running[item["id"]] = item
            return item

    def start_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        """按 id 领走指定条目开始跑（S3-2 agent_goal：提交者领自己的条目，
        不抢队首别人的活）。并发满了或不在队列里返回 None；调用方执行完
        要调 finish。"""
        if _governance_dispatch_blocked():
            return None
        with self._lock:
            if len(self._running) >= self._concurrency_cap():
                return None
            wanted = judged_dispatch_id(task_id)
            if not wanted:
                return None
            for item in self._queued:
                if item.get("id") == wanted:
                    self._queued.remove(item)
                    self._running[item["id"]] = item
                    return item
            return None

    def finish(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            done = self._running.pop(
                judged_dispatch_id(task_id), None)
            if done is None:
                return None
            # 溢出区有任务就补进主队列：按调度序挑下一件
            # （重要先做，aging 同口径），不按落盘先后硬排。
            state = load_state()
            overflow = clean_overflow(
                state.get("dispatch_overflow", []))
            if overflow and len(self._queued) < self._queue_cap():
                nxt = min(overflow, key=self._sort_key)
                overflow.remove(nxt)
                if nxt.get("id") not in self._running and all(
                        x.get("id") != nxt.get("id")
                        for x in self._queued):
                    self._queued.append(nxt)
                state["dispatch_overflow"] = overflow
                save_state(state)
            return done

    def status(self) -> Dict[str, Any]:
        state = load_state()
        with self._lock:
            return {
                "max_concurrency": self._concurrency_cap(),
                "max_queue": self._queue_cap(),
                "running": len(self._running),
                "queued": len(self._queued),
                "overflow": len(clean_overflow(
                    state.get("dispatch_overflow", []))),
                "running_ids": sorted(self._running),
                "message": "派活排队正常。" if len(self._queued) < self._queue_cap() else "派活队列已满，新任务先进溢出区等着，不会丢。",
            }


DISPATCH_QUEUE = DispatchQueue()


# ---------------------------------------------------------------------------
# 第 15 项：启动自检
# ---------------------------------------------------------------------------

def run_startup_checks() -> List[Dict[str, Any]]:
    """启动自检：端口 / 模型 / 磁盘 / 网络。

    每项只给三种老实状态：pass（通过）/ fail（失败）/ not_configured
    （没配好）；“没检查”绝不写成“通过”。
    """
    from ..common.data_paths import data_root

    checks: List[Dict[str, Any]] = []

    # 磁盘：数据根剩余空间。
    try:
        root = data_root() or Path("data")
        usage = shutil.disk_usage(str(root))
        free_gb = usage.free / (1024 ** 3)
        checks.append({
            "name": "disk", "label": "磁盘空间",
            "status": "pass" if free_gb >= 1 else "fail",
            "detail": f"数据目录剩余 {free_gb:.1f} GB（少于 1 GB 会失败）。",
        })
    except Exception as exc:  # noqa: BLE001
        checks.append({"name": "disk", "label": "磁盘空间", "status": "fail",
                       "detail": f"磁盘检查没跑成：{exc}"})

    # 模型：有没有配好的模型记录（只计数，不读 Key、不调接口）。
    try:
        from ..ai.model_config import ModelConfigStore

        store = ModelConfigStore()
        models = store.list_models()
        configured = [m for m in models if (m.get("api_key_status") or "") == "ok"]
        if not models:
            checks.append({"name": "models", "label": "模型配置", "status": "not_configured",
                           "detail": "还没配任何模型：去设置 → 模型与 Key 里填一个 Key 才能聊天。"})
        elif not configured:
            checks.append({"name": "models", "label": "模型配置", "status": "not_configured",
                           "detail": f"配了 {len(models)} 个模型，但没有一个 Key 是可用的，请检查 Key。"})
        else:
            checks.append({"name": "models", "label": "模型配置", "status": "pass",
                           "detail": f"配了 {len(models)} 个模型，其中 {len(configured)} 个 Key 可用。"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"name": "models", "label": "模型配置", "status": "fail",
                       "detail": f"模型配置读不出来：{exc}"})

    # 端口：本机网关端口能不能连上（默认 8765，JARVIS_PORT 可覆盖）。
    port = int(os.environ.get("JARVIS_PORT") or os.environ.get("PORT") or 8765)
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            checks.append({"name": "port", "label": "本机网关端口", "status": "pass",
                           "detail": f"127.0.0.1:{port} 能连上。"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"name": "port", "label": "本机网关端口", "status": "fail",
                       "detail": f"127.0.0.1:{port} 连不上（{exc}）：网关可能还没启动。"})

    # 网络：只做 DNS 解析，不调任何模型接口、不用 Key。
    try:
        socket.getaddrinfo("api.deepseek.com", 443)
        checks.append({"name": "network", "label": "网络（DNS）", "status": "pass",
                       "detail": "域名能解析，网络是通的。"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"name": "network", "label": "网络（DNS）", "status": "fail",
                       "detail": f"域名解析失败（{exc}）：先检查能不能上网。"})

    return checks


# ---------------------------------------------------------------------------
# 第 16 项：报错说人话
# ---------------------------------------------------------------------------

def humanize_error(text: str) -> Dict[str, Any]:
    """把面向 Hughes 的报错翻成人话。只做文案映射，不改鉴权逻辑。

    注意：src/gateway/owner_data.py:324 与 src/gateway/local_proof.py:161
    的 403 文案是禁区，本函数不碰它们；这里只翻译调用方传进来的文本。
    """
    raw = str(text or "")
    lowered = raw.lower()
    for needle, human in HUMAN_ERROR_MAP:
        if needle in lowered:
            return {"original": raw, "message": human, "matched": needle}
    if not raw.strip():
        return {"original": raw, "message": "出了一点问题，但没说清原因：先重试一次，还不行就把这句话原样发给 Muse 看。", "matched": None}
    return {"original": raw, "message": f"出问题了：{raw}。先重试一次，还不行就换一个模型试试。", "matched": None}


# ---------------------------------------------------------------------------
# 第 3 项：备份可见性＋一键恢复＋演练＋异地入口
# ---------------------------------------------------------------------------


def backup_status() -> Dict[str, Any]:
    """备份页要看得到的东西：每日自动备份跑没跑、最近一次什么时候、多大。

    从来没备过就老实说没备过，不编一个假的“最近一次”。
    """
    from ..backup.auto_backup import auto_backup_status

    status = auto_backup_status(_data_dir())
    latest = status.get("latest")
    # 设置 ops 行计数（单通道复用本状态面）：备份加密/同步传输/浏览器
    # 引擎如实分档，不摊名单、不含任何令牌材料。单项失败降级为未知，
    # 不拖垮备份状态本身。
    protection: Dict[str, Any] = {}
    try:
        listing = list_local_backups()
        items = listing["backups"] + listing["snapshots"]
        protection["backup_encrypted"] = sum(
            1 for item in items if item.get("encrypted"))
        protection["backup_plain"] = len(items) - protection["backup_encrypted"]
        protection["backup_age"] = sum(
            1 for item in items if item.get("encryption_format") == "age")
        protection["backup_legacy"] = sum(
            1 for item in items if item.get("encryption_format") == "legacy-lhbak")
    except Exception:  # noqa: BLE001
        protection["backup_encrypted"] = None
        protection["backup_plain"] = None
        protection["backup_age"] = None
        protection["backup_legacy"] = None
    try:
        from ..sync import state as _sync_state

        sync = _sync_state.load_state()
        peers = sync.get("peers") or []
        protection.update({
            "sync_enabled": bool(sync.get("enabled")),
            "sync_peers": len(peers),
            "sync_token_wrapped": sum(
                1 for peer in peers if peer.get("token_wrapped")),
            "sync_token_plaintext": sum(
                1 for peer in peers
                if peer.get("token") and not peer.get("token_wrapped")),
            "sync_transport": "x25519-hkdf-aes256gcm",
        })
    except Exception:  # noqa: BLE001
        protection.update({
            "sync_enabled": None, "sync_peers": None,
            "sync_token_wrapped": None, "sync_token_plaintext": None,
            "sync_transport": "x25519-hkdf-aes256gcm",
        })
    try:
        from src.ai.tools.browser_tools import browser_sessions_summary

        protection["browser"] = browser_sessions_summary()
    except Exception:  # noqa: BLE001
        protection["browser"] = {"engine": "playwright",
                                 "engine_available": None}
    return {
        "auto_backup_hour": 3,
        "retention_days": 7,
        "backup_dir": status.get("backup_dir"),
        "key_exists": status.get("key_exists"),
        "backup_count": status.get("backup_count", 0),
        "latest": latest,
        "ran": latest is not None,
        "message": (
            f"最近一次自动备份在 {latest.get('timestamp_text') or latest['timestamp']}，大小 {latest['size_bytes']} 字节。"
            if latest else
            "每日自动备份还没跑过一次（每天本地时间 03:00 跑，跑完这里会显示时间）。"
        ),
        "offsite": load_state().get("offsite", {}),
        "protection": protection,
    }


def list_local_backups() -> Dict[str, Any]:
    """本机备份文件清单（自动备份 + 恢复前快照），给备份页挑一份恢复用。"""
    from ..backup.auto_backup import list_local_backups as _list_local_backups

    data = _list_local_backups(_data_dir())
    return {
        "backups": data["backups"],
        "snapshots": data["snapshots"],
        "backup_count": len(data["backups"]),
        "snapshot_count": len(data["snapshots"]),
    }


def _local_backup_manager(data_dir: Path, *, subdir: str, backup_id: str):
    """恢复用的 manager：必须带备份时的源映射；是否加密按目标备份来。

    之前这里只传 ``backup_dir``：加密归档解不开（恢复永远失败），就算
    解开也因没有 ``source_paths`` 一个文件都写不回去还报成功。
    加密的备份要密钥；明文备份（老版本/手工备份）不需要密钥，别硬要。
    """
    from ..backup.auto_backup import (
        AUTO_BACKUP_EXCLUDE_NAMES,
        auto_backup_source_paths,
        load_backup_key,
    )
    from ..backup.backup_manager import BackupManager

    meta = _light_manager(subdir).get_backup(backup_id)
    encrypted = bool(meta is not None and meta.encrypted)
    key = load_backup_key(data_dir) if encrypted else None
    return BackupManager(
        backup_dir=data_dir / "backups" / subdir,
        source_paths=auto_backup_source_paths(data_dir),
        encryption_enabled=encrypted,
        encryption_key=key,
        exclude_names=AUTO_BACKUP_EXCLUDE_NAMES,
    )


def _latest_usable_backup(manager):
    """最近一份能恢复的备份：COMPLETED 与 VERIFIED 都算（校验会把内存态
    status 改成 VERIFIED，重启前再取 latest 不能把它漏掉）。"""
    from ..backup.backup_manager import BackupStatus

    usable = (BackupStatus.COMPLETED, BackupStatus.VERIFIED)
    for meta in manager.list_backups():
        if meta.status in usable:
            return meta
    return None


def _restore_with_snapshot(data_dir: Path, *, manager, backup_id: str,
                           dry_run: bool = False) -> Dict[str, Any]:
    """校验 → 恢复前快照 → 动手恢复 → 失败自动回滚到快照。

    dry_run=True 时只校验（给恢复演练用），不写任何文件、不备快照。
    恢复是大事：快照备不成就别动手；恢复失败必须回到恢复前的样子，
    回不去也要把快照 id 留给用户手动恢复，不能含糊过去。
    """
    from ..backup.auto_backup import format_backup_time, run_pre_restore_snapshot

    meta = manager.get_backup(backup_id)
    when = format_backup_time(meta.timestamp) if meta is not None else ""
    label = f"备份（{when}）" if when else f"备份 {backup_id}"
    # 1. 先校验：校验不过直接拒，现有数据不动，也没必要备快照。
    if not manager.verify_backup(backup_id):
        return {"ok": False, "backup_id": backup_id,
                "message": f"{label}校验没通过（文件不完整或解不开），没敢用它恢复，现有数据没动。先重新备一份再说。"}
    if dry_run:
        return {"ok": True, "backup_id": backup_id,
                "message": "演练校验通过：备份文件完整、能解开。"}
    # 2. 恢复前快照：备不成就别动手。
    try:
        snapshot = run_pre_restore_snapshot(data_dir)
    except Exception as exc:  # noqa: BLE001 - 快照失败的原因要原样说
        return {"ok": False, "backup_id": backup_id,
                "message": f"恢复前给当前数据备一份没备成（{exc}），没敢动手，现有数据没动。"}
    # 3. 动手恢复。
    result = manager.restore_backup(backup_id)
    if getattr(result, "success", False) is True:
        detail = result.to_dict() if hasattr(result, "to_dict") else {}
        files = detail.get("total_files_restored") or 0
        return {"ok": True, "backup_id": backup_id,
                "snapshot_backup_id": snapshot.backup_id,
                "restored_files": files,
                "restored_bytes": detail.get("total_bytes_restored"),
                "restored_sources": detail.get("restored_sources"),
                "message": (
                    f"已恢复到{label}：恢复了 {files} 个文件。"
                    f"恢复前已自动备一份当前数据（快照 {snapshot.backup_id}），"
                    "恢复得不对可以在备份页把它恢复回来。"
                ), "test": True}
    # 4. 恢复失败：用快照回到恢复前的样子。
    rolled_back = False
    try:
        from ..backup.auto_backup import PRE_RESTORE_SUBDIR

        snap_manager = _local_backup_manager(
            data_dir, subdir=PRE_RESTORE_SUBDIR, backup_id=snapshot.backup_id
        )
        rollback = snap_manager.restore_backup(snapshot.backup_id)
        rolled_back = getattr(rollback, "success", False) is True
    except Exception:  # noqa: BLE001 - 回滚失败也要如实报，不吞掉
        rolled_back = False
    if rolled_back:
        return {"ok": False, "backup_id": backup_id,
                "snapshot_backup_id": snapshot.backup_id,
                "message": "恢复没成功，但已自动回到恢复前的样子（恢复前快照已恢复），现有数据就是恢复前的数据。"}
    return {"ok": False, "backup_id": backup_id,
            "snapshot_backup_id": snapshot.backup_id,
            "message": (
                "恢复没成功，而且自动回滚也没跑成；恢复前快照还在"
                f"（{snapshot.backup_id}），可以在备份页手动把它恢复回来。"
            )}


def _light_manager(subdir: str):
    """只读元数据的 manager：找“有没有备份”不需要密钥。

    恢复前必须先用它确认备份存在：空数据目录里既没有备份也没有密钥，
    先报“没有可恢复的备份”才对，而不是先报密钥不在了。
    """
    from ..backup.backup_manager import BackupManager

    return BackupManager(backup_dir=_data_dir() / "backups" / subdir)


def restore_latest_backup(*, dry_run: bool = False) -> Dict[str, Any]:
    """一键恢复到上一个好的版本：本机自动备份库里最近一份。

    真恢复，不是摆设：带解密密钥 + 备份时的源映射；先校验、再给当前
    数据备一份恢复前快照、再动手；恢复失败自动用快照回到恢复前的样子。
    dry_run=True 时只校验（给恢复演练用），不写任何文件、不备快照。
    """
    from ..backup.auto_backup import AUTO_BACKUP_SUBDIR

    from src.common.restore_value import judged_dry_run

    dry_run = judged_dry_run(dry_run)
    data_dir = _data_dir()
    latest = _latest_usable_backup(_light_manager(AUTO_BACKUP_SUBDIR))
    if latest is None:
        return {"ok": False, "message": "没有可恢复的备份：先等每天 03:00 的自动备份跑一次，或者手动备一份。"}
    try:
        manager = _local_backup_manager(
            data_dir, subdir=AUTO_BACKUP_SUBDIR, backup_id=latest.backup_id
        )
    except ValueError as exc:
        return {"ok": False, "message": str(exc)}
    return _restore_with_snapshot(
        data_dir, manager=manager, backup_id=latest.backup_id, dry_run=dry_run
    )


def restore_backup_by_id(backup_id: str, *, collection: str = "auto") -> Dict[str, Any]:
    """恢复本机备份库里指定的一份（自动备份或恢复前快照）。

    最近一份不一定是好的那份（坏数据也可能已被自动备份进去）：灾难恢复
    要能挑一份更早的好备份。流程与一键恢复相同：先校验、再备快照、再动手，
    失败自动回滚到快照。
    """
    from ..backup.auto_backup import AUTO_BACKUP_SUBDIR, PRE_RESTORE_SUBDIR

    from src.common.backup_value import judged_backup_id
    from src.common.restore_value import judged_collection

    cleaned = judged_backup_id(backup_id)
    if not cleaned:
        return {"ok": False, "message": "请先选一份备份。"}
    if judged_collection(collection) is None:
        return {"ok": False, "message": "恢复来源不对：只能从本机自动备份或恢复前快照里选。"}
    subdir = PRE_RESTORE_SUBDIR if collection == "pre-restore" else AUTO_BACKUP_SUBDIR
    if _light_manager(subdir).get_backup(cleaned) is None:
        return {"ok": False, "message": "没找到这份备份：可能已被自动清理（自动备份只留 7 天，快照只留最近 3 份）。"}
    data_dir = _data_dir()
    try:
        manager = _local_backup_manager(data_dir, subdir=subdir, backup_id=cleaned)
    except ValueError as exc:
        return {"ok": False, "message": str(exc)}
    return _restore_with_snapshot(data_dir, manager=manager, backup_id=cleaned)


def run_restore_drill() -> Dict[str, Any]:
    """恢复演练：真恢复最近备份到临时目录并对账，跑通/跑不通都如实记一条。"""
    from ..backup.auto_backup import run_temp_restore_drill

    from src.common.restore_value import (
        clean_drill_record, judged_drill_history)

    try:
        outcome = run_temp_restore_drill(_data_dir())
    except Exception:
        # 演练跑不起来也是失败记录，绝不 500、绝不回吐原文。
        outcome = {"ok": False, "backup_id": None,
                   "message": "恢复演练没跑起来：备份或数据目录不对。"}
    record = clean_drill_record(outcome, at=_now_iso())
    state = load_state()
    if type(state) is not dict:
        state = _default_state()
    # drill-check 20261227: tampered non-list drills crashed the
    # append and the ledger grew without bound; judged history
    # keeps only clean rows, capped at the newest 100.
    state["drills"] = (judged_drill_history(state.get("drills"))
                       + [record])[-100:]
    save_state(state)
    return record


def set_offsite_target(target: str) -> Dict[str, Any]:
    """配异地/外盘备份目标位置（只配位置，不假装已自动异地）。"""
    cleaned = str(target or "").strip()
    if not cleaned:
        raise ValueError("请先填异地备份的目标位置（比如另一个盘的文件夹或 U 盘路径）")
    state = load_state()
    state["offsite"] = {"target": cleaned, "last_triggered_at": None,
                        "last_result": None, "automatic": False}
    save_state(state)
    return state["offsite"]


def trigger_offsite_backup() -> Dict[str, Any]:
    """手动触发一次异地备份：把最近一次自动备份拷到目标位置，并记状态。"""
    from ..backup.auto_backup import AUTO_BACKUP_SUBDIR
    from ..backup.backup_manager import BackupManager

    offsite = load_state().get("offsite", {})
    target = str(offsite.get("target") or "").strip()
    if not target:
        return {"ok": False, "message": "还没配异地备份的目标位置：先在备份页填一个目标位置（另一个盘或 U 盘），再点手动备份。"}
    manager = BackupManager(backup_dir=_data_dir() / "backups" / AUTO_BACKUP_SUBDIR)
    latest = manager.latest_backup()
    if latest is None or not latest.file_path:
        return {"ok": False, "message": "没有可拷的备份：先等自动备份跑一次。"}
    try:
        dest_dir = Path(target)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / Path(str(latest.file_path)).name
        shutil.copy2(str(latest.file_path), str(dest))
    except Exception as exc:  # noqa: BLE001
        result = {"ok": False, "message": f"异地备份没拷过去：{exc}。请检查目标位置写得对不对、盘在不在。"}
        state = load_state()
        state["offsite"] = {**offsite, "last_triggered_at": _now_iso(), "last_result": result}
        save_state(state)
        return result
    result = {"ok": True, "message": f"已把最近一次备份拷到异地位置：{dest}。注意：这只是手动触发的一次，自动异地还没做。"}
    state = load_state()
    state["offsite"] = {**offsite, "target": target, "last_triggered_at": _now_iso(),
                        "last_result": result, "automatic": False}
    save_state(state)
    return result


# ---------------------------------------------------------------------------
# 第 18 项：多设备同步一套数据
# ---------------------------------------------------------------------------

def record_sync(account_id: str, device_id: str, *, base_version: Optional[int] = None) -> Dict[str, Any]:
    """多设备同步：同一账号只存一份数据（本来就是一份 sqlite，不按设备分）。

    后到的写覆盖先到的（last-write-wins），冲突留一条记录：调用方传
    ``base_version``，与当前版本对不上就记“冲突：后到的为准”。
    """
    account = str(account_id)
    device = str(device_id or "unknown")
    state = load_state()
    sync = state.setdefault("sync", {})
    record = sync.get(account, {"version": 0, "conflicts": [], "devices": []})
    if not isinstance(record, dict):
        raise ValueError("同步记录已损坏，版本号无法判定")
    current_version = judged_counter_version(record.get("version", 0))
    if current_version is None:
        raise ValueError("同步记录已损坏，版本号无法判定")
    judged_base = None
    if base_version is not None:
        judged_base = judged_counter_version(base_version)
        if judged_base is None:
            raise ValueError("base_version 必须是整数版本号")
    conflict = None
    if judged_base is not None and judged_base != current_version:
        conflict = {
            "at": _now_iso(), "device_id": device,
            "base_version": judged_base,
            "current_version": current_version,
            "resolution": "后到的为准（last-write-wins），先到的那份被覆盖了",
        }
        record.setdefault("conflicts", []).append(conflict)
    record["version"] = current_version + 1
    record["last_device"] = device
    record["last_at"] = _now_iso()
    if device not in record.setdefault("devices", []):
        record["devices"].append(device)
    sync[account] = record
    save_state(state)
    return {
        "account_id": account, "version": record["version"],
        "conflict": conflict,
        "message": (
            "同步冲突：你这台设备的数据是旧版本，我按后到的为准覆盖了，冲突已记下来。"
            if conflict else "已同步：同一账号所有设备看到的都是同一份数据。"
        ),
    }


def sync_state(account_id: str) -> Dict[str, Any]:
    record = load_state().get("sync", {}).get(str(account_id))
    if record is None:
        return {"account_id": str(account_id), "version": 0, "devices": [],
                "conflicts": [], "message": "这个账号还没在多设备上同步过。"}
    return {"account_id": str(account_id), **record}


# ---------------------------------------------------------------------------
# 第 17 项：恢复码提醒＋恢复入口
# ---------------------------------------------------------------------------

RECOVERY_REMINDER_TEXT = (
    "请把恢复码记好（抄在纸上或存在你信任的地方）：它是忘记密码时唯一能"
    "重置密码的东西，只在建账号成功时显示这一次，丢了就找不回来。"
)


def recovery_entry() -> Dict[str, Any]:
    """恢复入口说明：接线已有恢复码重置机制（登录页“忘记密码 → 恢复码重置”），
    不重写认证核心。远程重置只在服务端显式允许时才放行，见 accounts.py。"""
    return {
        "entry": "登录页 → “忘记密码” → “用恢复码重置”",
        "local_only_by_default": True,
        "reminder": RECOVERY_REMINDER_TEXT,
        "message": "恢复码只在建账号成功时显示一次；重置密码成功后旧恢复码即失效，请记好新码。",
    }


def ack_recovery_reminder(account_id: str) -> Dict[str, Any]:
    state = load_state()
    state.setdefault("recovery_ack", {})[str(account_id)] = {
        "acked_at": _now_iso(), "reminder": RECOVERY_REMINDER_TEXT,
    }
    save_state(state)
    return {"account_id": str(account_id), "acked": True,
            "message": "已记下你保存好了恢复码，下次不再提醒这一条。"}


# ---------------------------------------------------------------------------
# 第 19 项：每天早上 8 点推今天待办（走现有例程机制）
# ---------------------------------------------------------------------------

def build_daily_digest_text(owner: str) -> str:
    """今天待办的结果汇总（只报结果，不推过程）。

    内容来自真实记录：今天到点的例程＋未处理的三类通知；没有就是老实
    的“今天没待办”，不编。
    """
    lines = ["今天的待办汇总："]
    try:
        from ..tasks.routines import _digest_date, _digest_today, get_routine_store

        store = get_routine_store()
        routines = store.list_routines(owners=[str(owner)], limit=100)
        today = _digest_today()
        due = []
        for routine in routines:
            nxt = routine.get("next_run_at")
            if nxt and _digest_date(float(nxt)) == today:
                due.append(str(routine.get("name") or routine.get("routine_id")))
        if due:
            lines.append("今天要跑的例程：" + "、".join(due))
    except Exception:  # noqa: BLE001 - 例程库读不到时不让汇总整个失败
        logger.warning("daily digest could not read routines", exc_info=True)
    pending = [n for n in list_notices(owner, only_unacked=True) if n["kind"] in ("stuck", "needs_decision")]
    if pending:
        lines.append("还需要你处理的：")
        for notice in pending[:10]:
            lines.append(f"· {notice['title']}——{notice['body']}")
    if len(lines) == 1:
        lines.append("今天没有待办。")
    return "\n".join(lines)


def ensure_morning_digest(owner: str, *, created_by: Optional[str] = None) -> Dict[str, Any]:
    """确保“每天早上 8 点待办汇总”例程存在（走现有例程机制，不新造定时系统）。"""
    from ..tasks.routines import ensure_morning_digest_routine

    routine = ensure_morning_digest_routine(
        owner_account_id=str(owner), created_by=str(created_by or owner),
    )
    return {
        "routine_id": routine.get("routine_id"),
        "name": routine.get("name"),
        "schedule": routine.get("schedule"),
        "timezone": routine.get("timezone"),
        "enabled": routine.get("enabled"),
        "message": "每天早上 8 点的待办汇总已开着（走例程机制）；设置里关掉“每天待办汇总”就能停。",
    }


# ---------------------------------------------------------------------------
# 第 8 项：错过规则文本（实现在 src/tasks/routines.py）
# ---------------------------------------------------------------------------

MISSED_RUN_RULE = _MISSED_RULE_TEXT


# ---------------------------------------------------------------------------
# 第 12 项：主线说明
# ---------------------------------------------------------------------------

MAINLINE = {
    "knowledge": {
        "mainline": "src/api/routes/knowledge.py（网关挂载的 /v1/knowledge，真实 RAG 管线）",
        "deprecated": [
            "旧 src/api 知识脚手架已删（backend-five11）；知识面唯一权威是主线。",
        ],
    },
    "memory": {
        "mainline": "src/gateway/account_memory.py（按账号隔离的 sqlite 记忆，主线）",
        "deprecated": [
            "旧 src/api 记忆脚手架已删（backend-five11）；记忆面唯一权威是主线。",
            "src/knowledge/memory.py：知识库内部的记忆组件（旧 memory_system 已退役删除），"
            "只作为 RAG 内部使用，不再作为面向用户的第二套记忆入口；新记忆一律走主线。",
        ],
    },
}


# ---------------------------------------------------------------------------
# HTTP 路由（/v1/me 正式面；挂载见 src/gateway/main.py）
# ---------------------------------------------------------------------------

# proof40/41/42: formal faces /v1/me/settings + /v1/me/notifications + /v1/me/backup (old a2a faces deleted)
settings_router = APIRouter(prefix="/v1/me", tags=["me"])


def _principal(context=Depends(require_account_principal)):
    return context


def _write_principal(context=Depends(require_write_account_principal)):
    """R6 Fix-A (R6-2): shared/global writes -- viewer refused 403 upstream."""
    return context


def _require_bot_owner(context, bot_id: str) -> None:
    """R6 Fix-A (R6-2, C-0289/C-0292): a Bot's usage cap / status may only be
    set by an account that can see the Bot (owner or ancestor in the tree)
    or by root. An empty id carries no Bot (legacy probe shape) and a
    nonexistent id keeps the historical behaviour (no Bot to own)."""
    bot_id = str(bot_id or "").strip()
    if not bot_id:
        return
    if context.is_root:
        return
    try:
        from src.workbench.store import get_workbench_store

        owner = get_workbench_store().get_bot_owner(bot_id)
    except Exception:  # noqa: BLE001 - store unavailable -> fail closed
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "无权操作该 Bot")
    if owner is None:
        return
    visible = list(context.subtree or ()) or [context.principal]
    if owner not in visible:
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "无权操作他人的 Bot")
    # Space 成员门（backend-five20，space_guard 单权威）：owner/祖先
    # 命中不绕门——space-bound 员工的用量/额度对非成员中性 404，
    # 与不存在同形零副作用；legacy 员工沿 owner 口径不变。
    from .space_guard import agent_space_member_ok

    if not agent_space_member_ok(context.principal, bot_id,
                                 is_root=context.is_root):
        raise HTTPException(404, detail={
            "code": "company_or_space_not_found",
            "message": "找不到该员工/Space"})


# 哨兵：区分 PUT 里“没传 theme”（不动）与“传了 null”（清掉手动主题）。
_SETTING_UNSET = object()


class SettingsBody(BaseModel):
    language: Optional[str] = None
    timezone: Optional[str] = None
    daily_digest_enabled: Optional[bool] = None
    cost_routing_enabled: Optional[bool] = None
    theme: Any = _SETTING_UNSET
    notifications_read: Optional[List[str]] = None
    expected_version: Optional[int] = None


class MemoryImportJsonBody(BaseModel):
    filename: str = "import.json"
    content: str = ""


class InviteBody(BaseModel):
    principal: str = Field(..., min_length=1, max_length=64)
    ttl_days: StrictInt = DEFAULT_INVITE_TTL_DAYS
    role: str = "viewer"


class OffsiteBody(BaseModel):
    target: str = ""


class SyncBody(BaseModel):
    device_id: str = ""
    base_version: Optional[int] = None


class DispatchBody(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    bot_id: str = ""
    payload: Dict[str, Any] = Field(default_factory=dict)


class NoticeBody(BaseModel):
    kind: str = Field("", max_length=32)
    title: str = Field("", max_length=500)
    body: str = Field("", max_length=5000)


class CapBody(BaseModel):
    bot_id: str = ""
    cap_usd: Optional[float] = None


@settings_router.get("/settings")
def get_settings(context=Depends(_principal)) -> Dict[str, Any]:
    return get_account_settings(context.principal)


@settings_router.put("/settings")
def put_settings(body: SettingsBody, context=Depends(_principal)) -> Dict[str, Any]:
    try:
        return set_account_settings(
            context.principal,
            language=body.language,
            timezone=body.timezone,
            daily_digest_enabled=body.daily_digest_enabled,
            cost_routing_enabled=body.cost_routing_enabled,
            **({"theme": body.theme} if body.theme is not _SETTING_UNSET else {}),
            notifications_read=body.notifications_read,
            expected_version=body.expected_version,
        )
    except SettingsConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "SETTINGS_CONFLICT",
                "message": "另一台设备刚才改了设置，这次没写进去——已按最新的来，没悄悄说已同步。",
                "current": exc.current,
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


def _origin_same_as_host(origin: str, host_header: str) -> bool:
    """Origin 与 Host 是否同源；判定归 origin_value 唯一权威
    （origin-check 收敛 main/a2a/auth 三处同形手写）。"""
    from src.common.origin_value import same_origin_as_host

    return same_origin_as_host(origin, host_header)


def _ws_viewer(websocket: WebSocket):
    """WS 握手鉴权：令牌必验，Origin 若带必须与 Host 同源。

    令牌走与 HTTP 相同的三头（X-Jarvis-Token / X-Liuhao-Token /
    Authorization: Bearer，桌宠已发 Bearer）；浏览器 WebSocket 不能设
    自定义头，允许 ``?token=`` 查询参数兜底。校验复用 policy 的唯一
    实现（含账号撤销/离席锁预检）并要求 human 主体，与 HTTP 端点同
    口径。Origin：跨站页面直连回环端口时 Origin 是外站来源、与 Host
    不一致 → 拒绝；无 Origin 的本机客户端（桌宠）靠令牌放行。
    通过返回订阅者账号上下文（PushHub 受众过滤用，含 root/
    standalone 口径，与 HTTP require_account_principal 同源），
    不过返回 None。
    """
    # csrf-check-b：握手判定归 websocket_value 唯一权威
    # （此前只判 Origin 同源，无 Origin + 外站 Referer/
    # Sec-Fetch cross-site 照握手，与网关闸口径分裂；
    # 影子空 Origin 不是缺席同判）。
    from ..common.websocket_value import websocket_handshake_allowed

    if not websocket_handshake_allowed(
            websocket.headers.get("origin"),
            str(websocket.headers.get("host") or ""),
            websocket.headers.get("sec-fetch-site"),
            referer=websocket.headers.get("referer"),
            referrer=websocket.headers.get("referrer")):
        return None
    from .policy import _human_claims, require_bearer_payload

    query_token = str(websocket.query_params.get("token") or "").strip()
    authorization = websocket.headers.get("authorization")
    # Garbage Authorization must not shadow the ?token= fallback
    # (bearer-check-d, same fall-through as policy extract).
    from ..common.token_value import bearer_token_or_none

    if bearer_token_or_none(authorization) is None and query_token:
        authorization = f"Bearer {query_token}"
    try:
        payload = require_bearer_payload(
            websocket.headers.get("x-jarvis-token"),
            websocket.headers.get("x-liuhao-token"),
            authorization,
        )
        _human_claims(payload)
        return require_account_principal(payload)
    except Exception:  # noqa: BLE001 - 无令牌/假令牌/非人类一律拒绝握手
        return None


@settings_router.get("/backup/status")
def get_backup_status(context=Depends(_principal)) -> Dict[str, Any]:
    return backup_status()


@settings_router.get("/backup/list")
def get_backup_list(context=Depends(_principal)) -> Dict[str, Any]:
    return list_local_backups()


class RestoreBody(BaseModel):
    backup_id: str = ""
    collection: str = "auto"


@settings_router.post("/backup/restore")
def post_restore_by_id(body: RestoreBody, context=Depends(_write_principal)) -> Dict[str, Any]:
    outcome = restore_backup_by_id(body.backup_id, collection=body.collection or "auto")
    if not outcome.get("ok"):
        raise HTTPException(status_code=409, detail=outcome.get("message", "恢复没成功"))
    return outcome


@settings_router.post("/backup/restore-latest")
def post_restore_latest(context=Depends(_write_principal)) -> Dict[str, Any]:
    outcome = restore_latest_backup()
    if not outcome.get("ok"):
        raise HTTPException(status_code=409, detail=outcome.get("message", "恢复没成功"))
    return outcome


@settings_router.post("/backup/drill")
def post_restore_drill(context=Depends(_write_principal)) -> Dict[str, Any]:
    return run_restore_drill()


def run_backup_now() -> Dict[str, Any]:
    """手动立刻备一份：跟每天 03:00 的自动备份同一份代码、同一位置。

    备份页一直写着“或者手动备一份”，但以前根本没有这个口子——自动备份
    又要等半夜，页上永远是“最近还没备份过”。失败时抛异常，由调用方
    转成 409 人话，不静默吞掉。
    """
    from ..backup.auto_backup import run_daily_auto_backup

    meta = run_daily_auto_backup(_data_dir(), description="手动备份（备份页“立即备份一次”）", respect_resource_pressure=False)
    return {
        "ok": True,
        "backup_id": meta.backup_id,
        "timestamp": meta.timestamp,
        "size_bytes": meta.size_bytes,
        "message": f"已备好一份备份（{meta.backup_id}），大小 {meta.size_bytes} 字节。",
    }


@settings_router.post("/backup/run-now")
def post_run_backup_now(context=Depends(_write_principal)) -> Dict[str, Any]:
    try:
        return run_backup_now()
    except Exception as exc:  # noqa: BLE001 - 失败原因要原样告诉页面
        raise HTTPException(status_code=409, detail=f"备份没跑成：{exc}") from exc


def todo_counts(context: Any, request: Optional[Request] = None) -> Dict[str, int]:
    """F1 角标真值聚合：待办三类计数 + 合计（全产品唯一聚合口径）。

    取数全部复用各域现成口径，不另写一份查询：
    * 提醒待确认：``ReminderStore.count_pending_ack``（与
      ``latest_pending_ack`` 同 WHERE）；store 经提醒服务的现成路径拿——
      照 ``gateway/reminders.py`` 的 ``_service`` 模式：优先网关进程内
      托管排程器对应的 service，否则默认 service 单例；
    * 待批：``gateway/approvals.py`` 的 ``pending_approval_count`` +
      ``_owners_for``（即 ``GET /v1/approvals/summary`` 的同一查询与
      同一可见范围口径；视角由本端点的账号上下文同构构造）；
    * 未确认通知：``list_notices(owner, only_unacked=True)`` 的条数，
      owner 口径与本端点现状一致（``context.principal``）。
    """
    from ..tasks.reminders import get_reminder_service
    from .ai_management import GoalViewer
    from .approvals import _owners_for, pending_approval_count

    host = getattr(request.app.state, "local_scheduler_host", None) if request is not None else None
    scheduler = getattr(host, "scheduler", None) if host is not None else None
    if scheduler is not None:
        reminder_store = get_reminder_service(scheduler=scheduler).store
    else:
        reminder_store = get_reminder_service().store
    reminders_pending_ack = reminder_store.count_pending_ack(context.principal)

    viewer = GoalViewer(
        principal=context.principal,
        subtree=tuple(context.subtree or ()) or (context.principal,),
        is_root=bool(context.is_root and not context.standalone),
        standalone=bool(context.standalone),
    )
    approvals_pending = pending_approval_count(_owners_for(viewer), viewer)

    notifications_unacked = len(list_notices(
        context.principal, only_unacked=True, is_root=bool(context.is_root)))
    return {
        "reminders_pending_ack": int(reminders_pending_ack),
        "approvals_pending": int(approvals_pending),
        "notifications_unacked": int(notifications_unacked),
        "total": int(reminders_pending_ack) + int(approvals_pending) + int(notifications_unacked),
    }


@settings_router.get("/notifications")
def get_notifications(request: Request, only_unacked: bool = Query(False),
                      context=Depends(_principal)) -> Dict[str, Any]:
    return {
        "notifications": list_notices(
            context.principal, only_unacked=only_unacked,
            is_root=bool(context.is_root)),
        "counts": todo_counts(context, request),
        "note": "只推三类：做完了 / 卡住了 / 要他拍板；过程流水不推。"}


@settings_router.post("/notifications")
def post_notice(body: NoticeBody, context=Depends(_principal)) -> Dict[str, Any]:
    try:
        return push_notice(body.kind, body.title, body.body, owner=context.principal)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@settings_router.post("/notifications/{notice_id}/ack")
def post_ack_notice(notice_id: str, context=Depends(_write_principal)) -> Dict[str, Any]:
    # ack only one's own notice; owner-less legacy notices belong
    # to root only (not any write-capable account); root may ack any.
    notice = next(
        (n for n in _load_notice_state().get("notifications", [])
         if _judged_notice_id(n) == _judged_notice_id(
             {"id": notice_id}) and _judged_notice_id(n)),
        None,
    )
    if notice is not None and not context.is_root and not _notice_belongs_to(
            notice, context.principal, False):
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "只能确认自己的通知")
    return {"acked": ack_notice(notice_id)}


@settings_router.post("/notifications/ack-all")
def post_ack_all_notices(context=Depends(_write_principal)) -> Dict[str, Any]:
    """E6 569 通知全部已读（只确认自己的；root 另含无主，绝不抹他人）。"""
    return {"acked_count": ack_all_notices(
        context.principal, is_root=context.is_root is True)}


@settings_router.delete("/notifications/{notice_id}")
def delete_notice_endpoint(notice_id: str, context=Depends(_write_principal)) -> Dict[str, Any]:
    """E6 568 通知删除（只能删自己的通知，口径同 ack）。"""
    notice = next(
        (n for n in _load_notice_state().get("notifications", [])
         if _judged_notice_id(n) == _judged_notice_id(
             {"id": notice_id}) and _judged_notice_id(n)),
        None,
    )
    if notice is not None and not context.is_root and not _notice_belongs_to(
            notice, context.principal, False):
        raise deny(403, "ACCOUNT_SCOPE_DENIED", "只能删除自己的通知")
    return {"deleted": delete_notice(notice_id)}
