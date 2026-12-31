"""工作台 Bot / 分组 / 群聊存储（SQLite）。

工作台的 Bot、分组、群聊、置顶以前只活在浏览器 localStorage 里：单机
刷新还在，换设备就没了，备份带不走，子账号和多设备也对不上。本模块
把它们落到后端数据库，和协作空间（``src/spaces/store.py``）同一套
模式：按账号隔离，Owner（root）看到整棵子树，成员只看到自己的，
看不见的当不存在（接口返回 404，不区分“没有”和“无权”）。

表：
- ``bots``：Bot 本体（名字/职责/性格/配色/模型/置顶/隐藏/所属分组/例程）。
- ``bot_groups``：分组（名字/是否折叠/排序）。
- ``group_chats``：群聊（名字/是否归档/是否已退群）。
- ``group_chat_members``：群聊成员（Bot id 集合；贾维斯是隐式成员，不存表）。

``jarvis`` 是贾维斯本人的固定 id，不是 Bot 行：建 Bot、迁移时跳过它。
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from src.common.sqlite_connection import connect_sqlite
from src.common.data_paths import resolve_store_path
from src._time import utc_now_iso_aware as _now_iso
from src.common.json_codec import dumps_json, loads_json
from src.common.mood_value import mood_or_empty, mood_or_none
from src.common.role_value import is_chief_config
from src.common.profile_value import (
    PROFILE_CAPS, PROFILE_LABELS, REGISTRY_CAPS, REGISTRY_LABELS,
    order_index_or_none, order_index_or_zero, profile_flag,
    profile_flag_or_none, profile_or_empty, profile_or_none,
    avatar_url_or_empty, registry_or_empty, registry_or_none,
    system_prompt_or_empty,
    system_prompt_or_none)
from src.common.singleton import LazySingleton
from src.common.group_value import (
    clean_group_chat_row, group_bot_id_or_none, group_chat_id_or_none,
    group_flag_or_none, group_members_or_none, group_name_or_none,
    group_owner_or_none, group_principals_or_empty)

_log = logging.getLogger(__name__)

#: 贾维斯本人的固定 id：不是 Bot，不进 bots 表。
JARVIS_ID = "jarvis"

#: 吉祥物家族头像 id（UI/UX 2.0 Registry 字段 avatar_id 的合法取值）：
#: jarvis-family-01 .. jarvis-family-14 共 14 款；空串 = 未选（前端走
#: 默认头像）。00 = JARVIS 本体头像，只许总负责人（chief）用，普通
#: 员工选 00 拒绝；15 起亦非法。
MASCOT_AVATAR_IDS = frozenset(
    f"jarvis-family-{index:02d}" for index in range(1, 15)
)


class RegistryFieldError(ValueError):
    """Registry 增量字段（avatar_id / parent_agent_id 等）不合规。

    继承 ValueError 方便既有调用方按值错误处理；``code`` 给网关层
    原样放进 422 的 detail.code，前端据此定位字段。
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


CHIEF_AVATAR_ID = "jarvis-family-00"


def _is_chief_config(cfg: Any) -> bool:
    """advanced_config 是否声明总负责人（chief）。

    判定唯一权威 src/common/role_value：显式角色为准，
    is_chief 字符串 "false" 等假值旗标绝不授予 chief。
    """
    return is_chief_config(cfg)


def _registry_field_judge(method, params):
    from src.dual_engine.registry_fields import judge

    return judge(method, "", params)


def validate_avatar_id(value: Any, *, allow_chief: bool = False) -> str:
    """avatar_id 归一化校验：None/空串 = 未选；合法家族 id 原样返回。

    jarvis-family-00 是 JARVIS 本体头像：仅 allow_chief（总负责人）
    时合法，普通员工选 00 拒绝。其余一律抛 RegistryFieldError
    （网关转 422），绝不悄悄存进一个前端画不出来的头像 id。

    判定唯一权威是 TS 核心
    ``sidecar/src/registry-field-judgement.ts``（IPC
    ``registry.fields``，dual-engine 138A）；本函数只提取
    typed facts（空/custom/家族/chief 等值探针、allow_chief
    布尔、转换与探针错误步）并按 verdict 在本地回填清洗值
    与错误文案——avatar_id 原文不进 IPC。核心不可用
    fail-closed 抛错，绝不编造放行、绝不落库。探针按旧
    短路顺序提取，转换/探针错误按旧序重放，Python 旧判定
    已删。
    """
    facts = {
        "convert_error": False, "is_empty": False,
        "is_custom": False, "in_mascot": False,
        "allow_chief": False, "is_chief": False,
        "error_step": -1,
    }
    captured = None
    avatar_id = ""
    try:
        avatar_id = str(value or "").strip()
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        captured = exc
        facts["convert_error"] = True
        facts["error_step"] = 0
    else:
        try:
            facts["is_empty"] = not avatar_id
        except Exception as exc:  # noqa: BLE001 - 按旧序重放
            captured = exc
            facts["error_step"] = 1
        else:
            if not facts["is_empty"]:
                try:
                    facts["is_custom"] = bool(avatar_id == "custom")
                except Exception as exc:  # noqa: BLE001
                    captured = exc
                    facts["error_step"] = 2
                else:
                    if not facts["is_custom"]:
                        try:
                            facts["in_mascot"] = bool(
                                avatar_id in MASCOT_AVATAR_IDS)
                        except Exception as exc:  # noqa: BLE001
                            captured = exc
                            facts["error_step"] = 3
                        else:
                            if not facts["in_mascot"]:
                                try:
                                    facts["allow_chief"] = bool(
                                        allow_chief)
                                except Exception as exc:  # noqa: BLE001
                                    captured = exc
                                    facts["error_step"] = 4
                                else:
                                    if facts["allow_chief"]:
                                        try:
                                            facts["is_chief"] = bool(
                                                avatar_id
                                                == CHIEF_AVATAR_ID)
                                        except Exception as exc:  # noqa: BLE001
                                            captured = exc
                                            facts["error_step"] = 5
    verdict = _registry_field_judge("avatar_id", facts)
    outcome = verdict.get("outcome")
    if outcome == "ok":
        return avatar_id
    if outcome == "error":
        raise captured
    raise RegistryFieldError(
        "invalid_avatar_id",
        f"头像不在吉祥物家族列表里：{avatar_id}"
        "（可选 jarvis-family-01 至 jarvis-family-14，或留空）。",
    )


def _sanitized_avatar_id(value: Any) -> str:
    """同步/迁移路径的宽容版：合法保留，非法按未选处理，不拖垮整批同步。"""
    avatar_id = str(value or "").strip()
    if avatar_id in (CHIEF_AVATAR_ID, "custom") or avatar_id in MASCOT_AVATAR_IDS:
        return avatar_id
    return ""


def default_avatar_id(seed: Any, *, chief: bool = False) -> str:
    """无头像时的家族默认分配（Hughes 定版：不显字母占位）。

    chief/JARVIS 本体恒 jarvis-family-00 不可换；普通 Bot 按 seed
    （bot id）确定性落 01..14，同一 Bot 每次同款、四处一致。
    """
    if chief:
        return CHIEF_AVATAR_ID
    digest = 0
    for ch in str(seed or ""):
        digest = (digest * 31 + ord(ch)) & 0xFFFFFFFF
    return f"jarvis-family-{digest % 14 + 1:02d}"


def _assigned_avatar_id(bot: Dict[str, Any]) -> str:
    """旧行/无头像 Bot 应补的头像：chief 或预建行→00，其余默认款。

    预建真标识是 id 前缀 jarvis-bot-*，绝不按名字识别：首位 CEO
    预填名正是「贾维斯」，成员同名绝不因此拿到本体 00
    （mascot-check 2026-12-26，与 gateway _is_prebuilt_bot 同口径）。
    """
    chief = _is_chief_config(bot.get("advanced_config")) or str(
        bot.get("id") or ""
    ).startswith("jarvis-bot-")
    return default_avatar_id(bot.get("id"), chief=chief)


def _needs_avatar(bot: Dict[str, Any]) -> bool:
    avatar_id = str(bot.get("avatar_id") or "")
    if avatar_id not in (MASCOT_AVATAR_IDS | {CHIEF_AVATAR_ID, "custom"}):
        return True
    # 成员持有本体 00（降级残留/按名误授存量行）须换回家族款。
    if avatar_id == CHIEF_AVATAR_ID:
        return _assigned_avatar_id(bot) != CHIEF_AVATAR_ID
    return False


def _judged_registry(fields: Dict[str, Any]) -> Dict[str, str]:
    """Direct-write registry fields: invalid raises, no half Bot."""
    judged = {}
    for _field, _cap in REGISTRY_CAPS.items():
        if _field == "parent_agent_id":
            continue
        _value = registry_or_none(_field, fields.get(_field))
        if _value is None:
            raise RegistryFieldError(
                f"invalid_{_field}",
                f"{REGISTRY_LABELS[_field]}不合法"
                f"（{_cap} 字内单行文本）。")
        judged[_field] = _value
    return judged


#: memory_scope 合法取值（UI/UX 2.0 补充决议）：记忆可见范围。
#: private = 仅本 Bot；department = 同部门共享；global = 全局共享。
MEMORY_SCOPES = frozenset({"private", "department", "space", "company", "global"})
DEFAULT_MEMORY_SCOPE = "private"


def validate_memory_scope(value: Any) -> str:
    """memory_scope 归一化校验：None/空串 = 默认 private。

    合法三值（大小写不敏感、去空白）原样小写返回；其余抛
    RegistryFieldError（网关转 422），绝不悄悄存一个记忆层不认的
    范围值（存错范围 = 记忆可能被错误共享或错误隔离）。
    判定唯一权威同归 TS 核心（dual-engine 138A，IPC
    ``registry.fields``）；本函数只提取 typed facts（空/
    已知范围等值探针、转换与探针错误步）并按 verdict 在
    本地回填清洗值、默认 private 与错误文案——memory_scope
    原文不进 IPC。核心不可用 fail-closed 抛错，绝不编造
    范围、绝不落库。Python 旧判定已删。
    """
    facts = {
        "convert_error": False, "is_empty": False,
        "in_scopes": False, "error_step": -1,
    }
    captured = None
    scope = ""
    try:
        scope = str(value or "").strip().lower()
    except Exception as exc:  # noqa: BLE001 - 按旧序重放
        captured = exc
        facts["convert_error"] = True
        facts["error_step"] = 0
    else:
        try:
            facts["is_empty"] = not scope
        except Exception as exc:  # noqa: BLE001 - 按旧序重放
            captured = exc
            facts["error_step"] = 1
        else:
            if not facts["is_empty"]:
                try:
                    facts["in_scopes"] = bool(scope in MEMORY_SCOPES)
                except Exception as exc:  # noqa: BLE001
                    captured = exc
                    facts["error_step"] = 2
    verdict = _registry_field_judge("memory_scope", facts)
    outcome = verdict.get("outcome")
    if outcome == "default":
        return DEFAULT_MEMORY_SCOPE
    if outcome == "ok":
        return scope
    if outcome == "error":
        raise captured
    raise RegistryFieldError(
        "invalid_memory_scope",
        f"记忆范围不合法：{scope}"
        "（可选 private / department / space / company / global，或留空走默认 private）。",
    )


def _sanitized_memory_scope(value: Any) -> str:
    """同步/迁移/读老行路径的宽容版：合法保留，非法/缺失按 private。"""
    scope = str(value or "").strip().lower()
    return scope if scope in MEMORY_SCOPES else DEFAULT_MEMORY_SCOPE


def _validate_parent_agent_id(
    conn: sqlite3.Connection, owner: str, bot_id: str, value: Any
) -> str:
    """parent_agent_id 归一化校验，返回落库值（空串 = 无上级）。

    规则（UI/UX 2.0 组织图 reportsTo 的后端事实源）：
    - None/空串合法（顶层员工）；
    - ``jarvis`` 合法（直属贾维斯本人，贾维斯不是 Bot 行）；旧
      reportsTo 值「贾维斯」/``Jarvis`` 兼容归一化为 ``jarvis``；
    - 否则必须是同 owner 的既有 Bot（同 owner 即调用者可见：能看见
      本 Bot 的主体集合必然含该 owner，也就看得见上级）；旧数据按
      名字写上级时，同 owner 唯一同名归一化为该 Bot id 落库，
      重名歧义拒绝（绝不猜，防重名串话）；
    - 禁自指；禁环（沿上级链上溯，回到本 Bot 或链内自环都拒绝）。
    落库值永远是不可变 Agent ID，不存名字。不合规抛
    RegistryFieldError（网关转 422）。
    """
    from .agent_identity import is_jarvis_ref, normalize_name

    parent_id = str(value or "").strip()
    if not parent_id:
        return parent_id
    if is_jarvis_ref(parent_id):
        return JARVIS_ID
    exists = conn.execute(
        "SELECT 1 FROM bots WHERE id = ?", (parent_id,)
    ).fetchone()
    if exists is None:
        wanted = normalize_name(parent_id)
        matches = [
            str(row[0])
            for row in conn.execute(
                "SELECT id, name FROM bots WHERE owner = ?", (owner,)
            ).fetchall()
            if normalize_name(row[1]) == wanted
        ]
        if len(matches) == 1:
            parent_id = matches[0]
        elif len(matches) > 1:
            raise RegistryFieldError(
                "invalid_parent_agent_id",
                f"上级名字「{parent_id}」对应多位同名员工，无法确定是哪一位；"
                "请改用上级员工的 Agent ID。",
            )
    if parent_id == bot_id:
        raise RegistryFieldError(
            "invalid_parent_agent_id", "上级不能是 Bot 自己。"
        )
    seen = {bot_id}
    cursor_id = parent_id
    is_direct_parent = True
    while cursor_id and cursor_id != JARVIS_ID:
        if cursor_id in seen:
            raise RegistryFieldError(
                "invalid_parent_agent_id",
                "上级关系成环：沿上级链会回到本 Bot 或形成闭环。",
            )
        seen.add(cursor_id)
        row = conn.execute(
            "SELECT owner, parent_agent_id FROM bots WHERE id = ?",
            (cursor_id,),
        ).fetchone()
        if row is None or str(row[0]) != owner:
            if is_direct_parent:
                raise RegistryFieldError(
                    "invalid_parent_agent_id",
                    f"上级 Bot 不存在或不属于同一账号：{parent_id}",
                )
            # 更上层是历史悬空引用（旧版删 Bot 未清子级 / 同步未到齐）：
            # 链到此为止，不因祖先行缺失拒绝一个本身合法的直接上级。
            break
        is_direct_parent = False
        cursor_id = str(row[1] or "").strip()
    return parent_id


_SCHEMA = """
CREATE TABLE IF NOT EXISTS bots (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL,
    name TEXT NOT NULL,
    job TEXT NOT NULL DEFAULT '',
    personality TEXT NOT NULL DEFAULT '',
    idea TEXT NOT NULL DEFAULT '',
    direction TEXT NOT NULL DEFAULT '',
    mood TEXT NOT NULL DEFAULT '',
    gender TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT '',
    accessory TEXT NOT NULL DEFAULT '',
    shape TEXT NOT NULL DEFAULT '',
    model_id TEXT NOT NULL DEFAULT '',
    system_prompt TEXT NOT NULL DEFAULT '',
    tools TEXT,
    pinned INTEGER NOT NULL DEFAULT 0,
    hidden INTEGER NOT NULL DEFAULT 0,
    group_id TEXT NOT NULL DEFAULT '',
    routines TEXT NOT NULL DEFAULT '[]',
    order_index INTEGER NOT NULL DEFAULT 0,
    avatar_url TEXT NOT NULL DEFAULT '',
    probation TEXT NOT NULL DEFAULT '',
    avatar_id TEXT NOT NULL DEFAULT '',
    parent_agent_id TEXT NOT NULL DEFAULT '',
    department TEXT NOT NULL DEFAULT '',
    fallback_model_id TEXT NOT NULL DEFAULT '',
    memory_scope TEXT NOT NULL DEFAULT 'private',
    provider_id TEXT NOT NULL DEFAULT '',
    company_id TEXT NOT NULL DEFAULT '',
    space_id TEXT NOT NULL DEFAULT '',
    archived INTEGER NOT NULL DEFAULT 0,
    archived_at TEXT NOT NULL DEFAULT '',
    advanced_config TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bots_owner ON bots(owner);
CREATE TABLE IF NOT EXISTS bot_groups (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL,
    name TEXT NOT NULL,
    folded INTEGER NOT NULL DEFAULT 0,
    order_index INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bot_groups_owner ON bot_groups(owner);
CREATE TABLE IF NOT EXISTS group_chats (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL,
    name TEXT NOT NULL,
    archived INTEGER NOT NULL DEFAULT 0,
    left_group INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_group_chats_owner ON group_chats(owner);
CREATE TABLE IF NOT EXISTS group_chat_members (
    chat_id TEXT NOT NULL,
    bot_id TEXT NOT NULL,
    joined_at TEXT NOT NULL,
    PRIMARY KEY (chat_id, bot_id)
);
CREATE INDEX IF NOT EXISTS idx_group_chat_members_chat ON group_chat_members(chat_id);
CREATE TABLE IF NOT EXISTS jarvis_routines (
    owner TEXT PRIMARY KEY,
    routines TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL
);
"""


def _tools_json(value: Any) -> Optional[str]:
    """Bot tools 字段 → 存库的 JSON 串；None = 不限制。

    接受已解析的列表、JSON 串、None；其余一律按不限制处理，绝不因
    一个坏值拖垮建 Bot / 同步 / 迁移。
    """
    if value is None:
        return None
    if isinstance(value, str):
        if not value.strip():
            return None
        try:
            parsed = loads_json(value)
        except (ValueError, TypeError):
            return None
        return (
            dumps_json([str(item) for item in parsed])
            if isinstance(parsed, list)
            else None
        )
    if isinstance(value, list):
        return dumps_json([str(item) for item in value])
    return None


def _default_db_path() -> str:
    return resolve_store_path(
        "workbench.db",
        Path(__file__).resolve().parents[2] / "data" / "workbench.db",
        env_var="JARVIS_WORKBENCH_DB",
    )


def _bot_row(row: sqlite3.Row) -> Dict[str, Any]:
    data = dict(row)
    try:
        routines = loads_json(data.get("routines") or "[]")
    except (ValueError, TypeError):
        routines = []
    data["routines"] = routines if isinstance(routines, list) else []
    data["pinned"] = profile_flag(data.get("pinned"))
    data["hidden"] = profile_flag(data.get("hidden"))
    data["order_index"] = order_index_or_zero(data.get("order_index"))
    # 试用期记录（src/ai/probation.py）：列里存 JSON；空/损坏按存量
    # 已转正解读，新建 Bot 由 create_bot 写入试用期记录。
    raw_probation = data.get("probation")
    parsed_probation = None
    if isinstance(raw_probation, str) and raw_probation.strip():
        try:
            parsed_probation = loads_json(raw_probation)
        except (ValueError, TypeError):
            parsed_probation = None
    elif isinstance(raw_probation, dict):
        parsed_probation = raw_probation
    from src.ai.probation import normalise_probation

    data["probation"] = normalise_probation(parsed_probation)
    # 老库没有 avatar_url/avatar_id 列时行里也没有键。读面判定
    # (avatar-check): avatar_url 只认本 Bot 稳定接口路径, 外链/
    # javascript:/data:/非字符串存量行读空, 不进前端 <img>;
    # avatar_id 只认家族/custom/00, 垃圾读空。
    data["avatar_url"] = avatar_url_or_empty(
        data.get("avatar_url"), data.get("id"))
    data["avatar_id"] = _sanitized_avatar_id(data.get("avatar_id"))
    # 同上：老库没有 shape 列时默认空串（未选形状）。
    data["shape"] = registry_or_empty("shape", data.get("shape"))
    data["model_id"] = registry_or_empty("model_id", data.get("model_id"))
    data["group_id"] = registry_or_empty("group_id", data.get("group_id"))
    # P0-6：独立系统提示词（老库无此列时默认空串，走默认 prompt）。
    data["system_prompt"] = system_prompt_or_empty(
        data.get("system_prompt"))
    # P0-6 工具权限：列里存 JSON 列表；NULL/空/损坏 = 不限制（None，
    # 沿用全局工具开关），区别于显式 []（一个工具都不许）。
    raw_tools = data.get("tools")
    parsed_tools = None
    if isinstance(raw_tools, str) and raw_tools.strip():
        try:
            candidate = loads_json(raw_tools)
        except (ValueError, TypeError):
            candidate = None
        if isinstance(candidate, list):
            parsed_tools = [str(item) for item in candidate]
    elif isinstance(raw_tools, list):
        parsed_tools = [str(item) for item in raw_tools]
    data["tools"] = parsed_tools
    # UI/UX 2.0 Registry 增量字段：老库没有这四列时行里也没有键，
    # 一律默认空串（未选头像 / 无上级 / 未分部门 / 无备用模型）。
    data["parent_agent_id"] = registry_or_empty(
        "parent_agent_id", data.get("parent_agent_id"))
    data["department"] = registry_or_empty(
        "department", data.get("department"))
    data["fallback_model_id"] = registry_or_empty(
        "fallback_model_id", data.get("fallback_model_id"))
    # 补充决议两字段：memory_scope 老库缺列/非法值一律 private
    # （最保守的记忆可见范围）；provider_id 是与 model_id 分开的
    # 独立不可变 ID 字符串（指向 Model Hub 的 provider 记录，
    # 改名不换 id），可空 = 未绑定 provider、走默认路由。
    data["memory_scope"] = _sanitized_memory_scope(data.get("memory_scope"))
    data["provider_id"] = registry_or_empty(
        "provider_id", data.get("provider_id"))
    data["company_id"] = registry_or_empty(
        "company_id", data.get("company_id"))
    data["space_id"] = registry_or_empty("space_id", data.get("space_id"))
    # W3 软归档：老库无此列默认未归档；归档只隐藏、不删任何数据。
    data["archived"] = bool(data.get("archived"))
    data["archived_at"] = str(data.get("archived_at") or "")
    # G2 六组高级配置：列里存 JSON；老库缺列/损坏按列字段生成默认六组，
    # 详情永远读到完整后端真值，不靠前端拼默认值冒充已保存。
    raw_cfg = data.get("advanced_config")
    parsed_cfg = None
    if isinstance(raw_cfg, str) and raw_cfg.strip() not in ("", "{}"):
        try:
            candidate = loads_json(raw_cfg)
        except (ValueError, TypeError):
            candidate = None
        if isinstance(candidate, dict):
            parsed_cfg = candidate
    elif isinstance(raw_cfg, dict) and raw_cfg:
        parsed_cfg = raw_cfg
    from .advanced_config import AdvancedConfigError, validate_advanced_config

    try:
        data["advanced_config"] = validate_advanced_config(
            parsed_cfg,
            department=data["department"], space_id=data["space_id"],
            company_id=data["company_id"], provider_id=data["provider_id"],
            memory_scope=data["memory_scope"],
        )
    except AdvancedConfigError:
        # 历史行配置与现归属冲突（如已移出 Space 仍留公司知识）：
        # 读时收敛到不越权默认，不拖垮列表；下次保存按新规则校验。
        data["advanced_config"] = validate_advanced_config(
            None, department=data["department"], space_id=data["space_id"],
            company_id=data["company_id"], provider_id=data["provider_id"],
            memory_scope="private",
        )
    return data


#: 头像图片上限：2MB。头像是小图，超过这个多半是误传了原图/照片。
MAX_AVATAR_BYTES = 2 * 1024 * 1024

#: 允许的头像格式：扩展名 → 媒体类型。格式识别走 Pillow 唯一权威
#: （src/common/image_format.py），不认客户端报的 Content-Type /
#: 文件名后缀——后缀能随便改，伪造文件头也过不了真解析。
AVATAR_FORMATS = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
}


def validate_avatar_bytes(data: bytes) -> str:
    """校验头像图片字节，返回扩展名（png/jpg/gif/webp）。

    不合规抛 ValueError（人话原因，网关原样返回 422）：
    空文件、超过 2MB、不是四种格式之一的真图片（伪造/截断头拒绝）。
    """
    if not data:
        raise ValueError("这张图片是空的：请重新选一张图片。")
    if len(data) > MAX_AVATAR_BYTES:
        raise ValueError("图片太大了：头像最多 2MB，请换张小一点的图片。")
    from src.common.image_format import probe_image

    probe = probe_image(
        data, allowed_formats={"PNG", "JPEG", "GIF", "WEBP"}, verify=True
    )
    if probe is not None and probe.extension in AVATAR_FORMATS:
        return probe.extension
    raise ValueError("这张图片打不开：头像只支持 PNG、JPG、GIF、WebP 四种格式。")


def avatar_media_type(extension: str) -> str:
    """头像扩展名 → 媒体类型（GET 头像时回给浏览器）。"""
    return AVATAR_FORMATS.get(extension, "application/octet-stream")


def _safe_avatar_stem(bot_id: str) -> str:
    """Bot id → 头像文件名主干：只留字母数字、下划线、横线，其余变横线。

    Bot id 可能来自浏览器本地迁移的旧数据，不能直接拼进文件路径。
    """
    raw = str(bot_id)
    stem = "".join(ch if ch.isalnum() or ch in ("_", "-") else "-" for ch in raw)
    stem = stem.strip("-") or "bot"
    if raw and stem != raw:
        # avatar-check: "a/b" 与 "a-b" 旧口径同主干, 两 Bot 共用/
        # 覆盖/误删同一头像文件。非安全 id 带原文哈希后缀区分;
        # 安全 id (常态 bot-*) 主干不变, 存量文件不孤儿。
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
        stem = f"{stem}-{digest}"
    return stem


def _group_row(row: sqlite3.Row) -> Dict[str, Any]:
    data = dict(row)
    data["folded"] = bool(data["folded"])
    return data


def _chat_row(row: sqlite3.Row, member_ids: Sequence[str]) -> Dict[str, Any]:
    return clean_group_chat_row(dict(row), list(member_ids))


class WorkbenchStore:
    """工作台 Bot / 分组 / 群聊的 SQLite 存储。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = db_path or _default_db_path()
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = connect_sqlite(str(self._db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self._connect() as conn:
            conn.executescript(_SCHEMA)
            # 老库升级：本轮之前建的 bots 表没有 avatar_url 列，补上；
            # 已有行默认空串（没有传过图），不丢任何已有数据。
            columns = [row[1] for row in conn.execute("PRAGMA table_info(bots)")]
            if "avatar_url" not in columns:
                conn.execute("ALTER TABLE bots ADD COLUMN avatar_url TEXT NOT NULL DEFAULT ''")
            # 试用期（S3-1）：老库没有 probation 列时补上；已有行默认空串，
            # 读时按存量已转正解读（见 _bot_row），不追溯、不丢数据。
            if "probation" not in columns:
                conn.execute("ALTER TABLE bots ADD COLUMN probation TEXT NOT NULL DEFAULT ''")
            # 头像形状（操作台阶段，Grok New Bot 对话框的 13 种形状）：
            # 老库没有 shape 列时补上；已有行默认空串（未选形状），不丢数据。
            if "shape" not in columns:
                conn.execute("ALTER TABLE bots ADD COLUMN shape TEXT NOT NULL DEFAULT ''")
            # P0-6：老库没有 system_prompt 列时补上；已有行默认空串
            # （无独立系统提示词，走默认 prompt），不丢数据。
            if "system_prompt" not in columns:
                conn.execute("ALTER TABLE bots ADD COLUMN system_prompt TEXT NOT NULL DEFAULT ''")
            # P0-6 工具权限：老库没有 tools 列时补上；NULL = 不限制
            # （沿用全局工具开关），区别于显式 []（一个工具都不许）。
            if "tools" not in columns:
                conn.execute("ALTER TABLE bots ADD COLUMN tools TEXT")
            # UI/UX 2.0 Registry 增量字段：老库只加列、不改已有列与数据；
            # 已有行四字段默认空串，逐列判断、重复打开幂等。
            for column in (
                "avatar_id",
                "parent_agent_id",
                "department",
                "fallback_model_id",
            ):
                if column not in columns:
                    conn.execute(
                        f"ALTER TABLE bots ADD COLUMN {column}"
                        " TEXT NOT NULL DEFAULT ''"
                    )
            # 补充决议两字段：memory_scope 老行默认 private（最保守），
            # provider_id 老行默认空串（未绑定）。同样只加列、幂等。
            if "memory_scope" not in columns:
                conn.execute(
                    "ALTER TABLE bots ADD COLUMN memory_scope"
                    " TEXT NOT NULL DEFAULT 'private'"
                )
            if "provider_id" not in columns:
                conn.execute(
                    "ALTER TABLE bots ADD COLUMN provider_id"
                    " TEXT NOT NULL DEFAULT ''"
                )
            # W3 软归档两列：老行默认未归档，只加列、幂等、不丢数据。
            if "archived" not in columns:
                conn.execute(
                    "ALTER TABLE bots ADD COLUMN archived"
                    " INTEGER NOT NULL DEFAULT 0"
                )
            for column in ("company_id", "space_id"):
                if column not in columns:
                    conn.execute(f"ALTER TABLE bots ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_bots_space ON bots(space_id)")
            if "archived_at" not in columns:
                conn.execute(
                    "ALTER TABLE bots ADD COLUMN archived_at"
                    " TEXT NOT NULL DEFAULT ''"
                )
            # G2 六组高级配置 JSON 列：老行默认 '{}'，读时按列字段生成。
            if "advanced_config" not in columns:
                conn.execute(
                    "ALTER TABLE bots ADD COLUMN advanced_config"
                    " TEXT NOT NULL DEFAULT '{}'"
                )
            conn.commit()

    def avatar_dir(self) -> Path:
        """头像文件目录：跟 workbench.db 同一个数据目录下的 avatars/。

        备份走数据目录整份备份（auto_backup 的 USER_DATA 就是整个数据
        目录），头像文件跟着备份走，不会只剩数据库里的链接。
        """
        return Path(self._db_path).parent / "avatars"

    def find_bot_avatar_file(self, bot_id: str) -> Optional[Path]:
        """该 Bot 已存的头像文件（有就返回，没有返回 None）。"""
        stem = _safe_avatar_stem(bot_id)
        directory = self.avatar_dir()
        if not directory.is_dir():
            return None
        for extension in AVATAR_FORMATS:
            candidate = directory / f"{stem}.{extension}"
            if candidate.is_file():
                return candidate
        return None

    # -- Bot ---------------------------------------------------------

    def list_bots(
        self,
        principals: Sequence[str],
        q: Optional[str] = None,
        include_archived: bool = False,
        space_id: Optional[str] = None,
        company_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """列出可见的 Bot；``q`` 非空时按名字/职责/性格/想法/方向子串过滤（P1-7）。

        子串匹配用 ``casefold``（中文无大小写、英文不敏感），在已取行上做：
        Bot 列表是导航级小数据，SQL LIKE 的大小写与 Unicode 口径反而不稳。
        空白 ``q`` 等同于不过滤。

        W3 软归档：默认隐藏已归档 Bot（列表/组织图口径）；显式
        ``include_archived=True`` 才带回（行上 ``archived`` 标记），
        供「已归档」区恢复用。归档不删行、不删聊天/记忆。
        """
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM bots WHERE owner IN (%s)"
                " ORDER BY pinned DESC, order_index ASC, created_at ASC"
                % ",".join("?" * len(principals)),
                list(principals),
            ).fetchall()
            bots = [_bot_row(row) for row in rows]
            # 旧 Bot 无头像迁移：只补 avatar_id 一列（不动 updated_at/
            # 聊天/记忆/绑定，不清数据），补后落库、重启同款。
            for bot in bots:
                if _needs_avatar(bot):
                    bot["avatar_id"] = _assigned_avatar_id(bot)
                    conn.execute(
                        "UPDATE bots SET avatar_id = ? WHERE id = ?",
                        [bot["avatar_id"], bot["id"]],
                    )
            conn.commit()
        if space_id:
            bots = [b for b in bots if b.get("space_id") == space_id]
        if company_id:
            bots = [b for b in bots if b.get("company_id") == company_id]
        if not include_archived:
            bots = [bot for bot in bots if not bot.get("archived")]
        needle = (q or "").strip().casefold()
        if not needle:
            return bots
        fields = ("name", "job", "personality", "idea", "direction")
        return [
            bot
            for bot in bots
            if any(needle in str(bot.get(field) or "").casefold() for field in fields)
        ]

    def get_bot(
        self, principals: Sequence[str], bot_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM bots WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [bot_id, *principals],
            ).fetchone()
            if row is None:
                return None
            bot = _bot_row(row)
            if _needs_avatar(bot):
                bot["avatar_id"] = _assigned_avatar_id(bot)
                conn.execute(
                    "UPDATE bots SET avatar_id = ? WHERE id = ?",
                    [bot["avatar_id"], bot["id"]],
                )
                conn.commit()
            return bot

    def get_bot_unscoped(self, bot_id: str) -> Optional[Dict[str, Any]]:
        """运行时闸专用：按 id 读 Bot（含 advanced_config），不做可见性
        判断——调用方只用配置做执行判定，不回显给用户。"""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM bots WHERE id = ?", [str(bot_id)]
            ).fetchone()
        return _bot_row(row) if row is not None else None

    def list_bot_identities_unscoped(self) -> List[Dict[str, Any]]:
        """迁移专用：全部 Bot 的 id/name/owner（不做可见性判断，
        只供身份回填解析，不回显给用户）。"""
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT id, name, owner FROM bots").fetchall()
        return [
            {"id": row[0], "name": row[1], "owner": row[2]} for row in rows
        ]

    def resolve_bot_ref(self, ref: Any):
        """旧引用（Bot id / 唯一员工名 / 「贾维斯」）→ AgentResolution。

        运行时兼容解析专用（不做可见性判断，与 get_bot_unscoped 同
        口径：只用于执行判定，不回显）。重名返回 ambiguous，调用方
        必须 fail-closed，绝不挑一位同名员工。
        """
        from .agent_identity import resolve_agent_ref

        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT id, name FROM bots").fetchall()
        bots = [{"id": row[0], "name": row[1]} for row in rows]
        return resolve_agent_ref(ref, bots)

    def get_bot_by_ref_unscoped(self, ref: Any) -> Optional[Dict[str, Any]]:
        """按 id 或唯一名读 Bot；重名/无此人返回 None（不猜）。"""
        resolution = self.resolve_bot_ref(ref)
        if not resolution.agent_id or resolution.agent_id == JARVIS_ID:
            return None
        return self.get_bot_unscoped(resolution.agent_id)

    def get_bot_owner(self, bot_id: str) -> Optional[str]:
        """R6 Fix-A (R6-2, C-0289/C-0292): the owning account of a Bot, or
        ``None`` when no such Bot exists. Visibility-free by design -- the
        caller only learns the owner string and compares it against its own
        visible principals; it never sees the Bot itself."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT owner FROM bots WHERE id = ?",
                [str(bot_id)],
            ).fetchone()
        return str(row[0]) if row is not None else None

    def create_bot(self, owner: str, fields: Dict[str, Any]) -> Dict[str, Any]:
        now = _now_iso()
        bot_id = str(fields.get("id") or f"bot-{uuid.uuid4().hex[:12]}")
        if bot_id == JARVIS_ID:
            bot_id = f"bot-{uuid.uuid4().hex[:12]}"
        # 试用期（S3-1）：新建 Bot 默认进试用期；显式带 probation dict
        # 的调用方（如恢复/迁移的定制路径）按其原样写入。
        from src.ai.probation import new_probation_record

        probation_in = fields.get("probation")
        probation_record = (
            probation_in
            if isinstance(probation_in, dict)
            else new_probation_record(origin="workbench")
        )
        # 心情判定（mood_value 唯一权威）：非字符串/超 100/换行控制
        # 字符一律拒绝，不 str() 化落库、不进提示词伪造行。
        mood = mood_or_none(fields.get("mood"))
        if mood is None:
            raise RegistryFieldError(
                "invalid_mood", "心情须为 100 字内单行文本。")
        # 档案判定（profile_value 唯一权威）：名字/职责/性格/想法/
        # 方向/性别/配色/配件非字符串/超界/换行控制字符一律拒绝，
        # 不 str() 化落库、不进提示词伪造行。
        profile = {}
        for _field, _cap in PROFILE_CAPS.items():
            _judged = profile_or_none(_field, fields.get(_field))
            if _judged is None:
                raise RegistryFieldError(
                    f"invalid_{_field}",
                    f"{PROFILE_LABELS[_field]}须为 {_cap} 字内单行文本。")
            profile[_field] = _judged
        registry = _judged_registry(fields)
        system_prompt = system_prompt_or_none(fields.get("system_prompt"))
        if system_prompt is None:
            raise RegistryFieldError(
                "invalid_system_prompt",
                "系统提示词须为 8000 字内文本。")
        pinned = profile_flag_or_none(fields.get("pinned"))
        hidden = profile_flag_or_none(fields.get("hidden"))
        if pinned is None or hidden is None:
            raise RegistryFieldError(
                "invalid_pinned", "置顶/隐藏须为真假值。")
        order_index = order_index_or_none(fields.get("order_index"))
        if order_index is None:
            raise RegistryFieldError(
                "invalid_order_index", "排序须为整数。")
        # Registry 增量字段先校验再落库：avatar_id 非法、parent 自指/
        # 不存在/跨账号/成环一律 RegistryFieldError，不建半成品 Bot。
        avatar_id = validate_avatar_id(
            fields.get("avatar_id"),
            allow_chief=_is_chief_config(fields.get("advanced_config")),
        )
        if not avatar_id:
            # 创建即有家族头像：chief/预建行→00，普通按 id 默认款（同名不授）。
            avatar_id = _assigned_avatar_id({
                "id": bot_id,
                "name": fields.get("name"),
                "advanced_config": fields.get("advanced_config"),
            })
        department = registry["department"]
        fallback_model_id = registry["fallback_model_id"]
        memory_scope = validate_memory_scope(fields.get("memory_scope"))
        provider_id = registry["provider_id"]
        from .advanced_config import (
            AdvancedConfigError, derive_memory_scope, validate_advanced_config,
        )

        converged_legacy_scope = False
        try:
            advanced_config = validate_advanced_config(
                fields.get("advanced_config"),
                department=department,
                space_id=registry["space_id"],
                company_id=registry["company_id"],
                provider_id=provider_id, memory_scope=memory_scope,
            )
        except AdvancedConfigError as exc:
            # 显式给出 model_memory.memory 的越权共享一律拒绝
            # （memory_scope_exceeds 本意，防越权不放松）。未显式给
            # memory 时 memory 是由 memory_scope 列派生的：旧路径只传
            # 列（如 department 无部门）、或网关首位员工默认注入的
            # identity-only 配置，都按旧语义收敛有效配置为不越权
            # private、列值原样保留，其余分组（如 chief 角色）不丢。
            raw_cfg = fields.get("advanced_config")
            explicit_memory = (
                isinstance(raw_cfg, dict)
                and isinstance(raw_cfg.get("model_memory"), dict)
                and raw_cfg["model_memory"].get("memory") is not None
            )
            if explicit_memory or exc.code != "memory_scope_exceeds":
                raise RegistryFieldError(exc.code, str(exc)) from exc
            advanced_config = validate_advanced_config(
                raw_cfg, department=department,
                space_id=registry["space_id"],
                company_id=registry["company_id"],
                provider_id=provider_id, memory_scope="private")
            # 列值保留旧语义，不被收敛后的 private 覆盖；provider
            # 仍以配置为准同步。
            provider_id = advanced_config["model_memory"]["provider_id"]
            converged_legacy_scope = True
        if fields.get("advanced_config") is not None and not converged_legacy_scope:
            memory_scope = derive_memory_scope(
                advanced_config["model_memory"]["memory"])
            provider_id = advanced_config["model_memory"]["provider_id"]
        with self._lock, self._connect() as conn:
            parent_agent_id = _validate_parent_agent_id(
                conn, owner, bot_id, fields.get("parent_agent_id")
            )
            conn.execute(
                "INSERT INTO bots (id, owner, name, job, personality, idea,"
                " direction, mood, gender, color, accessory, shape, model_id,"
                " system_prompt, tools,"
                " pinned, hidden, group_id, routines, order_index,"
                " avatar_url, probation, avatar_id, parent_agent_id,"
                " department, fallback_model_id, memory_scope, provider_id,"
                " company_id, space_id, advanced_config,"
                " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?,"
                " ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    bot_id,
                    owner,
                    profile["name"],
                    profile["job"],
                    profile["personality"],
                    profile["idea"],
                    profile["direction"],
                    mood,
                    profile["gender"],
                    profile["color"],
                    profile["accessory"],
                    registry["shape"],
                    registry["model_id"],
                    system_prompt,
                    _tools_json(fields.get("tools")),
                    1 if pinned else 0,
                    1 if hidden else 0,
                    registry["group_id"],
                    dumps_json(list(fields.get("routines") or [])),
                    order_index,
                    "",
                    dumps_json(probation_record),
                    avatar_id,
                    parent_agent_id,
                    department,
                    fallback_model_id,
                    memory_scope,
                    provider_id,
                    registry["company_id"],
                    registry["space_id"],
                    dumps_json(advanced_config),
                    str(fields.get("created_at") or now),
                    str(fields.get("updated_at") or now),
                ),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM bots WHERE id = ?", (bot_id,)).fetchone()
        return _bot_row(row)

    def set_bot_probation(
        self,
        principals: Sequence[str],
        bot_id: str,
        record: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """写入 Bot 的试用期记录（闸门计数/放权/机主手动变更的落盘口）。

        只动 probation 一列；Bot 不存在或不在可见范围返回 None（与
        ``update_bot`` 同口径，不区分"没有"和"无权"）。
        """
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bots SET probation = ?, updated_at = ?"
                " WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [
                    dumps_json(dict(record or {})),
                    _now_iso(),
                    bot_id,
                    *principals,
                ],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
        return self.get_bot(principals, bot_id)

    def update_bot(
        self,
        principals: Sequence[str],
        bot_id: str,
        patch: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        # 先取可见行：不存在/无权返回 None（404 口径），且 parent 校验
        # 需要本 Bot 的 owner 与 id（同 owner / 自指 / 成环判断）。
        existing = self.get_bot(principals, bot_id)
        if existing is None:
            return None
        allowed = {
            "name", "job", "personality", "idea", "direction", "mood",
            "gender", "color", "accessory", "shape", "model_id",
            "system_prompt", "group_id", "avatar_id",
        }
        if "mood" in patch and patch["mood"] is not None:
            _mood = mood_or_none(patch["mood"])
            if _mood is None:
                raise RegistryFieldError(
                    "invalid_mood", "心情须为 100 字内单行文本。")
            patch = {**patch, "mood": _mood}
        for _field, _cap in PROFILE_CAPS.items():
            if _field in patch and patch[_field] is not None:
                _judged = profile_or_none(_field, patch[_field])
                if _judged is None:
                    raise RegistryFieldError(
                        f"invalid_{_field}",
                        f"{PROFILE_LABELS[_field]}须为 {_cap} 字内单行文本。")
                patch = {**patch, _field: _judged}
        for _field, _cap in REGISTRY_CAPS.items():
            if _field in patch and patch[_field] is not None:
                _judged = registry_or_none(_field, patch[_field])
                if _judged is None:
                    raise RegistryFieldError(
                        f"invalid_{_field}",
                        f"{REGISTRY_LABELS[_field]}不合法"
                        f"（{_cap} 字内单行文本）。")
                patch = {**patch, _field: _judged}
        if "system_prompt" in patch and patch["system_prompt"] is not None:
            _prompt = system_prompt_or_none(patch["system_prompt"])
            if _prompt is None:
                raise RegistryFieldError(
                    "invalid_system_prompt",
                    "系统提示词须为 8000 字内文本。")
            patch = {**patch, "system_prompt": _prompt}
        for _flag in ("pinned", "hidden"):
            if _flag in patch and patch[_flag] is not None:
                if profile_flag_or_none(patch[_flag]) is None:
                    raise RegistryFieldError(
                        f"invalid_{_flag}", "置顶/隐藏须为真假值。")
        if "order_index" in patch and patch["order_index"] is not None:
            if order_index_or_none(patch["order_index"]) is None:
                raise RegistryFieldError(
                    "invalid_order_index", "排序须为整数。")
        _cfg_patched = (
            "advanced_config" in patch
            and patch["advanced_config"] is not None)
        _effective_cfg = (
            patch.get("advanced_config") if _cfg_patched
            else existing.get("advanced_config"))
        _allow_chief_avatar = _is_chief_config(_effective_cfg) or str(
            existing.get("id") or "").startswith("jarvis-bot-")
        if "avatar_id" in patch:
            _clean_avatar = validate_avatar_id(
                patch["avatar_id"], allow_chief=_allow_chief_avatar
            )
            patch = {
                **patch,
                # 清空头像≠字母占位：回落家族默认款（chief→00）。
                "avatar_id": _clean_avatar or _assigned_avatar_id(
                    {**existing, "advanced_config": _effective_cfg}),
            }
        elif (_cfg_patched and not _allow_chief_avatar
              and existing.get("avatar_id") == CHIEF_AVATAR_ID):
            # 降级 chief→成员同轮换下本体 00，不留冒充残留。
            patch = {
                **patch,
                "avatar_id": _assigned_avatar_id(
                    {**existing, "advanced_config": _effective_cfg}),
            }
        sets: List[str] = []
        values: List[Any] = []
        for key in allowed:
            if key in patch and patch[key] is not None:
                sets.append(f"{key} = ?")
                values.append(str(patch[key]))
        # Registry 增量字段：显式出现才改，None/空串 = 清空（可空字段，
        # 与 tools 的显式 null 语义一致，不同于上面 None=不改的字段）。
        if "avatar_id" in patch:
            sets.append("avatar_id = ?")
            values.append(str(patch["avatar_id"]))
        if "department" in patch:
            sets.append("department = ?")
            values.append(registry_or_empty("department", patch["department"]))
        if "fallback_model_id" in patch:
            sets.append("fallback_model_id = ?")
            values.append(registry_or_empty(
                "fallback_model_id", patch["fallback_model_id"]))
        if "memory_scope" in patch:
            # 显式 null/空串 = 回默认 private；非法值 422（存储层抛
            # RegistryFieldError），原值不动。
            sets.append("memory_scope = ?")
            values.append(validate_memory_scope(patch["memory_scope"]))
        if "provider_id" in patch:
            # provider_id 本身是独立不可变 ID（改名不换 id）；Bot 改绑
            # 另一个 provider 是正常编辑，显式 null/空串 = 解绑。
            sets.append("provider_id = ?")
            values.append(registry_or_empty("provider_id", patch["provider_id"]))
        for _k in ("company_id", "space_id"):
            if _k in patch:
                sets.append(f"{_k} = ?")
                values.append(registry_or_empty(_k, patch[_k]))
        if "parent_agent_id" in patch:
            with self._lock, self._connect() as conn:
                parent_agent_id = _validate_parent_agent_id(
                    conn,
                    str(existing.get("owner") or ""),
                    bot_id,
                    patch["parent_agent_id"],
                )
            sets.append("parent_agent_id = ?")
            values.append(parent_agent_id)
        for key in ("pinned", "hidden"):
            if key in patch and patch[key] is not None:
                sets.append(f"{key} = ?")
                values.append(1 if profile_flag(patch[key]) else 0)
        if "routines" in patch and patch["routines"] is not None:
            sets.append("routines = ?")
            values.append(
                dumps_json(list(patch["routines"]))
            )
        # P0-6 工具权限：显式 null = 清回不限制（NULL），显式 [] = 一个
        # 工具都不许；与 routines 不同，这里 None 也有含义，不能跳过。
        if "tools" in patch:
            sets.append("tools = ?")
            values.append(
                None
                if patch["tools"] is None
                else dumps_json(
                    [str(item) for item in patch["tools"]]
                )
            )
        if "order_index" in patch and patch["order_index"] is not None:
            sets.append("order_index = ?")
            values.append(order_index_or_zero(patch["order_index"]))
        if "advanced_config" in patch and patch["advanced_config"] is not None:
            # 与创建同一规则：按 patch 后的有效归属校验，Memory 不越权、
            # 保留边界不可绕；同步回写 memory_scope/provider_id 列保持一致。
            from .advanced_config import (
                AdvancedConfigError, derive_memory_scope,
                validate_advanced_config,
            )

            eff_dept = (registry_or_empty("department", patch["department"])
                        if "department" in patch else existing.get("department") or "")
            eff_space = (registry_or_empty("space_id", patch.get("space_id"))
                         if "space_id" in patch else existing.get("space_id") or "")
            eff_company = (registry_or_empty("company_id", patch.get("company_id"))
                           if "company_id" in patch else existing.get("company_id") or "")
            eff_provider = (registry_or_empty("provider_id", patch["provider_id"])
                            if "provider_id" in patch else existing.get("provider_id") or "")
            try:
                cfg = validate_advanced_config(
                    patch["advanced_config"], department=eff_dept,
                    space_id=eff_space, company_id=eff_company,
                    provider_id=eff_provider,
                    memory_scope=existing.get("memory_scope") or "private",
                )
            except AdvancedConfigError as exc:
                raise RegistryFieldError(exc.code, str(exc)) from exc
            sets.append("advanced_config = ?")
            values.append(dumps_json(cfg))
            sets.append("memory_scope = ?")
            values.append(derive_memory_scope(cfg["model_memory"]["memory"]))
            sets.append("provider_id = ?")
            values.append(cfg["model_memory"]["provider_id"])
        if not sets:
            return self.get_bot(principals, bot_id)
        sets.append("updated_at = ?")
        values.append(_now_iso())
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bots SET %s WHERE id = ? AND owner IN (%s)"
                % (", ".join(sets), ",".join("?" * len(principals))),
                [*values, bot_id, *principals],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM bots WHERE id = ?", (bot_id,)).fetchone()
        return _bot_row(row)

    def delete_bot(self, principals: Sequence[str], bot_id: str) -> bool:
        """删 Bot 并级联清理其会话与记忆（P0-7）。

        先取行（验权 + 取 owner）再删：不存在/无权返回 False，什么都不动。
        删行后同步清：该 Bot 的会话（内存实例 + 持久化历史，新旧两个
        会话键）与全部记忆条目（source='bot' + 标签 bot:<id>）。级联是
        best-effort：某一步失败只记日志，不把已删的 Bot 行复活、也不把
        删除本身报成失败——调用方按“Bot 已删”处理，残留由日志追踪。
        """
        bot = self.get_bot(principals, bot_id)
        if bot is None:
            return False
        owner = str(bot.get("owner") or "")
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM bots WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [bot_id, *principals],
            )
            conn.execute("DELETE FROM group_chat_members WHERE bot_id = ?", (bot_id,))
            if cursor.rowcount > 0:
                # 子级 Bot 的上级指向已删 Bot 时清回无上级，不留悬空
                # parent_agent_id（组织图不画指向不存在节点的边）。
                conn.execute(
                    "UPDATE bots SET parent_agent_id = '', updated_at = ?"
                    " WHERE parent_agent_id = ? AND owner = ?",
                    [_now_iso(), bot_id, owner],
                )
            conn.commit()
            deleted = cursor.rowcount > 0
        if deleted:
            try:
                from src.company_space import get_company_space_store
                get_company_space_store().unbind_bot(bot_id)
            except Exception:
                pass
            # Bot 删了，头像文件一起删，不留孤儿文件占地方。
            try:
                avatar = self.find_bot_avatar_file(bot_id)
                if avatar is not None:
                    avatar.unlink()
            except OSError:
                pass
            # 级联 1：会话——内存实例出栈（reset 清历史）+ 持久库两键全清。
            # delete_session 只清调用方有权读的键（旧键仅根/全局视图可读）；
            # 0.1.0 时代的旧键行可能因此漏掉，这里直接再清一次旧键——
            # 键里只有本 Bot 的会话 id，不会碰到别的 Bot 的行。
            try:
                from ..gateway.chat import delete_session

                delete_session(f"workbench-{bot_id}", principal=owner)
            except Exception:  # noqa: BLE001 - 级联失败不复活 Bot 行
                _log.warning(
                    "delete_bot %s: session cascade failed", bot_id, exc_info=True
                )
            try:
                from ..gateway.chat import delete_session, get_conversation_store

                get_conversation_store().clear(f"jarvis-workbench-{bot_id}")
            except Exception:  # noqa: BLE001 - 级联失败不复活 Bot 行
                _log.warning(
                    "delete_bot %s: legacy session clear failed",
                    bot_id,
                    exc_info=True,
                )
            try:
                # ChatSession 实体随 Bot 走（含无消息的登记行）。
                from ..gateway.chat import get_conversation_store

                purge = getattr(
                    get_conversation_store(),
                    "delete_chat_sessions_for_agent",
                    None,
                )
                if callable(purge):
                    purge(bot_id, owner)
            except Exception:  # noqa: BLE001 - 级联失败不复活 Bot 行
                _log.warning(
                    "delete_bot %s: chat session purge failed",
                    bot_id,
                    exc_info=True,
                )
            # 级联 2：记忆——该 Bot 的全部记忆条目。
            try:
                from ..gateway.account_memory import delete_all_bot_entries

                delete_all_bot_entries(owner, bot_id)
            except Exception:  # noqa: BLE001 - 级联失败不复活 Bot 行
                _log.warning(
                    "delete_bot %s: memory cascade failed", bot_id, exc_info=True
                )
        return deleted

    def set_bot_archived(
        self, principals: Sequence[str], bot_id: str, archived: bool
    ) -> Optional[Dict[str, Any]]:
        """软归档/恢复（W3）：只翻 archived 标记与 archived_at 时间。

        归档不删 Bot 行、不删聊天/记忆/绑定，列表与组织图默认隐藏，
        恢复后原样回来。Bot 不存在或不在可见范围返回 None（404 口径，
        与 update_bot 一致）。重复归档/恢复幂等。
        """
        now = _now_iso()
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bots SET archived = ?, archived_at = ?,"
                " updated_at = ? WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [
                    1 if archived else 0,
                    now if archived else "",
                    now,
                    bot_id,
                    *principals,
                ],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
        return self.get_bot(principals, bot_id)

    def set_bot_avatar(
        self, principals: Sequence[str], bot_id: str
    ) -> Optional[Dict[str, Any]]:
        """头像文件已落盘后调用：把 avatar_url 指到稳定的头像接口。

        avatar_url 只由服务端写（上传接口），创建/修改 Bot 的接口不接受
        这个字段——不然谁都能往 Bot 行里写任意图片链接。
        """
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bots SET avatar_url = ?, updated_at = ?"
                " WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [f"/v1/workbench/bots/{bot_id}/avatar", _now_iso(), bot_id, *principals],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM bots WHERE id = ?", (bot_id,)).fetchone()
        return _bot_row(row)

    def clear_bot_avatar(
        self, principals: Sequence[str], bot_id: str
    ) -> Optional[Dict[str, Any]]:
        """删头像：文件删掉，avatar_url 清空，Bot 回到配色+饰件头像。

        先验权再删文件：之前先删文件后验权，成员对着根账号的 Bot 调
        删除会返回 404、却已经把根账号的头像文件删掉了。
        """
        if self.get_bot(principals, bot_id) is None:
            return None
        try:
            avatar = self.find_bot_avatar_file(bot_id)
            if avatar is not None:
                avatar.unlink()
        except OSError:
            pass
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bots SET avatar_url = '', updated_at = ?"
                " WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [_now_iso(), bot_id, *principals],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM bots WHERE id = ?", (bot_id,)).fetchone()
        return _bot_row(row)

    def set_bot_avatar_id(
        self, principals: Sequence[str], bot_id: str, avatar_id: str
    ) -> Optional[Dict[str, Any]]:
        """绑定/更换吉祥物 avatar_id：只动 avatar_id 一列（+updated_at）。

        改头像不影响聊天/记忆/任务/模型/权限等其它数据。校验口径：
        jarvis-family-01..14 / custom / 空（回落家族默认款），00 只许
        chief/JARVIS 本体，非法抛 ValueError。Bot 不存在返回 None。
        """

        # PUT 换头像不可选 00（本体头像只在创建时由 chief 身份落库），
        # 非法值 422 先于 Bot 不存在 404；空串回落 assigned（chief 回 00）。
        validated = validate_avatar_id(avatar_id)
        existing = self.get_bot(principals, bot_id)
        if existing is None:
            return None
        clean = validated or _assigned_avatar_id(existing)
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bots SET avatar_id = ?, updated_at = ?"
                " WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [clean, _now_iso(), bot_id, *principals],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM bots WHERE id = ?", (bot_id,)).fetchone()
        return _bot_row(row)

    def _reorder(
        self, table: str, principals: Sequence[str], ordered_ids: List[str]
    ) -> None:
        """owner 域内排序写唯一判定（backend-five24）。

        reorder_bots/reorder_groups 此前逐字复制；table 只许内部
        字面量，他 owner 行不被改动。
        """
        with self._lock, self._connect() as conn:
            for index, row_id in enumerate(ordered_ids):
                conn.execute(
                    f"UPDATE {table} SET order_index = ?, updated_at = ?"
                    " WHERE id = ? AND owner IN (%s)"
                    % ",".join("?" * len(principals)),
                    [index, _now_iso(), row_id, *principals],
                )
            conn.commit()

    def reorder_bots(self, principals: Sequence[str], ordered_ids: List[str]) -> None:
        self._reorder("bots", principals, ordered_ids)

    # -- 分组 --------------------------------------------------------

    def list_groups(self, principals: Sequence[str]) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM bot_groups WHERE owner IN (%s)"
                " ORDER BY order_index ASC, created_at ASC"
                % ",".join("?" * len(principals)),
                list(principals),
            ).fetchall()
        return [_group_row(row) for row in rows]

    def get_group(
        self, principals: Sequence[str], group_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM bot_groups WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [group_id, *principals],
            ).fetchone()
        return _group_row(row) if row is not None else None

    def get_group_unscoped(self, group_id: str) -> Optional[Dict[str, Any]]:
        """同步写闸专用：按 id 读分组（含 owner），不做可见性判断
        ——调用方只用 owner/Space 做零副作用判定，不回显给用户。"""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM bot_groups WHERE id = ?", (group_id,)
            ).fetchone()
        return _group_row(row) if row is not None else None

    def group_member_refs(self, group_id: str) -> List[Dict[str, Any]]:
        """组内员工引用（id + 行 space_id，含归档、不分 owner）：
        分组 Space 成员门（space_guard）推导分组所属 Space 用。"""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT id, space_id FROM bots WHERE group_id = ?",
                (group_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_group(self, owner: str, name: str) -> Dict[str, Any]:
        now = _now_iso()
        group_id = f"group-{uuid.uuid4().hex[:12]}"
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO bot_groups (id, owner, name, folded, order_index,"
                " created_at, updated_at) VALUES (?, ?, ?, 0, 0, ?, ?)",
                (group_id, owner, name, now, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM bot_groups WHERE id = ?", (group_id,)
            ).fetchone()
        return _group_row(row)

    def update_group(
        self,
        principals: Sequence[str],
        group_id: str,
        patch: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        sets: List[str] = []
        values: List[Any] = []
        if patch.get("name") is not None:
            sets.append("name = ?")
            values.append(str(patch["name"]))
        if patch.get("folded") is not None:
            sets.append("folded = ?")
            values.append(1 if patch["folded"] else 0)
        if patch.get("order_index") is not None:
            sets.append("order_index = ?")
            values.append(int(patch["order_index"]))
        if not sets:
            return self.get_group(principals, group_id)
        sets.append("updated_at = ?")
        values.append(_now_iso())
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE bot_groups SET %s WHERE id = ? AND owner IN (%s)"
                % (", ".join(sets), ",".join("?" * len(principals))),
                [*values, group_id, *principals],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM bot_groups WHERE id = ?", (group_id,)
            ).fetchone()
        return _group_row(row)

    # -- U5 同步专用：整行 upsert，保留对端的时间戳（LWW 合并的前提） -------
    def upsert_bot_for_sync(self, owner: str, row: Dict[str, Any]) -> Dict[str, Any]:
        """按 id 整行写入 Bot（存在则覆盖），created_at/updated_at 用行内值。

        只供多端同步引擎调用：普通编辑路径仍走 create/update（它们负责把
        updated_at  bump 到当前时间）。头像二进制不走同步（avatar_url 置空，
        与导出包口径一致）。
        """
        bot_id = str(row.get("id") or "")
        if not bot_id or bot_id == JARVIS_ID:
            raise ValueError("同步 Bot 缺少合法 id")
        now = _now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO bots (id, owner, name, job, personality, idea,"
                " direction, mood, gender, color, accessory, shape, model_id,"
                " system_prompt, tools,"
                " pinned, hidden, group_id, routines, order_index,"
                " avatar_url, avatar_id, parent_agent_id, department,"
                " fallback_model_id, memory_scope, provider_id,"
                " company_id, space_id, advanced_config,"
                " archived, archived_at, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?,"
                " ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,"
                " name=excluded.name, job=excluded.job, personality=excluded.personality,"
                " idea=excluded.idea, direction=excluded.direction, mood=excluded.mood,"
                " gender=excluded.gender, color=excluded.color,"
                " accessory=excluded.accessory, shape=excluded.shape,"
                " model_id=excluded.model_id,"
                " system_prompt=excluded.system_prompt, tools=excluded.tools,"
                " pinned=excluded.pinned, hidden=excluded.hidden,"
                " group_id=excluded.group_id, routines=excluded.routines,"
                " order_index=excluded.order_index,"
                " avatar_id=excluded.avatar_id,"
                " parent_agent_id=excluded.parent_agent_id,"
                " department=excluded.department,"
                " fallback_model_id=excluded.fallback_model_id,"
                " memory_scope=excluded.memory_scope,"
                " provider_id=excluded.provider_id,"
                " company_id=excluded.company_id, space_id=excluded.space_id,"
                " advanced_config=excluded.advanced_config,"
                " archived=excluded.archived,"
                " archived_at=excluded.archived_at,"
                " updated_at=excluded.updated_at",
                (
                    bot_id,
                    owner,
                    profile_or_empty("name", row.get("name")),
                    profile_or_empty("job", row.get("job")),
                    profile_or_empty("personality", row.get("personality")),
                    profile_or_empty("idea", row.get("idea")),
                    profile_or_empty("direction", row.get("direction")),
                    mood_or_empty(row.get("mood")),
                    profile_or_empty("gender", row.get("gender")),
                    profile_or_empty("color", row.get("color")),
                    profile_or_empty("accessory", row.get("accessory")),
                    registry_or_empty("shape", row.get("shape")),
                    registry_or_empty("model_id", row.get("model_id")),
                    system_prompt_or_empty(row.get("system_prompt")),
                    _tools_json(row.get("tools")),
                    1 if profile_flag(row.get("pinned")) else 0,
                    1 if profile_flag(row.get("hidden")) else 0,
                    registry_or_empty("group_id", row.get("group_id")),
                    dumps_json(list(row.get("routines") or [])),
                    order_index_or_zero(row.get("order_index")),
                    "",
                    # Registry 字段随整行同步：avatar 非法按未选（宽容，
                    # 不拖垮同步）；parent 原样保留（上级行可能后到）。
                    _sanitized_avatar_id(row.get("avatar_id")),
                    registry_or_empty("parent_agent_id", row.get("parent_agent_id")),
                    registry_or_empty("department", row.get("department")),
                    registry_or_empty("fallback_model_id", row.get("fallback_model_id")),
                    _sanitized_memory_scope(row.get("memory_scope")),
                    registry_or_empty("provider_id", row.get("provider_id")),
                    registry_or_empty("company_id", row.get("company_id")),
                    registry_or_empty("space_id", row.get("space_id")),
                    dumps_json(row.get("advanced_config")
                               if isinstance(row.get("advanced_config"), dict)
                               else {}),
                    1 if row.get("archived") else 0,
                    str(row.get("archived_at") or ""),
                    str(row.get("created_at") or now),
                    str(row.get("updated_at") or now),
                ),
            )
            conn.commit()
            saved = conn.execute("SELECT * FROM bots WHERE id = ?", (bot_id,)).fetchone()
        return _bot_row(saved)

    def upsert_group_for_sync(self, owner: str, row: Dict[str, Any]) -> Dict[str, Any]:
        """按 id 整行写入分组（存在则覆盖），时间戳用行内值。仅供同步引擎。"""
        group_id = str(row.get("id") or "")
        if not group_id:
            raise ValueError("同步分组缺少 id")
        now = _now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO bot_groups (id, owner, name, folded, order_index,"
                " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,"
                " name=excluded.name, folded=excluded.folded,"
                " order_index=excluded.order_index, updated_at=excluded.updated_at",
                (
                    group_id,
                    owner,
                    str(row.get("name") or ""),
                    1 if row.get("folded") else 0,
                    int(row.get("order_index") or 0),
                    str(row.get("created_at") or now),
                    str(row.get("updated_at") or now),
                ),
            )
            conn.commit()
            saved = conn.execute(
                "SELECT * FROM bot_groups WHERE id = ?", (group_id,)
            ).fetchone()
        return _group_row(saved)

    def delete_group(self, principals: Sequence[str], group_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM bot_groups WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(principals)),
                [group_id, *principals],
            )
            if cursor.rowcount > 0:
                # 组里的 Bot 回到未分组，不删 Bot。
                conn.execute(
                    "UPDATE bots SET group_id = '', updated_at = ?"
                    " WHERE group_id = ? AND owner IN (%s)"
                    % ",".join("?" * len(principals)),
                    [_now_iso(), group_id, *principals],
                )
            conn.commit()
            return cursor.rowcount > 0

    def reorder_groups(
        self, principals: Sequence[str], ordered_ids: List[str]
    ) -> None:
        self._reorder("bot_groups", principals, ordered_ids)

    # -- 群聊 --------------------------------------------------------

    def list_group_chats(
        self, principals: Sequence[str]
    ) -> List[Dict[str, Any]]:
        judged = group_principals_or_empty(principals)
        if not judged:
            return []
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM group_chats WHERE owner IN (%s)"
                " ORDER BY created_at ASC LIMIT 1000" % ",".join("?" * len(judged)),
                judged,
            ).fetchall()
            out: List[Dict[str, Any]] = []
            for row in rows:
                members = conn.execute(
                    "SELECT bot_id FROM group_chat_members WHERE chat_id = ?"
                    " ORDER BY joined_at ASC LIMIT 1000",
                    (row["id"],),
                ).fetchall()
                out.append(
                    _chat_row(row, [member["bot_id"] for member in members])
                )
        return out

    def get_group_chat(
        self, principals: Sequence[str], chat_id: str
    ) -> Optional[Dict[str, Any]]:
        judged = group_principals_or_empty(principals)
        judged_id = group_chat_id_or_none(chat_id)
        if not judged or judged_id is None:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM group_chats WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(judged)),
                [judged_id, *judged],
            ).fetchone()
            if row is None:
                return None
            members = conn.execute(
                "SELECT bot_id FROM group_chat_members WHERE chat_id = ?"
                " ORDER BY joined_at ASC LIMIT 1000",
                (judged_id,),
            ).fetchall()
        return _chat_row(row, [member["bot_id"] for member in members])

    def create_group_chat(
        self,
        owner: str,
        name: str,
        member_bot_ids: Sequence[str],
    ) -> Dict[str, Any]:
        judged_owner = group_owner_or_none(owner)
        judged_name = group_name_or_none(name)
        judged_members = group_members_or_none(member_bot_ids)
        if judged_owner is None or judged_name is None or judged_members is None:
            raise ValueError("invalid group chat")
        now = _now_iso()
        chat_id = f"chat-{uuid.uuid4().hex[:12]}"
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO group_chats (id, owner, name, archived, left_group,"
                " created_at, updated_at) VALUES (?, ?, ?, 0, 0, ?, ?)",
                (chat_id, judged_owner, judged_name, now, now),
            )
            for bot_id in judged_members:
                if bot_id == JARVIS_ID:
                    continue
                conn.execute(
                    "INSERT OR IGNORE INTO group_chat_members"
                    " (chat_id, bot_id, joined_at) VALUES (?, ?, ?)",
                    (chat_id, bot_id, now),
                )
            conn.commit()
        result = self.get_group_chat([judged_owner], chat_id)
        assert result is not None
        return result

    def update_group_chat(
        self,
        principals: Sequence[str],
        chat_id: str,
        patch: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        judged = group_principals_or_empty(principals)
        judged_id = group_chat_id_or_none(chat_id)
        if not judged or judged_id is None:
            return None
        if type(patch) is not dict:
            return self.get_group_chat(judged, judged_id)
        sets: List[str] = []
        values: List[Any] = []
        if "name" in patch and patch["name"] is not None:
            judged_name = group_name_or_none(patch["name"])
            if judged_name is None:
                return self.get_group_chat(judged, judged_id)
            sets.append("name = ?")
            values.append(judged_name)
        for key, column in (("archived", "archived"), ("left", "left_group")):
            if key in patch and patch[key] is not None:
                flag = group_flag_or_none(patch[key])
                if flag is None:
                    return self.get_group_chat(judged, judged_id)
                sets.append(f"{column} = ?")
                values.append(1 if flag else 0)
        if not sets:
            return self.get_group_chat(judged, judged_id)
        sets.append("updated_at = ?")
        values.append(_now_iso())
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE group_chats SET %s WHERE id = ? AND owner IN (%s)"
                % (", ".join(sets), ",".join("?" * len(judged))),
                [*values, judged_id, *judged],
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
        return self.get_group_chat(judged, judged_id)

    def add_group_chat_member(
        self, principals: Sequence[str], chat_id: str, bot_id: str
    ) -> Optional[Dict[str, Any]]:
        judged_id = group_chat_id_or_none(chat_id)
        judged_bot = group_bot_id_or_none(bot_id)
        if judged_id is None:
            return None
        existing = self.get_group_chat(principals, judged_id)
        if existing is None or judged_bot is None or judged_bot == JARVIS_ID:
            return existing
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO group_chat_members"
                " (chat_id, bot_id, joined_at) VALUES (?, ?, ?)",
                (judged_id, judged_bot, _now_iso()),
            )
            conn.commit()
        return self.get_group_chat(principals, judged_id)

    def remove_group_chat_member(
        self, principals: Sequence[str], chat_id: str, bot_id: str
    ) -> Optional[Dict[str, Any]]:
        judged_id = group_chat_id_or_none(chat_id)
        judged_bot = group_bot_id_or_none(bot_id)
        if judged_id is None:
            return None
        existing = self.get_group_chat(principals, judged_id)
        if existing is None or judged_bot is None:
            return existing
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM group_chat_members WHERE chat_id = ? AND bot_id = ?",
                (judged_id, judged_bot),
            )
            conn.commit()
        return self.get_group_chat(principals, judged_id)

    def delete_group_chat(self, principals: Sequence[str], chat_id: str) -> bool:
        judged = group_principals_or_empty(principals)
        judged_id = group_chat_id_or_none(chat_id)
        if not judged or judged_id is None:
            return False
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM group_chats WHERE id = ? AND owner IN (%s)"
                % ",".join("?" * len(judged)),
                [judged_id, *judged],
            )
            if cursor.rowcount > 0:
                conn.execute(
                    "DELETE FROM group_chat_members WHERE chat_id = ?",
                    (judged_id,),
                )
            conn.commit()
            return cursor.rowcount > 0

    # -- 贾维斯本人教过的例程：跟 Bot 的 routines 同一个东西，只是
    #    贾维斯不是 Bot 行，单开一张表按账号存（教一次变按钮，下次点一下就行）。
    def get_jarvis_routines(self, owner: str) -> List[str]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT routines FROM jarvis_routines WHERE owner = ?", (owner,)
            ).fetchone()
        if row is None:
            return []
        try:
            routines = loads_json(row["routines"] or "[]")
        except (ValueError, TypeError):
            return []
        return [str(r) for r in routines if isinstance(r, str) and str(r).strip()]

    def set_jarvis_routines(self, owner: str, routines: Sequence[str]) -> List[str]:
        cleaned = [str(r).strip() for r in routines if str(r).strip()][:100]
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO jarvis_routines (owner, routines, updated_at)"
                " VALUES (?, ?, ?)"
                " ON CONFLICT(owner) DO UPDATE SET routines = excluded.routines,"
                " updated_at = excluded.updated_at",
                (owner, dumps_json(cleaned), _now_iso()),
            )
            conn.commit()
        return cleaned

    # -- 迁移：把浏览器里已有的本地数据一次性并进后端 ----------------

    def migrate_snapshot(
        self, owner: str, snapshot: Dict[str, Any]
    ) -> Dict[str, int]:
        """按 id 幂等并入本地快照；同 id 时 updated_at 新的赢。

        返回各表并入的条数。``jarvis`` 本人跳过；不存在的分组 id 引用
        在 Bot 行里保留原样（前端按“未分组”展示，不会因此丢 Bot）。

        fullaudit-F3：同 id 行属于他人时整行跳过——此前 ON CONFLICT
        无 owner 校验，任一可写成员带他人 Bot id + 新 updated_at 即可
        覆写他人员工（含 system_prompt/company/space）。Bot 的
        company/space 配对须属于迁移者本人，否则清掉配对（不冒充
        归属）；群聊成员只并入迁移者自己的 Bot。
        """
        counts = {"bots": 0, "groups": 0, "group_chats": 0}
        now = _now_iso()
        with self._lock, self._connect() as conn:
            for raw in snapshot.get("groups") or []:
                group_id = str(raw.get("id") or "")
                if not group_id:
                    continue
                updated_at = str(raw.get("updated_at") or now)
                # 快照缺字段时不抹掉已有值：只覆盖快照里真的给出的字段，
                # 其余沿用已有行（旧版/手写快照常只给 id+name）。
                _existing = conn.execute(
                    "SELECT * FROM bot_groups WHERE id = ?", (group_id,)
                ).fetchone()
                if _existing is not None and str(_existing["owner"]) != owner:
                    continue
                merged = dict(_existing) if _existing is not None else {}
                for _key in ("name", "folded", "order_index", "created_at"):
                    if _key in raw:
                        merged[_key] = raw[_key]
                conn.execute(
                    "INSERT INTO bot_groups (id, owner, name, folded,"
                    " order_index, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT(id) DO UPDATE SET name = excluded.name,"
                    " folded = excluded.folded, order_index = excluded.order_index,"
                    " updated_at = excluded.updated_at"
                    " WHERE excluded.updated_at >= bot_groups.updated_at",
                    (
                        group_id,
                        owner,
                        str(merged.get("name") or "未命名分组"),
                        1 if merged.get("folded") else 0,
                        int(merged.get("order_index") or 0),
                        str(merged.get("created_at") or now),
                        updated_at,
                    ),
                )
                counts["groups"] += 1
            for raw in snapshot.get("bots") or []:
                bot_id = str(raw.get("id") or "")
                if not bot_id or bot_id == JARVIS_ID:
                    continue
                updated_at = str(raw.get("updated_at") or now)
                # 快照缺字段时不抹掉已有值（见分组循环的注释）。
                _existing = conn.execute(
                    "SELECT * FROM bots WHERE id = ?", (bot_id,)
                ).fetchone()
                if _existing is not None and str(_existing["owner"]) != owner:
                    continue
                merged = _bot_row(_existing) if _existing is not None else {}
                for _key in (
                    "name", "job", "personality", "idea", "direction", "mood",
                    "gender", "color", "accessory", "shape", "model_id",
                    "system_prompt", "tools", "pinned",
                    "hidden", "group_id", "routines", "order_index", "avatar_url",
                    "avatar_id", "parent_agent_id", "department",
                    "fallback_model_id", "memory_scope", "provider_id",
                    "company_id", "space_id",
                    "archived", "archived_at", "created_at",
                ):
                    if _key in raw:
                        merged[_key] = raw[_key]
                # company/space 配对归属校验：不属于迁移者/配对不一致
                # 一律清掉，绝不借快照把员工塞进他人公司。
                _cid = str(merged.get("company_id") or "").strip()
                _sid = str(merged.get("space_id") or "").strip()
                if _cid or _sid:
                    try:
                        from src.company_space.store import _store_if_exists
                        _cs = _store_if_exists()
                        if _cs is None:
                            raise LookupError("no company store")
                        _resolved = _cs.validate_company_space(
                            _cid, _sid, [owner])
                        merged["company_id"] = _resolved["company_id"]
                        merged["space_id"] = _resolved["space_id"]
                    except Exception:
                        merged["company_id"] = ""
                        merged["space_id"] = ""
                conn.execute(
                    "INSERT INTO bots (id, owner, name, job, personality, idea,"
                    " direction, mood, gender, color, accessory, shape, model_id,"
                    " system_prompt, tools,"
                    " pinned, hidden, group_id, routines, order_index,"
                    " avatar_url, avatar_id, parent_agent_id, department,"
                    " fallback_model_id, memory_scope, provider_id,"
                    " company_id, space_id,"
                    " archived, archived_at, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?,"
                    " ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT(id) DO UPDATE SET name = excluded.name,"
                    " job = excluded.job, personality = excluded.personality,"
                    " idea = excluded.idea, direction = excluded.direction,"
                    " mood = excluded.mood, gender = excluded.gender,"
                    " color = excluded.color, accessory = excluded.accessory,"
                    " shape = excluded.shape, model_id = excluded.model_id,"
                    " system_prompt = excluded.system_prompt,"
                    " tools = excluded.tools,"
                    " pinned = excluded.pinned,"
                    " hidden = excluded.hidden, group_id = excluded.group_id,"
                    " routines = excluded.routines,"
                    " order_index = excluded.order_index,"
                    " avatar_url = excluded.avatar_url,"
                    " avatar_id = excluded.avatar_id,"
                    " parent_agent_id = excluded.parent_agent_id,"
                    " department = excluded.department,"
                    " fallback_model_id = excluded.fallback_model_id,"
                    " memory_scope = excluded.memory_scope,"
                    " provider_id = excluded.provider_id,"
                    " company_id = excluded.company_id,"
                    " space_id = excluded.space_id,"
                    " archived = excluded.archived,"
                    " archived_at = excluded.archived_at,"
                    " updated_at = excluded.updated_at"
                    " WHERE excluded.updated_at >= bots.updated_at",
                    (
                        bot_id,
                        owner,
                        profile_or_empty("name", merged.get("name"))
                        or "未命名 Bot",
                        profile_or_empty("job", merged.get("job")),
                        profile_or_empty(
                            "personality", merged.get("personality")),
                        profile_or_empty("idea", merged.get("idea")),
                        profile_or_empty("direction", merged.get("direction")),
                        mood_or_empty(merged.get("mood")),
                        profile_or_empty("gender", merged.get("gender")),
                        profile_or_empty("color", merged.get("color")),
                        profile_or_empty("accessory", merged.get("accessory")),
                        registry_or_empty("shape", merged.get("shape")),
                        registry_or_empty(
                            "model_id", merged.get("model_id")),
                        system_prompt_or_empty(
                            merged.get("system_prompt")),
                        _tools_json(merged.get("tools")),
                        1 if profile_flag(merged.get("pinned")) else 0,
                        1 if profile_flag(merged.get("hidden")) else 0,
                        registry_or_empty(
                            "group_id", merged.get("group_id")),
                        dumps_json(
                            list(merged.get("routines") or [])
                        ),
                        order_index_or_zero(merged.get("order_index")),
                        avatar_url_or_empty(merged.get("avatar_url"), bot_id),
                        _sanitized_avatar_id(merged.get("avatar_id")),
                        registry_or_empty("parent_agent_id", merged.get("parent_agent_id")),
                        registry_or_empty("department", merged.get("department")),
                        registry_or_empty("fallback_model_id", merged.get("fallback_model_id")),
                        _sanitized_memory_scope(merged.get("memory_scope")),
                        registry_or_empty("provider_id", merged.get("provider_id")),
                        registry_or_empty("company_id", merged.get("company_id")),
                        registry_or_empty("space_id", merged.get("space_id")),
                        1 if merged.get("archived") else 0,
                        str(merged.get("archived_at") or ""),
                        str(merged.get("created_at") or now),
                        updated_at,
                    ),
                )
                counts["bots"] += 1
            for raw in snapshot.get("group_chats") or []:
                chat_id = str(raw.get("id") or "")
                if not chat_id:
                    continue
                updated_at = str(raw.get("updated_at") or now)
                # 快照缺字段时不抹掉已有值（见分组循环的注释）。
                _existing = conn.execute(
                    "SELECT * FROM group_chats WHERE id = ?", (chat_id,)
                ).fetchone()
                if _existing is not None and str(_existing["owner"]) != owner:
                    continue
                merged = dict(_existing) if _existing is not None else {}
                merged["left"] = bool(merged.get("left_group"))
                for _key in ("name", "archived", "left", "created_at"):
                    if _key in raw:
                        merged[_key] = raw[_key]
                conn.execute(
                    "INSERT INTO group_chats (id, owner, name, archived,"
                    " left_group, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT(id) DO UPDATE SET name = excluded.name,"
                    " archived = excluded.archived,"
                    " left_group = excluded.left_group,"
                    " updated_at = excluded.updated_at"
                    " WHERE excluded.updated_at >= group_chats.updated_at",
                    (
                        chat_id,
                        owner,
                        str(merged.get("name") or "未命名群聊"),
                        1 if merged.get("archived") else 0,
                        1 if merged.get("left") else 0,
                        str(merged.get("created_at") or now),
                        updated_at,
                    ),
                )
                for bot_id in dict.fromkeys(raw.get("member_bot_ids") or []):
                    if str(bot_id) == JARVIS_ID:
                        continue
                    _own = conn.execute(
                        "SELECT 1 FROM bots WHERE id = ? AND owner = ?",
                        (str(bot_id), owner)).fetchone()
                    if _own is None:
                        continue
                    conn.execute(
                        "INSERT OR IGNORE INTO group_chat_members"
                        " (chat_id, bot_id, joined_at) VALUES (?, ?, ?)",
                        (chat_id, str(bot_id), now),
                    )
                counts["group_chats"] += 1
            conn.commit()
        return counts


_store_singleton: LazySingleton[WorkbenchStore] = LazySingleton(
    lambda: WorkbenchStore())


def get_workbench_store() -> WorkbenchStore:
    return _store_singleton.get()


def _reset_workbench_store() -> None:
    """测试用：丢弃进程内单例，下次按当前环境变量重建。"""
    _store_singleton.reset()
