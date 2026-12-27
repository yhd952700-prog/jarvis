"""U5 多端同步网关面。

- 管理面（``router``，挂人类闸门）：状态、签发配对令牌、登记对端、开关。
- 对端面（``peer_router``，不挂人类闸门）：每台设备先在管理面签发
  令牌，用户把令牌抄到另一台设备登记为对端。交换 bundle 只走加密
  信封（X25519 临时密钥 + AES-GCM，配对令牌以 HMAC 证明持有，
  见 src/sync/transport.py）——明文 Bearer、明文 bundle 一律拒绝；
  令牌在本机只存哈希。同步总开关关着时对端面一律拒绝。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from ..sync import service as sync_service
from ..sync import state as sync_state
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)

router = APIRouter(prefix="/v1/sync", tags=["sync"])
peer_router = APIRouter(prefix="/v1/sync/peer", tags=["sync-peer"])


class PeerIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    base_url: str = Field(min_length=1, max_length=2048)
    token: str = Field(min_length=1, max_length=512)


class EnableIn(BaseModel):
    enabled: bool


class RunIn(BaseModel):
    peer: str = ""


@router.get("/status")
def status(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    return sync_service.sync_status(context.principal)


@router.post("/pairing-token")
def pairing_token(context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    """签发配对令牌（明文只显示这一次，请抄到另一台设备上登记）。"""
    token = sync_state.create_pairing_token(context.principal)
    return {"token": token, "note": "只显示这一次：把这串令牌填到另一台设备的「登记对端」里。"}


@router.post("/peers")
def add_peer(body: PeerIn, context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    try:
        base_url = sync_service._validate_base_url(body.base_url)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not body.token.strip():
        raise HTTPException(status_code=400, detail="配对令牌不能为空")
    try:
        sync_state.add_peer(body.name, base_url, body.token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "status": sync_service.sync_status(context.principal)}


@router.post("/enable")
def enable(body: EnableIn, context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    sync_state.set_enabled(body.enabled)
    return {"ok": True, "status": sync_service.sync_status(context.principal)}


@router.post("/run")
def run(body: RunIn, context: AccountContext = Depends(require_write_account_principal)) -> Dict[str, Any]:
    peer_name = str(body.peer or "")
    try:
        return sync_service.sync_with_peer(peer_name, context.principal)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --------------------------------------------------------------------- #
# 对端面：HMAC 证明 + 加密信封（明文令牌/bundle 拒绝）
# --------------------------------------------------------------------- #
# 握手临时私钥：只存内存、单次使用、120 秒过期。
_HANDSHAKES: Dict[str, Any] = {}
_HANDSHAKE_TTL_SECONDS = 120


def _require_peer_proof(method: str, path: str, pub: Optional[str],
                        ts: Optional[str], nonce: Optional[str],
                        proof: Optional[str]) -> str:
    """验同步证明并返回发起方公钥；不合格 401/403，不降级明文。"""
    from ..sync.transport import TransportError, verify_proof

    state = sync_state.load_state()
    if state.get("enabled") is not True:
        raise HTTPException(status_code=403, detail="本机未开启多端同步")
    try:
        verify_proof(
            state.get("pairing_token_hashes") or [], method, path,
            ts, nonce or "", pub or "", proof or "")
    except TransportError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return str(pub or "")


def _peer_owner() -> str:
    owner = str(sync_state.load_state().get("owner") or "")
    if not owner:
        raise HTTPException(
            status_code=400,
            detail="本机还没登记同步归属账号（请先签发一次配对令牌）")
    return owner


@peer_router.get("/handshake")
def peer_handshake(
    x_jarvis_sync_pub: Optional[str] = Header(default=None),
    x_jarvis_sync_ts: Optional[str] = Header(default=None),
    x_jarvis_sync_nonce: Optional[str] = Header(default=None),
    x_jarvis_sync_proof: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    """推包前握手：验证明后发一把临时公钥（私钥内存单次使用）。"""
    import secrets as _secrets
    import time as _time

    from ..sync.transport import ServerHandshake

    _require_peer_proof(
        "GET", "/v1/sync/peer/handshake", x_jarvis_sync_pub,
        x_jarvis_sync_ts, x_jarvis_sync_nonce, x_jarvis_sync_proof)
    now = _time.time()
    for hid in list(_HANDSHAKES):
        created = getattr(_HANDSHAKES[hid], "created_at", None)
        if not isinstance(created, (int, float)) \
                or isinstance(created, bool) \
                or now - created > _HANDSHAKE_TTL_SECONDS:
            _HANDSHAKES.pop(hid, None)
    while len(_HANDSHAKES) >= 64:
        _HANDSHAKES.pop(next(iter(_HANDSHAKES)), None)
    handshake = ServerHandshake()
    handshake_id = _secrets.token_hex(16)
    _HANDSHAKES[handshake_id] = handshake
    return {"handshake_id": handshake_id, "pub": handshake.pub_b64}


@peer_router.get("/bundle")
def peer_bundle(
    x_jarvis_sync_pub: Optional[str] = Header(default=None),
    x_jarvis_sync_ts: Optional[str] = Header(default=None),
    x_jarvis_sync_nonce: Optional[str] = Header(default=None),
    x_jarvis_sync_proof: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    from ..sync.transport import seal_response

    client_pub = _require_peer_proof(
        "GET", "/v1/sync/peer/bundle", x_jarvis_sync_pub,
        x_jarvis_sync_ts, x_jarvis_sync_nonce, x_jarvis_sync_proof)
    bundle = sync_service.build_local_bundle(_peer_owner(), "")
    return seal_response(
        client_pub, "GET", "/v1/sync/peer/bundle", {"bundle": bundle})


@peer_router.post("/bundle")
def peer_apply(
    body: Dict[str, Any],
    x_jarvis_sync_pub: Optional[str] = Header(default=None),
    x_jarvis_sync_ts: Optional[str] = Header(default=None),
    x_jarvis_sync_nonce: Optional[str] = Header(default=None),
    x_jarvis_sync_proof: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    from ..sync.transport import TransportError

    client_pub = _require_peer_proof(
        "POST", "/v1/sync/peer/bundle", x_jarvis_sync_pub,
        x_jarvis_sync_ts, x_jarvis_sync_nonce, x_jarvis_sync_proof)
    if not isinstance(body.get("pub"), str) or body["pub"] != client_pub:
        raise HTTPException(status_code=400, detail="同步信封公钥与证明不一致")
    hid = body.get("handshake_id")
    handshake = _HANDSHAKES.pop(hid, None) if isinstance(hid, str) else None
    if handshake is None:
        raise HTTPException(
            status_code=400, detail="同步握手不存在或已用过，请重新同步")
    import time as _time

    created = getattr(handshake, "created_at", None)
    if not isinstance(created, (int, float)) or isinstance(created, bool) \
            or _time.time() - created > _HANDSHAKE_TTL_SECONDS:
        raise HTTPException(status_code=400, detail="同步握手已过期，请重新同步")
    try:
        payload = handshake.open_request("POST", "/v1/sync/peer/bundle", body)
    except TransportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    bundle = payload.get("bundle") or {}
    try:
        report = sync_service.apply_remote_bundle(bundle, _peer_owner())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return handshake.seal_response(
        client_pub, "POST", "/v1/sync/peer/bundle", {"report": report})
