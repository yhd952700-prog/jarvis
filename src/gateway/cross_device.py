"""跨设备同数据 + 设备配对（网关侧最小闭环）。

为什么需要这一层
----------------
桌面与手机读的是同一个网关、同一套后端存储，本来就"同数据"；缺的是
**可验证**的一致性与**可管理**的设备身份：

1. 一致性验证：``GET /v1/cross-device/snapshot`` 一次给出员工 / 公司
   Space / 聊天会话 / 任务四类集合的最小字段、计数与**内容版本哈希**
   （canonical JSON 的 sha256）。双端拿到同一 ``snapshot_version``
   即证明读到同一份后端数据；``ETag``/``If-None-Match`` 让手机轮询
   只在变化时拉全量。``/version`` 是只回版本与计数的便宜探针。
2. 冲突信号：员工行带 ``updated_at``；PATCH 可带
   ``expected_updated_at`` 做乐观并发（见 workbench.update_bot），
   双端同时编辑时后写者收到 409 而不是静默覆盖。
3. 设备配对：桌面（已登录 + 本机回环）生成**一次性配对码**
   （5 分钟 TTL、单次使用、尝试上限、只存哈希）；手机经既有 LAN
   relay（回环 + relay 共享密钥）用码换设备身份（device_id +
   device_secret，secret 只存哈希、只回一次）；桌面可列设备、撤销
   设备；被撤销设备 verify 立即失败。

安全边界（不放宽）
------------------
* 网关仍只绑 localhost，本模块不新增任何公网入口；
* 生成配对码 / 列设备：已登录主体 **且** 本机回环
  （``local_session_allowed`` 同口径）或 relay 身份；
* 撤销设备：仅 Owner（Hughes，账号树根/单人独立根）的人侧令牌
  **且** 本机回环或 relay 身份 **且** 显式二次确认
  ``confirm=true``；普通成员（哪怕 operator）与 Bot 令牌
  （``kind != human``）一律拒绝，非 Owner 动他人设备回 404 防枚举；
  撤销与拒绝都写审计（``cross_device.device.revoked`` /
  ``cross_device.device.revoke_denied``，details 无令牌/secret）；
* 认领配对码 / verify：本机回环或 relay 身份（手机只能经 relay 到达
  网关，relay 侧另有自己的配对与 Cookie；这里是网关侧注册表）；
* 配对码与 device_secret 明文永不落盘（sha256 哈希），列表永不回哈希；
* 设备生命周期全审计：配对码生成 / claim 成功与拒绝 / relay 登记 /
  撤销与拒绝都写 identity 哈希链（details 无码/secret/令牌）；
* 快照诚实：集合存储异常标 ``available=false`` + 顶层 ``degraded``
  （版本哈希含可用性，异常空集 ≠ 真空集）；tasks 截断时 ``total``
  入版本哈希，截断窗外的变化也能被双端感知。

relay 互通（本轮）
------------------
注册表存储在 ``device_registry``（``gateway_devices.json``，与 relay
设备表 ``devices.json`` 分家——上一轮共用同一文件会被 relay 保存整表
抹掉）。relay 配对后向网关登记（``POST /relay-devices``），换令牌
（``/v1/auth/device``）自动登记并记录令牌 JTI；桌面撤销设备时吊销
全部已发令牌，内嵌 relay 当场 pop 设备掐连接，独立 relay 同步
``GET /relay-revocations`` 名单 pop 设备使 Cookie 失效，且已撤销
设备在 ``/v1/auth/device`` 被拒绝再换令牌。relay 管理面撤销设备时
经 ``POST /relay-devices/{id}/revoke`` 同步网关注册表。

配对码 claim 绑定 relay 设备（本轮）：手机 claim 经 relay 转发到达时，
relay 带可信头 ``X-Jarvis-Device=<relay_id>``（仅 relay 身份成立时
采信，请求体里的 relay id 永不采信，防手机伪造绑别人设备），claim
把配对码身份合并进 relay 设备那一条记录（或新建即带 relay id，
后续登记/换令牌复用同一条）。统一后桌面撤销与 relay 管理面撤销
作用于同一条记录：都踢 relay Cookie、都吊销已发令牌、verify 都
失败。已撤销 tombstone 不复活；主体不一致不跨主体合并、不烧码、
不回对方设备信息。无 relay 身份的本机 claim 保持原样（不绑）。

设备-员工绑定与断连生产者（device-disconnect）：设备记录加法
字段 employee_bindings（不可变 Agent ID + Space 快照）与
connection_state；PUT/DELETE /devices/{id}/employee-bindings/
{agent_id} 绑/解绑（跨 Space 拒绝、已撤销不可新绑、审计）；
撤销/心跳超时（机会式评估挂列设备与 relay 名单同步，无定时
器）只对绑定员工发 connection.lost，claim/verify/relay 登记/
auth 换令牌真实成功且当前 offline 才 connection.restored，
无绑定丢弃计数（见 device_connection）。
"""
from __future__ import annotations

import hashlib
import json
import logging
import secrets
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, field_validator

from src.common.device_value import (
    audit_details,
    audit_text,
    collection_total,
    judged_bindings,
    secret_hash_or_none,
    true_flag,
)
from src.common.pairing_value import (
    code_alive,
    device_id_or_none,
    device_name_or_default,
    epoch_or_none,
    presented_pairing_code_or_none,
    principal_or_none,
)
from src.common.token_value import attempts_or_max

from . import device_connection, device_registry
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .device_sessions import DEVICE_HEADER, device_principal, relay_authorized

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/cross-device", tags=["cross-device"])

PAIR_CODE_TTL_SECONDS = 300
PAIR_CODE_MAX_ATTEMPTS = 5


def _local_or_relay(request: Request) -> bool:
    if relay_authorized(request):
        return True
    from .auth import local_session_allowed

    return local_session_allowed(request)


def _require_local_or_relay(request: Request) -> None:
    if not _local_or_relay(request):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "cross_device_local_only",
                "message": "设备管理只在本机或经手机中继可用，网关不对外开放。",
            },
        )


def _require_relay(request: Request) -> None:
    """relay 互通端点只认中继身份（回环 + relay.secret），手机直达不了。"""
    if not relay_authorized(request):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "relay_only",
                "message": "这个接口只供本机手机中继同步设备状态。",
            },
        )


def _is_owner(ctx: Any) -> bool:
    """Owner = 账号树根（含单人模式独立根），即 Hughes 本人侧。

    ``AccountContext.is_root`` 是唯一判据；缺该属性的上下文一律非
    Owner（fail-closed），绝不因上下文形状异常放行撤销。
    """
    return true_flag(getattr(ctx, "is_root", False))


def _audit_device_event(
    action: str,
    actor: str,
    target: str,
    outcome: str,
    details: Dict[str, Any],
) -> bool:
    """设备生命周期事件写 identity 哈希链审计；失败只记日志不改判定。

    覆盖配对码生成 / claim 成功与拒绝 / relay 登记 / 撤销与拒绝，
    使「谁在何时配了哪台设备」可追溯。details 只放计数、来源与
    错误码，绝不放令牌、device_secret、配对码明文。
    返回是否真正写入，响应里如实回报 ``audit_recorded``。
    """
    try:
        from ..kernels.identity import get_identity_manager

        return true_flag(get_identity_manager().record_event(
            action=audit_text(action),
            actor=audit_text(actor),
            target=audit_text(target),
            outcome=audit_text(outcome, 64),
            details=audit_details(details),
        ))
    except Exception:  # noqa: BLE001 - 审计不可用不阻断已判定结果
        logger.warning("device audit failed")
        return False


# 旧名保留：撤销路径与既有引用不改名义。
_audit_device_revoke = _audit_device_event


def _drop_inline_relay_device(relay_device_id: str) -> bool:
    """内嵌 relay（lan_access 开关）运行时直接 pop 设备掐连接。

    独立 relay 进程靠 relay-revocations 同步（数秒内）；这里返回是否
    当场掐掉，如实回报，不假装 Cookie 已失效。
    """
    relay_device_id = device_id_or_none(relay_device_id) or ""
    if not relay_device_id:
        return False
    try:
        from . import lan_access

        runtime = lan_access._state._current()
        if runtime is None:
            return False
        relay_state = runtime.relay
        record = relay_state.devices.pop(relay_device_id)
        relay_state.close_device_connections(relay_device_id)
        return record is not None
    except Exception:  # noqa: BLE001 - 内嵌 relay 不可用时靠同步兜底
        return False


def _revoke_relay_stored_tokens(relay_device_id: str) -> int:
    """吊销 relay 设备表里存的令牌（注册表 JTI 之外的存量令牌）。"""
    relay_device_id = device_id_or_none(relay_device_id) or ""
    if not relay_device_id:
        return 0
    tokens: List[str] = []
    for entry in device_registry.relay_store_devices():
        if isinstance(entry, dict) and \
                entry.get("relay_device_id") == relay_device_id:
            raw = entry.get("tokens")
            tokens = [tok for tok in raw if isinstance(tok, str)] \
                if isinstance(raw, list) else []
            break
    if not tokens:
        return 0
    revoked = 0
    try:
        from ..security.jwt_handler import get_jwt_handler

        handler = get_jwt_handler()
        for token in tokens:
            if true_flag(handler.revoke_token(token)):
                revoked += 1
    except Exception:  # noqa: BLE001
        pass
    return revoked


# ---------------------------------------------------------------- pairing
class PairClaim(BaseModel):
    code: str = Field(min_length=4, max_length=32)
    device_name: str = Field(default="手机", max_length=64)

    @field_validator("code")
    @classmethod
    def _code_shape(cls, value: str) -> str:
        # Shadow digits / copied grouping fold to the issued
        # code via pairing_value (code-check 20261228).
        judged = presented_pairing_code_or_none(value)
        if judged is None:
            raise ValueError("配对码是数字")
        return judged

    @field_validator("device_name")
    @classmethod
    def _name_shape(cls, value: str) -> str:
        return device_name_or_default(value)


class DeviceVerify(BaseModel):
    device_id: str = Field(min_length=4, max_length=64)
    device_secret: str = Field(min_length=8, max_length=256)

    @field_validator("device_id")
    @classmethod
    def _id_shape(cls, value: str) -> str:
        judged = device_id_or_none(value)
        if judged is None:
            raise ValueError("device_id 形状不对")
        return judged

    @field_validator("device_secret")
    @classmethod
    def _secret_shape(cls, value: str) -> str:
        if any(ch.isspace() or ord(ch) < 32 for ch in value):
            raise ValueError("device_secret 形状不对")
        return value


class RelayDeviceRegister(BaseModel):
    relay_device_id: str = Field(min_length=4, max_length=64)
    device_name: str = Field(default="手机", max_length=64)

    @field_validator("relay_device_id")
    @classmethod
    def _id_shape(cls, value: str) -> str:
        judged = device_id_or_none(value)
        if judged is None:
            raise ValueError("relay_device_id 形状不对")
        return judged

    @field_validator("device_name")
    @classmethod
    def _name_shape(cls, value: str) -> str:
        return device_name_or_default(value)


@router.post("/pairing-codes", status_code=201)
def create_pairing_code(
    request: Request,
    ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """桌面生成一次性配对码（明文只回这一次，落盘只存哈希）。"""
    _require_local_or_relay(request)
    code = "".join(secrets.choice("0123456789") for _ in range(8))
    now = time.time()

    def _create(data):
        # 同主体旧码作废：任一时刻至多一枚有效码，减小猜测面。
        data["pairing_codes"] = [
            c for c in data["pairing_codes"]
            if isinstance(c, dict)
            and principal_or_none(c.get("principal")) != ctx.principal
            and code_alive(c, now=now)
        ]
        data["pairing_codes"].append({
            "code_hash": device_registry.hash_value(code),
            "principal": ctx.principal,
            "created_at": now,
            "expires_at": now + PAIR_CODE_TTL_SECONDS,
            "attempts": 0,
            "used_at": None,
        })

    device_registry.mutate(_create)
    audit_recorded = _audit_device_event(
        "cross_device.pairing_code.created",
        ctx.principal,
        ctx.principal,
        "allowed",
        {"via": "workbench", "expires_in": PAIR_CODE_TTL_SECONDS},
    )
    return {
        "code": code,
        "expires_in": PAIR_CODE_TTL_SECONDS,
        "principal": ctx.principal,
        "audit_recorded": audit_recorded,
    }


@router.post("/pair", status_code=201)
def claim_pairing_code(body: PairClaim, request: Request) -> Dict[str, Any]:
    """手机经 relay 用一次性码换设备身份；码用后即焚。

    经 relay 转发到达时（relay 身份 + X-Jarvis-Device 头）把配对码
    身份绑定到该 relay 设备，统一为一条记录；绑定失败（已撤销 /
    主体不一致）不烧码。无 relay 身份的本机 claim 不绑定，行为不变。
    """
    _require_local_or_relay(request)
    now = time.time()
    code_hash = device_registry.hash_value(body.code.strip())
    relay_device_id = ""
    if relay_authorized(request):
        # Header id judgement delegates to pairing_value:
        # a bare regex let reserved/Windows/punctuation ids
        # through to bind, which raised uncaught (500)
        # instead of the judged no-bind path
        # (pairing-check-d).
        relay_device_id = device_id_or_none(
            request.headers.get(DEVICE_HEADER)) or ""
    outcome: Dict[str, Any] = {}

    def _claim(data):
        matches = [
            c for c in data["pairing_codes"]
            if isinstance(c, dict)
            and secret_hash_or_none(c.get("code_hash"))
            and secrets.compare_digest(
                secret_hash_or_none(c.get("code_hash")).encode("utf-8"),
                code_hash.encode("utf-8"))
        ]
        # A dead duplicate-hash row must not shadow a live
        # one (code-check 20261228): pick the first live
        # match whose principal judges. Judged principal
        # spelling is the device owner: a fullwidth stored
        # principal must not become a second identity beside
        # the canonical one (pairing-check-d).
        entry = None
        entry_principal = None
        for candidate in matches:
            if not code_alive(candidate, now=now):
                continue
            principal = principal_or_none(candidate.get("principal"))
            if principal is None:
                continue
            entry = candidate
            entry_principal = principal
            break
        if entry is None and matches:
            # Right code, but every matching row is dead or
            # unjudgeable: invalid without burning attempts
            # on other live codes (existing dead-entry rule).
            outcome["error"] = "pairing_code_invalid"
            return
        if entry is None:
            # 猜错也计入所有未过期码的尝试数，达上限整批作废（防枚举）。
            # 存量坏行（非 dict / attempts 垃圾）不崩 claim：
            # attempts 垃圾读作已耗尽并被剪掉（fail-closed）。
            alive = [c for c in data["pairing_codes"]
                     if code_alive(c, now=now)]
            for c in alive:
                c["attempts"] = attempts_or_max(
                    c.get("attempts"), PAIR_CODE_MAX_ATTEMPTS) + 1
            data["pairing_codes"] = [
                c for c in data["pairing_codes"]
                if code_alive(c, now=now)
                and attempts_or_max(
                    c.get("attempts"), PAIR_CODE_MAX_ATTEMPTS)
                < PAIR_CODE_MAX_ATTEMPTS
            ]
            outcome["error"] = "pairing_code_invalid"
            return
        if not code_alive(entry, now=now):
            outcome["error"] = "pairing_code_invalid"
            return
        device_secret = secrets.token_urlsafe(32)
        secret_hash = device_registry.hash_value(device_secret)
        name = device_name_or_default(body.device_name)
        if relay_device_id:
            device, error = device_registry.bind_pairing_claim(
                data,
                relay_device_id=relay_device_id,
                principal=entry_principal,
                name=name,
                secret_hash=secret_hash,
                device_principal_value=device_principal(),
                now=now,
            )
            if error:
                # 已撤销/主体不一致：不烧码、不建第二条记录。
                outcome["error"] = error
                outcome["principal"] = entry_principal
                return
        else:
            device = {
                "device_id": "dev-" + secrets.token_hex(8),
                "name": name,
                "principal": entry_principal,
                "source": "pairing-code",
                "relay_device_id": None,
                "secret_hash": secret_hash,
                "created_at": now,
                "last_seen_at": now,
                "revoked_at": None,
                "token_jtis": [],
                "employee_bindings": [],
                "connection_state": "connected",
                "disconnect_reason": None,
                "connection_changed_at": now,
                "disconnect_notified_agent_ids": [],
            }
            data["devices"].append(device)
        # Burn every duplicate-hash row: one presented code
        # claims once, however many stock rows carry it
        # (code-check 20261228).
        for match in matches:
            match["used_at"] = now
        outcome.update({
            "device_id": device["device_id"],
            "device_secret": device_secret,
            "principal": device["principal"],
            "name": device["name"],
            "source": device.get("source") or "pairing-code",
            "relay_device_id": device.get("relay_device_id") or None,
            "bound_to_relay": bool(device.get("relay_device_id")),
        })

    device_registry.mutate(_claim)
    error = outcome.get("error")
    if error:
        # claim 拒绝也记审计（猜码/已撤销/主体不一致可追溯）；
        # details 只有错误码与是否经 relay，绝不放配对码明文。
        # actor 记配对码主体；码无效时主体未知，记设备主体（开手机
        # 访问的根账号）使 Owner 在审计子树视图里能看到猜码记录，
        # details 明示 principal_known=false，不冒充已知主体。
        known_principal = str(outcome.get("principal") or "")
        _audit_device_event(
            "cross_device.device.claim_denied",
            known_principal or device_principal() or "unknown",
            relay_device_id or "pairing-code",
            "denied",
            {"error_code": str(error), "via_relay": bool(relay_device_id),
             "principal_known": bool(known_principal)},
        )
    if error == "device_revoked":
        raise HTTPException(403, detail={
            "code": "device_revoked",
            "message": "这台设备已被撤销，请在电脑上重新配对后再输入配对码。"})
    if error == "pairing_principal_mismatch":
        raise HTTPException(403, detail={
            "code": "pairing_principal_mismatch",
            "message": "配对码的账号与手机中继的账号不一致，请用开启手机访问的账号在电脑上重新生成配对码。"})
    if error:
        raise HTTPException(403, detail={"code": "pairing_code_invalid",
                                         "message": "配对码不正确或已失效，请在电脑上重新生成。"})
    # claim 成功是设备真实在线信号：此前断连通知过的绑定员工
    # 当前 offline 才 restored（device_connection 内判定）。
    device_connection.note_device_connected(
        str(outcome.get("device_id") or ""), source="pairing_claim")
    outcome["audit_recorded"] = _audit_device_event(
        "cross_device.device.claimed",
        str(outcome.get("principal") or ""),
        str(outcome.get("device_id") or ""),
        "allowed",
        {
            "source": outcome.get("source") or "",
            "bound_to_relay": bool(outcome.get("bound_to_relay")),
            "via_relay": bool(relay_device_id),
        },
    )
    return outcome


@router.post("/devices/verify")
def verify_device(body: DeviceVerify, request: Request) -> Dict[str, Any]:
    """已配对设备自证身份（relay 转发）；撤销后立即失败。"""
    _require_local_or_relay(request)
    now = time.time()
    outcome: Dict[str, Any] = {}

    def _verify(data):
        device = device_registry.find_device(data, body.device_id)
        ok = bool(
            device
            and not device.get("revoked_at")
            and secret_hash_or_none(device.get("secret_hash"))
            and secrets.compare_digest(
                secret_hash_or_none(device.get("secret_hash")).encode("utf-8"),
                device_registry.hash_value(body.device_secret).encode("utf-8"),
            )
        )
        if ok:
            device["last_seen_at"] = now
            outcome["device"] = device_registry.public_device(device)

    device_registry.mutate(_verify)
    if "device" not in outcome:
        raise HTTPException(403, detail={"code": "device_not_authorized",
                                         "message": "这台设备未配对或已被撤销，请重新配对。"})
    device_connection.note_device_connected(
        body.device_id, source="device_verify")
    outcome["device"]["connection_state"] = "connected"
    outcome["device"]["disconnect_reason"] = None
    return {"ok": True, "device": outcome["device"]}


@router.get("/devices")
def list_devices(
    request: Request,
    ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """已登记设备 + 存量 relay 设备（未登记也列出，可直接撤销建 tombstone）。

    Owner（Hughes）见全部主体设备（成员设备也须有人能撤销）；
    普通成员只见自己名下。每台带 ``can_revoke``（仅 Owner 且未撤销
    为 True），前端据此显示撤销入口，不摆点了必失败的按钮。
    """
    _require_local_or_relay(request)
    owner = _is_owner(ctx)
    # 机会式心跳超时评估（真实请求路径，无后台定时器冒充探活）。
    device_connection.evaluate_heartbeat_timeouts()
    data = device_registry.load()
    visible = [
        d for d in data["devices"]
        if isinstance(d, dict) and device_id_or_none(d.get("device_id"))
        and (owner or principal_or_none(d.get("principal")) == ctx.principal)
    ]
    visible.sort(key=lambda d: epoch_or_none(d.get("created_at")) or 0)
    devices = []
    for d in visible:
        pub = device_registry.public_device(d)
        pub["can_revoke"] = bool(owner and not pub["revoked"])
        devices.append(pub)
    # 未登记的存量 relay 设备归属是设备主体（开手机访问的人/根账号），
    # 只对该主体或 Owner 列出，不让其它本地账号看到别人的手机。
    if not owner and device_principal() != ctx.principal:
        return {"devices": devices, "count": len(devices),
                "can_revoke_devices": owner}
    known_relay_ids = {
        judged for d in data["devices"] if isinstance(d, dict)
        for judged in [device_id_or_none(d.get("relay_device_id"))]
        if judged
    }
    for entry in device_registry.relay_store_devices():
        if entry["relay_device_id"] in known_relay_ids:
            continue
        devices.append({
            "device_id": entry["relay_device_id"],
            "name": entry["name"],
            "principal": device_principal() or ctx.principal,
            "source": "relay",
            "relay_device_id": entry["relay_device_id"],
            "registered": False,
            "created_at": entry["paired_at"],
            "last_seen_at": entry["last_seen_at"],
            "revoked": False,
            "revoked_at": None,
            "can_revoke": bool(owner),
            "employee_bindings": [],
            "connection_state": "unknown",
            "disconnect_reason": None,
        })
    return {"devices": devices, "count": len(devices),
            "can_revoke_devices": owner}


@router.delete("/devices/{device_id}")
def revoke_device(
    device_id: str,
    request: Request,
    confirm: bool = Query(
        False, description="二次确认：确认框点过才为 true，缺失不撤销"
    ),
    ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """撤销设备（Owner 专属 + 二次确认 + 审计）。

    标记 + 吊销已发令牌 + relay Cookie 失效（内嵌当场掐，独立 relay
    数秒内同步名单 pop；auth/device 拒绝再换令牌兜底）。撤销后该
    设备令牌立即 401、verify/mint 拒绝、旧配对码不可复用、claim 不
    复活 tombstone；重新配对须走新码（relay 设备还须先在 relay 侧
    重新配对拿到新 relay 身份）。普通成员/Bot 不能撤销：Bot 令牌
    在人侧门禁即被挡，成员动自己设备 403、动他人设备 404 防枚举。
    """
    _require_local_or_relay(request)
    owner = _is_owner(ctx)

    def _denied(status: int, code: str, message: str) -> HTTPException:
        _audit_device_revoke(
            "cross_device.device.revoke_denied",
            ctx.principal,
            device_id,
            "denied",
            {"error_code": code, "via": "workbench"},
        )
        return HTTPException(status, detail={"code": code, "message": message})

    # 先只读定位目标判权限（不落盘）：已登记设备按 device_id 或
    # relay id 命中；未登记存量 relay 设备归属设备主体。
    data = device_registry.load()
    target = device_registry.find_device(data, device_id) or (
        device_registry.find_by_relay_id(data, device_id)
    )
    legacy_entry = None
    if target is not None:
        target_principal = principal_or_none(target.get("principal")) or ""
    else:
        legacy_entry = next(
            (e for e in device_registry.relay_store_devices()
             if e["relay_device_id"] == device_id_or_none(device_id)),
            None,
        )
        target_principal = device_principal()
    if target is None and legacy_entry is None:
        raise _denied(404, "device_not_found", "找不到这台设备。")
    if not owner:
        if target_principal != ctx.principal:
            # 跨主体/跨 Space 篡改设备 ID：与不存在不可区分。
            raise _denied(404, "device_not_found", "找不到这台设备。")
        raise _denied(
            403,
            "device_revoke_owner_only",
            "只有 Hughes（Owner）能撤销已配对设备，请让 Hughes 在电脑上撤销。",
        )
    if not confirm:
        raise _denied(
            400,
            "confirm_required",
            "撤销设备要二次确认：请看清设备名称后再次确认，确认前不会撤销。",
        )

    outcome: Dict[str, Any] = {}

    def _revoke(data):
        device = device_registry.find_device(data, device_id) or (
            device_registry.find_by_relay_id(data, device_id)
        )
        if device is None:
            relay_entry = next(
                (e for e in device_registry.relay_store_devices()
                 if e["relay_device_id"] == device_id_or_none(device_id)),
                None,
            )
            if relay_entry is None:
                outcome["not_found"] = True
                return
            # 存量 relay 设备未登记：建 tombstone 撤销，防它再换令牌；
            # 归属记设备主体（无主体时记 Owner），不冒充 Owner 的设备。
            device = device_registry.register_relay_device(
                data,
                relay_device_id=device_id,
                name=relay_entry["name"],
                principal=device_principal() or ctx.principal,
            )
        outcome["already_revoked"] = bool(device.get("revoked_at"))
        outcome["revoked_jtis"] = device_registry.revoke_device_record(device)
        outcome["device"] = device_registry.public_device(device)
        outcome["relay_device_id"] = device.get("relay_device_id") or ""

    device_registry.mutate(_revoke)
    if outcome.get("not_found"):
        raise _denied(404, "device_not_found", "找不到这台设备。")
    relay_id = str(outcome.get("relay_device_id") or "")
    # 撤销是真实断连信号：只对绑定员工发 connection.lost。
    disconnect = device_connection.note_device_disconnected(
        str(outcome["device"].get("device_id") or device_id),
        reason="revoked")
    stored_revoked = _revoke_relay_stored_tokens(relay_id)
    cookie_dropped = _drop_inline_relay_device(relay_id)
    device_pub = outcome["device"]
    audit_recorded = _audit_device_revoke(
        "cross_device.device.revoked",
        ctx.principal,
        str(device_pub.get("device_id") or device_id),
        "allowed",
        {
            "via": "workbench",
            "device_principal": device_pub.get("principal") or "",
            "source": device_pub.get("source") or "",
            "relay_bound": bool(relay_id),
            "already_revoked": bool(outcome.get("already_revoked")),
            "revoked_token_jtis": outcome.get("revoked_jtis", 0),
            "revoked_relay_tokens": stored_revoked,
            "relay_cookie_dropped": cookie_dropped,
        },
    )
    return {
        "ok": True,
        "device": device_pub,
        "already_revoked": bool(outcome.get("already_revoked")),
        "revoked_token_jtis": outcome.get("revoked_jtis", 0),
        "revoked_relay_tokens": stored_revoked,
        # 内嵌 relay 当场掐掉为 True；独立 relay 靠撤销名单同步，
        # 数秒内 pop 设备使 Cookie 失效，这里如实不冒充已掐。
        "relay_cookie_dropped": cookie_dropped,
        "audit_recorded": audit_recorded,
        "notified_agent_ids": disconnect.get("notified") or [],
    }


# ------------------------------------------------------- 设备-员工绑定
class EmployeeBindingBody(BaseModel):
    # 可选的预期 Space：给了就必须与员工实际 Space 一致（跨
    # Space 校验）；落盘快照一律以服务端读到的员工 Space 为准，
    # 客户端不能自报 Space 把绑定挂到别的空间。
    space_id: Optional[str] = Field(default=None, max_length=128)


def _binding_target_device(device_id: str, ctx: AccountContext):
    """定位可绑定设备：Owner 任意，成员仅自己名下，他人设备 404。"""
    data = device_registry.load()
    target = device_registry.find_device(data, device_id) or (
        device_registry.find_by_relay_id(data, device_id)
    )
    if target is None or (
        not _is_owner(ctx)
        and principal_or_none(target.get("principal")) != ctx.principal
    ):
        raise HTTPException(404, detail={
            "code": "device_not_found", "message": "找不到这台设备。"})
    return target


@router.put("/devices/{device_id}/employee-bindings/{agent_id}")
def bind_device_employee(
    device_id: str,
    agent_id: str,
    body: EmployeeBindingBody,
    request: Request,
    ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """把设备绑到一位员工（不可变 Agent ID + Space 快照）。

    绑定后设备真实断连（撤销/心跳超时）只对该员工发
    connection.lost，真实恢复信号才 connection.restored。
    员工须对调用者可见、未归档；请求 space_id 与员工实际
    Space 不符拒绝（跨 Space 不绑）；已撤销设备不可新绑。
    重复绑定幂等；员工已迁 Space 时重绑更新快照。绑定本身
    不是设备在线信号，不发 restored。
    """
    _require_local_or_relay(request)
    target = _binding_target_device(device_id, ctx)
    if target.get("revoked_at"):
        raise HTTPException(409, detail={
            "code": "device_revoked",
            "message": "这台设备已被撤销，不能再绑定员工。"})
    agent_id = audit_text(agent_id.strip(), 128)
    if not agent_id:
        raise HTTPException(404, detail={
            "code": "employee_not_found", "message": "找不到这位员工。"})
    if agent_id == "jarvis":
        if not _is_owner(ctx):
            raise HTTPException(403, detail={
                "code": "device_binding_owner_only",
                "message": "只有 Hughes（Owner）能把设备绑到 Jarvis 本体。"})
        space_id = ""
    else:
        from src.workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot(tuple(ctx.subtree), agent_id)
        # 十五批：space-bound 员工过实体成员门——祖先借下属
        # owner、被移出成员不得把设备绑到甲 Space 员工，同形 404。
        from .space_guard import entity_space_member_ok
        if bot is None or not entity_space_member_ok(
                ctx.principal, bot.get("space_id"),
                is_root=ctx.is_root):
            # 不存在与不可见同响应，防枚举他人员工。
            raise HTTPException(404, detail={
                "code": "employee_not_found",
                "message": "找不到这位员工。"})
        if bot.get("archived"):
            raise HTTPException(409, detail={
                "code": "employee_archived",
                "message": "这位员工已归档，不能绑定设备。"})
        space_id = str(bot.get("space_id") or "")
    if body.space_id is not None and body.space_id.strip() != space_id:
        raise HTTPException(422, detail={
            "code": "device_binding_space_mismatch",
            "message": "员工不在所选空间里，跨空间不绑定。"})
    now = time.time()
    outcome: Dict[str, Any] = {}

    def _bind(data):
        device = device_registry.find_device(
            data, str(target["device_id"]))
        if device is None:
            outcome["error"] = "device_not_found"
            return
        if device.get("revoked_at"):
            outcome["error"] = "device_revoked"
            return
        bindings = judged_bindings(device.get("employee_bindings"))
        device["employee_bindings"] = bindings
        existing = next(
            (b for b in bindings if b.get("agent_id") == agent_id),
            None,
        )
        if existing is not None and str(
                existing.get("space_id") or "") == space_id:
            outcome["already_bound"] = True
        elif existing is not None:
            existing["space_id"] = space_id
            existing["bound_at"] = now
            existing["bound_by"] = ctx.principal
            outcome["already_bound"] = False
        elif len(bindings) >= 256:
            outcome["error"] = "device_binding_limit"
            return
        else:
            bindings.append({
                "agent_id": agent_id,
                "space_id": space_id,
                "bound_at": now,
                "bound_by": ctx.principal,
            })
            outcome["already_bound"] = False
        outcome["device"] = device_registry.public_device(device)

    device_registry.mutate(_bind)
    if outcome.get("error") == "device_revoked":
        raise HTTPException(409, detail={
            "code": "device_revoked",
            "message": "这台设备已被撤销，不能再绑定员工。"})
    if outcome.get("error") == "device_binding_limit":
        raise HTTPException(409, detail={
            "code": "device_binding_limit",
            "message": "这台设备绑定的员工已达上限。"})
    if outcome.get("error"):
        raise HTTPException(404, detail={
            "code": "device_not_found", "message": "找不到这台设备。"})
    audit_recorded = _audit_device_event(
        "cross_device.device.employee_bound",
        ctx.principal,
        str(target["device_id"]),
        "allowed",
        {"agent_id": agent_id, "space_id": space_id,
         "already_bound": bool(outcome.get("already_bound"))},
    )
    return {
        "ok": True,
        "device": outcome["device"],
        "binding": {"agent_id": agent_id, "space_id": space_id},
        "already_bound": bool(outcome.get("already_bound")),
        "audit_recorded": audit_recorded,
    }


@router.delete("/devices/{device_id}/employee-bindings/{agent_id}")
def unbind_device_employee(
    device_id: str,
    agent_id: str,
    request: Request,
    ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """解绑设备-员工（幂等：无此绑定 removed=false 不报错）。

    解绑本身不发状态事件；此后该设备断连不再归属该员工。
    已撤销设备也可解绑清理。
    """
    _require_local_or_relay(request)
    target = _binding_target_device(device_id, ctx)
    agent_id = audit_text(agent_id.strip(), 128)
    outcome: Dict[str, Any] = {}

    def _unbind(data):
        device = device_registry.find_device(
            data, str(target["device_id"]))
        if device is None:
            outcome["error"] = "device_not_found"
            return
        bindings = judged_bindings(device.get("employee_bindings"))
        kept = [b for b in bindings if b.get("agent_id") != agent_id]
        outcome["removed"] = len(kept) != len(bindings)
        device["employee_bindings"] = kept
        # 断连通知名单同步清掉，恢复信号不再归属已解绑员工。
        from src.common.device_value import clean_id_list

        device["disconnect_notified_agent_ids"] = [
            item for item in clean_id_list(
                device.get("disconnect_notified_agent_ids"))
            if item != agent_id
        ]
        outcome["device"] = device_registry.public_device(device)

    device_registry.mutate(_unbind)
    if outcome.get("error"):
        raise HTTPException(404, detail={
            "code": "device_not_found", "message": "找不到这台设备。"})
    audit_recorded = False
    if outcome.get("removed"):
        audit_recorded = _audit_device_event(
            "cross_device.device.employee_unbound",
            ctx.principal,
            str(target["device_id"]),
            "allowed",
            {"agent_id": agent_id},
        )
    return {
        "ok": True,
        "device": outcome["device"],
        "removed": bool(outcome.get("removed")),
        "audit_recorded": audit_recorded,
    }


# ---------------------------------------------------------------- relay 互通
@router.post("/relay-devices", status_code=201)
def register_relay_device(body: RelayDeviceRegister, request: Request) -> Dict[str, Any]:
    """relay 配对成功后登记设备（relay 身份专属）；已撤销不复活。"""
    _require_relay(request)
    principal = device_principal()
    if not principal:
        raise HTTPException(
            status_code=409,
            detail={"code": "no_principal",
                    "message": "这台电脑还没有可登录的账号，设备未登记。"},
        )
    outcome: Dict[str, Any] = {}

    def _register(data):
        # 只在新建登记 / 撞已撤销 tombstone 时记审计：换令牌的
        # 幂等复登记不刷审计链（那是 last_seen 更新，不是新配对）。
        outcome["existed"] = device_registry.find_by_relay_id(
            data, body.relay_device_id) is not None
        device = device_registry.register_relay_device(
            data,
            relay_device_id=body.relay_device_id,
            name=body.device_name,
            principal=principal,
        )
        outcome["device"] = device_registry.public_device(device)

    device_registry.mutate(_register)
    device_pub = outcome["device"]
    device_connection.note_device_connected(
        str(device_pub.get("device_id") or body.relay_device_id),
        source="relay_register")
    audit_recorded = False
    if not outcome.get("existed") or device_pub.get("revoked"):
        audit_recorded = _audit_device_event(
            "cross_device.relay_device.registered",
            principal,
            str(device_pub.get("device_id") or body.relay_device_id),
            "denied" if device_pub.get("revoked") else "allowed",
            {
                "via": "relay",
                "source": device_pub.get("source") or "",
                "already_revoked": bool(device_pub.get("revoked")),
            },
        )
    return {"ok": True, "device": device_pub,
            "audit_recorded": audit_recorded}


@router.post("/relay-devices/{relay_device_id}/revoke")
def revoke_relay_device(relay_device_id: str, request: Request) -> Dict[str, Any]:
    """relay 管理面撤销设备时同步网关注册表（标记 + 吊销 JTI + 审计）。

    relay 身份专属（回环 + relay.secret），手机/Bot 直达不了；这是
    Hughes 在 relay 管理面撤销的同步入口，与桌面撤销同审计口径。
    """
    _require_relay(request)
    outcome: Dict[str, Any] = {}

    def _revoke(data):
        device = device_registry.find_by_relay_id(data, relay_device_id)
        if device is None:
            principal = device_principal()
            if not principal:
                outcome["not_found"] = True
                return
            device = device_registry.register_relay_device(
                data,
                relay_device_id=relay_device_id,
                name="手机",
                principal=principal,
            )
        outcome["already_revoked"] = bool(device.get("revoked_at"))
        outcome["revoked_jtis"] = device_registry.revoke_device_record(device)
        outcome["device"] = device_registry.public_device(device)

    device_registry.mutate(_revoke)
    if outcome.get("not_found"):
        raise HTTPException(404, detail={"code": "device_not_found",
                                         "message": "找不到这台设备。"})
    # 与桌面撤销同口径：relay 存量令牌也逐个吊销（统一记录的已记
    # JTI 之外不留活令牌；relay 侧 pop 后读不到时如实计 0）。
    disconnect = device_connection.note_device_disconnected(
        str(outcome["device"].get("device_id") or relay_device_id),
        reason="revoked")
    stored_revoked = _revoke_relay_stored_tokens(relay_device_id)
    device_pub = outcome["device"]
    audit_recorded = _audit_device_revoke(
        "cross_device.device.revoked",
        device_principal() or "relay",
        str(device_pub.get("device_id") or relay_device_id),
        "allowed",
        {
            "via": "relay_admin",
            "device_principal": device_pub.get("principal") or "",
            "source": device_pub.get("source") or "",
            "relay_bound": True,
            "already_revoked": bool(outcome.get("already_revoked")),
            "revoked_token_jtis": outcome.get("revoked_jtis", 0),
            "revoked_relay_tokens": stored_revoked,
        },
    )
    return {
        "ok": True,
        "device": device_pub,
        "already_revoked": bool(outcome.get("already_revoked")),
        "revoked_token_jtis": outcome.get("revoked_jtis", 0),
        "revoked_relay_tokens": stored_revoked,
        "audit_recorded": audit_recorded,
        "notified_agent_ids": disconnect.get("notified") or [],
    }


@router.get("/relay-revocations")
def relay_revocations(request: Request) -> Dict[str, Any]:
    """relay 同步撤销名单：名单里的 relay 设备应立即 pop，Cookie 失效。"""
    _require_relay(request)
    # relay 同步轮询是真实请求路径：顺带做心跳超时评估，
    # 不起后台定时器冒充探活。
    device_connection.evaluate_heartbeat_timeouts()
    data = device_registry.load()
    return {"revoked_relay_device_ids": device_registry.revoked_relay_ids(data)}


# ---------------------------------------------------------------- snapshot
def _version_of(items: List[Dict[str, Any]]) -> str:
    canonical = json.dumps(items, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def _collection(
    items: List[Dict[str, Any]],
    *,
    available: bool = True,
    total: Optional[int] = None,
) -> Dict[str, Any]:
    """集合版本哈希含可用性与总数：存储异常的空集 ≠ 真空集，
    截断集合在截断窗外的增减也必须改变版本（不假一致）。"""
    judged_total = collection_total(total, len(items))
    version = _version_of([{
        "items": items,
        "available": true_flag(available),
        "total": judged_total,
    }])
    out: Dict[str, Any] = {
        "count": len(items),
        "version": version,
        "available": true_flag(available),
        "items": items,
    }
    if total is not None:
        out["total"] = judged_total
        out["truncated"] = judged_total > len(items)
    return out


def build_snapshot(ctx: AccountContext) -> Dict[str, Any]:
    """四类集合的双端一致性快照（最小字段，不含正文/密钥）。"""
    owners = list(ctx.subtree) if ctx.subtree else [ctx.principal]
    # 十五批：员工/会话/任务集合过成员门——祖先借下属 owner、
    # 被移出成员 owner 本人不进 space-bound 行与计数/版本
    # （viewer_visible_space_ids 列表/计数单权威，root 不限域；
    # 无 Space legacy 行沿账号子树口径）。
    from .space_guard import viewer_visible_space_ids
    _allowed_spaces = viewer_visible_space_ids(ctx)
    _allowed = (None if _allowed_spaces is None
                else set(_allowed_spaces))

    def _space_ok(space_id) -> bool:
        cleaned = str(space_id or "").strip()
        return _allowed is None or not cleaned or cleaned in _allowed

    from ..workbench.store import get_workbench_store

    bots = [b for b in get_workbench_store().list_bots(
        owners, include_archived=True) if _space_ok(b.get("space_id"))]
    employees = sorted(
        ({
            "id": b["id"], "name": b.get("name") or "",
            "company_id": b.get("company_id") or "",
            "space_id": b.get("space_id") or "",
            "archived": bool(b.get("archived")),
            "updated_at": b.get("updated_at"),
        } for b in bots),
        key=lambda x: x["id"],
    )

    from ..company_space import get_company_space_store

    cs = get_company_space_store()
    # space-tighten: 公司/Space 集合非 root 只认本人
    # membership/owner; 员工/会话/任务十五批起同过成员门。
    from .space_guard import space_principals
    space_owners = space_principals(ctx)
    companies = {}
    for o in space_owners:
        for c in cs.list_companies(o):
            companies[c["company_id"]] = {
                "company_id": c["company_id"], "space_id": c["space_id"],
                "name": c.get("name") or "", "created_at": c.get("created_at"),
            }
    spaces = sorted(
        ({
            "space_id": s["space_id"], "company_id": s.get("company_id") or "",
            "company_name": s.get("company_name") or "",
            "created_at": s.get("created_at"),
        } for s in cs.list_spaces(space_owners)),
        key=lambda x: x["space_id"],
    )

    chat_items: Dict[str, Dict[str, Any]] = {}
    chat_available = True
    try:
        from .chat import get_conversation_store

        conv = get_conversation_store()
        try:
            conv.backfill_chat_session_space_ids()
        except Exception:  # noqa: BLE001 - 回落 binding 映射判定
            pass
        _bot_spaces = {}
        if _allowed is not None:
            try:
                _bot_spaces = cs.bot_space_map()
            except Exception:  # noqa: BLE001
                _bot_spaces = {}
        for o in owners:
            for row in conv.list_chat_sessions(owner_principal=o):
                sid = str(row.get("session_id") or "")
                row_space = str(row.get("space_id") or "").strip() or str(
                    _bot_spaces.get(str(row.get("agent_id") or ""))
                    or "")
                if not _space_ok(row_space):
                    continue
                chat_items[sid] = {
                    "session_id": sid,
                    "agent_id": row.get("agent_id") or "",
                    "space_id": row_space,
                    "title": row.get("title") or "",
                    "archived": bool(row.get("archived")),
                    "updated_at": row.get("updated_at"),
                }
    except Exception:  # noqa: BLE001 - 会话库不可用时标 degraded，不冒充空集
        logger.warning("cross-device snapshot: chat sessions unavailable")
        chat_items = {}
        chat_available = False
    chat_sessions = [chat_items[k] for k in sorted(chat_items)]

    task_items: List[Dict[str, Any]] = []
    tasks_total = 0
    tasks_available = True
    try:
        from .task_ledger import get_task_ledger

        result = get_task_ledger().list_tasks(
            owners=owners, limit=200, sort_by="updated_at",
            sort_order="desc",
            visible_space_ids=_allowed_spaces,
        )
        tasks_total = int(result.get("total") or 0)
        task_items = sorted(
            ({
                "task_id": t.get("task_id") or t.get("id") or "",
                "title": t.get("title") or "",
                "status": t.get("status") or "",
                "assignee_id": t.get("assignee_id") or "",
                "space_id": t.get("space_id") or "",
                "updated_at": t.get("updated_at"),
            } for t in result.get("items") or []),
            key=lambda x: x["task_id"],
        )
    except Exception:  # noqa: BLE001 - 任务库不可用时标 degraded，不冒充空集
        logger.warning("cross-device snapshot: tasks unavailable")
        task_items, tasks_total = [], 0
        tasks_available = False

    collections = {
        "employees": _collection(employees),
        "companies": _collection([companies[k] for k in sorted(companies)]),
        "spaces": _collection(spaces),
        "chat_sessions": _collection(chat_sessions, available=chat_available),
        "tasks": _collection(task_items, available=tasks_available,
                             total=tasks_total),
    }
    degraded = sorted(
        name for name, c in collections.items() if not c["available"]
    )
    snapshot_version = _version_of([
        {"name": name, "version": c["version"], "count": c["count"],
         "available": c["available"]}
        for name, c in sorted(collections.items())
    ])
    return {
        "principal": ctx.principal,
        "generated_at": time.time(),
        "snapshot_version": snapshot_version,
        # 非空 = 有集合读不到：双端版本相同也不代表数据完整，
        # 调用方必须明示 degraded，不得宣称「已同步一致」。
        "degraded": degraded,
        "collections": collections,
    }


@router.get("/snapshot")
def snapshot(
    request: Request,
    ctx: AccountContext = Depends(require_account_principal),
) -> Response:
    snap = build_snapshot(ctx)
    etag = f'"{snap["snapshot_version"]}"'
    from ..common.checksum_value import etag_matches
    if etag_matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers={"ETag": etag})
    return JSONResponse(content=snap, headers={"ETag": etag})


@router.get("/version")
def version(
    ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    snap = build_snapshot(ctx)
    return {
        "principal": snap["principal"],
        "generated_at": snap["generated_at"],
        "snapshot_version": snap["snapshot_version"],
        "degraded": snap["degraded"],
        "collections": {
            name: {
                "count": c["count"],
                "version": c["version"],
                "available": c["available"],
                **({"total": c["total"], "truncated": c["truncated"]}
                   if "total" in c else {}),
            }
            for name, c in snap["collections"].items()
        },
    }
