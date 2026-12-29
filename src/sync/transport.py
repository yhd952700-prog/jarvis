"""同步传输加密信封：X25519 临时密钥交换 + AES-256-GCM。

成熟核心只用已锁 ``cryptography``（Apache-2.0/BSD），不自研密码学：
每轮请求双方各生成临时 X25519 密钥对，共享秘密经 HKDF-SHA256 派生
AES-256-GCM 密钥，bundle/报告 JSON 只以密文上网——局域网 http 也
不传明文数据、不传明文配对令牌。

认证：发起方用 ``HMAC-SHA256(key=SHA256(配对令牌), msg=方法|路径|
时间戳|nonce|发起方公钥)`` 证明持有令牌；接收方本机只存令牌哈希，
正好以哈希为 HMAC 密钥逐个常数时间比对——令牌明文永不上网、
接收方也不必落盘明文令牌。时间戳窗口 ±300 秒防重放（合并本身
幂等，重放至多重复合并同一包）。

信封形状（JSON）：``{v, pub, ts, nonce, proof?, ct}``，ct 为
base64(nonce12 || AES-GCM 密文+tag)，AAD 绑定方向/方法/路径/双方
公钥，换包/串方向/篡改一律解封失败（fail-closed）。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Dict
from src.common.base64_codec import b64_decode
from src.common.atomic_value import strict_json_loads
from src.common.sync_value import (
    MAX_CT_B64, envelope_parts, finite_clock_or_none, label_or_none,
    path_or_none)
from src.common.token_value import token_text_or_none

ENVELOPE_VERSION = 1
MAX_CLOCK_SKEW_SECONDS = 300
_INFO = b"jarvis-sync-transport-v1"


class TransportError(ValueError):
    """信封/证明不合格：调用方一律拒绝，不降级明文。"""


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unb64(text: Any, what: str, limit: int = MAX_CT_B64) -> bytes:
    # exact str + 有界：子类 strip/encode 钩子与巨串整段解码此前
    # 照收（transport-check）。
    if type(text) is not str or not text or len(text) > limit:
        raise TransportError(f"同步信封 {what} 不是合法 base64")
    try:
        return b64_decode(text)
    except Exception as exc:
        raise TransportError(f"同步信封 {what} 不是合法 base64") from exc


def token_hash(token: str) -> str:
    judged = token_text_or_none(token)
    if judged is None:
        raise TransportError("配对令牌形状不合格")
    return hashlib.sha256(judged.encode("utf-8")).hexdigest()


_PROOF_MATERIAL_CHARS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    "0123456789+/=_-")


def _proof_material(value: Any) -> bool:
    # Nonce / X25519 public key are cryptographic material, not
    # identity labels: the secret-shaped label judgement refused
    # ~2% of random public keys, so proof intermittently raised
    # "incomplete" for a well-formed handshake (ci43).  Exact
    # bounded base64/hex charset only; the HMAC itself is the
    # authentication judgement.
    return type(value) is str and 0 < len(value) <= 4096 \
        and all(ch in _PROOF_MATERIAL_CHARS for ch in value)


def _proof_message(method: str, path: str, ts: int, nonce: str,
                   client_pub_b64: str) -> bytes:
    judged_method = label_or_none(method, 16)
    judged_path = path_or_none(path, 2048)
    if judged_method is None or judged_path is None \
            or type(ts) is not int \
            or not _proof_material(nonce) \
            or not _proof_material(client_pub_b64):
        raise TransportError("同步证明不完整")
    return "|".join(
        [judged_method.upper(), judged_path, str(ts), nonce, client_pub_b64]
    ).encode("utf-8")


def make_proof(token: str, method: str, path: str, ts: int, nonce: str,
               client_pub_b64: str) -> str:
    key = bytes.fromhex(token_hash(token))
    mac = hmac.new(
        key, _proof_message(method, path, ts, nonce, client_pub_b64),
        hashlib.sha256)
    return mac.hexdigest()


def verify_proof(token_hashes, method: str, path: str, ts: Any,
                 nonce: str, client_pub_b64: str, proof: str,
                 *, now: float | None = None) -> None:
    """验发起方证明；任一不合格抛 TransportError（不区分细节给对端）。"""
    # exact 形状（transport-check）：evil str strip() 造当前时间戳、
    # evil list 迭代造哈希、存量哈希表无界逐个 HMAC（2 万条数秒）
    # 此前照收。HTTP 头恒为字符串：有界十进制与 int 同判。
    if type(ts) is str and 0 < len(ts) <= 20 and ts.isascii() \
            and ts.isdigit():
        ts = int(ts)
    if type(ts) is not int:
        raise TransportError("同步证明时间戳不合格")
    ts_int = ts
    current = finite_clock_or_none(time.time() if now is None else now)
    if current is None or abs(current - ts_int) > MAX_CLOCK_SKEW_SECONDS:
        raise TransportError("同步证明已过期（两台设备时钟差过大？）")
    if not all(type(v) is str and v and len(v) <= 4096
               for v in (nonce, client_pub_b64, proof)):
        raise TransportError("同步证明不完整")
    message = _proof_message(method, path, ts_int, nonce, client_pub_b64)
    if type(token_hashes) not in (list, tuple) \
            or len(token_hashes) > 1024:
        raise TransportError("配对令牌不对")
    for stored in token_hashes:
        try:
            key = bytes.fromhex(stored) \
                if type(stored) is str and len(stored) == 64 else b''
            if len(key) != 32:
                continue
        except ValueError:
            continue
        expected = hmac.new(key, message, hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected, proof):
            return
    raise TransportError("配对令牌不对")


def _new_keypair():
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey,
    )
    from cryptography.hazmat.primitives.serialization import (
        Encoding, PublicFormat,
    )

    private = X25519PrivateKey.generate()
    public_raw = private.public_key().public_bytes(
        Encoding.Raw, PublicFormat.Raw)
    return private, public_raw


def _derive_key(private, peer_pub_raw: bytes,
                client_pub_raw: bytes, server_pub_raw: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PublicKey,
    )
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    if len(peer_pub_raw) != 32:
        raise TransportError("同步信封公钥长度不合格")
    try:
        shared = private.exchange(X25519PublicKey.from_public_bytes(peer_pub_raw))
    except Exception as exc:
        raise TransportError("同步密钥交换失败") from exc
    return HKDF(
        algorithm=hashes.SHA256(), length=32,
        salt=client_pub_raw + server_pub_raw, info=_INFO,
    ).derive(shared)


def _aad(direction: str, method: str, path: str,
         client_pub_b64: str, server_pub_b64: str) -> bytes:
    judged_method = label_or_none(method, 16)
    judged_path = path_or_none(path, 2048)
    if judged_method is None or judged_path is None:
        raise TransportError("同步信封形状不合格")
    return "|".join(
        [_INFO.decode(), direction, judged_method.upper(), judged_path,
         client_pub_b64, server_pub_b64]).encode("utf-8")


def _seal(key: bytes, payload: Dict[str, Any], aad: bytes) -> str:
    # exact dict + 严格 JSON（transport-check）：evil dict、NaN/inf
    # 此前照封出对端严格解析必拒的信封；超对端密文上限同拒。
    if type(payload) is not dict or type(key) is not bytes \
            or len(key) != 32:
        raise TransportError("同步信封明文形状不合格")
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    try:
        plain = json.dumps(
            payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise TransportError("同步信封明文形状不合格") from exc
    nonce = secrets.token_bytes(12)
    ct = _b64(nonce + AESGCM(key).encrypt(nonce, plain, aad))
    if len(ct) > MAX_CT_B64:
        raise TransportError("同步信封明文太大")
    return ct


def _open(key: bytes, ct_b64: str, aad: bytes) -> Dict[str, Any]:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    blob = _unb64(ct_b64, "ct")
    if len(blob) < 12 + 16:
        raise TransportError("同步信封密文太短")
    try:
        plain = AESGCM(key).decrypt(blob[:12], blob[12:], aad)
    except InvalidTag as exc:
        raise TransportError("同步信封解封失败（篡改或密钥不对）") from exc
    # 严格 JSON（atomic_value 唯一权威）：重复键 last-wins、NaN、
    # 1e999 inf、深嵌套此前照收（transport-check）。
    try:
        text = plain.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TransportError("同步信封明文不是 JSON") from exc
    ok, data = strict_json_loads(text)
    if not ok or type(data) is not dict:
        raise TransportError("同步信封明文不是 JSON")
    # 深度封顶 100（与 atomic_value JSON 口径一致）：500 深嵌套
    # 此前照收，下游递归合并必崩。
    stack = [(data, 0)]
    while stack:
        node, depth = stack.pop()
        if depth > 100:
            raise TransportError("同步信封明文不是 JSON")
        if type(node) is dict:
            stack.extend((v, depth + 1) for v in node.values())
        elif type(node) is list:
            stack.extend((v, depth + 1) for v in node)
    return data


class ClientSession:
    """发起方一轮会话：一把临时私钥贯穿拉/推两个请求各自的信封。"""

    def __init__(self, token: str) -> None:
        judged = token_text_or_none(token)
        if judged is None:
            raise TransportError("配对令牌不能为空")
        self._token = judged
        self._private, self._pub_raw = _new_keypair()
        self.pub_b64 = _b64(self._pub_raw)

    def proof_headers(self, method: str, path: str) -> Dict[str, str]:
        ts = int(time.time())
        nonce = secrets.token_hex(16)
        return {
            "X-Jarvis-Sync-Pub": self.pub_b64,
            "X-Jarvis-Sync-Ts": str(ts),
            "X-Jarvis-Sync-Nonce": nonce,
            "X-Jarvis-Sync-Proof": make_proof(
                self._token, method, path, ts, nonce, self.pub_b64),
        }

    def open_response(self, method: str, path: str,
                      envelope: Dict[str, Any]) -> Dict[str, Any]:
        parts = envelope_parts(envelope, ENVELOPE_VERSION)
        if parts is None:
            raise TransportError("同步信封形状不合格")
        server_pub_b64, ct_b64 = parts
        server_pub_raw = _unb64(server_pub_b64, "pub", 4096)
        key = _derive_key(
            self._private, server_pub_raw, self._pub_raw, server_pub_raw)
        return _open(key, ct_b64,
                     _aad("response", method, path,
                          self.pub_b64, server_pub_b64))


def seal_response(client_pub_b64: str, method: str, path: str,
                  payload: Dict[str, Any]) -> Dict[str, Any]:
    """接收方回应信封：新临时密钥对，密钥由 client 公钥交换派生。"""
    client_pub_raw = _unb64(client_pub_b64, "pub", 4096)
    private, server_pub_raw = _new_keypair()
    key = _derive_key(private, client_pub_raw, client_pub_raw, server_pub_raw)
    server_pub_b64 = _b64(server_pub_raw)
    return {
        "v": ENVELOPE_VERSION,
        "pub": server_pub_b64,
        "ct": _seal(key, payload,
                    _aad("response", method, path,
                         client_pub_b64, server_pub_b64)),
    }


# ----------------------------------------------------------------------
# 请求方向（推 bundle）：接收方无静态公钥，两段式——
# 1) 发起方先 GET /peer/handshake（带证明）拿到接收方临时公钥+握手 id；
# 2) 发起方以该公钥封请求信封 POST，接收方凭握手 id 取回临时私钥解封。
# 握手私钥只存内存、单次使用、120 秒过期（见 gateway/sync.py）。
# ----------------------------------------------------------------------
def seal_request(client: ClientSession, server_pub_b64: str,
                 method: str, path: str,
                 payload: Dict[str, Any]) -> Dict[str, Any]:
    if type(client) is not ClientSession:
        raise TransportError("同步信封形状不合格")
    server_pub_raw = _unb64(server_pub_b64, "pub", 4096)
    key = _derive_key(
        client._private, server_pub_raw, client._pub_raw, server_pub_raw)
    return {
        "v": ENVELOPE_VERSION,
        "pub": client.pub_b64,
        "ct": _seal(key, payload,
                    _aad("request", method, path,
                         client.pub_b64, server_pub_b64)),
    }


class ServerHandshake:
    """接收方握手：临时私钥内存持有，解请求+封回应后即弃。"""

    def __init__(self) -> None:
        self._private, self._pub_raw = _new_keypair()
        self.pub_b64 = _b64(self._pub_raw)
        self.created_at = time.time()

    def open_request(self, method: str, path: str,
                     envelope: Dict[str, Any]) -> Dict[str, Any]:
        parts = envelope_parts(envelope, ENVELOPE_VERSION)
        if parts is None:
            raise TransportError("同步信封形状不合格")
        client_pub_b64, ct_b64 = parts
        client_pub_raw = _unb64(client_pub_b64, "pub", 4096)
        key = _derive_key(
            self._private, client_pub_raw, client_pub_raw, self._pub_raw)
        return _open(key, ct_b64,
                     _aad("request", method, path,
                          client_pub_b64, self.pub_b64))

    def seal_response(self, client_pub_b64: str, method: str, path: str,
                      payload: Dict[str, Any]) -> Dict[str, Any]:
        client_pub_raw = _unb64(client_pub_b64, "pub", 4096)
        key = _derive_key(
            self._private, client_pub_raw, client_pub_raw, self._pub_raw)
        return {
            "v": ENVELOPE_VERSION,
            "pub": self.pub_b64,
            "ct": _seal(key, payload,
                        _aad("response", method, path,
                             client_pub_b64, self.pub_b64)),
        }


__all__ = [
    "ENVELOPE_VERSION", "MAX_CLOCK_SKEW_SECONDS", "TransportError",
    "ClientSession", "ServerHandshake", "seal_request", "seal_response",
    "token_hash", "make_proof", "verify_proof",
]
