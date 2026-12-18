"""PWA Web Push（大升级第二季 V2c）：简报与提醒推到已安装的手机端。

口径（写死，不留模糊地带）：
* **默认关**：总开关 ``enabled`` 默认 False；关着时不发任何推送、
  订阅接口也拒绝登记（先开开关再订阅，顺序不许反）。
* **VAPID 密钥本地生成**：EC P-256 密钥对在本机数据目录生成，私钥
  文件 0600、绝不进 git/日志/接口响应；公钥（applicationServerKey）
  供浏览器订阅用，可以公开。
* **推送内容最小化**：提醒推送只写「贾维斯提醒 / 你有一条提醒到了」，
  简报推送只写「晨间简报 / 今日简报已生成」，**绝不带提醒标题、简报
  正文等敏感内容**——锁屏上谁都能看见通知栏，正文要打开应用才看得到。
* **协议走成熟实现**（2026-12-17 替换审计 16 类）：Web Push 加密
  （RFC 8291 aes128gcm）与 VAPID 签名（RFC 8292 ES256 JWT）默认走
  ``pywebpush`` / ``py-vapid``（MPL-2.0，未修改其源码）；旧手写实现
  保留一版作回退与影子对拍参照，``JARVIS_WEBPUSH_BACKEND=legacy``
  切回。接口、订阅格式、VAPID 密钥文件与最小化口径不变，用户无需
  重新订阅。
* 订阅按账号存（``<数据目录>/push/subscriptions.json``）；推送端点
  返回 404/410 的订阅视为已失效，发送时自动清除，不反复打死端点。
* **只发给归属账号**（P1 N3）：发送必须带 account，只发该账号的
  订阅；account 为空一律 fail-closed 不广播（只记日志，调用方台账
  记 ``skipped_no_account``），绝不退化成「全部订阅账号」。
* **endpoint 防 SSRF**（P1 N2）：只收 https + 443 端口 + 已知推送
  服务域名白名单（FCM / Mozilla / Apple / WNS），订阅登记与每次
  发送前都校验，含 DNS 解析结果校验（解析到私网/回环/链路本地/
  metadata 等非公网地址即拒绝，防 DNS rebinding 基本面）；发送
  请求不跟随重定向。不合规 endpoint 不保存、不发送。
"""

from __future__ import annotations

import base64
import ipaddress
import json
import logging
import os
import socket
import struct
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

logger = logging.getLogger("jarvis.webpush")

#: VAPID JWT 的 sub（RFC 8292 联系方式，非密钥）。真实联系邮箱不入仓：
#: 部署时用环境变量 ``JARVIS_VAPID_SUBJECT`` 注入（mailto: 或 https: URI，
#: 裸邮箱自动补 mailto:）；未设时用通用占位，推送功能不受影响，
#: 只是推送服务商联系不到运营者——正式部署应设置。
VAPID_SUBJECT_ENV = "JARVIS_VAPID_SUBJECT"
DEFAULT_VAPID_SUBJECT = "mailto:jarvis@example.com"
#: 兼容旧引用：默认值本身；生效值一律走 vapid_subject()。
VAPID_SUBJECT = DEFAULT_VAPID_SUBJECT


def vapid_subject() -> str:
    """当前生效的 VAPID sub：env 注入优先，未设/不合法回通用占位。"""
    raw = (os.environ.get(VAPID_SUBJECT_ENV) or "").strip()
    if not raw:
        return DEFAULT_VAPID_SUBJECT
    if raw.startswith(("mailto:", "https:")):
        return raw
    if "@" in raw and " " not in raw:
        return f"mailto:{raw}"
    logger.warning(
        "%s 取值不合法（须 mailto:/https: URI 或裸邮箱），按默认占位处理",
        VAPID_SUBJECT_ENV,
    )
    return DEFAULT_VAPID_SUBJECT


# --------------------------------------------------------------------------- #
# Push endpoint 防 SSRF 校验（P1 N2）
# --------------------------------------------------------------------------- #

#: 已知推送服务域名白名单：精确主机名，或以「.」开头的域名后缀。
#: 浏览器 PushManager.subscribe 给出的 endpoint 只会来自浏览器厂商的
#: 推送服务（Chrome/安卓=FCM、Firefox=Mozilla autopush、Safari=Apple、
#: Edge=WNS）；白名单之外的 https 地址一律不是合法推送端点，拒绝保存
#: 与发送，杜绝把带 VAPID 签名的 POST 打到任意内网/外部地址。
PUSH_ENDPOINT_ALLOWED_HOSTS = (
    "fcm.googleapis.com",  # Chrome / Android FCM
    "android.googleapis.com",  # 旧 GCM 端点
    "push.services.mozilla.com",  # Firefox autopush
    ".push.services.mozilla.com",
    ".push.apple.com",  # Safari / iOS（web.push.apple.com 等）
    ".notify.windows.com",  # Edge / Windows WNS
    ".wns.windows.com",
)


def _ip_is_public(ip_text: str) -> bool:
    """IP 是否为可路由公网地址（私网/回环/链路本地/metadata/保留/
    组播/未指定/CGNAT/文档段一律不算）。"""
    try:
        ip = ipaddress.ip_address(ip_text)
    except ValueError:
        return False
    # IPv4-mapped IPv6（::ffff:127.0.0.1）按内嵌 IPv4 判定。
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    return bool(
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _resolve_host_ips(host: str) -> List[str]:
    """解析主机名到 IP 列表（测试可 monkeypatch 本函数注入解析结果）。"""
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    return sorted({str(info[4][0]) for info in infos})


def _host_allowed(host: str) -> bool:
    for allowed in PUSH_ENDPOINT_ALLOWED_HOSTS:
        if allowed.startswith("."):
            if host.endswith(allowed):
                return True
        elif host == allowed:
            return True
    return False


def validate_push_endpoint(endpoint: str) -> str:
    """校验推送 endpoint，合法返回规范化 endpoint，不合法 raise ValueError。

    规则：仅 https；无 userinfo/fragment；端口只能缺省或 443；主机名
    必须在已知推送服务白名单内（IP 字面量、localhost、.local/.internal
    等天然不在白名单）；DNS 解析结果必须全部为公网 IP（任一解析到
    私网/回环/链路本地/metadata 即拒绝，防 rebinding 基本面）。解析
    失败同样拒绝——推送本就需要公网可达，解析不了的端点发不出去。
    """
    raw = str(endpoint or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme != "https":
        raise ValueError("推送 endpoint 只接受 https 地址。")
    if parsed.username or parsed.password:
        raise ValueError("推送 endpoint 不接受带账号密码的地址。")
    if parsed.fragment:
        raise ValueError("推送 endpoint 不接受带 fragment 的地址。")
    try:
        port = parsed.port
    except ValueError:
        raise ValueError("推送 endpoint 端口不合法。") from None
    if port not in (None, 443):
        raise ValueError("推送 endpoint 只接受 443 端口。")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValueError("推送 endpoint 缺少主机名。")
    try:
        host_ascii = host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        raise ValueError("推送 endpoint 主机名不合法。") from None
    # IP 字面量先判公网性（内网/metadata 地址在此明确拒绝），且 IP
    # 字面量不在域名白名单内，最终一律不收。
    try:
        ipaddress.ip_address(host_ascii)
    except ValueError:
        pass
    else:
        raise ValueError("推送 endpoint 只接受已知推送服务域名，不接受 IP 地址。")
    if not _host_allowed(host_ascii):
        raise ValueError("推送 endpoint 不是已知推送服务域名，已拒绝。")
    try:
        ips = _resolve_host_ips(host_ascii)
    except OSError:
        raise ValueError("推送 endpoint 域名无法解析，已拒绝。") from None
    if not ips or not all(_ip_is_public(ip) for ip in ips):
        raise ValueError("推送 endpoint 解析到非公网地址，已拒绝。")
    return raw


#: 推送正文（最小化口径，见模块说明；这两组文案是唯一允许的推送正文）。
REMINDER_PUSH = {"title": "贾维斯提醒", "body": "你有一条提醒到了，打开贾维斯查看。"}
BRIEFING_PUSH = {"title": "晨间简报", "body": "今日简报已生成，打开贾维斯查看。"}
TEST_PUSH = {"title": "贾维斯推送测试", "body": "推送通道已打通。"}

#: 推送加密后端开关：默认 pywebpush（成熟实现）；``legacy`` 回退旧
#: 手写 RFC 8291/8292 实现（保留一版，单维护者风险对冲，见替换审计
#: 16 类）。未知取值按默认处理并告警，绝不静默换路。
BACKEND_ENV = "JARVIS_WEBPUSH_BACKEND"
BACKEND_PYWEBPUSH = "pywebpush"
BACKEND_LEGACY = "legacy"

_backend_warned = False


def push_backend() -> str:
    """当前生效的加密后端（``pywebpush`` / ``legacy``）。

    pywebpush 未安装时如实告警并回退 legacy——推送不因缺依赖停摆，
    但回退绝不静默（日志 + status 的 backend 字段都可见）。
    """
    global _backend_warned
    raw = (os.environ.get(BACKEND_ENV) or "").strip().lower()
    if raw in (BACKEND_LEGACY, "handwritten", "old"):
        return BACKEND_LEGACY
    if raw not in ("", BACKEND_PYWEBPUSH, "new") and not _backend_warned:
        logger.warning(
            "%s 取值 %r 不认识，按默认 %s 处理", BACKEND_ENV, raw, BACKEND_PYWEBPUSH
        )
        _backend_warned = True
    try:
        import py_vapid  # noqa: F401
        import pywebpush  # noqa: F401
    except ImportError:
        if not _backend_warned:
            logger.warning(
                "pywebpush 未安装，推送加密回退 legacy 手写实现；"
                "装上 pywebpush 后自动切回，或设 %s=legacy 明确回退",
                BACKEND_ENV,
            )
            _backend_warned = True
        return BACKEND_LEGACY
    return BACKEND_PYWEBPUSH


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def push_dir() -> Path:
    from src.common.engines import data_dir

    return data_dir() / "push"


def _store_path() -> Path:
    return push_dir() / "subscriptions.json"


def _key_path() -> Path:
    return push_dir() / "vapid_private.pem"


# --------------------------------------------------------------------------- #
# VAPID 密钥（本地生成，私钥 0600）
# --------------------------------------------------------------------------- #


def _load_or_create_private_key():
    from cryptography.hazmat.primitives.asymmetric import ec

    path = _key_path()
    if path.is_file():
        from cryptography.hazmat.primitives import serialization

        try:
            os.chmod(path, 0o600)  # 存量私钥文件权限不对时收紧
        except OSError:
            pass
        return serialization.load_pem_private_key(path.read_bytes(), password=None)
    push_dir().mkdir(parents=True, exist_ok=True)
    key = ec.generate_private_key(ec.SECP256R1())
    from cryptography.hazmat.primitives import serialization

    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    # 先以 0600 落盘再写内容，避免窗口期被读。
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, pem)
    finally:
        os.close(fd)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    logger.info("已在本机生成 VAPID 密钥对（私钥仅存数据目录）")
    return key


def vapid_public_key() -> str:
    """applicationServerKey：EC 公钥未压缩点（65 字节）的 base64url。"""
    from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicNumbers

    numbers = _load_or_create_private_key().public_key().public_numbers()
    assert isinstance(numbers, EllipticCurvePublicNumbers)
    raw = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")
    return _b64url(raw)


def _vapid_jwt_legacy(audience: str) -> str:
    """旧手写 VAPID JWT（ES256）：aud=推送端点源，exp=+12h，sub=联系邮箱。

    保留一版作 ``legacy`` 回退与影子对拍参照；默认路径走 py-vapid。
    """
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec as ec_mod
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

    header = {"typ": "JWT", "alg": "ES256"}
    claims = {"aud": audience, "exp": int(time.time()) + 12 * 3600, "sub": vapid_subject()}
    signing_input = (
        _b64url(json.dumps(header, separators=(",", ":")).encode())
        + "."
        + _b64url(json.dumps(claims, separators=(",", ":")).encode())
    )
    key = _load_or_create_private_key()
    der = key.sign(signing_input.encode("ascii"), ec_mod.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    signature = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{signing_input}.{_b64url(signature)}"


#: 旧名别名：存量测试/演练按此名取 legacy JWT 对拍。
_vapid_jwt = _vapid_jwt_legacy


def _vapid_authorization(audience: str, backend: str) -> str:
    """Authorization 头（RFC 8292 ``vapid t=<JWT>, k=<公钥>``）。

    两路共用同一把本地 VAPID 密钥（私钥文件不变、公钥不变，存量订阅
    无需重订）；pywebpush 路径把已加载的私钥对象直接交给 py-vapid，
    绝不走其 ``from_file``（文件缺失时它会自动生成新密钥，会与
    ``vapid_public_key()`` 分叉）。
    """
    if backend == BACKEND_LEGACY:
        return f"vapid t={_vapid_jwt_legacy(audience)}, k={vapid_public_key()}"
    from py_vapid import Vapid

    headers = Vapid(private_key=_load_or_create_private_key()).sign(
        {
            "aud": audience,
            "exp": int(time.time()) + 12 * 3600,
            "sub": vapid_subject(),
        }
    )
    return str(headers["Authorization"])


# --------------------------------------------------------------------------- #
# RFC 8291 aes128gcm 负载加密（默认 pywebpush；legacy 手写保留一版回退）
# --------------------------------------------------------------------------- #


def _encrypt_payload_pywebpush(
    plaintext: bytes, endpoint: str, ua_public_b64: str, auth_b64: str
) -> bytes:
    """pywebpush 加密：WebPusher.encode 只做本地加密、不发请求。

    发送仍走本模块的 poster 缝（保 404/410 失效清理与演练注入语义），
    不用 pywebpush 的一键 send（它自带 requests 发送且非 2xx 抛错，
    会改掉既有状态码口径）。
    """
    from pywebpush import WebPusher

    encoded = WebPusher(
        {"endpoint": endpoint, "keys": {"p256dh": ua_public_b64, "auth": auth_b64}}
    ).encode(plaintext, content_encoding="aes128gcm")
    return bytes(encoded["body"])


def encrypt_payload(
    plaintext: bytes,
    ua_public_b64: str,
    auth_b64: str,
    endpoint: str = "https://push.invalid/",
) -> bytes:
    """把推送负载加密成 aes128gcm body（接收端用订阅密钥解）。

    后端由 ``push_backend()`` 决定；``endpoint`` 只供 pywebpush 构造
    订阅对象（encode 不访问该地址），发送路径传真实端点。
    """
    if push_backend() == BACKEND_LEGACY:
        return _encrypt_payload_legacy(plaintext, ua_public_b64, auth_b64)
    return _encrypt_payload_pywebpush(plaintext, endpoint, ua_public_b64, auth_b64)


def _encrypt_payload_legacy(plaintext: bytes, ua_public_b64: str, auth_b64: str) -> bytes:
    """旧手写 aes128gcm 加密（legacy 回退 + 影子对拍参照）。"""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    ua_public = _b64url_decode(ua_public_b64)
    auth_secret = _b64url_decode(auth_b64)
    ua_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_public)
    sender = ec.generate_private_key(ec.SECP256R1())
    sender_numbers = sender.public_key().public_numbers()
    sender_public = (
        b"\x04"
        + sender_numbers.x.to_bytes(32, "big")
        + sender_numbers.y.to_bytes(32, "big")
    )
    ecdh_secret = sender.exchange(ec.ECDH(), ua_key)

    def hkdf(salt: bytes, ikm: bytes, info: bytes, length: int) -> bytes:
        return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(ikm)

    # RFC 8291 §3.4：先以 auth_secret 为盐从 ECDH 秘密导出 IKM。
    ikm = hkdf(
        auth_secret,
        ecdh_secret,
        b"WebPush: info\x00" + ua_public + sender_public,
        32,
    )
    salt = os.urandom(16)
    cek = hkdf(salt, ikm, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = hkdf(salt, ikm, b"Content-Encoding: nonce\x00", 12)
    record_size = 4096
    # 单条记录：负载 + 0x02 结尾填充标记（最后一条记录）。
    ciphertext = AESGCM(cek).encrypt(nonce, plaintext + b"\x02", None)
    header = salt + struct.pack(">I", record_size) + bytes([len(sender_public)]) + sender_public
    return header + ciphertext


def decrypt_payload(body: bytes, ua_private_key: Any, auth_b64: str) -> bytes:
    """接收端解密（演练/测试用：证明加密可被标准口径解开）。

    默认走 pywebpush 栈内的 http-ece；legacy 后端或 http-ece 缺失时
    走旧手写解密。影子对拍即新加密→旧解密、旧加密→本函数双向验。
    """
    if push_backend() != BACKEND_LEGACY:
        try:
            import http_ece
        except ImportError:
            pass
        else:
            return bytes(
                http_ece.decrypt(
                    body,
                    private_key=ua_private_key,
                    auth_secret=_b64url_decode(auth_b64),
                    version="aes128gcm",
                )
            )
    return _decrypt_payload_legacy(body, ua_private_key, auth_b64)


def _decrypt_payload_legacy(body: bytes, ua_private_key: Any, auth_b64: str) -> bytes:
    """旧手写接收端解密（legacy 回退 + 影子对拍参照）。"""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    salt, _, id_len = body[:16], struct.unpack(">I", body[16:20])[0], body[20]
    sender_public = body[21: 21 + id_len]
    ciphertext = body[21 + id_len:]
    sender_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), sender_public)
    ecdh_secret = ua_private_key.exchange(ec.ECDH(), sender_key)
    auth_secret = _b64url_decode(auth_b64)

    def hkdf(salt_: bytes, ikm: bytes, info: bytes, length: int) -> bytes:
        return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt_, info=info).derive(ikm)

    ua_public_numbers = ua_private_key.public_key().public_numbers()
    ua_public = (
        b"\x04"
        + ua_public_numbers.x.to_bytes(32, "big")
        + ua_public_numbers.y.to_bytes(32, "big")
    )
    ikm = hkdf(auth_secret, ecdh_secret, b"WebPush: info\x00" + ua_public + sender_public, 32)
    cek = hkdf(salt, ikm, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = hkdf(salt, ikm, b"Content-Encoding: nonce\x00", 12)
    plain = AESGCM(cek).decrypt(nonce, ciphertext, None)
    assert plain.endswith(b"\x02")
    return plain[:-1]


# --------------------------------------------------------------------------- #
# 订阅存储 + 开关
# --------------------------------------------------------------------------- #

_LOCK = threading.Lock()


def _load_store() -> Dict[str, Any]:
    try:
        loaded = json.loads(_store_path().read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            loaded.setdefault("enabled", False)
            loaded.setdefault("subscriptions", [])
            return loaded
    except Exception:  # noqa: BLE001 - 文件不存在/损坏按空库处理，不炸推送
        pass
    return {"enabled": False, "subscriptions": []}


def _save_store(store: Dict[str, Any]) -> None:
    push_dir().mkdir(parents=True, exist_ok=True)
    path = _store_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    # 订阅库含 auth 密钥，与 VAPID 私钥同口径收紧到 0600（落地修正）。
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def push_enabled() -> bool:
    with _LOCK:
        return bool(_load_store().get("enabled"))


def set_push_enabled(enabled: bool) -> Dict[str, Any]:
    with _LOCK:
        store = _load_store()
        store["enabled"] = bool(enabled)
        _save_store(store)
        return {"enabled": store["enabled"], "subscriptions": len(store["subscriptions"])}


def add_subscription(account: str, subscription: Dict[str, Any]) -> Dict[str, Any]:
    """登记一条浏览器订阅（同账号同 endpoint 覆盖更新密钥）。"""
    endpoint = str(subscription.get("endpoint") or "").strip()
    keys = subscription.get("keys") or {}
    p256dh = str(keys.get("p256dh") or "").strip()
    auth = str(keys.get("auth") or "").strip()
    if not endpoint or not p256dh or not auth:
        raise ValueError("订阅不完整：需要 https endpoint 与 keys.p256dh / keys.auth。")
    # 防 SSRF（P1 N2）：不合规 endpoint 拒绝保存（白名单域名 + 443 +
    # DNS 解析公网校验），不进订阅库、更不会被发送路径打到。
    endpoint = validate_push_endpoint(endpoint)
    with _LOCK:
        store = _load_store()
        if not store.get("enabled"):
            raise ValueError("推送总开关还没开：先开启推送，再登记订阅。")
        rows = [
            row
            for row in store["subscriptions"]
            if not (row.get("account") == account and row.get("endpoint") == endpoint)
        ]
        rows.append(
            {
                "account": account,
                "endpoint": endpoint,
                "keys": {"p256dh": p256dh, "auth": auth},
                "created_at": int(time.time()),
            }
        )
        store["subscriptions"] = rows
        _save_store(store)
        return {"subscriptions": len(rows)}


def remove_subscription(account: str, endpoint: str) -> Dict[str, Any]:
    with _LOCK:
        store = _load_store()
        before = len(store["subscriptions"])
        store["subscriptions"] = [
            row
            for row in store["subscriptions"]
            if not (row.get("account") == account and row.get("endpoint") == endpoint)
        ]
        _save_store(store)
        return {"removed": before - len(store["subscriptions"])}


def list_subscriptions(account: Optional[str] = None) -> List[Dict[str, Any]]:
    with _LOCK:
        rows = list(_load_store()["subscriptions"])
    if account is not None:
        rows = [row for row in rows if row.get("account") == account]
    return rows


def push_status(account: Optional[str] = None) -> Dict[str, Any]:
    with _LOCK:
        store = _load_store()
    mine = (
        len(store["subscriptions"])
        if account is None
        else sum(1 for row in store["subscriptions"] if row.get("account") == account)
    )
    return {
        "enabled": bool(store.get("enabled")),
        "backend": push_backend(),
        "subscriptions_here": mine,
        "subscriptions_total": len(store["subscriptions"]),
        "vapid_public_key": vapid_public_key() if store.get("enabled") else "",
        "note": "推送默认关；开启后简报与提醒只推通用文案，不带正文。",
    }


# --------------------------------------------------------------------------- #
# 发送
# --------------------------------------------------------------------------- #

#: 推送 HTTP 发送（可注入，演练用假传输）。
Poster = Callable[[str, bytes, Dict[str, str]], int]


def _default_poster(url: str, body: bytes, headers: Dict[str, str]) -> int:
    import requests

    # 不跟随重定向：白名单端点 3xx 跳内网是 SSRF 的经典绕法（P1 N2）。
    response = requests.post(
        url, data=body, headers=headers, timeout=20, allow_redirects=False
    )
    return int(response.status_code)


def send_push(
    payload: Dict[str, str],
    *,
    account: Optional[str] = None,
    poster: Optional[Poster] = None,
) -> Dict[str, Any]:
    """给订阅发一条推送。开关关着/无订阅时如实返回，不假装发过。

    只发 account 归属账号的订阅；account 为空 fail-closed 不广播
    （P1 N3），只记日志并返回 reason=no_account，调用方据此记台账。
    """
    if not str(account or "").strip():
        logger.warning("推送未带归属账号，按 fail-closed 不广播（title=%s）",
                       payload.get("title", ""))
        return {"sent": 0, "failed": 0, "reason": "no_account"}
    if not push_enabled():
        return {"sent": 0, "failed": 0, "reason": "disabled"}
    rows = list_subscriptions(str(account).strip())
    if not rows:
        return {"sent": 0, "failed": 0, "reason": "no_subscriptions"}
    post = poster or _default_poster
    # url/tag 是可选深链字段（S3-2 手机批文）：给了才带，SW 点击时按
    # url 打开、按 tag 折叠同一条通知；不给时与旧口径完全一致。
    wire: Dict[str, str] = {
        "title": payload.get("title", ""),
        "body": payload.get("body", ""),
    }
    for extra in ("url", "tag"):
        if payload.get(extra):
            wire[extra] = str(payload[extra])
    plaintext = json.dumps(wire, ensure_ascii=False).encode("utf-8")
    backend = push_backend()  # 一次发送内后端固定，不中途换路
    sent = failed = 0
    dead: List[str] = []
    for row in rows:
        endpoint = str(row["endpoint"])
        origin = "{0.scheme}://{0.netloc}".format(urlparse(endpoint))
        try:
            # 发送前复校验（P1 N2）：存量订阅/被篡改的订阅库/DNS
            # rebinding 都在此拦下，不合规绝不发出带 VAPID 的 POST。
            endpoint = validate_push_endpoint(endpoint)
            if backend == BACKEND_LEGACY:
                body = _encrypt_payload_legacy(
                    plaintext, row["keys"]["p256dh"], row["keys"]["auth"]
                )
            else:
                body = _encrypt_payload_pywebpush(
                    plaintext, endpoint, row["keys"]["p256dh"], row["keys"]["auth"]
                )
            headers = {
                "Authorization": _vapid_authorization(origin, backend),
                "Content-Encoding": "aes128gcm",
                "Content-Type": "application/octet-stream",
                "TTL": "86400",
            }
            code = post(endpoint, body, headers)
        except Exception as exc:  # noqa: BLE001 - 单条失败不拖垮其余订阅
            logger.warning("推送发送失败（%s）：%s", origin, type(exc).__name__)
            failed += 1
            continue
        if code in (200, 201, 202):
            sent += 1
        elif code in (404, 410):
            dead.append(endpoint)
            failed += 1
        else:
            failed += 1
    for endpoint in dead:
        with _LOCK:
            store = _load_store()
            store["subscriptions"] = [
                row for row in store["subscriptions"] if row.get("endpoint") != endpoint
            ]
            _save_store(store)
    return {"sent": sent, "failed": failed, "expired_removed": len(dead)}
