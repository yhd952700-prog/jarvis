"""贾维斯之间协作核心（V3-V10 下一档 E，2026-12-19）。

真缺口：此前 ``src/gateway/a2a.py`` 是 19 项杂批 deprecated 模块，
不是 Agent 互联协议——没有 Agent Card、没有外部 AI 谈事面。

本模块按「不要自研先」装官方成熟核心：Agent2Agent 协议类型唯一
权威 = a2a-sdk（a2a-python，Apache-2.0，锁 1.4.0）的 protobuf
类型，Agent Card 构建/解析、SendMessage 构建/解析全部经 SDK，
禁止手写协议 schema 第二实现。Jarvis 侧只保留三件自己的事：

1. 对端登记账（peer 绑 Space，入站令牌只存 sha256 摘要）；
2. 谈事账（negotiation 单账本，状态机 pending_approval → sent）；
3. 审批门：对外发送永远先建 workflow_approvals 待办（敏感类
   external_send），批准后才真正发出；入站请求只登记待批，
   绝不自动执行、绝不绕审批。

URL 校验走 src/common/url_parse 唯一权威（yarl）；https 为主，
http 只许 loopback（本机对端调试）。凭证不明文落盘、不回吐。
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from src.common.atomic_write import atomic_write_json, load_json_state
from src.common.data_paths import workspace_store_path
from src.common.ids import prefixed_id
from src.common.url_parse import UrlParseError, parse_absolute_url

_STATE_ENV = "JARVIS_FEDERATION_STATE_FILE"
_LOCK = threading.Lock()
_MAX_CARD_BYTES = 256 * 1024
_MAX_TEXT = 8000
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


class FederationError(ValueError):
    """谈事面可预期错误（code 给前端/测试，message 人话）。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


# ─── 状态账（单账本） ─────────────────────────────────────────────


def _state_path(path: Optional[str] = None) -> str:
    return path or os.environ.get(_STATE_ENV) or workspace_store_path(
        "jarvis_federation.json"
    )


def _load(path: Optional[str] = None) -> Dict[str, Any]:
    state = load_json_state(_state_path(path), lambda: {})
    if not isinstance(state, dict):
        state = {}
    state.setdefault("peers", [])
    state.setdefault("negotiations", [])
    return state


def _save(state: Dict[str, Any], path: Optional[str] = None) -> None:
    atomic_write_json(_state_path(path), state)


# ─── A2A 协议面（SDK 唯一权威） ───────────────────────────────────


def _sdk_types():
    try:
        from a2a import types as a2a_types
    except Exception as exc:  # fail-closed，不回落手写 schema
        raise FederationError(
            "a2a_sdk_unavailable", "A2A 协议核心不可用，谈事面停用"
        ) from exc
    return a2a_types


def build_agent_card(base_url: str) -> Dict[str, Any]:
    """Jarvis 自己的 Agent Card（公开发现面，不含任何凭证/内部数据）。"""
    from google.protobuf.json_format import MessageToDict

    t = _sdk_types()
    base = str(base_url or "").rstrip("/")
    card = t.AgentCard(
        name="Jarvis",
        description=(
            "Jarvis AI employee platform. External agents may propose "
            "tasks; every outbound/inbound negotiation requires human "
            "approval before execution."
        ),
        version="2.0.2",
        capabilities=t.AgentCapabilities(
            streaming=False, push_notifications=False
        ),
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[
            t.AgentSkill(
                id="negotiate-task",
                name="Negotiate task",
                description=(
                    "Propose a task or quote negotiation; a human approves "
                    "before Jarvis acts or replies."
                ),
                tags=["negotiation", "approval-gated"],
            )
        ],
        supported_interfaces=[
            t.AgentInterface(
                url=f"{base}/v1/federation/inbound",
                protocol_binding="JSONRPC",
                protocol_version="1.0",
            )
        ],
    )
    return MessageToDict(card)


def _validate_peer_url(raw: str, *, what: str) -> str:
    try:
        parsed = parse_absolute_url(raw, allowed_schemes=("https", "http"))
    except UrlParseError as exc:
        raise FederationError("bad_url", f"{what} 不是合法 URL") from exc
    if parsed.scheme == "http" and parsed.host_ascii not in _LOOPBACK_HOSTS:
        raise FederationError(
            "bad_url", f"{what} 必须用 https（http 只许本机 loopback）"
        )
    return raw


def parse_agent_card(payload: Any) -> Dict[str, Any]:
    """解析并校验对端 Agent Card；协议形态只认 SDK，非法 fail-closed。"""
    from google.protobuf.json_format import MessageToDict, ParseDict, ParseError

    t = _sdk_types()
    if not isinstance(payload, dict):
        raise FederationError("bad_card", "Agent Card 不是 JSON 对象")
    try:
        card = ParseDict(payload, t.AgentCard())
    except (ParseError, ValueError, TypeError) as exc:
        raise FederationError("bad_card", "Agent Card 不符合 A2A 协议") from exc
    if not str(card.name or "").strip():
        raise FederationError("bad_card", "Agent Card 缺 name")
    interface_url = ""
    for iface in card.supported_interfaces:
        if str(iface.protocol_binding or "").upper() == "JSONRPC" and iface.url:
            interface_url = _validate_peer_url(
                str(iface.url), what="对端接口地址"
            )
            break
    if not interface_url:
        raise FederationError(
            "bad_card", "Agent Card 没有可用的 JSONRPC 接口地址"
        )
    return {
        "name": str(card.name),
        "description": str(card.description or ""),
        "version": str(card.version or ""),
        "interface_url": interface_url,
        "skills": [
            {"id": str(s.id), "name": str(s.name)} for s in card.skills
        ],
        "card": MessageToDict(card),
    }


# ─── 对端登记 ─────────────────────────────────────────────────────


def _fetch_card(card_url: str) -> Dict[str, Any]:
    import httpx

    try:
        with httpx.Client(timeout=10.0, follow_redirects=False) as client:
            resp = client.get(
                card_url, headers={"Accept": "application/json"}
            )
    except Exception as exc:
        raise FederationError(
            "peer_unreachable", "拉不到对端 Agent Card"
        ) from exc
    if resp.status_code != 200:
        raise FederationError(
            "peer_unreachable",
            f"对端 Agent Card 返回 {resp.status_code}",
        )
    if len(resp.content) > _MAX_CARD_BYTES:
        raise FederationError("bad_card", "Agent Card 过大")
    try:
        payload = resp.json()
    except Exception as exc:
        raise FederationError("bad_card", "Agent Card 不是 JSON") from exc
    return parse_agent_card(payload)


def register_peer(
    card_url: str,
    *,
    space_id: str,
    owner: str,
    fetcher: Optional[Callable[[str], Dict[str, Any]]] = None,
    path: Optional[str] = None,
) -> Dict[str, Any]:
    """登记外部 AI 对端：拉卡验卡、绑 Space、发入站令牌（明文只回一次）。"""
    card_url = _validate_peer_url(str(card_url or ""), what="Agent Card 地址")
    parsed = (fetcher or _fetch_card)(card_url)
    token = secrets.token_urlsafe(32)
    peer = {
        "id": prefixed_id("peer", 12),
        "name": parsed["name"],
        "description": parsed["description"],
        "version": parsed["version"],
        "card_url": card_url,
        "interface_url": parsed["interface_url"],
        "skills": parsed["skills"],
        "space_id": str(space_id or ""),
        "owner": str(owner or ""),
        "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
        "created_at": time.time(),
    }
    with _LOCK:
        state = _load(path)
        state["peers"].append(peer)
        _save(state, path)
    public = {k: v for k, v in peer.items() if k != "token_sha256"}
    # 入站令牌明文只在登记时回一次，落盘只有摘要。
    public["inbound_token"] = token
    return public


def list_peers(
    *, space_id: Optional[str] = "", path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """space_id=None 为根账号全部空间视图；"" 只看 legacy 全局对端。"""
    with _LOCK:
        peers = list(_load(path)["peers"])
    if space_id is not None:
        peers = [p for p in peers if p.get("space_id") == space_id]
    return [
        {k: v for k, v in p.items() if k != "token_sha256"} for p in peers
    ]


def _find_peer(state: Dict[str, Any], peer_id: str) -> Optional[Dict[str, Any]]:
    for peer in state["peers"]:
        if peer.get("id") == peer_id:
            return peer
    return None


# ─── 谈事：出站先审批，批准才发 ───────────────────────────────────


def propose_message(
    peer_id: str,
    text: str,
    *,
    space_id: str,
    submitted_by: str,
    owner: str,
    path: Optional[str] = None,
) -> Dict[str, Any]:
    """向外部 AI 谈事的第一步：只建审批待办，绝不直接发出。"""
    text = str(text or "").strip()
    if not text or len(text) > _MAX_TEXT:
        raise FederationError("bad_text", "谈事内容为空或过长")
    with _LOCK:
        state = _load(path)
        peer = _find_peer(state, peer_id)
        # 跨 Space 对端中性不存在，不泄漏他 Space 对端信息。
        if peer is None or peer.get("space_id") != str(space_id or ""):
            raise FederationError("peer_not_found", "对端不存在")
        negotiation = {
            "id": prefixed_id("neg", 12),
            "peer_id": peer_id,
            "peer_name": peer.get("name", ""),
            "direction": "outbound",
            "space_id": str(space_id or ""),
            "text": text,
            "status": "pending_approval",
            "approval_id": "",
            "task_id": "",
            "error": "",
            "created_at": time.time(),
            "updated_at": time.time(),
        }
        state["negotiations"].append(negotiation)
        _save(state, path)

    from src.gateway.decision_approval import create_decision_approval

    created = create_decision_approval(
        title=f"向外部 AI「{peer.get('name', '')}」发送谈事消息",
        operation="federation.external_send",
        reason=(
            "对外发送永远审批。批准后才会把下面内容发给对端 AI：\n"
            + text[:500]
        ),
        submitted_by=submitted_by,
        owner_account_id=owner,
        def_id="jarvis-federation-send",
        extra_inputs={
            "negotiation_id": negotiation["id"],
            "peer_id": peer_id,
        },
        space_id=str(space_id or ""),
    )
    with _LOCK:
        state = _load(path)
        for row in state["negotiations"]:
            if row.get("id") == negotiation["id"]:
                row["approval_id"] = created["approval_id"]
                row["updated_at"] = time.time()
                negotiation = dict(row)
        _save(state, path)
    return negotiation


def _send_jsonrpc(interface_url: str, envelope: Dict[str, Any]) -> Dict[str, Any]:
    import httpx

    with httpx.Client(timeout=30.0, follow_redirects=False) as client:
        resp = client.post(
            interface_url,
            json=envelope,
            headers={"A2A-Version": "1.0"},
        )
    if resp.status_code != 200:
        raise FederationError(
            "peer_error", f"对端返回 {resp.status_code}"
        )
    try:
        return resp.json()
    except Exception as exc:
        raise FederationError("peer_error", "对端响应不是 JSON") from exc


def dispatch_approved(
    negotiation_id: str,
    *,
    sender: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None,
    path: Optional[str] = None,
) -> Dict[str, Any]:
    """批准后真正发出；未批准/已拒绝一律拒绝发送（fail-closed）。"""
    from google.protobuf.json_format import MessageToDict

    with _LOCK:
        state = _load(path)
        row = next(
            (r for r in state["negotiations"] if r.get("id") == negotiation_id),
            None,
        )
        if row is None:
            raise FederationError("negotiation_not_found", "谈事记录不存在")
        if row.get("status") == "sent":
            return dict(row)
        peer = _find_peer(state, str(row.get("peer_id") or ""))
        negotiation = dict(row)
    if peer is None:
        raise FederationError("peer_not_found", "对端不存在")

    from src.gateway.decision_approval import decision_status

    approval = decision_status(str(negotiation.get("approval_id") or ""))
    status = str((approval or {}).get("status") or "")
    if status != "approved":
        raise FederationError(
            "not_approved",
            f"审批未通过（当前 {status or '未知'}），不发送",
        )

    t = _sdk_types()
    request = t.SendMessageRequest(
        message=t.Message(
            message_id=negotiation["id"],
            role=t.Role.ROLE_USER,
            parts=[t.Part(text=str(negotiation.get("text") or ""))],
        )
    )
    envelope = {
        "jsonrpc": "2.0",
        "id": negotiation["id"],
        "method": "message/send",
        "params": MessageToDict(request),
    }
    try:
        response = (sender or _send_jsonrpc)(
            str(peer["interface_url"]), envelope
        )
    except FederationError:
        raise
    except Exception as exc:
        raise FederationError("peer_error", "发送到对端失败") from exc
    if isinstance(response, dict) and response.get("error"):
        raise FederationError("peer_error", "对端拒绝了这条消息")
    result = (response or {}).get("result") or {}
    task = result.get("task") or result
    task_id = str(task.get("id") or "") if isinstance(task, dict) else ""

    with _LOCK:
        state = _load(path)
        for row in state["negotiations"]:
            if row.get("id") == negotiation_id:
                row["status"] = "sent"
                row["task_id"] = task_id
                row["updated_at"] = time.time()
                negotiation = dict(row)
        _save(state, path)
    return negotiation


# ─── 谈事：入站只登记待批，绝不自动执行 ───────────────────────────


def receive_inbound(
    token: str,
    payload: Any,
    *,
    path: Optional[str] = None,
) -> Dict[str, Any]:
    """外部 AI 发来的谈事请求：验令牌、验协议、建审批待办，不执行。"""
    from google.protobuf.json_format import ParseDict, ParseError

    digest = hashlib.sha256(str(token or "").encode()).hexdigest()
    with _LOCK:
        state = _load(path)
        peer = next(
            (
                p
                for p in state["peers"]
                if hmac.compare_digest(
                    str(p.get("token_sha256") or ""), digest
                )
            ),
            None,
        )
    if peer is None:
        raise FederationError("unauthorized", "入站令牌无效")

    t = _sdk_types()
    params = payload.get("params") if isinstance(payload, dict) else None
    if not isinstance(params, dict):
        raise FederationError("bad_request", "入站请求缺 params")
    try:
        request = ParseDict(params, t.SendMessageRequest())
    except (ParseError, ValueError, TypeError) as exc:
        raise FederationError(
            "bad_request", "入站请求不符合 A2A 协议"
        ) from exc
    text = "\n".join(
        str(part.text) for part in request.message.parts if part.text
    ).strip()[:_MAX_TEXT]
    if not text:
        raise FederationError("bad_request", "入站请求没有文本内容")

    negotiation = {
        "id": prefixed_id("neg", 12),
        "peer_id": peer["id"],
        "peer_name": peer.get("name", ""),
        "direction": "inbound",
        "space_id": str(peer.get("space_id") or ""),
        "text": text,
        "status": "inbound_pending_approval",
        "approval_id": "",
        "task_id": str(request.message.task_id or ""),
        "error": "",
        "created_at": time.time(),
        "updated_at": time.time(),
    }
    with _LOCK:
        state = _load(path)
        state["negotiations"].append(negotiation)
        _save(state, path)

    from src.gateway.decision_approval import create_decision_approval

    created = create_decision_approval(
        title=f"外部 AI「{peer.get('name', '')}」发来谈事请求",
        operation="federation.inbound_request",
        reason=(
            "外部 AI 请求已登记，未执行。批准后由 Jarvis 员工处理并回复：\n"
            + text[:500]
        ),
        submitted_by=str(peer.get("owner") or ""),
        owner_account_id=str(peer.get("owner") or ""),
        def_id="jarvis-federation-inbound",
        extra_inputs={
            "negotiation_id": negotiation["id"],
            "peer_id": peer["id"],
        },
        space_id=str(peer.get("space_id") or ""),
    )
    with _LOCK:
        state = _load(path)
        for row in state["negotiations"]:
            if row.get("id") == negotiation["id"]:
                row["approval_id"] = created["approval_id"]
                row["updated_at"] = time.time()
        _save(state, path)
    return {
        "status": "pending_approval",
        "negotiation_id": negotiation["id"],
        "approval_id": created["approval_id"],
    }


def list_negotiations(
    *, space_id: Optional[str] = "", path: Optional[str] = None
) -> List[Dict[str, Any]]:
    with _LOCK:
        rows = list(_load(path)["negotiations"])
    if space_id is not None:
        rows = [r for r in rows if r.get("space_id") == space_id]
    return rows[-100:]


def federation_status(
    *, space_id: Optional[str] = "", path: Optional[str] = None
) -> Dict[str, Any]:
    """前端状态面：只给计数，不摊对端名单/谈事原文。"""
    peers = list_peers(space_id=space_id, path=path)
    rows = list_negotiations(space_id=space_id, path=path)
    return {
        "peers": len(peers),
        "negotiations": len(rows),
        "pending_approval": sum(
            1 for r in rows if "pending" in str(r.get("status") or "")
        ),
        "sent": sum(1 for r in rows if r.get("status") == "sent"),
        "protocol": "A2A 1.0 (a2a-sdk)",
        "approval_gated": True,
    }
