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
* 生成配对码 / 列设备 / 撤销：已登录主体 **且** 本机回环
  （``local_session_allowed`` 同口径）或 relay 身份；
* 认领配对码 / verify：本机回环或 relay 身份（手机只能经 relay 到达
  网关，relay 侧另有自己的配对与 Cookie；这里是网关侧注册表）；
* 配对码与 device_secret 明文永不落盘（sha256 哈希），列表永不回哈希。
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .device_sessions import relay_authorized, relay_dir

router = APIRouter(prefix="/v1/cross-device", tags=["cross-device"])

PAIR_CODE_TTL_SECONDS = 300
PAIR_CODE_MAX_ATTEMPTS = 5
_STORE_FILE = "devices.json"
_lock = threading.Lock()


# ---------------------------------------------------------------- store
def _store_path() -> Path:
    return relay_dir() / _STORE_FILE


def _load() -> Dict[str, Any]:
    try:
        data = json.loads(_store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("pairing_codes", [])
    data.setdefault("devices", [])
    return data


def _save(data: Dict[str, Any]) -> None:
    path = _store_path()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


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


def _public_device(d: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "device_id": d["device_id"],
        "name": d.get("name") or "",
        "principal": d.get("principal") or "",
        "created_at": d.get("created_at"),
        "last_seen_at": d.get("last_seen_at"),
        "revoked": bool(d.get("revoked_at")),
        "revoked_at": d.get("revoked_at"),
    }


# ---------------------------------------------------------------- pairing
class PairClaim(BaseModel):
    code: str = Field(min_length=4, max_length=32)
    device_name: str = Field(default="手机", max_length=64)


class DeviceVerify(BaseModel):
    device_id: str = Field(min_length=4, max_length=64)
    device_secret: str = Field(min_length=8, max_length=256)


@router.post("/pairing-codes", status_code=201)
def create_pairing_code(
    request: Request,
    ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """桌面生成一次性配对码（明文只回这一次，落盘只存哈希）。"""
    _require_local_or_relay(request)
    code = "".join(secrets.choice("0123456789") for _ in range(8))
    now = time.time()
    with _lock:
        data = _load()
        # 同主体旧码作废：任一时刻至多一枚有效码，减小猜测面。
        data["pairing_codes"] = [
            c for c in data["pairing_codes"]
            if c.get("principal") != ctx.principal and c.get("expires_at", 0) > now
        ]
        data["pairing_codes"].append({
            "code_hash": _hash(code),
            "principal": ctx.principal,
            "created_at": now,
            "expires_at": now + PAIR_CODE_TTL_SECONDS,
            "attempts": 0,
            "used_at": None,
        })
        _save(data)
    return {
        "code": code,
        "expires_in": PAIR_CODE_TTL_SECONDS,
        "principal": ctx.principal,
    }


@router.post("/pair", status_code=201)
def claim_pairing_code(body: PairClaim, request: Request) -> Dict[str, Any]:
    """手机经 relay 用一次性码换设备身份；码用后即焚。"""
    _require_local_or_relay(request)
    now = time.time()
    code_hash = _hash(body.code.strip())
    with _lock:
        data = _load()
        entry = next(
            (c for c in data["pairing_codes"]
             if secrets.compare_digest(str(c.get("code_hash") or ""), code_hash)),
            None,
        )
        if entry is None:
            # 猜错也计入所有未过期码的尝试数，达上限整批作废（防枚举）。
            alive = [c for c in data["pairing_codes"] if c.get("expires_at", 0) > now]
            for c in alive:
                c["attempts"] = int(c.get("attempts") or 0) + 1
            data["pairing_codes"] = [
                c for c in data["pairing_codes"]
                if int(c.get("attempts") or 0) < PAIR_CODE_MAX_ATTEMPTS
                and c.get("expires_at", 0) > now
            ]
            _save(data)
            raise HTTPException(403, detail={"code": "pairing_code_invalid",
                                             "message": "配对码不正确或已失效，请在电脑上重新生成。"})
        if entry.get("used_at") or entry.get("expires_at", 0) <= now:
            raise HTTPException(403, detail={"code": "pairing_code_invalid",
                                             "message": "配对码不正确或已失效，请在电脑上重新生成。"})
        entry["used_at"] = now
        device_id = "dev-" + secrets.token_hex(8)
        device_secret = secrets.token_urlsafe(32)
        device = {
            "device_id": device_id,
            "name": (body.device_name or "手机").strip()[:64] or "手机",
            "principal": entry["principal"],
            "secret_hash": _hash(device_secret),
            "created_at": now,
            "last_seen_at": now,
            "revoked_at": None,
        }
        data["devices"].append(device)
        _save(data)
    return {
        "device_id": device_id,
        "device_secret": device_secret,
        "principal": device["principal"],
        "name": device["name"],
    }


@router.post("/devices/verify")
def verify_device(body: DeviceVerify, request: Request) -> Dict[str, Any]:
    """已配对设备自证身份（relay 转发）；撤销后立即失败。"""
    _require_local_or_relay(request)
    now = time.time()
    with _lock:
        data = _load()
        device = next(
            (d for d in data["devices"] if d.get("device_id") == body.device_id),
            None,
        )
        ok = bool(
            device
            and not device.get("revoked_at")
            and secrets.compare_digest(
                str(device.get("secret_hash") or ""), _hash(body.device_secret)
            )
        )
        if ok:
            device["last_seen_at"] = now
            _save(data)
    if not ok:
        raise HTTPException(403, detail={"code": "device_not_authorized",
                                         "message": "这台设备未配对或已被撤销，请重新配对。"})
    return {"ok": True, "device": _public_device(device)}


@router.get("/devices")
def list_devices(
    request: Request,
    ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    _require_local_or_relay(request)
    with _lock:
        data = _load()
    mine = [d for d in data["devices"] if d.get("principal") == ctx.principal]
    mine.sort(key=lambda d: d.get("created_at") or 0)
    return {"devices": [_public_device(d) for d in mine], "count": len(mine)}


@router.delete("/devices/{device_id}")
def revoke_device(
    device_id: str,
    request: Request,
    ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _require_local_or_relay(request)
    with _lock:
        data = _load()
        device = next(
            (d for d in data["devices"]
             if d.get("device_id") == device_id
             and d.get("principal") == ctx.principal),
            None,
        )
        if device is None:
            raise HTTPException(404, detail={"code": "device_not_found",
                                             "message": "找不到这台设备。"})
        if not device.get("revoked_at"):
            device["revoked_at"] = time.time()
            _save(data)
    return {"ok": True, "device": _public_device(device)}


# ---------------------------------------------------------------- snapshot
def _version_of(items: List[Dict[str, Any]]) -> str:
    canonical = json.dumps(items, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def _collection(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"count": len(items), "version": _version_of(items), "items": items}


def build_snapshot(ctx: AccountContext) -> Dict[str, Any]:
    """四类集合的双端一致性快照（最小字段，不含正文/密钥）。"""
    owners = list(ctx.subtree) if ctx.subtree else [ctx.principal]

    from ..workbench.store import get_workbench_store

    bots = get_workbench_store().list_bots(owners, include_archived=True)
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
    companies = {}
    for o in owners:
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
        } for s in cs.list_spaces(owners)),
        key=lambda x: x["space_id"],
    )

    chat_items: Dict[str, Dict[str, Any]] = {}
    try:
        from .chat import get_conversation_store

        conv = get_conversation_store()
        for o in owners:
            for row in conv.list_chat_sessions(owner_principal=o):
                sid = str(row.get("session_id") or "")
                chat_items[sid] = {
                    "session_id": sid,
                    "agent_id": row.get("agent_id") or "",
                    "space_id": row.get("space_id") or "",
                    "title": row.get("title") or "",
                    "archived": bool(row.get("archived")),
                    "updated_at": row.get("updated_at"),
                }
    except Exception:  # noqa: BLE001 - 会话库不可用时如实空集，不拖垮快照
        chat_items = {}
    chat_sessions = [chat_items[k] for k in sorted(chat_items)]

    task_items: List[Dict[str, Any]] = []
    tasks_total = 0
    try:
        from .task_ledger import get_task_ledger

        result = get_task_ledger().list_tasks(
            owners=owners, limit=200, sort_by="updated_at", sort_order="desc",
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
    except Exception:  # noqa: BLE001
        task_items, tasks_total = [], 0

    collections = {
        "employees": _collection(employees),
        "companies": _collection([companies[k] for k in sorted(companies)]),
        "spaces": _collection(spaces),
        "chat_sessions": _collection(chat_sessions),
        "tasks": {**_collection(task_items), "total": tasks_total},
    }
    snapshot_version = _version_of([
        {"name": name, "version": c["version"], "count": c["count"]}
        for name, c in sorted(collections.items())
    ])
    return {
        "principal": ctx.principal,
        "generated_at": time.time(),
        "snapshot_version": snapshot_version,
        "collections": collections,
    }


@router.get("/snapshot")
def snapshot(
    request: Request,
    ctx: AccountContext = Depends(require_account_principal),
) -> Response:
    snap = build_snapshot(ctx)
    etag = f'"{snap["snapshot_version"]}"'
    if (request.headers.get("if-none-match") or "").strip() == etag:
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
        "collections": {
            name: {"count": c["count"], "version": c["version"]}
            for name, c in snap["collections"].items()
        },
    }
