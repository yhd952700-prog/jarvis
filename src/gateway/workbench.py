"""工作台 Bot / 分组 / 群聊 / 置顶的网关接口（``/v1/workbench``）。

跟协作空间（``spaces.py``）同一套可见性规则：按账号隔离，Owner
（root）看到整棵子树，成员只看到自己的；看不见的当不存在，统一
返回 404，不区分“没有”和“无权”。前端 Workbench 改走这套接口，
localStorage 只留作离线缓存，首次把已有的本地数据迁移一次进后端。

端点一览：
- Bot：``GET/POST /bots``、``GET/PATCH/DELETE /bots/{id}``、
  ``POST /bots/creation-drafts`` + ``PATCH .../{id}`` +
  ``POST .../{id}/confirm`` +
  ``DELETE .../{id}``（一句话创建草稿/确认/丢弃，F 线接线）、
  ``POST /bots/{id}/archive|restore``（W3 软归档：须 confirm + 数据保留
  语义，列表默认隐藏归档、``?include_archived=true`` 带回可恢复）、
  ``POST /bots/reorder``、``POST/GET/DELETE /bots/{id}/avatar``（传图做头像）
- 分组：``GET/POST /groups``、``PATCH/DELETE /groups/{id}``、
  ``POST /groups/reorder``（删组后组里的 Bot 回到未分组）
- 群聊：``GET/POST /group-chats``、``GET/PATCH /group-chats/{id}``、
  ``POST /group-chats/{id}/members``、``DELETE /group-chats/{id}/members/{bot_id}``、
  ``POST /group-chats/{id}/archive|restore|leave|rejoin``、
  ``DELETE /group-chats/{id}``（解散）
- ``POST /migrate``：浏览器本地快照一次性并入后端（幂等，updated_at 新的赢）
- ``GET /layout-config``：三区布局只读配置/解析（F 线 Rakazo
  layout_ratios 真接线；flag ``JARVIS_RAKAZO_LAYOUT_ENABLED`` 默认开，
  关时只回 ``enabled=false`` 且 config/layout 为 null，现行布局不变）
"""

from __future__ import annotations

import copy

import logging
import threading
import time
from typing import Any, Dict, List, Optional, Sequence

from fastapi import (APIRouter, Depends, File, Header, HTTPException, Query,
                     Request, UploadFile)
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from ..common.input_guard import normalize_required_text, reject_unsafe_text
from ..common.profile_value import AVATAR_SHAPES
from ..common.role_value import (
    bot_collaboration_role, collaboration_role_specified,
    config_collaboration_role, config_role_specified,
    parse_collaboration_role)
from ..workbench.store import (
    JARVIS_ID,
    MAX_AVATAR_BYTES,
    RegistryFieldError,
    avatar_media_type,
    get_workbench_store,
    validate_avatar_bytes,
    validate_avatar_id,
    validate_memory_scope,
    _is_chief_config,
    _safe_avatar_stem,
)
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .idempotency import MAX_KEY_LENGTH, IdempotencyConflict, idempotent_response, run_idempotent
from .account_memory import (
    BOT_SOURCE,
    bot_tag,
    delete_bot_entry,
    list_bot_entries,
    record_entry_for_owner,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/workbench", tags=["workbench"])


def _principals(context: AccountContext) -> List[str]:
    return list(context.subtree) if context.subtree else [context.principal]


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="找不到该内容")


def _avatar_lifecycle(bot_id: str, kind: str) -> None:
    """员工生命周期 -> 吉祥物状态真生产者（mascot-producers）。

    created/restored -> connection.restored（idle 待命，新员工不再
    呈 no_runtime offline）；archived -> connection.lost（offline）；
    deleted -> process.exit（offline）。锁定态（waiting/blocked/
    awaiting/error/paused）不由此解除——引擎聚合管，归档一个在等
    输入的员工仍显等待，恢复后同理。状态面失败不拖垮生命周期。
    """
    try:
        from ..avatar_state_adapters import (
            notify_connection_lost,
            notify_connection_restored,
            notify_process_exit,
        )

        if kind in ("created", "restored"):
            notify_connection_restored(bot_id)
        elif kind == "archived":
            notify_connection_lost(bot_id)
        elif kind == "deleted":
            notify_process_exit(bot_id)
    except Exception:  # noqa: BLE001
        logger.warning("avatar lifecycle emit failed", exc_info=True)


#: 头像形状词表唯一权威在 common/profile_value.AVATAR_SHAPES。


class BotCreateRequest(BaseModel):
    # B3（产品升级审计 2026-12-25）：extra=forbid——未知键一律 422
    # 明示，不静默吞掉。调用方传 role/identity 以为身份生效、实际
    # 201 假成功落「通用助手」即此因；身份唯一真源是
    # advanced_config.identity.collaboration_role。与
    # BotCreationDraftPatchRequest 的 extra=forbid 先例一致。
    model_config = ConfigDict(extra="forbid")

    # 批1 零表单建 Bot：全部字段可空——空 body 即建一个默认 Bot
    # （自动起名/通用助手/默认颜色形状），一句话 sentence 即定岗位。
    name: str = Field(default="", max_length=64)
    sentence: str = Field(default="", max_length=500)
    job: str = Field(default="", max_length=200)
    personality: str = Field(default="", max_length=500)
    idea: str = Field(default="", max_length=500)
    direction: str = Field(default="", max_length=500)
    mood: str = Field(default="", max_length=100)
    gender: str = Field(default="", max_length=20)
    color: str = Field(default="", max_length=32)
    accessory: str = Field(default="", max_length=64)
    shape: str = Field(default="", max_length=32)
    model_id: str = Field(default="", max_length=128)
    # P0-6：独立系统提示词（空 = 走默认 prompt）与工具权限。
    # tools=None（未传）= 不限制，沿用全局工具开关；显式 [] = 一个工具
    # 都不许；名单里写工具名（如 system_status）或工具 id（如
    # jarvis.system.status），两者都认。
    system_prompt: str = Field(default="", max_length=8000)
    tools: Optional[List[str]] = None
    group_id: str = Field(default="", max_length=64)
    # UI/UX 2.0 Registry 增量字段：吉祥物家族头像 / 上级（组织图
    # reportsTo，可空或 jarvis 或同账号 Bot）/ 部门 / 备用模型。
    # 全部可空：不传或 null/空串 = 未设，落库空串、读回空串。
    avatar_id: Optional[str] = Field(default=None, max_length=32)
    parent_agent_id: Optional[str] = Field(default=None, max_length=128)
    department: Optional[str] = Field(default=None, max_length=100)
    fallback_model_id: Optional[str] = Field(default=None, max_length=128)
    # 补充决议：memory_scope 记忆可见范围（private 默认 /
    # department / global，非法 422）；provider_id 独立不可变
    # ID 字符串（Model Hub provider 记录 id，与 model_id 分开），可空。
    memory_scope: Optional[str] = Field(default=None, max_length=32)
    provider_id: Optional[str] = Field(default=None, max_length=128)
    company_id: Optional[str] = Field(default=None, max_length=128)
    space_id: Optional[str] = Field(default=None, max_length=128)
    # G2 六组高级配置（身份/模型记忆/Skills工具/安全审批/协作通知/预算）
    advanced_config: Optional[Dict[str, Any]] = None
    pinned: bool = False
    hidden: bool = False
    routines: List[str] = Field(default_factory=list)
    # New Bot 的第一条消息：任务简报（Grok 做法是"名字 + 头像，任务放第一条
    # 消息"）。创建时顺手写进该 Bot 的记忆（source='bot'，标签 bot:<id> +
    # brief），Bot 的详情窗格可读；不传则不写。写记忆失败不拖垮建 Bot。
    brief: str = Field(default="", max_length=8000)


class BotCreationDraftRequest(BaseModel):
    """一句话创建草稿（OpenMausBot creation_draft 接线，F 线）。

    草稿不落库、不占名册、不分配 bot id；只有 confirm 才经真实
    创建路径建 Bot。``sentence`` 与 ``duty`` 同义（一句话岗位），
    ``avatar_id`` 认吉祥物家族 01-14（``"03"`` 或
    ``"jarvis-family-03"``；00 本体不可选）。``advanced`` 只认
    creation_draft 白名单引用键，密钥类键一律拒绝。
    """

    sentence: str = Field(default="", max_length=500)
    duty: str = Field(default="", max_length=500)
    name: str = Field(default="", max_length=64)
    avatar_id: Optional[str] = Field(default=None, max_length=32)
    advanced: Optional[Dict[str, Any]] = None
    company_id: Optional[str] = Field(default=None, max_length=128)
    space_id: Optional[str] = Field(default=None, max_length=128)
    # 暂存分仓（确认时才应用）：skills 经技能审批链待审落库，
    # routines 经 routines 真后端建（绑定新 Bot 与其 Space）。
    skills: Optional[List[Any]] = None
    routines: Optional[List[Any]] = None


class BotCreationDraftPatchRequest(BaseModel):
    """改未确认草稿（OpenMausBot BotCreationDraft.patch 接线）。

    extra=forbid：owner/company_id/space_id 等不在模型里的键一律
    422，草稿归属与 Space 在创建时定死、patch 改不了。consent 两键
    与 profile 分离暂存；memory 按上游 path->text 暂存、确认时
    写入 Bot 记忆（失败回滚删 Bot）；skills/routines 暂存确认时
    真应用（skills 待审不生效、routines 绑定新 Bot/Space），
    autoApprove 与审批/Space 绕过键明确拒绝。
    """

    model_config = ConfigDict(extra="forbid")

    sentence: Optional[str] = Field(default=None, max_length=500)
    duty: Optional[str] = Field(default=None, max_length=500)
    name: Optional[str] = Field(default=None, max_length=64)
    avatar_id: Optional[str] = Field(default=None, max_length=32)
    advanced: Optional[Dict[str, Any]] = None
    acknowledgeLocalAuto: Optional[StrictBool] = None
    acknowledgePeerScope: Optional[StrictBool] = None
    autoApprove: Optional[StrictBool] = None
    routines: Optional[List[Any]] = None
    skills: Optional[List[Any]] = None
    memory: Optional[Dict[str, Any]] = None


class BotPatchRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=64)
    job: Optional[str] = Field(default=None, max_length=200)
    personality: Optional[str] = Field(default=None, max_length=500)
    idea: Optional[str] = Field(default=None, max_length=500)
    direction: Optional[str] = Field(default=None, max_length=500)
    mood: Optional[str] = Field(default=None, max_length=100)
    gender: Optional[str] = Field(default=None, max_length=20)
    color: Optional[str] = Field(default=None, max_length=32)
    accessory: Optional[str] = Field(default=None, max_length=64)
    shape: Optional[str] = Field(default=None, max_length=32)
    model_id: Optional[str] = Field(default=None, max_length=128)
    system_prompt: Optional[str] = Field(default=None, max_length=8000)
    # P0-6：显式 null = 清回不限制；显式 [] = 一个工具都不许。
    tools: Optional[List[str]] = None
    group_id: Optional[str] = Field(default=None, max_length=64)
    # Registry 增量字段：显式 null/空串 = 清空（可空字段语义）。
    avatar_id: Optional[str] = Field(default=None, max_length=32)
    parent_agent_id: Optional[str] = Field(default=None, max_length=128)
    department: Optional[str] = Field(default=None, max_length=100)
    fallback_model_id: Optional[str] = Field(default=None, max_length=128)
    # memory_scope 显式 null/空串 = 回默认 private；provider_id
    # 显式 null/空串 = 解绑 provider。
    memory_scope: Optional[str] = Field(default=None, max_length=32)
    provider_id: Optional[str] = Field(default=None, max_length=128)
    company_id: Optional[str] = Field(default=None, max_length=128)
    space_id: Optional[str] = Field(default=None, max_length=128)
    advanced_config: Optional[Dict[str, Any]] = None
    pinned: Optional[bool] = None
    hidden: Optional[bool] = None
    routines: Optional[List[str]] = None
    # 跨设备乐观并发：带上读到的 updated_at，期间被另一端改过则 409，
    # 不静默覆盖。不带 = 旧行为（无条件写）。
    expected_updated_at: Optional[str] = Field(default=None, max_length=64)


class BotArchiveRequest(BaseModel):
    # 数据处理确认语义（W3）：归档是软隐藏——聊天/记忆/绑定全部保留、
    # 可恢复；调用方必须显式 confirm 并声明 data_handling="retain"。
    # 想删数据走 DELETE /bots/{id}（独立确认面），归档接口绝不删数据，
    # 传 "delete" 一律 422 拒绝，不静默降级。
    confirm: StrictBool = False
    data_handling: str = Field(default="retain", max_length=32)


class BotMemoryWriteRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)


class CuratedMemoryWriteRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class CuratedMemoryPatchRequest(BaseModel):
    old_text: str = Field(min_length=1, max_length=4000)
    content: str = Field(min_length=1, max_length=4000)


class CuratedMemoryRemoveRequest(BaseModel):
    old_text: str = Field(min_length=1, max_length=4000)


class GroupCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=64)


class GroupPatchRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=64)
    folded: Optional[bool] = None


class GroupChatCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    member_bot_ids: List[str] = Field(
        default_factory=list, max_length=1000)

    @field_validator("member_bot_ids")
    @classmethod
    def _member_ids_bounded(cls, value):
        if any(type(v) is not str or not v.strip() or len(v) > 128
               for v in value):
            raise ValueError("invalid member_bot_ids")
        return value


class GroupChatPatchRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=64)


class MemberAddRequest(BaseModel):
    bot_id: str = Field(min_length=1, max_length=64)


class ReorderRequest(BaseModel):
    ids: List[str] = Field(default_factory=list)


class JarvisRoutinesRequest(BaseModel):
    routines: List[str] = Field(default_factory=list)


class WorkbenchMigrateRequest(BaseModel):
    bots: List[Dict[str, Any]] = Field(default_factory=list)
    groups: List[Dict[str, Any]] = Field(default_factory=list)
    group_chats: List[Dict[str, Any]] = Field(default_factory=list)


def _clean_optional_text(value: Optional[str], label: str, max_chars: int) -> Optional[str]:
    if value is None:
        return None
    try:
        reject_unsafe_text(value, label)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if len(value) > max_chars:
        raise HTTPException(
            status_code=422, detail=f"{label}过长，最多允许 {max_chars} 个字符。"
        )
    return value


def _registry_422(exc: RegistryFieldError) -> HTTPException:
    """存储层 Registry 字段校验失败 → 422（code 定位字段，人话 message）。"""
    return HTTPException(
        status_code=422, detail={"code": exc.code, "message": str(exc)}
    )


def _resolve_company_space(context, company_id, space_id):
    """校验 company/space 归属并补齐配对；都空返回 None。
    公司/Space 不存在或不属于调用者=404；配对不一致(跨Space改ID)=403。"""
    from ..company_space import IsolationError, get_company_space_store
    try:
        from .space_guard import space_principals
        return get_company_space_store().validate_company_space(
            company_id or "", space_id or "", space_principals(context))
    except LookupError:
        raise HTTPException(status_code=404, detail={"code": "company_or_space_not_found", "message": "找不到该公司/Space"})
    except IsolationError as exc:
        raise HTTPException(status_code=403, detail={"code": "space_isolation", "message": str(exc)})


def _sync_bot_binding(bot):
    from ..company_space import get_company_space_store
    store = get_company_space_store()
    if bot.get("company_id"):
        store.bind_bot(bot["id"], bot["company_id"], bot.get("department") or "")
    else:
        store.unbind_bot(bot["id"])


def _assert_bot_space(bot, space_id) -> None:
    """fullaudit-F3：带 Space 上下文操作员工时，员工不在该 Space 一律
    中性 404（此前参数被忽略，甲上下文可改删乙员工）。"""
    if space_id and str((bot or {}).get("space_id") or "") != space_id:
        raise _not_found()


def _bot_space_ok(context, bot) -> bool:
    """员工实体成员门（十五批）：space-bound 员工非 root 调用者须
    本人是该 Space 成员——owner 子树命中、省略 space_id、自报
    space_id 都不绕门（space_guard.entity_space_member_ok 单
    权威）；root/无 Space legacy 员工口径不变。"""
    from .space_guard import entity_space_member_ok
    return entity_space_member_ok(
        context.principal, (bot or {}).get("space_id"),
        is_root=context.is_root)


def _group_space_ok(context, group_id) -> bool:
    """分组实体成员门（二十五批）：组内 space-bound 员工即分组
    Space，判定收敛 space_guard.bot_group_space_member_ok 单
    权威——祖先借下属 owner、被移出成员 owner 本人不绕门。"""
    from .space_guard import bot_group_space_member_ok

    return bot_group_space_member_ok(
        context.principal, group_id, is_root=context.is_root)


def _visible_bot_or_404(context, bot_id, space_id=None):
    if space_id:
        # space-tighten: 带 Space 上下文先验本人 membership
        # (root 子树等效 owner); 祖先/被移出成员借员工归属进
        # Space 上下文一律中性 404。
        from .space_guard import require_space_context
        require_space_context(context, space_id)
    bot = get_workbench_store().get_bot(_principals(context), bot_id)
    if bot is None or not _bot_space_ok(context, bot):
        raise _not_found()
    _assert_bot_space(bot, space_id)
    return bot


def _assert_parent_same_space(context, parent_agent_id, space_id) -> None:
    """上级员工须与本员工同 Space（jarvis/空合法）；跨 Space 422。
    上级不可见时留给存储层同 owner 校验报错，这里只判 Space。"""
    parent_id = str(parent_agent_id or "").strip()
    if not parent_id or parent_id == JARVIS_ID:
        return
    store = get_workbench_store()
    # 旧名/「贾维斯」先解析成 id 再判 Space，防按名绕过跨 Space 校验。
    resolution = store.resolve_bot_ref(parent_id)
    if resolution.agent_id == JARVIS_ID:
        return
    if resolution.agent_id:
        parent_id = resolution.agent_id
    parent = store.get_bot(_principals(context), parent_id)
    if parent is None:
        return
    if str(parent.get("space_id") or "") != str(space_id or ""):
        raise HTTPException(status_code=422, detail={
            "code": "parent_cross_space",
            "message": "上级员工与本员工不在同一公司 Space。"})


def _assert_advanced_config_refs(context, config, eff_space_id, self_id="") -> None:
    """G2 配置引用校验：Provider 须选已有账号（稳定 ID，禁手填假 ID）；
    协作对象须同 Space 员工（禁跨公司），撤销名单后判定即时失效。"""
    if not isinstance(config, dict):
        return
    pid = str(((config.get("model_memory") or {}).get("provider_id")) or "").strip()
    if pid:
        try:
            from .model_hub_api import get_service as _mh_service

            providers = _mh_service().list_providers()
        except Exception:  # noqa: BLE001 - Model Hub 不可用时不放行假 ID
            providers = []
        if pid not in {str(p.get("provider_id") or "") for p in providers}:
            raise HTTPException(status_code=422, detail={
                "code": "provider_not_found",
                "message": "Provider 须从已有账号中选择（存稳定 ID），不能手填不存在的 ID。"})
    store = get_workbench_store()
    peers = ((config.get("collaboration") or {}).get("peer_agent_ids")) or []
    for peer_id in peers:
        peer_id = str(peer_id or "").strip()
        if not peer_id or peer_id == self_id:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_collaboration_peer",
                "message": "协作对象不能是自己。"})
        peer = store.get_bot(_principals(context), peer_id)
        if peer is None:
            raise _not_found()
        if str(peer.get("space_id") or "") != str(eff_space_id or ""):
            raise HTTPException(status_code=422, detail={
                "code": "collaboration_cross_space",
                "message": "协作对象须为同公司 Space 员工，禁止跨公司协作。"})


def _bot_role(bot) -> str:
    # 角色判定唯一权威 role_value（大小写/空白规范化）。
    return bot_collaboration_role(bot)


def _demote_other_leads(context, bot) -> list:
    """交接：新 JARVIS 总负责人落库后，原 JARVIS 自动降空间主管
    （其空间原主管降成员）；新空间主管落库后，同空间原主管降成员。
    JARVIS 管所有空间、向 Hughes 汇报；空间主管向 JARVIS 汇报。"""
    role = _bot_role(bot)
    if role not in ("lead", "chief"):
        return []
    store = get_workbench_store()
    demoted = []
    # 十五批：降级交接只动调用者成员门内的员工——建 chief/lead
    # 不得借子树改写非成员 Space 的主管配置。
    others = [o for o in store.list_bots(_principals(context))
              if str(o.get("id") or "") != str(bot.get("id") or "")
              and not o.get("archived") and _bot_space_ok(context, o)]
    if role == "chief":
        for other in others:
            if _bot_role(other) != "chief":
                continue
            for x in others:
                if str(x.get("id") or "") == str(other.get("id") or ""):
                    continue
                if str(x.get("space_id") or "") != str(other.get("space_id") or ""):
                    continue
                if _bot_role(x) != "lead":
                    continue
                cfg = copy.deepcopy(x.get("advanced_config") or {})
                cfg.setdefault("identity", {})["collaboration_role"] = "member"
                cfg["identity"]["is_chief"] = False
                store.update_bot(_principals(context), x["id"],
                                 {"advanced_config": cfg})
                demoted.append(str(x.get("name") or x.get("id") or ""))
            cfg = copy.deepcopy(other.get("advanced_config") or {})
            cfg.setdefault("identity", {})["collaboration_role"] = "lead"
            cfg["identity"]["is_chief"] = False
            if str(cfg["identity"].get("position") or "") in (
                    "JARVIS", "管所有空间，向 Hughes 汇报"):
                cfg["identity"]["position"] = "管本空间，向 JARVIS 汇报"
            store.update_bot(_principals(context), other["id"],
                             {"advanced_config": cfg})
            demoted.append(str(other.get("name") or other.get("id") or "")
                           + "（原 JARVIS 降空间主管）")
    if role == "lead":
        for other in others:
            if str(other.get("space_id") or "") != str(bot.get("space_id") or ""):
                continue
            if _bot_role(other) != "lead":
                continue
            cfg = copy.deepcopy(other.get("advanced_config") or {})
            cfg.setdefault("identity", {})["collaboration_role"] = "member"
            cfg["identity"]["is_chief"] = False
            store.update_bot(_principals(context), other["id"],
                             {"advanced_config": cfg})
            demoted.append(str(other.get("name") or other.get("id") or ""))
    return demoted


def _default_first_lead(context, fields) -> None:
    """首位员工默认 JARVIS 总负责人；新空间首位默认空间主管。
    调用方未指定角色时才默认，显式选择不覆盖。"""
    cfg = fields.get("advanced_config")
    ident = (cfg or {}).get("identity") if isinstance(cfg, dict) else None
    # Shadow/invalid explicit roles count as specified (never
    # washed into a default chief); judgement is role_value.
    if config_role_specified(cfg):
        if config_collaboration_role(cfg) == "chief" \
                and isinstance(ident, dict):
            cfg = copy.deepcopy(cfg)
            if str(cfg.setdefault("identity", {}).get("position") or "") in (
                    "", "JARVIS"):
                cfg["identity"]["position"] = "管所有空间，向 Hughes 汇报"
            cfg["identity"]["is_chief"] = True
            fields["advanced_config"] = cfg
            if not str(fields.get("parent_agent_id") or "").strip():
                fields["parent_agent_id"] = None
        return
    all_bots = [b for b in get_workbench_store().list_bots(_principals(context))
                if not b.get("archived")]
    same_space = [b for b in all_bots
                  if str(b.get("space_id") or "") == str(fields.get("space_id") or "")]
    if same_space:
        return
    cfg = copy.deepcopy(cfg) if isinstance(cfg, dict) else {}
    chief = not all_bots
    cfg.setdefault("identity", {})["collaboration_role"] = "chief" if chief else "lead"
    cfg["identity"]["is_chief"] = chief
    if chief:
        if str(cfg["identity"].get("position") or "") in ("", "JARVIS"):
            cfg["identity"]["position"] = "管所有空间，向 Hughes 汇报"
        # 显式 parent_agent_id 不得被首位默认静默清掉：不存在的上级
        # 必须由存储层 422 拒绝，旧名/「贾维斯」归一化为 id 落库。
        if not str(fields.get("parent_agent_id") or "").strip():
            fields["parent_agent_id"] = None
    fields["advanced_config"] = cfg


def _assert_group_members(context, member_ids, existing_ids=()) -> None:
    """群聊成员须调用者可见且同 Space（fullaudit-F3：此前不验归属，
    成员可把他人员工拉进群、两公司员工可混群）。无绑定员工只与
    无绑定员工同群（旧群聊口径），已绑定只与同 Space 同群。"""
    store = get_workbench_store()
    spaces = set()
    for bid in list(existing_ids) + list(member_ids):
        if not bid or bid == JARVIS_ID:
            continue
        bot = store.get_bot(_principals(context), bid)
        # 十五批：自报成员 bot_id 同过实体成员门——祖先/被移出
        # 成员不得把甲 Space 员工拉进自己群聊，中性 404 同形。
        if bot is None or not _bot_space_ok(context, bot):
            raise _not_found()
        spaces.add(str(bot.get("space_id") or ""))
    if len(spaces) > 1:
        raise HTTPException(status_code=422, detail={
            "code": "group_chat_cross_space",
            "message": "群聊成员不在同一公司 Space，不能混群。"})
    # G2 协作配置判定（读最新配置，撤销即失效）：mode=none 或
    # selected 名单外的成员不许同群协作。
    from ..workbench.advanced_config import collaboration_allowed

    all_ids = [b for b in list(existing_ids) + list(member_ids)
               if b and b != JARVIS_ID]
    for bid in all_ids:
        bot = store.get_bot(_principals(context), bid)
        if bot is None:
            continue
        for other in all_ids:
            if other != bid and not collaboration_allowed(
                    bot.get("advanced_config"), other, same_space=True):
                raise HTTPException(status_code=422, detail={
                    "code": "collaboration_not_allowed",
                    "message": "该员工的协作设置不允许与所选成员协作（撤销后即时失效）。"})


def _group_chat_space_ok(context, chat) -> bool:
    """群聊实体成员门（十五批）：群聊无自身 space_id，成员员工
    的 Space 绑定即其 Space（同群同 Space 已由建群门保证）——
    任一成员员工 space-bound 且调用者非该 Space 成员，整群不
    可见（祖先借下属 owner、被移出成员 owner 本人不绕门）。
    绑定以 company_space bot_binding 为准（不依赖员工 owner
    是否在调用者子树），无绑定回落员工行 space_id。"""
    from .space_guard import entity_space_member_ok
    store = get_workbench_store()
    try:
        from ..company_space import get_company_space_store
        cs = get_company_space_store()
    except Exception:  # noqa: BLE001 - 绑定查不到回落员工行
        cs = None
    if type(chat) is not dict:
        return False
    from ..common.group_value import (
        group_members_or_empty, group_owner_or_none)
    owner = group_owner_or_none(chat.get("owner"))
    principals = list(dict.fromkeys(
        [*_principals(context), *([owner] if owner else [])]))
    for bid in group_members_or_empty(chat.get("member_bot_ids")):
        if not bid or bid == JARVIS_ID:
            continue
        space_id = ""
        if cs is not None:
            try:
                binding = cs.bot_binding(bid)
            except Exception:  # noqa: BLE001
                binding = None
            space_id = str((binding or {}).get("space_id") or "")
        if not space_id:
            bot = store.get_bot(principals, bid)
            space_id = str((bot or {}).get("space_id") or "")
        if not entity_space_member_ok(
                context.principal, space_id, is_root=context.is_root):
            return False
    return True


def _visible_group_chat_or_404(context, chat_id):
    chat = get_workbench_store().get_group_chat(
        _principals(context), chat_id)
    if chat is None or not _group_chat_space_ok(context, chat):
        raise _not_found()
    return chat


def _clean_registry_fields(
    fields: Dict[str, Any], *, allow_chief_avatar: bool = False
) -> None:
    """就地清洗 create/patch 里的 Registry 字段（只处理出现的键）。

    文本安全与长度先过；avatar_id 再过吉祥物家族白名单（00 仅总
    负责人 chief 合法、15/乱填一律 422），memory_scope 过白名单。
    parent_agent_id 的存在性/自指/成环要查库，留给存储层
    在落库事务里判，失败经 _registry_422 同样转 422。
    """
    for key, label, limit in (
        ("avatar_id", "头像", 32),
        ("parent_agent_id", "上级", 128),
        ("department", "部门", 100),
        ("fallback_model_id", "备用模型", 128),
        ("memory_scope", "记忆范围", 32),
        ("provider_id", "Provider", 128),
    ):
        if key in fields:
            fields[key] = _clean_optional_text(fields[key], label, limit)
    if fields.get("avatar_id"):
        try:
            fields["avatar_id"] = validate_avatar_id(
                fields["avatar_id"],
                allow_chief=allow_chief_avatar
                or _is_chief_config(fields.get("advanced_config")),
            )
        except RegistryFieldError as exc:
            raise _registry_422(exc) from exc
    if "memory_scope" in fields:
        try:
            fields["memory_scope"] = validate_memory_scope(
                fields["memory_scope"]
            )
        except RegistryFieldError as exc:
            raise _registry_422(exc) from exc


# -- Bot ---------------------------------------------------------------


#: 历史预建贾维斯 Bot（Hughes 2026-12-18「我想自己创建Bot不要
#: 系统自带」后不再预建：空列表，第一位由 Hughes 自己创建）。
#: 存量预建行真标识是 id 前缀 jarvis-bot-*（自建为 bot-*），
#: 绝不能按名字识别：首位 CEO 预填名正是「贾维斯」，按名标
#: prebuilt 会把 Hughes 自建 CEO 当预建行排除出名册（live 缺陷
#: 2026-12-26：建 Bot 后名册仍空）。不再新建、不动存量数据。
JARVIS_BOT_NAME = "贾维斯"
_PREBUILT_BOT_ID_PREFIX = "jarvis-bot-"


def _is_prebuilt_bot(bot) -> bool:
    return str((bot or {}).get("id") or "").startswith(
        _PREBUILT_BOT_ID_PREFIX)


def _bot_paused(bot_id: str) -> bool:
    """权限中心暂停真状态（W3 列表注入，刷新后暂停态不丢）。

    best-effort：权限库读不到时按未暂停呈现，不拖垮 Bot 列表；
    暂停/恢复写入仍走 /api/v2/agents/{id}/pause|resume 真接口。
    """
    paused = False
    try:
        from .permission_center_api import get_service

        binding = get_service().store.get_agent_permission(bot_id)
        paused = bool(binding and binding.get("paused"))
    except Exception:  # noqa: BLE001 - 暂停态读失败不拖垮列表
        logger.warning("bot paused lookup failed: %s", bot_id, exc_info=True)
    if not paused:
        # 第三暂停面 governance paused_bots 同显：治理面暂停的 Bot
        # 列表须显暂停，与聊天派工闸三面一致（fail-soft 同口径）。
        from ..ai.governance_control import bot_governance_paused

        paused = bot_governance_paused(bot_id)
    return paused


@router.get("/layout-config")
def workbench_layout_config(
    viewport_width: Optional[int] = Query(
        default=None, ge=1, le=100000,
        description="视口宽（px）；给了才附三区解析结果",
    ),
    roster_width: Optional[int] = Query(
        default=None, ge=1, le=100000,
        description="拖拽后的左栏宽（px），服务端按契约夹到 256-480",
    ),
    roster_collapsed: bool = Query(default=False),
    panel_width: int = Query(default=384, ge=1, le=100000),
    panel_open: bool = Query(default=True),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """三区布局只读配置（Rakazo layout_ratios 后端真接线）。

    纯呈现算术的只读下发：不读不写任何员工/Session 状态。flag
    ``JARVIS_RAKAZO_LAYOUT_ENABLED`` 默认开（显式关/垃圾值关）——关时只回
    ``enabled=false``、config/layout 均为 null，调用方维持现行布局
    不变；开时回契约常量，给了 viewport_width 再附 resolve_layout
    的解析结果（面板先 overlay、左栏后折叠、聊天不低于 320 地板）。
    """
    from ..integrations.rakazo.layout_ratios import (
        ENABLED_ENV,
        RakazoLayoutDisabled,
        layout_config,
        layout_enabled,
        resolve_layout,
    )

    if not layout_enabled():
        return {
            "enabled": False,
            "feature_flag": ENABLED_ENV,
            "config": None,
            "layout": None,
        }
    layout = None
    if viewport_width is not None:
        try:
            resolved = resolve_layout(
                viewport_width,
                roster_width=roster_width,
                roster_collapsed=roster_collapsed,
                panel_width=panel_width,
                panel_open=panel_open,
            )
        except RakazoLayoutDisabled:
            return {
                "enabled": False,
                "feature_flag": ENABLED_ENV,
                "config": None,
                "layout": None,
            }
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_layout_input",
                        "message": str(exc)},
            ) from exc
        layout = {
            "mode": resolved.mode,
            "roster_width": resolved.roster_width,
            "roster_overlay": resolved.roster_overlay,
            "panel_width": resolved.panel_width,
            "panel_inline": resolved.panel_inline,
            "panel_overlay": resolved.panel_overlay,
            "chat_width": resolved.chat_width,
            "chat_meets_min": resolved.chat_meets_min,
        }
    return {
        "enabled": True,
        "feature_flag": ENABLED_ENV,
        # Contract constants are judged single-source in the TS
        # layout-ratios core (dual-engine 78A), not mirrored here.
        "config": layout_config(),
        "layout": layout,
    }


@router.get("/bots")
def list_bots(
    q: Optional[str] = Query(default=None, max_length=200, description="按名字/职责/简介搜索（P1-7）"),
    include_archived: bool = Query(
        default=False, description="W3：true 时带回已归档 Bot（默认隐藏）"
    ),
    space_id: Optional[str] = Query(default=None, max_length=128),
    company_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    resolved = _resolve_company_space(context, company_id, space_id)
    bots = get_workbench_store().list_bots(
        _principals(context), q=q, include_archived=include_archived,
        space_id=resolved["space_id"] if resolved else None,
        company_id=resolved["company_id"] if resolved else None,
    )
    # 十五批：省略 space_id 的列表/计数同样过成员门——祖先借下属
    # owner、被移出成员 owner 本人不见 space-bound 员工
    # （viewer_visible_space_ids 列表/计数单权威，root 不限域）。
    from .space_guard import viewer_visible_space_ids
    _allowed_spaces = viewer_visible_space_ids(context)
    if _allowed_spaces is not None:
        _allowed = set(_allowed_spaces)
        bots = [b for b in bots
                if not str(b.get("space_id") or "").strip()
                or str(b.get("space_id") or "") in _allowed]
    for bot in bots:
        bot["prebuilt"] = _is_prebuilt_bot(bot)
        bot["paused"] = _bot_paused(str(bot["id"]))
        # 13 状态真快照注入列表首帧（mascot-producers）：前端 mapBot
        # 读 bot.status，缺失默认 offline 会把已待命员工首帧误显离线，
        # 等 SSE 到达才纠正。无事件存量员工仍 offline（诚实态）。
        try:
            from ..avatar_state_adapters import get_avatar_engine
            from ..integrations.openmausbot.activity import (
                employee_activity)

            snap = get_avatar_engine().snapshot(str(bot["id"]))
            # OpenMaus activity core: status and activity derive from
            # the same real-event snapshot (single authority).
            bot["activity"] = employee_activity(str(bot["id"]), snap)
            bot["status"] = bot["activity"]["state"]
        except Exception:  # noqa: BLE001 - 状态读失败不拖垮列表
            bot["status"] = "offline"
            bot["activity"] = {"botId": str(bot["id"]),
                               "state": "offline", "rows": []}
    # ① Bot 列表即导航：每行带最后一条消息预览（Grok 左栏的 snippet）。
    # 预览是"调用者本人与该 Bot 的最后一条消息"，会话键与聊天口径一致
    # （jarvis-{principal}-workbench-{bot_id}，含旧键回落）；历史库读
    # 不到/读失败时该行只留 last_message=None，不拖垮整个列表。
    for bot in bots:
        bot["last_message"] = _bot_last_message(
            context.principal, str(bot["id"])
        )
    return {
        "bots": bots,
        "count": len(bots),
        "archived_count": sum(1 for bot in bots if bot.get("archived")),
        # JARVIS 本体（总负责人，归属全部空间，非 Bot 行）：加法暴露
        # 真值 id 供归属选择器选入 agent_id。守卫
        # assert_ownership_space_exists 只认此 id 配任意真实 Space；
        # 预建贾维斯 Bot 行（jarvis-bot-*、无 Space）不是本体 id，
        # 不得拿它绑归属。本体不进 bots 数组，不污染导航/计数。
        "jarvis_agent": {
            "id": JARVIS_ID,
            "name": "JARVIS",
            "all_spaces": True,
        },
    }


#: 列表预览截断：左栏只放一行摘要，超长截断并标记。
_LAST_MESSAGE_PREVIEW_CHARS = 200


def _bot_last_message(principal: str, bot_id: str) -> Optional[Dict[str, Any]]:
    """某 Bot 与调用者的最后一条消息（role/text/时间），没有返回 None。"""
    try:
        from .chat import _resolve_history_principal, get_conversation_store

        session_id = f"workbench-{bot_id}"
        history_principal = _resolve_history_principal(principal, session_id)
        page = get_conversation_store().load_page(history_principal, limit=1)
    except Exception:  # noqa: BLE001 - 预览读失败不拖垮 Bot 列表
        logger.warning(
            "bot last-message preview failed: %s", bot_id, exc_info=True
        )
        return None
    history = page.get("history") or []
    if not history:
        return None
    last = history[0]
    text = str(last.get("content") or "").replace("\n", " ").replace("\r", " ")
    return {
        "role": str(last.get("role") or ""),
        "text": text[:_LAST_MESSAGE_PREVIEW_CHARS],
        "truncated": len(text) > _LAST_MESSAGE_PREVIEW_CHARS,
        "created_at": float(last.get("created_at") or 0),
    }


#: 零表单建 Bot 的默认头像轮换（与前端 AVATAR_COLORS/SHAPES 同序子集）。
_DEFAULT_BOT_COLORS = ("#e8821e", "#2f6fd0", "#3d9b4f", "#7a4fd0", "#c23a8a", "#2bb3a3")
_DEFAULT_BOT_SHAPES = ("flower", "cloud", "star", "heart", "clover", "sparkle")


def _auto_bot_name(existing: Any) -> str:
    """自动起名：新 Bot / 新 Bot 2 / …，避开已有名字（不提问、不报错）。"""
    names = {str(b.get("name") or "") for b in existing}
    if "新 Bot" not in names:
        return "新 Bot"
    n = 2
    while f"新 Bot {n}" in names:
        n += 1
    return f"新 Bot {n}"


@router.post("/bots", status_code=201)
def create_bot(
    body: BotCreateRequest,
    # R6 Fix-A (R6-2, C-0889): workbench Bot creation -- viewer gets 403.
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    """建员工：Idempotency-Key 同键同体回放原员工（只建一份）；
    员工同名合法，无键/异键同名照常新建（见 idempotency.py 同名语义）。"""
    if idempotency_key and len(idempotency_key.strip()) > MAX_KEY_LENGTH:
        raise HTTPException(status_code=422, detail="Idempotency-Key too long")
    try:
        status, payload, replayed = run_idempotent(
            context.principal, idempotency_key, "POST",
            "/v1/workbench/bots", body.model_dump(), 201,
            lambda: _create_bot(context, body))
    except IdempotencyConflict as e:
        raise HTTPException(status_code=409,
                            detail={"code": e.code, "message": e.message})
    return JSONResponse(
        status_code=status, content=payload,
        headers={"Idempotency-Replayed": "true"} if replayed else None)


def _create_bot(context: AccountContext, body: BotCreateRequest) -> Dict[str, Any]:
    """真实 Bot 创建路径（POST /bots 与创建草稿确认共用同一入口）。

    草稿确认（OpenMausBot creation_draft 接线）经 confirm_creation_draft
    的注入回调调用本函数，绝不另开一条绕过校验的落库路径。
    """
    sentence = (body.sentence or "").strip()
    if sentence:
        try:
            sentence = normalize_required_text(sentence, "一句话岗位", max_chars=500)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    existing = get_workbench_store().list_bots(_principals(context))
    if (body.name or "").strip():
        try:
            name = normalize_required_text(body.name, "Bot 名字", max_chars=64)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    else:
        name = _auto_bot_name(existing)
    if body.shape and body.shape not in AVATAR_SHAPES:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_avatar_shape",
                "message": f"头像形状不在可选列表里：{body.shape}",
            },
        )
    brief = (body.brief or "").strip() or sentence
    if brief:
        try:
            brief = normalize_required_text(brief, "任务简报", max_chars=8000)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    fields = body.model_dump()
    fields.pop("sentence", None)
    resolved = _resolve_company_space(context, fields.get("company_id"), fields.get("space_id"))
    fields["company_id"] = resolved["company_id"] if resolved else ""
    fields["space_id"] = resolved["space_id"] if resolved else ""
    fields["name"] = name
    if fields.get("group_id") and not _group_space_ok(
            context, fields.get("group_id")):
        raise _not_found()
    _clean_registry_fields(fields)
    _assert_parent_same_space(context, fields.get("parent_agent_id"),
                              fields.get("space_id"))
    _default_first_lead(context, fields)
    _assert_advanced_config_refs(context, fields.get("advanced_config"),
                                 fields.get("space_id"))
    # 默认值零提问：岗位/颜色/形状缺省即填默认（轮换避开全同头像）。
    if not str(fields.get("job") or "").strip():
        fields["job"] = sentence[:200] if sentence else "通用助手"
    slot = len(existing)
    if not str(fields.get("color") or "").strip():
        fields["color"] = _DEFAULT_BOT_COLORS[slot % len(_DEFAULT_BOT_COLORS)]
    if not str(fields.get("shape") or "").strip():
        fields["shape"] = _DEFAULT_BOT_SHAPES[slot % len(_DEFAULT_BOT_SHAPES)]
    try:
        bot = get_workbench_store().create_bot(context.principal, fields)
    except RegistryFieldError as exc:
        raise _registry_422(exc) from exc
    except Exception as exc:
        # sidecar 故障明示降级（2026-12-21 审计 P1-2）：建 Bot 要过
        # TS 核试用期判定，sidecar 挂掉时此前 SidecarUnavailableError
        # 未捕获直达 500。判定权威在 TS 核，绝不 Python 伪造放行；
        # 转 503 可读错误，Bot 不落库，恢复 sidecar 后重试即可。
        from ..dual_engine.computer import SidecarUnavailableError

        if isinstance(exc, SidecarUnavailableError):
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "sidecar_unavailable",
                    "message": (
                        "双引擎判定服务暂时不可用，员工没有创建成功；"
                        "请到设置 → 系统健康重启双引擎后重试。"
                    ),
                },
            ) from exc
        raise
    if resolved:
        try:
            _sync_bot_binding(bot)
        except Exception:
            get_workbench_store().delete_bot(_principals(context), bot["id"])
            raise HTTPException(status_code=403, detail={"code": "space_isolation", "message": "Bot 绑定 Space 失败，已回滚创建"})
    demoted_leads = _demote_other_leads(context, bot)
    if brief:
        # 简报进 Bot 记忆：失败只记日志，不拖垮建 Bot（Bot 行已落盘）。
        try:
            record_entry_for_owner(
                context.principal,
                brief,
                source=BOT_SOURCE,
                tags=[bot_tag(bot["id"]), "brief"],
                space_id=str(bot.get("space_id") or ""),
            )
        except Exception:  # noqa: BLE001
            logger.warning(
                "create bot: brief memory write failed: %s", bot["id"], exc_info=True
            )
    _avatar_lifecycle(str(bot["id"]), "created")
    bot["prebuilt"] = _is_prebuilt_bot(bot)
    return {"bot": bot, "demoted_leads": demoted_leads}


# -- Bot 创建草稿（OpenMausBot creation_draft 真接线，F 线）--------------
# 草稿只活在网关进程内存、按创建者 principal 隔离（他人一律 404，
# 不暴露存在与否），1 小时过期自动清；未确认草稿不落库、不占名册、
# 不分配 bot id。确认经 confirm_creation_draft 的注入回调走上面
# _create_bot 真实创建路径（同一套 Space/上级/高级配置校验与落库）。
# flag JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED 默认开，显式
# 0/false/no/off 关（关时三端点 503，POST /bots 直建不受影响）。

_CREATION_DRAFT_TTL_SECONDS = 3600.0
_CREATION_DRAFT_MAX_PER_OWNER = 100
_creation_drafts: Dict[str, Dict[str, Any]] = {}
_creation_drafts_lock = threading.Lock()


def _creation_draft_view(entry: Dict[str, Any]) -> Dict[str, Any]:
    draft = entry["draft"]
    return {
        "draft_id": draft.draft_id,
        "status": draft.status,
        "sentence": draft.duty,
        "name": draft.proposed_name or "",
        "avatar_id": (
            f"jarvis-family-{draft.avatar_id}" if draft.avatar_id else None
        ),
        "advanced": dict(draft.advanced),
        "staged_skills": [str(s.get("name") or "")
                          for s in draft.template.get("skills") or []],
        "staged_routines": [str(r.get("name") or "")
                            for r in draft.template.get("routines") or []],
        "company_id": entry.get("company_id") or "",
        "space_id": entry.get("space_id") or "",
        "employee_id": draft.employee_id,
        "expires_at": entry["expires_at"],
    }


def _staged_422(message: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={"code": "invalid_creation_draft", "message": message})


def _normalize_staged_skills(skills: Any) -> List[Dict[str, Any]]:
    """Patch/create 时语义校验暂存技能（结构校验在 creation_draft）：
    SKILL.md 格式经 Hermes 唯一解析器，slug 以 frontmatter 为准。"""
    from src.integrations.hermes.skill_draft import (
        SkillDraftCoreError,
        parse_skill_markdown,
    )
    from src.integrations.openmausbot.creation_draft import (
        _SKILL_KEYS, _reject_secrets)

    if not isinstance(skills, list):
        raise _staged_422("skills must be a list")
    normalized: List[Dict[str, Any]] = []
    for entry in skills:
        if not isinstance(entry, dict):
            raise _staged_422("each staged skill must be an object")
        # 白名单/密钥先于规范化：绕过键绝不被静默吞掉。
        if set(entry) - _SKILL_KEYS:
            raise _staged_422(
                "staged skill keys not allowed: "
                f"{sorted(set(entry) - _SKILL_KEYS)!r}")
        try:
            _reject_secrets(entry, "skills")
        except ValueError as exc:
            raise _staged_422(str(exc)) from exc
        try:
            slug, description, _body = parse_skill_markdown(
                str(entry.get("content") or ""))
        except SkillDraftCoreError as exc:
            # 校验核心不可用 fail-closed：诚实 503，不伪装格式错误、
            # 不放行未校验技能（双引擎第九批 A）。
            raise HTTPException(
                status_code=503,
                detail={"code": exc.code, "message": str(exc)}) from exc
        except ValueError as exc:
            raise _staged_422(f"staged skill format invalid: {exc}") from exc
        item = dict(entry)
        item["slug"] = slug
        if not str(item.get("description") or "").strip():
            item["description"] = description
        normalized.append(item)
    return normalized


def _normalize_staged_routines(routines: Any) -> List[Dict[str, Any]]:
    """Patch/create 时语义校验暂存例程：复用 routines 真后端的
    请求模型与校验器（trigger/action/cron/时区/窗口/计划/触发
    配置/费用周期），与 POST /v1/routines 同一口径，不另写一套。
    Space/agent/owner/secret 不在此接受（creation_draft 白名单
    拒绝），确认时强制新 Bot、其 Space 与服务端生成密钥。"""
    from pydantic import ValidationError

    from src.tasks.natural_schedule import (
        NaturalScheduleUnavailable,
        parse_natural_schedule,
    )
    from src.tasks.routines import (
        ACTION_AGENT_GOAL, ACTION_CHAT_MESSAGE, ACTION_CREATE_PLAN,
        ACTION_WEB_RESEARCH, ALLOWED_ACTIONS, ALLOWED_TRIGGERS,
        COST_PERIODS, TRIGGER_CALENDAR, TRIGGER_EMAIL, TRIGGER_SCHEDULE,
        CronSchedule, RoutineError, resolve_timezone, validate_plan_steps,
        validate_trigger_config, validate_window,
    )
    from src.integrations.openmausbot.creation_draft import (
        _ROUTINE_KEYS, _reject_secrets)

    from .routines import RoutineCreateRequest

    if not isinstance(routines, list):
        raise _staged_422("routines must be a list")
    normalized: List[Dict[str, Any]] = []
    for entry in routines:
        if not isinstance(entry, dict):
            raise _staged_422("each staged routine must be an object")
        # 白名单/密钥先于请求模型：space/agent/owner/secret 键
        # 绝不被模型静默吞掉后假装接受。
        if set(entry) - _ROUTINE_KEYS:
            raise _staged_422(
                "staged routine keys not allowed: "
                f"{sorted(set(entry) - _ROUTINE_KEYS)!r}")
        try:
            _reject_secrets(entry, "routines")
        except ValueError as exc:
            raise _staged_422(str(exc)) from exc
        item = dict(entry)
        enabled = item.pop("enabled", True)
        confirm_duplicate = item.pop("confirm_duplicate", False)
        try:
            payload = RoutineCreateRequest(**item)
        except ValidationError as exc:
            raise _staged_422(f"staged routine invalid: {exc.errors()[0]['msg']}") from exc
        trigger_type = payload.trigger_type.strip()
        action_kind = payload.action_kind.strip()
        if trigger_type not in ALLOWED_TRIGGERS:
            raise _staged_422(f"没有这种触发器：{trigger_type}")
        if action_kind not in ALLOWED_ACTIONS:
            raise _staged_422(f"没有这种例程动作：{action_kind}")
        schedule = (payload.schedule or "").strip()
        schedule_text = (payload.schedule_text or "").strip()
        if trigger_type == TRIGGER_SCHEDULE and schedule_text:
            try:
                schedule = parse_natural_schedule(schedule_text)["cron"]
            except NaturalScheduleUnavailable as exc:
                raise HTTPException(
                    status_code=503,
                    detail={"code": exc.code, "message": str(exc)},
                ) from exc
            except ValueError as exc:
                raise _staged_422(str(exc)) from exc
        cost_period = (payload.cost_period or "day").strip().lower()
        if cost_period not in COST_PERIODS:
            raise _staged_422("结算周期只能是 day / week / month")
        plan_steps: List[Dict[str, Any]] = []
        trigger_config: Dict[str, Any] = {}
        try:
            if trigger_type == TRIGGER_SCHEDULE:
                CronSchedule(schedule)
                resolve_timezone((payload.timezone or "Asia/Shanghai").strip())
                validate_window(payload.window_start)
                validate_window(payload.window_end)
            if trigger_type in (TRIGGER_EMAIL, TRIGGER_CALENDAR):
                trigger_config = validate_trigger_config(
                    trigger_type, payload.trigger_config or {})
            if action_kind in (ACTION_CHAT_MESSAGE, ACTION_WEB_RESEARCH,
                               ACTION_AGENT_GOAL) and not (
                    payload.action_text or "").strip():
                raise RoutineError(422, "empty_action",
                                   "例程动作内容不能为空")
            if action_kind == ACTION_CREATE_PLAN:
                plan_steps = validate_plan_steps(payload.plan_steps)
                if not (payload.plan_title or "").strip():
                    raise RoutineError(422, "empty_plan_title",
                                       "建计划的例程要先写计划标题")
        except RoutineError as exc:
            raise _staged_422(exc.message) from exc
        normalized.append({
            "name": payload.name.strip(),
            "trigger_type": trigger_type,
            "schedule": schedule,
            "timezone": (payload.timezone or "Asia/Shanghai").strip(),
            "window_start": payload.window_start,
            "window_end": payload.window_end,
            "auto_run": bool(payload.auto_run),
            "enabled": bool(enabled),
            "confirm_duplicate": bool(confirm_duplicate),
            "cost_limit": payload.cost_limit,
            "cost_period": cost_period,
            "action_kind": action_kind,
            "action_text": (payload.action_text or "").strip(),
            "plan_title": (payload.plan_title or "").strip(),
            "plan_goal": (payload.plan_goal or "").strip(),
            "plan_steps": plan_steps,
            "trigger_config": trigger_config,
        })
    return normalized


def _staged_patch(skills: Any, routines: Any) -> Dict[str, Any]:
    """把请求里的暂存分仓规范化成 patch_creation_draft 入参。"""
    patch: Dict[str, Any] = {}
    if skills is not None:
        patch["skills"] = _normalize_staged_skills(skills)
    if routines is not None:
        patch["routines"] = _normalize_staged_routines(routines)
    return patch


def _prune_creation_drafts(now: float) -> None:
    # expiry-check-d: tampered draft rows (non-dict entry,
    # garbage/inf/huge expires_at) crashed prune or lived
    # forever; judged expiry (expiry_value sole authority)
    # within the draft TTL window or the row is pruned.
    from src.common.expiry_value import expires_at_within_or_none

    expired = []
    for draft_id, entry in _creation_drafts.items():
        judged = expires_at_within_or_none(
            entry.get("expires_at"), now,
            _CREATION_DRAFT_TTL_SECONDS + 300) \
            if isinstance(entry, dict) else None
        if judged is None or judged <= now:
            expired.append(draft_id)
    for draft_id in expired:
        _creation_drafts.pop(draft_id, None)


def _owned_creation_draft(context: AccountContext, draft_id: str) -> Dict[str, Any]:
    with _creation_drafts_lock:
        _prune_creation_drafts(time.time())
        entry = _creation_drafts.get(draft_id)
    if entry is None or entry["owner"] != context.principal:
        raise _not_found()
    return entry


def _creation_draft_disabled() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail={
            "code": "creation_draft_disabled",
            "message": "创建草稿已关闭，可直接创建 Bot。",
        },
    )


@router.post("/bots/creation-drafts", status_code=201)
def create_bot_creation_draft(
    body: BotCreationDraftRequest,
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """建一句话草稿并回草稿视图；此时绝不创建 Bot。"""
    from ..integrations.openmausbot.creation_draft import (
        OpenMausBotCreationDraftDisabled,
        create_creation_draft,
        patch_creation_draft,
    )

    sentence = (body.duty or "").strip()
    plain = (body.sentence or "").strip()
    if sentence and plain and sentence != plain:
        raise HTTPException(
            status_code=422,
            detail={"code": "draft_sentence_conflict",
                    "message": "sentence 与 duty 不一致，请只填一处。"},
        )
    sentence = sentence or plain
    advanced = dict(body.advanced or {})
    if "skill_ids" in advanced:
        # Jarvis Skills 默认全部可用（advanced_config 只有
        # disabled_skills），启用名单无对应语义：明确拒绝，
        # 绝不静默吞掉后假装已生效。
        raise HTTPException(
            status_code=422,
            detail={"code": "unsupported_advanced_setting",
                    "message": "skill_ids 无对应设置：Skills 默认全部可用，"
                               "创建后可在高级设置里停用个别 Skill。"},
        )
    avatar_raw = (body.avatar_id or "").strip()
    if avatar_raw.startswith("jarvis-family-"):
        avatar_raw = avatar_raw[len("jarvis-family-"):]

    def _do():
        try:
            draft = create_creation_draft(
                sentence,
                name=(body.name or "").strip() or None,
                avatar_id=avatar_raw or None,
                advanced=advanced or None,
            )
            staged = _staged_patch(body.skills, body.routines)
            if staged:
                patch_creation_draft(draft, staged)
        except OpenMausBotCreationDraftDisabled as exc:
            raise _creation_draft_disabled() from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_creation_draft", "message": str(exc)},
            ) from exc
        now = time.time()
        entry = {
            "owner": context.principal,
            "draft": draft,
            "company_id": (body.company_id or "").strip(),
            "space_id": (body.space_id or "").strip(),
            "expires_at": now + _CREATION_DRAFT_TTL_SECONDS,
        }
        with _creation_drafts_lock:
            _prune_creation_drafts(now)
            owned = sum(
                1 for item in _creation_drafts.values()
                if item["owner"] == context.principal
            )
            if owned >= _CREATION_DRAFT_MAX_PER_OWNER:
                raise HTTPException(
                    status_code=429,
                    detail={"code": "too_many_creation_drafts",
                            "message": "未确认草稿太多，请先确认或丢弃已有草稿。"},
                )
            _creation_drafts[draft.draft_id] = entry
        return {"draft": _creation_draft_view(entry)}
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        "/v1/workbench/bots/creation-drafts", body.model_dump(), 201, _do)


@router.post("/bots/creation-drafts/{draft_id}/confirm", status_code=201)
def confirm_bot_creation_draft(
    draft_id: str,
    request: Request,
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """确认草稿：经真实创建路径建 Bot，一份草稿至多确认一次。
    Idempotency-Key 同键重复确认回放原 Bot（重启后草稿内存态丢失
    也回放，不二次建）；无键重复确认仍 409。"""
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/v1/workbench/bots/creation-drafts/{draft_id}/confirm",
        {}, 201, lambda: _confirm_draft_once(context, draft_id, request))


def _rollback_staged(context: AccountContext, bot_id: str,
                     routine_ids: List[str], skill_ids: List[str],
                     request: Optional[Request],
                     space_id: str = "") -> None:
    """确认应用失败回滚（上游 cleanup）：删已建 routines（并取消
    待触发作业）、删新建 skill 的审批卡与记录、删 Bot；去重命中
    的既有待审技能不在 skill_ids 内、不删。审批卡真删除（审计
    先行，第三批分片 C）：先删卡后删 skill 记录；删卡失败则保留
    skill 记录——卡绝不指向已删技能，不变量优先于零残留。"""
    if routine_ids:
        try:
            from src.tasks.routines import get_routine_store

            from .routines import _cancel_routine_fire

            store = get_routine_store()
            for routine_id in routine_ids:
                if request is not None:
                    _cancel_routine_fire(request, routine_id)
                try:
                    store.delete_routine(routine_id)
                except Exception:  # noqa: BLE001 - 回滚尽力而为
                    logger.warning("staged routine rollback failed: %s",
                                   routine_id, exc_info=True)
        except Exception:  # noqa: BLE001
            logger.warning("staged routines rollback unavailable",
                           exc_info=True)
    if skill_ids:
        try:
            from .skill_draft_chain import delete_skill_approval_card
            from .skill_store import SkillStore

            store = SkillStore()
            for skill_id in skill_ids:
                try:
                    record = store.get(skill_id)
                    approval_id = str(
                        (record.get("metadata") or {}).get("approval_id")
                        or "")
                    if approval_id:
                        delete_skill_approval_card(
                            approval_id,
                            actor=context.principal,
                            owners=[context.principal],
                            space_id=str(space_id or ""),
                            reason="bot creation draft staging rollback",
                        )
                    store.delete(skill_id)
                except Exception:  # noqa: BLE001
                    logger.warning("staged skill rollback failed: %s",
                                   skill_id, exc_info=True)
        except Exception:  # noqa: BLE001
            logger.warning("staged skills rollback unavailable",
                           exc_info=True)
    get_workbench_store().delete_bot(_principals(context), bot_id)


def _confirm_draft_once(context: AccountContext, draft_id: str,
                        request: Optional[Request] = None):
    from ..integrations.openmausbot.creation_draft import (
        DraftStateError,
        OpenMausBotCreationDraftDisabled,
        confirm_creation_draft,
    )

    entry = _owned_creation_draft(context, draft_id)
    created: Dict[str, Any] = {}

    def _employee_create(payload: Dict[str, Any]) -> Dict[str, Any]:
        # 确认预检（建 Bot 前）：暂存技能过既有链校验（格式/重名
        # 硬错误 422 不建 Bot；findings/D 级 blocked 照常进待审、
        # 不建卡不可批），暂存例程同名未确认 409 不建 Bot。
        staged_skills = list(payload.get("skills") or [])
        staged_routines = list(payload.get("routines") or [])
        skill_drafts: List[Dict[str, Any]] = []
        if staged_skills:
            from src.ai.skill_learn import classify_draft

            from .skill_draft_chain import validate_draft
            from .skill_store import SkillStore

            skill_store = SkillStore()
            for entry_skill in staged_skills:
                draft_skill = {
                    "name": entry_skill["name"],
                    "description": entry_skill.get("description") or "",
                    "content": entry_skill["content"],
                    "slug": entry_skill.get("slug") or "",
                    "grade": classify_draft(entry_skill["content"]),
                }
                verdict = validate_draft(skill_store, draft_skill)
                if verdict["errors"]:
                    raise HTTPException(
                        status_code=422,
                        detail={"code": "staged_skill_invalid",
                                "message": "；".join(verdict["errors"])})
                skill_drafts.append(draft_skill)
        routine_store = None
        if staged_routines:
            from src.tasks.routines import get_routine_store

            routine_store = get_routine_store()
            for entry_routine in staged_routines:
                if entry_routine.get("confirm_duplicate"):
                    continue
                if routine_store.find_routines_by_name(
                        entry_routine["name"], context.principal):
                    raise HTTPException(
                        status_code=409,
                        detail={"code": "duplicate_routine_name",
                                "message": "已有同名例程，暂存时带 "
                                           "confirm_duplicate=true 才建第二条",
                                "existing_routine_name":
                                    entry_routine["name"]})
        advanced_config: Optional[Dict[str, Any]] = None
        security: Dict[str, Any] = {}
        if payload.get("permission_profile_id"):
            security["permission_profile"] = str(payload["permission_profile_id"])
        if payload.get("approval_policy_id"):
            security["approval_policy"] = str(payload["approval_policy_id"])
        if security:
            advanced_config = {"security": security}
        if payload.get("monthly_usage_limit") is not None:
            advanced_config = advanced_config or {}
            advanced_config["budget"] = {
                "monthly_token_limit": payload["monthly_usage_limit"]}
        if payload.get("collaboration_mode"):
            advanced_config = advanced_config or {}
            advanced_config["collaboration"] = {
                "mode": str(payload["collaboration_mode"]),
                "scope": "same_space"}
        _stk = {}
        if isinstance(payload.get("plugins_enabled"), bool):
            _stk["plugins_enabled"] = payload["plugins_enabled"]
        if isinstance(payload.get("mcp_enabled"), bool):
            _stk["mcp_enabled"] = payload["mcp_enabled"]
        if _stk:
            advanced_config = advanced_config or {}
            advanced_config["skills_tools"] = _stk
        _raw_role = payload.get("collaboration_role")
        _role = parse_collaboration_role(_raw_role, default=None) or ""
        if collaboration_role_specified(_raw_role) and not _role:
            # 显式给了非法角色绝不静默忽略（否则首位默认 chief
            # 会把垃圾角色洗成总负责人）。
            raise HTTPException(status_code=422, detail={
                "code": "invalid_identity",
                "message": "协作角色不合法"})
        if _role in ("chief", "lead", "member"):
            advanced_config = advanced_config or {}
            advanced_config["identity"] = {
                "collaboration_role": _role,
                "is_chief": _role == "chief",
                "position": str(payload.get("position") or ""),
            }
        result = _create_bot(
            context,
            BotCreateRequest(
                name=str(payload.get("name") or ""),
                sentence=str(payload.get("duty") or ""),
                job=str(payload.get("position") or "") or {
                    "chief": "CEO", "lead": "空间负责人",
                    "member": "成员"}.get(_role, ""),
                avatar_id=(
                    f"jarvis-family-{payload['avatar_id']}"
                    if payload.get("avatar_id")
                    else None
                ),
                department=payload.get("department"),
                parent_agent_id=payload.get("parent_agent_id"),
                model_id=str(payload.get("provider_model_id") or ""),
                fallback_model_id=payload.get("backup_model_id"),
                memory_scope=payload.get("memory_scope") or None,
                advanced_config=advanced_config,
                company_id=entry.get("company_id") or None,
                space_id=entry.get("space_id") or None,
            ),
        )
        # 上游 createConfiguredBot cleanup 语义：memory/skills/
        # routines 是独立 store，确认时逐项应用；任一失败回滚删
        # Bot + 已建 routines + 新建 skill 记录（不留半成品），
        # 草稿回未确认可重试。应用顺序 memory -> routines ->
        # skills（审批卡可真删除回滚，放最后缩小孤儿面）。
        bot = result["bot"]
        bot_id = str(bot["id"])
        bot_space = str(bot.get("space_id") or "") or None
        created_routine_ids: List[str] = []
        created_skill_ids: List[str] = []
        applied_routines: List[Dict[str, Any]] = []
        applied_skills: List[Dict[str, Any]] = []
        apply_stage = "memory"
        try:
            for path, text in sorted((payload.get("memory") or {}).items()):
                record_entry_for_owner(
                    context.principal, str(text), source=BOT_SOURCE,
                    tags=[bot_tag(bot_id), "draft-memory", str(path)],
                    space_id=str(bot.get("space_id") or ""))
            apply_stage = "routines"
            if staged_routines:
                from src.tasks.routines import (
                    TRIGGER_SCHEDULE, TRIGGER_WEBHOOK,
                    generate_webhook_secret,
                )

                from .routines import (
                    _sync_routine_fire,
                    _validated_space_id,
                )

                # Space 层：例程归属强制 = Bot 的 Space（成员校验
                # 与 POST /v1/routines 同一函数），暂存带不了
                # space/agent/owner，跨 Space 建例程无入口。
                routine_space = _validated_space_id(
                    bot_space, context.principal)
                for entry_routine in staged_routines:
                    secret = (generate_webhook_secret()
                              if entry_routine["trigger_type"]
                              == TRIGGER_WEBHOOK else "")
                    routine = routine_store.create_routine(
                        name=entry_routine["name"],
                        owner_account_id=context.principal,
                        created_by=context.principal,
                        trigger_type=entry_routine["trigger_type"],
                        schedule=entry_routine.get("schedule") or "",
                        timezone_name=entry_routine.get("timezone")
                        or "Asia/Shanghai",
                        action_kind=entry_routine["action_kind"],
                        action_text=entry_routine.get("action_text") or "",
                        plan_title=entry_routine.get("plan_title") or "",
                        plan_goal=entry_routine.get("plan_goal") or "",
                        plan_steps=entry_routine.get("plan_steps") or [],
                        webhook_secret=secret,
                        source="bot_creation_draft",
                        agent_bot=bot_id,
                        trigger_config=entry_routine.get("trigger_config")
                        or {},
                        window_start=entry_routine.get("window_start")
                        or "08:00",
                        window_end=entry_routine.get("window_end") or "22:00",
                        auto_run=bool(entry_routine.get("auto_run", True)),
                        cost_limit=entry_routine.get("cost_limit"),
                        cost_period=entry_routine.get("cost_period") or "day",
                        space_id=routine_space,
                    )
                    created_routine_ids.append(str(routine["routine_id"]))
                    if entry_routine.get("enabled", True):
                        if (request is not None
                                and entry_routine["trigger_type"]
                                == TRIGGER_SCHEDULE):
                            # 与 B-10 调度宿主收敛：经既有同步入口排
                            # 触发作业（无托管时启动播种补排）。
                            _sync_routine_fire(request, routine)
                    else:
                        routine = routine_store.update_routine(
                            str(routine["routine_id"]), enabled=0)
                    view_routine = {
                        "routine_id": str(routine["routine_id"]),
                        "name": routine.get("name"),
                        "enabled": bool(routine.get("enabled")),
                        "space_id": routine.get("space_id"),
                        "agent_bot": routine.get("agent_bot"),
                    }
                    if secret:
                        # webhook 密钥只在创建时回一次（同 routines 端点）。
                        view_routine["webhook_secret"] = secret
                        view_routine["webhook_url"] = (
                            f"/v1/routines/{routine['routine_id']}/webhook")
                    applied_routines.append(view_routine)
            apply_stage = "skills"
            if skill_drafts:
                from .skill_draft_chain import submit_chain_draft
                from .skill_store import SkillStore

                skill_store = SkillStore()
                pre_existing = {
                    str(r.get("id")) for r in skill_store.list_records()}
                for draft_skill in skill_drafts:
                    # 审批层：经既有技能链落库（校验->待审
                    # enabled=False->审批卡；blocked 不建卡）。
                    # 草稿确认绝不等于技能批准。
                    record = submit_chain_draft(
                        skill_store,
                        {**draft_skill, "employee_id": bot_id},
                        submitted_by=context.principal,
                        owner_account_id=context.principal,
                        extra_metadata={
                            "bot_creation_draft_id": draft_id,
                            "space_id": bot_space or "",
                        },
                        space_id=bot_space or "",
                    )
                    if str(record.get("id")) not in pre_existing:
                        created_skill_ids.append(str(record.get("id")))
                    metadata = record.get("metadata") or {}
                    applied_skills.append({
                        "skill_id": str(record.get("id") or ""),
                        "name": record.get("name"),
                        "enabled": bool(record.get("enabled")),
                        "validation_status": metadata.get(
                            "validation_status"),
                        "approval_status": metadata.get("approval_status"),
                        "approval_id": metadata.get("approval_id") or "",
                        "risk_findings": metadata.get("risk_findings") or [],
                    })
        except HTTPException:
            _rollback_staged(context, bot_id, created_routine_ids,
                             created_skill_ids, request,
                             space_id=bot_space or "")
            raise
        except Exception as exc:
            _rollback_staged(context, bot_id, created_routine_ids,
                             created_skill_ids, request,
                             space_id=bot_space or "")
            code = ("draft_memory_apply_failed" if apply_stage == "memory"
                    else "draft_staging_apply_failed")
            raise HTTPException(
                status_code=500,
                detail={"code": code,
                        "message": f"草稿{apply_stage}应用失败，已回滚"
                        "创建，可重试确认。"}) from exc
        created.update(result)
        if staged_routines:
            created["staged_routines"] = applied_routines
        if staged_skills:
            created["staged_skills"] = applied_skills
        return {"employee_id": bot_id}

    try:
        confirm_creation_draft(entry["draft"], _employee_create)
    except OpenMausBotCreationDraftDisabled as exc:
        raise _creation_draft_disabled() from exc
    except DraftStateError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "creation_draft_state", "message": str(exc)},
        ) from exc
    return {**created, "draft": _creation_draft_view(entry)}


@router.delete("/bots/creation-drafts/{draft_id}")
def discard_bot_creation_draft(
    draft_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """丢弃未确认草稿（零残留：从未建过 Bot）；已确认不可丢弃。"""
    from ..integrations.openmausbot.creation_draft import (
        DraftStateError,
        OpenMausBotCreationDraftDisabled,
        discard_creation_draft,
    )

    entry = _owned_creation_draft(context, draft_id)
    try:
        discard_creation_draft(entry["draft"])
    except OpenMausBotCreationDraftDisabled as exc:
        raise _creation_draft_disabled() from exc
    except DraftStateError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "creation_draft_state", "message": str(exc)},
        ) from exc
    with _creation_drafts_lock:
        _creation_drafts.pop(draft_id, None)
    return {"discarded": draft_id, "ok": True}


@router.patch("/bots/creation-drafts/{draft_id}")
def patch_bot_creation_draft(
    draft_id: str,
    body: BotCreationDraftPatchRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """改未确认草稿的 profile/consent；仍不创建 Bot、不分配 id。

    owner 隔离（他人 404）；确认中/已确认/已丢弃 409；非法字段、
    密钥类键、autoApprove、审批/Space 绕过键一律 422
    且草稿不变（校验先于任何 mutation）。skills/routines 暂存
    整体替换分仓，空列表清空，确认时才真应用。
    """
    from ..integrations.openmausbot.creation_draft import (
        DraftStateError,
        OpenMausBotCreationDraftDisabled,
        patch_creation_draft,
    )

    entry = _owned_creation_draft(context, draft_id)
    patch: Dict[str, Any] = {}
    sentence = (body.duty or "").strip()
    plain = (body.sentence or "").strip()
    if sentence and plain and sentence != plain:
        raise HTTPException(
            status_code=422,
            detail={"code": "draft_sentence_conflict",
                    "message": "sentence 与 duty 不一致，请只填一处。"})
    if sentence or plain:
        patch["duty"] = sentence or plain
    if body.name is not None:
        patch["name"] = body.name
    if body.avatar_id is not None:
        avatar_raw = body.avatar_id.strip()
        if avatar_raw.startswith("jarvis-family-"):
            avatar_raw = avatar_raw[len("jarvis-family-"):]
        patch["avatar_id"] = avatar_raw or None
    if body.advanced:
        patch.update(body.advanced)
    for key in ("acknowledgeLocalAuto", "acknowledgePeerScope",
                "autoApprove", "memory"):
        value = getattr(body, key)
        if value is not None:
            patch[key] = value
    patch.update(_staged_patch(body.skills, body.routines))
    try:
        patch_creation_draft(entry["draft"], patch)
    except OpenMausBotCreationDraftDisabled as exc:
        raise _creation_draft_disabled() from exc
    except DraftStateError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "creation_draft_state", "message": str(exc)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_creation_draft", "message": str(exc)},
        ) from exc
    return {"draft": _creation_draft_view(entry)}


@router.get("/bots/{bot_id}")
def get_bot(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    bot = get_workbench_store().get_bot(_principals(context), bot_id)
    if bot is None or not _bot_space_ok(context, bot) or (
            space_id and bot.get("space_id") != space_id):
        raise _not_found()
    bot["prebuilt"] = _is_prebuilt_bot(bot)
    bot["paused"] = _bot_paused(bot_id)
    return {"bot": bot}


@router.patch("/bots/{bot_id}")
def update_bot(
    bot_id: str,
    body: BotPatchRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    existing = _visible_bot_or_404(context, bot_id, space_id)
    patch = body.model_dump(exclude_unset=True)
    expected = patch.pop("expected_updated_at", None)
    if expected is not None and str(existing.get("updated_at") or "") != str(expected):
        # 直回 JSONResponse：HTTPException 的 detail 会被全局脱敏压成
        # 字符串，current_updated_at（客户端刷新重试所需）会丢。
        return JSONResponse(
            status_code=409,
            content={"detail": {
                "code": "version_conflict",
                "message": "这名员工刚被另一台设备修改过，请刷新后再改。",
                "current_updated_at": existing.get("updated_at"),
            }},
        )
    if "name" in patch and patch["name"] is not None:
        try:
            patch["name"] = normalize_required_text(
                patch["name"], "Bot 名字", max_chars=64
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    for key, label, limit in (
        ("job", "职责", 200),
        ("personality", "性格", 500),
        ("idea", "想法", 500),
        ("direction", "方向", 500),
        ("mood", "心情", 100),
        ("gender", "性别", 20),
        ("color", "配色", 32),
        ("accessory", "配件", 64),
        ("shape", "头像形状", 32),
        ("model_id", "模型", 128),
        ("system_prompt", "系统提示词", 8000),
        ("group_id", "分组", 64),
    ):
        if key in patch:
            patch[key] = _clean_optional_text(patch[key], label, limit)
    if patch.get("group_id") and not _group_space_ok(
            context, patch.get("group_id")):
        raise _not_found()
    # P0-6 工具权限：只接受非空字符串名单（工具名或工具 id），超长/空串
    # 拒绝 422；显式 null 保留（清回不限制），不在此分支。
    if "tools" in patch and patch["tools"] is not None:
        cleaned_tools = []
        for item in patch["tools"]:
            text = str(item or "").strip()
            if not text or len(text) > 128:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "invalid_tool_entry",
                        "message": "工具权限只接受非空工具名/工具 id（每项 ≤128 字符）。",
                    },
                )
            cleaned_tools.append(text)
        patch["tools"] = cleaned_tools
    if patch.get("shape") and patch["shape"] not in AVATAR_SHAPES:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_avatar_shape",
                "message": f"头像形状不在可选列表里：{patch['shape']}",
            },
        )
    _clean_registry_fields(
        patch,
        allow_chief_avatar=_is_chief_config(existing.get("advanced_config")),
    )
    _company_touched = "company_id" in patch or "space_id" in patch
    if _company_touched:
        _cid = str(patch.get("company_id") or "").strip()
        _sid = str(patch.get("space_id") or "").strip()
        if not _cid and not _sid:
            patch["company_id"] = ""
            patch["space_id"] = ""
        else:
            _resolved = _resolve_company_space(context, _cid, _sid)
            patch["company_id"] = _resolved["company_id"]
            patch["space_id"] = _resolved["space_id"]
    _eff_space = patch.get("space_id", existing.get("space_id") or "")
    _eff_parent = patch.get("parent_agent_id", existing.get("parent_agent_id"))
    _assert_parent_same_space(context, _eff_parent, _eff_space)
    if patch.get("advanced_config") is not None:
        _assert_advanced_config_refs(context, patch["advanced_config"],
                                     _eff_space, self_id=bot_id)
    elif _company_touched and isinstance(existing.get("advanced_config"), dict):
        _assert_advanced_config_refs(context, existing["advanced_config"],
                                     _eff_space, self_id=bot_id)
    try:
        bot = get_workbench_store().update_bot(
            _principals(context), bot_id, patch
        )
    except RegistryFieldError as exc:
        raise _registry_422(exc) from exc
    if bot is None:
        raise _not_found()
    if _company_touched or bot.get("company_id"):
        _sync_bot_binding(bot)
    demoted_leads = _demote_other_leads(context, bot)
    return {"bot": bot, "demoted_leads": demoted_leads}


@router.delete("/bots/{bot_id}")
def delete_bot(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _visible_bot_or_404(context, bot_id, space_id)
    if bot_id == JARVIS_ID:
        raise HTTPException(status_code=400, detail="贾维斯本人不能删除。")
    if not get_workbench_store().delete_bot(_principals(context), bot_id):
        raise _not_found()
    _avatar_lifecycle(bot_id, "deleted")
    return {"ok": True}


@router.post("/bots/{bot_id}/archive")
def archive_bot(
    bot_id: str,
    body: BotArchiveRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """软归档员工（W3）：列表/组织图隐藏，聊天/记忆/绑定保留，可恢复。

    数据处理确认：必须 confirm=true 且 data_handling="retain"；
    未确认或要求删数据一律 422（删数据是 DELETE 的独立确认面）。
    """
    if bot_id == JARVIS_ID:
        raise HTTPException(status_code=400, detail="贾维斯本人不能归档。")
    if not body.confirm:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "archive_confirmation_required",
                "message": "归档前须确认：归档后员工从列表与组织架构隐藏，"
                "聊天记录、记忆与模型绑定全部保留，可随时恢复。",
            },
        )
    if body.data_handling != "retain":
        raise HTTPException(
            status_code=422,
            detail={
                "code": "archive_data_handling_unsupported",
                "message": "归档只保留数据（data_handling=retain）；"
                "删除数据请走删除员工的独立确认流程，归档接口不删数据。",
            },
        )
    existing = _visible_bot_or_404(context, bot_id, space_id)
    if _is_prebuilt_bot(existing):
        raise HTTPException(status_code=400, detail="贾维斯本人不能归档。")
    bot = get_workbench_store().set_bot_archived(
        _principals(context), bot_id, True
    )
    if bot is None:
        raise _not_found()
    bot["prebuilt"] = False
    bot["paused"] = _bot_paused(bot_id)
    _avatar_lifecycle(bot_id, "archived")
    return {"bot": bot, "data_handling": "retain"}


@router.post("/bots/{bot_id}/restore")
def restore_bot(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """恢复已归档员工（W3）：原样回列表/组织图，数据从未删除。"""
    _visible_bot_or_404(context, bot_id, space_id)
    bot = get_workbench_store().set_bot_archived(
        _principals(context), bot_id, False
    )
    if bot is None:
        raise _not_found()
    bot["prebuilt"] = _is_prebuilt_bot(bot)
    bot["paused"] = _bot_paused(bot_id)
    _avatar_lifecycle(bot_id, "restored")
    return {"bot": bot}


@router.post("/bots/reorder")
def reorder_bots(
    body: ReorderRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    store = get_workbench_store()
    ids = [bid for bid in body.ids
           if (bot := store.get_bot(_principals(context), bid)) is not None
           and _bot_space_ok(context, bot)]
    store.reorder_bots(_principals(context), ids)
    return {"ok": True}


# -- Bot 头像传图 ------------------------------------------------------
# 传自己的图片做头像：配色+饰件（小铁抠图微调）留着，传图是多一个选择，
# 不是取代——没传图时头像照旧是配色+饰件的样子，传了图就显示那张图，
# 删了图就回到配色+饰件。文件只认魔数（PNG/JPG/GIF/WebP）+ 2MB 上限，
# 不合规返回 422 人话原因，不悄悄吞掉；头像文件跟 workbench.db 同一个
# 数据目录（avatars/），备份走数据目录整份备份，头像跟着备份走。


@router.post("/bots/{bot_id}/avatar")
async def upload_bot_avatar(
    bot_id: str,
    file: UploadFile = File(...),
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    # 可见性 DB 读、原子写/fsync、旧图清理与落库都是同步阻塞：
    # 走 files 共享有界池（v38），慢盘/慢库不堵网关事件循环；
    # 池满 503 retryable 且未触盘。取消时工作线程跑完恰一次，
    # 不会半写头像或重复落库。
    from .files import _run_file_blocking

    store = get_workbench_store()
    await _run_file_blocking(
        lambda: _visible_bot_or_404(context, bot_id, space_id))
    # 只读上限+1 字节：超了就知道超了，又不把几个 G 的文件读进内存。
    content = await file.read(MAX_AVATAR_BYTES + 1)
    try:
        extension = validate_avatar_bytes(content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    def _write_sync():
        directory = store.avatar_dir()
        directory.mkdir(parents=True, exist_ok=True)
        stem = _safe_avatar_stem(bot_id)
        # 先写临时文件再改名：写一半崩了也不会留一张坏图顶掉旧头像。
        final_path = directory / f"{stem}.{extension}"
        from src.common.atomic_write import atomic_write_bytes

        atomic_write_bytes(final_path, content)
        # 换了格式时旧格式的文件删掉，一个 Bot 只留一张头像。
        for old in store.avatar_dir().glob(f"{stem}.*"):
            if old.name != final_path.name:
                try:
                    old.unlink()
                except OSError:
                    pass
        return store.set_bot_avatar(_principals(context), bot_id)

    updated = await _run_file_blocking(_write_sync)
    if updated is None:
        raise _not_found()
    return {"bot": updated}


@router.get("/bots/{bot_id}/avatar")
def get_bot_avatar(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> FileResponse:
    store = get_workbench_store()
    bot = _visible_bot_or_404(context, bot_id, space_id)
    if bot is None or not bot.get("avatar_url"):
        raise _not_found()
    path = store.find_bot_avatar_file(bot_id)
    if path is None:
        raise _not_found()
    return FileResponse(path, media_type=avatar_media_type(path.suffix.lstrip(".")))


@router.delete("/bots/{bot_id}/avatar")
def delete_bot_avatar(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _visible_bot_or_404(context, bot_id, space_id)
    store = get_workbench_store()
    bot = store.clear_bot_avatar(_principals(context), bot_id)
    if bot is None:
        raise _not_found()
    return {"bot": bot}


# -- Bot 记忆 ----------------------------------------------------------
# 缺口 6 的最小落点：Bot 没有独立记忆分区，复用账号记忆表（source='bot'、
# 标签 bot:<bot_id>），归属仍是 Bot 所属账号。可见性先走 Bot 本身（看不见
# 的 Bot 一律 404，不区分"没有"和"无权"），再按 Bot 的 owner 读写记忆。
# 运行时把 Bot 记忆注入对话上下文是下一步（chat.py 的 workbench 钩子），
# 不在本批。


@router.get("/bots/{bot_id}/memory")
def list_bot_memory(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> dict[str, Any]:
    bot = _visible_bot_or_404(context, bot_id, space_id)
    entries = list_bot_entries(str(bot["owner"]), bot_id, space_id=space_id)
    return {"entries": entries, "count": len(entries)}


@router.post("/bots/{bot_id}/memory", status_code=201)
def write_bot_memory(
    bot_id: str,
    body: BotMemoryWriteRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    bot = _visible_bot_or_404(context, bot_id, space_id)
    try:
        text = normalize_required_text(body.text, "记忆内容", max_chars=8000)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    def _do():
        entry = record_entry_for_owner(
            str(bot["owner"]), text, source=BOT_SOURCE, tags=[bot_tag(bot_id)],
            space_id=str(bot.get("space_id") or ""),
        )
        return {"entry": entry}
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/v1/workbench/bots/{bot_id}/memory",
        {"body": body.model_dump(), "space_id": space_id}, 201, _do)


@router.delete("/bots/{bot_id}/memory/{entry_id}")
def delete_bot_memory(
    bot_id: str,
    entry_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> dict[str, Any]:
    bot = _visible_bot_or_404(context, bot_id, space_id)
    if not delete_bot_entry(str(bot["owner"]), bot_id, entry_id):
        raise _not_found()
    try:
        from ..kernels.identity import get_identity_manager

        get_identity_manager().record_event(
            action="memory.bot.delete",
            actor=context.principal,
            target=str(bot["owner"]),
            outcome="allowed",
            details={"entry_id": entry_id, "bot_id": bot_id},
        )
    except Exception:  # noqa: BLE001 - 审计写不进去不拖垮删除本身
        logger.warning("bot memory delete audit failed: %s", entry_id, exc_info=True)
    return {"ok": True}


@router.get("/bots/{bot_id}/memory/shared")
def list_shared_memory(
    bot_id: str,
    q: str = Query(default="", max_length=2000),
    limit: int = Query(default=20, ge=1, le=100),
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> dict[str, Any]:
    """H2：该员工按 Memory scope 能检索到的共享记忆（部门/Space/
    公司），越权条目不返回；每条带来源员工与 scope 标注。"""
    bot = _visible_bot_or_404(context, bot_id, space_id)
    from .config_consumption import retrieve_shared_memories

    entries = retrieve_shared_memories(
        str(bot["owner"]), bot, query=q, limit=limit)
    return {"entries": entries, "count": len(entries)}


@router.get("/bots/{bot_id}/budget-status")
def bot_budget_status(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> dict[str, Any]:
    """H2：预算软提醒状态（前端钩子）；评估即主动推送超阈值事件
    （同月去重），只提醒不中断，blocks_work 恒 False。"""
    bot = _visible_bot_or_404(context, bot_id, space_id)
    from .config_consumption import check_budget_alert

    return check_budget_alert(str(bot["owner"]), bot)


@router.get("/bots/{bot_id}/activity")
def bot_activity(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """OpenMaus activity rows for one employee (real events only).

    Space layer: the bot must be visible in the given Space context
    (404 otherwise); rows come from the transplanted activity core.
    """
    bot = _visible_bot_or_404(context, bot_id, space_id)
    from ..avatar_state_adapters import get_avatar_engine
    from ..integrations.openmausbot.activity import employee_activity

    snap = get_avatar_engine().snapshot(str(bot["id"]))
    return employee_activity(str(bot["id"]), snap)


def _curated_space_or_422(bot: Dict[str, Any]) -> str:
    from ..common.curated_value import curated_space_id

    space = curated_space_id(bot)
    if not space:
        raise HTTPException(status_code=422, detail={
            "code": "curated_memory_space_required",
            "message": "该员工未归属 Space，精选记忆 fail-closed 不写入"})
    return space


def _curated_view(bot_id: str, space: str, entries) -> Dict[str, Any]:
    from ..common.curated_value import curated_view
    from ..integrations.hermes.bounded_memory import DEFAULT_CHAR_LIMITS

    return curated_view(bot_id, space, entries,
                        DEFAULT_CHAR_LIMITS["agent"])


@router.get("/bots/{bot_id}/curated-memory")
def get_curated_memory(
    bot_id: str,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Hermes curated memory (agent scope) for one employee."""
    bot = _visible_bot_or_404(context, bot_id, space_id)
    space = _curated_space_or_422(bot)
    from ..integrations.hermes.bounded_memory import (
        HermesMemoryScope, curated_entries)
    from ..kernels.memory import get_memory_kernel

    try:
        entries = curated_entries(get_memory_kernel(), space_id=space,
                                  scope=HermesMemoryScope.AGENT,
                                  employee_id=bot_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _curated_view(bot_id, space, entries)


@router.post("/bots/{bot_id}/curated-memory", status_code=201)
def add_curated_memory(
    bot_id: str,
    body: CuratedMemoryWriteRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """Authorised curated write: scan/bound/duplicate all reject."""
    bot = _visible_bot_or_404(context, bot_id, space_id)
    space = _curated_space_or_422(bot)
    from ..integrations.hermes.bounded_memory import (
        HermesMemoryDisabled, HermesMemoryScope, curated_add)
    from ..kernels.memory import get_memory_kernel

    try:
        entries = curated_add(get_memory_kernel(), space_id=space,
                              scope=HermesMemoryScope.AGENT, employee_id=bot_id,
                              content=body.content)
    except HermesMemoryDisabled as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _curated_view(bot_id, space, entries)


@router.patch("/bots/{bot_id}/curated-memory")
def patch_curated_memory(
    bot_id: str,
    body: CuratedMemoryPatchRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    bot = _visible_bot_or_404(context, bot_id, space_id)
    space = _curated_space_or_422(bot)
    from ..integrations.hermes.bounded_memory import (
        HermesMemoryDisabled, HermesMemoryScope, curated_patch)
    from ..kernels.memory import get_memory_kernel

    try:
        entries = curated_patch(get_memory_kernel(), space_id=space,
                                scope=HermesMemoryScope.AGENT,
                                employee_id=bot_id,
                                old_text=body.old_text,
                                content=body.content)
    except HermesMemoryDisabled as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _curated_view(bot_id, space, entries)


@router.delete("/bots/{bot_id}/curated-memory")
def remove_curated_memory(
    bot_id: str,
    body: CuratedMemoryRemoveRequest,
    space_id: Optional[str] = Query(default=None, max_length=128),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    bot = _visible_bot_or_404(context, bot_id, space_id)
    space = _curated_space_or_422(bot)
    from ..integrations.hermes.bounded_memory import (
        HermesMemoryDisabled, HermesMemoryScope, curated_remove)
    from ..kernels.memory import get_memory_kernel

    try:
        entries = curated_remove(get_memory_kernel(), space_id=space,
                                 scope=HermesMemoryScope.AGENT,
                                 employee_id=bot_id,
                                 old_text=body.old_text)
    except HermesMemoryDisabled as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _curated_view(bot_id, space, entries)


# -- 分组 --------------------------------------------------------------


@router.get("/groups")
def list_groups(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    groups = [g for g in get_workbench_store().list_groups(
        _principals(context)) if _group_space_ok(context, g.get("id"))]
    return {"groups": groups, "count": len(groups)}


@router.post("/groups", status_code=201)
def create_group(
    body: GroupCreateRequest,
    # R6 Fix-A (R6-2, C-0901): workbench group creation -- viewer gets 403.
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    try:
        name = normalize_required_text(body.name, "分组名字", max_chars=64)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return idempotent_response(
        context.principal, idempotency_key, "POST", "/v1/workbench/groups",
        body.model_dump(), 201,
        lambda: {"group": get_workbench_store().create_group(
            context.principal, name)})


@router.patch("/groups/{group_id}")
def update_group(
    group_id: str,
    body: GroupPatchRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    patch = body.model_dump(exclude_unset=True)
    if "name" in patch and patch["name"] is not None:
        try:
            patch["name"] = normalize_required_text(
                patch["name"], "分组名字", max_chars=64
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not _group_space_ok(context, group_id):
        raise _not_found()
    group = get_workbench_store().update_group(
        _principals(context), group_id, patch
    )
    if group is None:
        raise _not_found()
    return {"group": group}


@router.delete("/groups/{group_id}")
def delete_group(
    group_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    if not _group_space_ok(context, group_id) or not (
            get_workbench_store().delete_group(
                _principals(context), group_id)):
        raise _not_found()
    return {"ok": True}


@router.post("/groups/reorder")
def reorder_groups(
    body: ReorderRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    get_workbench_store().reorder_groups(
        _principals(context),
        [gid for gid in body.ids if _group_space_ok(context, gid)])
    return {"ok": True}


# -- 群聊 --------------------------------------------------------------


@router.get("/group-chats")
def list_group_chats(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    chats = [chat for chat in get_workbench_store().list_group_chats(
        _principals(context)) if _group_chat_space_ok(context, chat)]
    return {"group_chats": chats, "count": len(chats)}


@router.post("/group-chats", status_code=201)
def create_group_chat(
    body: GroupChatCreateRequest,
    context: AccountContext = Depends(require_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    try:
        name = normalize_required_text(body.name, "群聊名字", max_chars=64)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    member_ids = [
        bot_id for bot_id in dict.fromkeys(body.member_bot_ids)
        if bot_id and bot_id != JARVIS_ID
    ]
    if len(member_ids) < 1:
        raise HTTPException(
            status_code=422, detail="群聊至少要有一个 Bot 参加。"
        )
    _assert_group_members(context, member_ids)
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        "/v1/workbench/group-chats", body.model_dump(), 201,
        lambda: {"group_chat": get_workbench_store().create_group_chat(
            context.principal, name, member_ids)})


@router.get("/group-chats/{chat_id}")
def get_group_chat(
    chat_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return {"group_chat": _visible_group_chat_or_404(context, chat_id)}


@router.patch("/group-chats/{chat_id}")
def update_group_chat(
    chat_id: str,
    body: GroupChatPatchRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    patch = body.model_dump(exclude_unset=True)
    if "name" in patch and patch["name"] is not None:
        try:
            patch["name"] = normalize_required_text(
                patch["name"], "群聊名字", max_chars=64
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    _visible_group_chat_or_404(context, chat_id)
    chat = get_workbench_store().update_group_chat(
        _principals(context), chat_id, patch
    )
    if chat is None:
        raise _not_found()
    return {"group_chat": chat}


@router.post("/group-chats/{chat_id}/members", status_code=201)
def add_group_chat_member(
    chat_id: str,
    body: MemberAddRequest,
    context: AccountContext = Depends(require_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    existing = _visible_group_chat_or_404(context, chat_id)
    _assert_group_members(context, [body.bot_id],
                          existing.get("member_bot_ids") or [])

    def _do():
        chat = get_workbench_store().add_group_chat_member(
            _principals(context), chat_id, body.bot_id
        )
        if chat is None:
            raise _not_found()
        return {"group_chat": chat}
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/v1/workbench/group-chats/{chat_id}/members",
        body.model_dump(), 201, _do)


@router.delete("/group-chats/{chat_id}/members/{bot_id}")
def remove_group_chat_member(
    chat_id: str,
    bot_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _visible_group_chat_or_404(context, chat_id)
    chat = get_workbench_store().remove_group_chat_member(
        _principals(context), chat_id, bot_id
    )
    if chat is None:
        raise _not_found()
    return {"group_chat": chat}


def _update_group_chat_flag(
    chat_id: str, context: AccountContext, patch: Dict[str, Any]
) -> Dict[str, Any]:
    """群聊标志位更新唯一判定（backend-five24）。

    archive/restore/leave/rejoin 四处此前逐字复制可见性检查 +
    update + 404；patch 由路由绑定。
    """
    _visible_group_chat_or_404(context, chat_id)
    chat = get_workbench_store().update_group_chat(
        _principals(context), chat_id, patch
    )
    if chat is None:
        raise _not_found()
    return {"group_chat": chat}


@router.post("/group-chats/{chat_id}/archive")
def archive_group_chat(
    chat_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return _update_group_chat_flag(chat_id, context, {"archived": True})


@router.post("/group-chats/{chat_id}/restore")
def restore_group_chat(
    chat_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return _update_group_chat_flag(chat_id, context, {"archived": False})


@router.post("/group-chats/{chat_id}/leave")
def leave_group_chat(
    chat_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return _update_group_chat_flag(chat_id, context, {"left": True})


@router.post("/group-chats/{chat_id}/rejoin")
def rejoin_group_chat(
    chat_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return _update_group_chat_flag(chat_id, context, {"left": False})


@router.delete("/group-chats/{chat_id}")
def dissolve_group_chat(
    chat_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _visible_group_chat_or_404(context, chat_id)
    if not get_workbench_store().delete_group_chat(
        _principals(context), chat_id
    ):
        raise _not_found()
    return {"ok": True}


# -- 贾维斯本人教过的例程 --------------------------------------------
# 贾维斯不是 Bot 行（不进 bots 表），教过的例程单开接口按账号存，
# 跟 Bot 的 routines 一样：教一次变按钮，下次点一下就行。
#
# 光变按钮还不够：教的是一句带时间的真任务（比如“每天早上 8 点提醒我
# 看邮箱”），只存字符串就永远不会跑——点按钮只是把原话再发进聊天，
# 没配模型时连这一步都走不通。所以保存时顺手把新教的、能解析出时间的
# 句子排成真提醒（复用提醒服务，跟模型调提醒工具同一条路：同一张表、
# 同一个排程器，到点一样会响）；解析不出的只留按钮，不猜、不反问、
# 不让教这一步失败。删掉一句教过的例程时，顺手取消由它排上的提醒
# （按原文 source_text 认领，只动这一句带来的那条）。


def _schedule_taught_reminders(
    principal: str, texts: Sequence[str]
) -> List[Dict[str, Any]]:
    """把新教的句子里能解析出时间的排成真提醒；排不上的只留按钮。"""
    if not texts:
        return []
    try:
        from ..tasks.reminder_time import NeedsClarification
        from ..tasks.reminders import get_reminder_service

        service = get_reminder_service()
    except Exception:  # noqa: BLE001 - 提醒服务起不来也不许拖垮教这一步
        logger.warning("teach: reminder service unavailable", exc_info=True)
        return []
    try:
        active = service.store.list(principal, status="active")
    except Exception:  # noqa: BLE001 - 去重查不到就按没排过处理
        active = []
    have = {str(r.get("source_text") or "") for r in active}
    scheduled: List[Dict[str, Any]] = []
    for text in texts:
        if text in have:
            continue  # 同一句话已经排过一次了，不重复建
        try:
            created = service.create(principal, text)
        except NeedsClarification:
            # 时间说不全（比如“每周五汇总本周花销”没几点）：只留按钮，
            # 等用户点按钮再跟贾维斯说清楚，不在这里反问。
            continue
        except ValueError:
            # 不是一句定时提醒：只留按钮。
            continue
        except Exception:  # noqa: BLE001 - 排程失败不许拖垮教这一步
            logger.warning("teach: schedule reminder failed: %r", text, exc_info=True)
            continue
        have.add(text)
        scheduled.append(
            {
                "reminder_id": created["id"],
                "text": text,
                "title": created["title"],
                "human_time": created["human_time"],
                "time_text": created.get("time_text") or "",
                "repeat": created["repeat"],
                "run_at_local": created["run_at_local"],
            }
        )
    return scheduled


def _cancel_removed_taught_reminders(
    principal: str, texts: Sequence[str]
) -> List[Dict[str, Any]]:
    """删掉的教过的例程：取消由它排上的提醒（按原文认领）。"""
    if not texts:
        return []
    try:
        from ..tasks.reminders import get_reminder_service

        service = get_reminder_service()
        active = service.store.list(principal, status="active")
    except Exception:  # noqa: BLE001 - 取消失败不许拖垮保存这一步
        logger.warning("teach: cancel removed reminders failed", exc_info=True)
        return []
    cancelled: List[Dict[str, Any]] = []
    for text in texts:
        for record in active:
            if str(record.get("source_text") or "") != text:
                continue
            try:
                result = service.cancel(principal, str(record["id"]))
            except Exception:  # noqa: BLE001 - 单条取消失败继续下一条
                logger.warning(
                    "teach: cancel reminder failed: %r", record.get("id"), exc_info=True
                )
                continue
            if result.get("status") == "cancelled":
                cancelled.append(
                    {"reminder_id": str(record["id"]), "text": text, "title": str(record.get("title") or "")}
                )
    return cancelled


@router.get("/jarvis-routines")
def list_jarvis_routines(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    routines = get_workbench_store().get_jarvis_routines(context.principal)
    return {"routines": routines, "count": len(routines)}


@router.put("/jarvis-routines")
def save_jarvis_routines(
    body: JarvisRoutinesRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    store = get_workbench_store()
    old = store.get_jarvis_routines(context.principal)
    routines = store.set_jarvis_routines(context.principal, body.routines)
    added = [r for r in routines if r not in old]
    removed = [r for r in old if r not in routines]
    scheduled = _schedule_taught_reminders(context.principal, added)
    cancelled = _cancel_removed_taught_reminders(context.principal, removed)
    return {
        "routines": routines,
        "count": len(routines),
        "scheduled": scheduled,
        "cancelled_reminders": cancelled,
    }


# -- 迁移 --------------------------------------------------------------


@router.post("/migrate")
def migrate_snapshot(
    body: WorkbenchMigrateRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    counts = get_workbench_store().migrate_snapshot(
        context.principal,
        {
            "bots": body.bots,
            "groups": body.groups,
            "group_chats": body.group_chats,
        },
    )
    # fullaudit-F3：迁移后同步 bot_bindings（此前只写 bots 行，
    # 绑定表与行内 company/space 可不一致）。只动自己可见的 Bot。
    for raw in body.bots:
        bot = get_workbench_store().get_bot(
            _principals(context), str(raw.get("id") or ""))
        if bot is not None and str(bot.get("owner")) == context.principal:
            try:
                _sync_bot_binding(bot)
            except Exception:
                logger.warning("migrate binding sync failed: %s",
                               bot.get("id"), exc_info=True)
    return {"migrated": counts}
