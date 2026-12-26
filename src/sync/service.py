"""同步编排：构建本机 bundle、合并对端 bundle、与对端网关完成一轮双向同步。

协议（对端端点，配对令牌 HMAC 证明 + X25519/AES-GCM 信封，
见 transport.py；明文 Bearer 与明文 bundle 一律拒绝）：
- ``GET  /v1/sync/peer/bundle``    → 对端以信封返回它的 bundle；
- ``GET  /v1/sync/peer/handshake`` → 对端临时公钥（推包前握手）；
- ``POST /v1/sync/peer/bundle``    → 对端解封合并我方 bundle，
  以信封返回报告。

一轮同步 = 先拉后推：拉到的先合并进本地，再把本地全量（按对端水位增量）
推给对端合并。两边最终收敛；冲突各自留痕。同步总开关默认关，关着时
编排层直接拒绝运行（端点层同样拒绝）。
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from typing import Any, Dict, Optional

from . import state as sync_state
from .adapters import KINDS, SyncAdapter
from .engine import build_bundle, bundle_sha, merge_bundle

_TIMEOUT_SECONDS = 30


def sync_status(owner: str) -> Dict[str, Any]:
    state = sync_state.load_state()
    # 离线队列计数：任务台账即唯一队列真相，pending 即排队待同步/
    # 待执行；台账不可用时如实报 null，不造假数、不拖垮状态面。
    try:
        from ..gateway.space_guard import (
            viewer_visible_space_ids_for_principal)
        from ..gateway.task_ledger import get_task_ledger

        offline_queue: Optional[Dict[str, int]] = (
            get_task_ledger().offline_queue_counts(
                owner,
                visible_space_ids=viewer_visible_space_ids_for_principal(
                    owner)))
    except Exception:  # noqa: BLE001 - 状态面降级
        offline_queue = None
    return {
        "enabled": bool(state.get("enabled")),
        "node_id": state.get("node_id"),
        "owner": owner,
        "peers": [
            {
                "name": p.get("name"),
                "base_url": p.get("base_url"),
                "last_sync_at": p.get("last_sync_at") or "",
                "has_token": bool(p.get("token") or p.get("token_wrapped")),
                "token_storage": (
                    "wrapped" if p.get("token_wrapped")
                    else "plaintext-legacy" if p.get("token") else "none"),
            }
            for p in state.get("peers") or []
        ],
        "pairing_tokens_issued": len(state.get("pairing_token_hashes") or []),
        "merge_engine": "pycrdt (Yrs CRDT)",
        "transport": "x25519-hkdf-aes256gcm",
        "plaintext_token_peers": sum(
            1 for p in state.get("peers") or []
            if p.get("token") and not p.get("token_wrapped")),
        "tracked_entities": len(state.get("crdt_docs") or {}),
        "offline_queue": offline_queue,
        "recent_conflicts": sync_state.read_conflicts(10),
    }


def build_local_bundle(owner: str, since: str = "", *, adapter: Optional[SyncAdapter] = None) -> Dict[str, Any]:
    adapter = adapter or SyncAdapter(owner)
    state = sync_state.load_state()
    entities = []
    errors: Dict[str, str] = {}
    for kind in KINDS:
        try:
            entities.extend(adapter.collect(kind, since))
        except Exception as exc:  # noqa: BLE001 - 单类失败降级上报，不拖垮整包
            errors[kind] = f"{type(exc).__name__}"
    bundle = build_bundle(state.get("node_id") or "", owner, entities)
    if errors:
        # collect_errors 必须在验签范围内：追加后重算 bundle_sha，
        # 否则拉取方 verify_bundle 必拒整包（单类降级变全包失败）。
        bundle["collect_errors"] = errors
        bundle["bundle_sha256"] = bundle_sha(bundle)
    adapter.flush_docs()
    return bundle


def apply_remote_bundle(bundle: Dict[str, Any], owner: str, *, adapter: Optional[SyncAdapter] = None) -> Dict[str, Any]:
    # 隔离：bundle 归属必须与本地同步归属一致。配对是同一用户两台
    # 设备之间的事；归属不符的包（串账号/串 Space 数据）整包拒绝，
    # 绝不合并进本地 owner 的 store。
    if str(bundle.get("owner") or "") != str(owner or ""):
        raise ValueError("同步包归属与本机同步账号不一致，已拒绝合并")
    adapter = adapter or SyncAdapter(owner)
    try:
        return merge_bundle(
            bundle, adapter, conflict_logger=sync_state.log_conflict,
            expected_owner=owner,
        )
    finally:
        adapter.flush_docs()


def _validate_base_url(base: str) -> str:
    """对端地址校验：只认 http/https、无内嵌凭据/片段。

    http 局域网地址可接受——数据与令牌都走加密信封（transport.py），
    明文上网的只有临时公钥与 HMAC 证明；https 同样走信封（双层）。
    形状判定归 url_parse 权威：空 userinfo/坏端口/反斜杠/制表
    剥离此前 urlparse 全照收（url-sweep）。
    """
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(
            str(base or "").strip(), allowed_schemes=("http", "https"))
    except UrlParseError:
        raise RuntimeError("对端地址必须是 http/https 链接") from None
    if parsed.has_userinfo:
        raise RuntimeError("对端地址里不能带用户名或密码")
    if parsed.has_fragment:
        raise RuntimeError("对端地址不能带 # 片段")
    return str(base).strip().rstrip("/")


class _SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    """重定向只许同源：urllib 默认把全部请求头（含 HMAC 证明头）
    原样带到跨源目标，对端 302 即可把证明头送去任意主机。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from src.common.url_parse import UrlParseError, parse_absolute_url
        from urllib.parse import urljoin

        target = urljoin(req.full_url, newurl)
        try:
            old = parse_absolute_url(req.full_url,
                                     allowed_schemes=("http", "https"))
            new = parse_absolute_url(target,
                                     allowed_schemes=("http", "https"))
        except UrlParseError:
            return None
        if new.origin != old.origin or new.has_userinfo:
            return None
        return super().redirect_request(req, fp, code, msg, headers, target)


def _http_raw(method: str, url: str, headers: Dict[str, str],
              payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    for name, value in headers.items():
        request.add_header(name, value)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        opener = urllib.request.build_opener(_SameOriginRedirect())
        with opener.open(request, timeout=_TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"对端返回 HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise RuntimeError("连不上对端设备（请确认对端已开机、地址正确）") from exc


def _peer_pull(base: str, client) -> Dict[str, Any]:
    path = "/v1/sync/peer/bundle"
    envelope = _http_raw(
        "GET", f"{base}{path}", client.proof_headers("GET", path))
    try:
        return client.open_response("GET", path, envelope)
    except Exception as exc:
        raise RuntimeError(f"对端同步信封解不开：{exc}") from exc


def _peer_push(base: str, client, bundle: Dict[str, Any]) -> Dict[str, Any]:
    from .transport import seal_request

    hs_path = "/v1/sync/peer/handshake"
    handshake = _http_raw(
        "GET", f"{base}{hs_path}", client.proof_headers("GET", hs_path))
    path = "/v1/sync/peer/bundle"
    envelope = seal_request(
        client, str(handshake.get("pub") or ""), "POST", path,
        {"bundle": bundle})
    envelope["handshake_id"] = str(handshake.get("handshake_id") or "")
    response = _http_raw(
        "POST", f"{base}{path}", client.proof_headers("POST", path),
        envelope)
    try:
        return client.open_response("POST", path, response)
    except Exception as exc:
        raise RuntimeError(f"对端同步信封解不开：{exc}") from exc


def sync_with_peer(peer_name: str, owner: str, *, adapter: Optional[SyncAdapter] = None) -> Dict[str, Any]:
    """与一个已配对设备完成一轮双向同步（拉 → 合并 → 推 → 对端合并）。"""
    state = sync_state.load_state()
    if not state.get("enabled"):
        raise RuntimeError("多端同步还没开启（默认关），请先开启再同步")
    peer = sync_state.get_peer(peer_name)
    if peer is None:
        raise RuntimeError(f"没有名为「{peer_name}」的已配对设备")
    base = _validate_base_url(str(peer.get("base_url") or ""))
    try:
        token = sync_state.peer_token(peer)
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc
    if not base or not token:
        raise RuntimeError("这个设备的地址或配对令牌不完整")

    adapter = adapter or SyncAdapter(owner)

    # 增量口径：按内容哈希，不按墙钟时间。水位（watermark）若按打包时刻
    # 与实体 updated_at 比较，两台设备时钟不一致时旧时间戳的修改会被漏掉
    # （双网关演练实测踩中）。改为：本机记下上次成功推给对端的
    # {kind:id: sha256}，只推变化了的实体；拉取方向由合并引擎的
    # identical 判定天然幂等。断线时哈希表不更新，下轮自动续传。
    from .transport import ClientSession

    client = ClientSession(token)
    pulled = _peer_pull(base, client)
    remote_bundle = pulled.get("bundle") or {}
    pull_report = apply_remote_bundle(remote_bundle, owner, adapter=adapter)

    local_bundle = build_local_bundle(owner, "", adapter=adapter)
    sent_shas = dict(peer.get("sent_shas") or {})
    changed = []
    current_shas: Dict[str, str] = {}
    for entity in local_bundle.get("entities") or []:
        key = f"{entity.get('kind')}:{entity.get('id')}"
        # delta 口径含 CRDT Doc 哈希：payload 没变但 Doc 吸收了对端
        # 操作时也要推，否则对端因果账本缺口（后续并发判定失真）。
        crdt_hash = hashlib.sha256(
            str(entity.get("crdt") or "").encode("ascii")).hexdigest()[:16]
        sha = ("deleted" if entity.get("deleted")
               else str(entity.get("sha256") or "")) + ":" + crdt_hash
        current_shas[key] = sha
        if sent_shas.get(key) != sha:
            changed.append(entity)
    push_bundle = dict(local_bundle)
    push_bundle["entities"] = changed
    push_bundle["bundle_sha256"] = bundle_sha(push_bundle)
    pushed = _peer_push(base, client, push_bundle)
    push_report = pushed.get("report") or {}

    from datetime import datetime

    sync_state.update_peer(
        peer_name,
        last_sync_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        sent_shas=current_shas,
    )
    return {
        "peer": peer_name,
        "pulled_from_node": remote_bundle.get("node_id") or "",
        "pull_report": pull_report,
        "push_report": push_report,
        "collect_errors": local_bundle.get("collect_errors") or {},
    }
