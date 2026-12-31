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
* **协议走成熟实现**（2026-12-17 替换审计 16 类，2026-12-19 全球
  扩展第十一批分片 A 删旧）：Web Push 加密（RFC 8291 aes128gcm）与
  VAPID 签名（RFC 8292 ES256 JWT）唯一权威是 ``pywebpush`` /
  ``py-vapid``（MPL-2.0，未修改其源码），演练解密走其栈内
  ``http-ece``（MIT）。旧手写实现保留一版影子对拍（双向交叉解密
  已证等价）后已删除：``JARVIS_WEBPUSH_BACKEND=legacy`` 不再切回
  手写路（只告警），pywebpush 缺失 fail-closed 不静默回退。接口、
  订阅格式、VAPID 密钥文件与最小化口径不变，用户无需重新订阅。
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
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.url_parse import UrlParseError, parse_absolute_url
from src.common.base64_codec import b64_decode_urlsafe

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
    """当前生效的 VAPID sub：env 注入优先，未设/不合法回通用占位。

    判定归 notify_value.vapid_subject_or_none（push-check）：
    ``mailto:`` 空地址、带空白/换行、https 带 userinfo 一律
    不合法，绝不把畸形 sub 签进 JWT。
    """
    from src.common.notify_value import vapid_subject_or_none

    raw = os.environ.get(VAPID_SUBJECT_ENV) or ""
    if not raw.strip():
        return DEFAULT_VAPID_SUBJECT
    judged = vapid_subject_or_none(raw)
    if judged is None:
        logger.warning(
            "%s 取值不合法（须 mailto:/https: URI 或裸邮箱），按默认占位处理",
            VAPID_SUBJECT_ENV,
        )
        return DEFAULT_VAPID_SUBJECT
    return judged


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
    if type(ip_text) is not str or len(ip_text) > 64:
        return False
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
    if type(host) is not str or len(host) > 253:
        return False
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
    from src.common.notify_value import push_endpoint_text_or_none

    judged = push_endpoint_text_or_none(endpoint)
    if judged is None:
        raise ValueError("推送 endpoint 主机名不合法。")
    raw = judged
    # URL 校验解析唯一权威 src/common/url_parse（yarl 单出口，
    # 第二十批分片 A；IDN 归一仍走其内 idna_host 权威）。策略与
    # 文案不变，坏端口/控制字符/非法转义在此 fail-closed。
    try:
        parsed = parse_absolute_url(raw, allowed_schemes=("https",))
    except UnicodeError:
        # Bad punycode labels (xn--a) raised UnicodeError past
        # the gateway's ValueError handling into a 500
        # (webpush-check b): judged refusal, neutral text.
        raise ValueError("推送 endpoint 主机名不合法。") from None
    except UrlParseError as exc:
        if exc.reason == "scheme_not_allowed":
            raise ValueError("推送 endpoint 只接受 https 地址。") from None
        if exc.reason == "bad_port":
            raise ValueError("推送 endpoint 端口不合法。") from None
        if exc.reason == "missing_host":
            raise ValueError("推送 endpoint 缺少主机名。") from None
        raise ValueError("推送 endpoint 主机名不合法。") from None
    if parsed.has_userinfo:
        raise ValueError("推送 endpoint 不接受带账号密码的地址。")
    if parsed.has_fragment:
        raise ValueError("推送 endpoint 不接受带 fragment 的地址。")
    if parsed.explicit_port not in (None, 443):
        raise ValueError("推送 endpoint 只接受 443 端口。")
    host_ascii = parsed.host_ascii
    if "_" in host_ascii:
        # 内网下划线主机名在通用 URL 层保留，但公网推送域名不接受。
        raise ValueError("推送 endpoint 主机名不合法。")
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
    # Canonical identity (endpoint-check): case/trailing-dot/:443
    # variants are one subscription, never duplicate rows/sends.
    from src.common.notify_value import canonical_push_endpoint_or_none

    try:
        canonical = canonical_push_endpoint_or_none(raw)
    except (UnicodeError, ValueError):
        canonical = None
    if canonical is None:
        raise ValueError("推送 endpoint 主机名不合法。")
    return canonical


#: 推送正文（最小化口径，见模块说明；这两组文案是唯一允许的推送正文）。
REMINDER_PUSH = {"title": "贾维斯提醒", "body": "你有一条提醒到了，打开贾维斯查看。"}
BRIEFING_PUSH = {"title": "晨间简报", "body": "今日简报已生成，打开贾维斯查看。"}
TEST_PUSH = {"title": "贾维斯推送测试", "body": "推送通道已打通。"}

#: 推送加密唯一后端 pywebpush（成熟实现）。旧手写 RFC 8291/8292
#: 实现已于 2026-12-19 全球扩展第十一批分片 A 删除（保留一版影子
#: 对拍已证等价）；``JARVIS_WEBPUSH_BACKEND`` 只作存量配置兼容：
#: 设成 legacy/未知值只告警，绝不切回手写路、绝不静默换路。
BACKEND_ENV = "JARVIS_WEBPUSH_BACKEND"
BACKEND_PYWEBPUSH = "pywebpush"

_backend_warned = False


def push_backend() -> str:
    """当前生效的加密后端：恒为 ``pywebpush``（唯一权威）。

    pywebpush 是运行期直接声明依赖；缺失时加密/发送 fail-closed
    抛 ImportError（发送路径按单条失败计数），不回退手写实现。
    """
    global _backend_warned
    raw = (os.environ.get(BACKEND_ENV) or "").strip().lower()
    if raw not in ("", BACKEND_PYWEBPUSH, "new") and not _backend_warned:
        logger.warning(
            "%s 取值不合法（长度 %d）已无手写后端可切，按唯一后端 %s 处理",
            BACKEND_ENV,
            len(raw),
            BACKEND_PYWEBPUSH,
        )
        _backend_warned = True
    return BACKEND_PYWEBPUSH


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    # Canonical unpadded base64url only: whitespace/padded
    # spellings were second identities of the same bytes
    # (vapid-check b); the judged auth key is already in
    # this form.
    import re

    if type(text) is not str or not text or len(text) > 1024 \
            or not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("base64url 文本不合法。")
    pad = "=" * (-len(text) % 4)
    try:
        raw = b64_decode_urlsafe(text + pad)
    except Exception as exc:
        raise ValueError("base64url 文本不合法。") from exc
    if _b64url(raw) != text:
        raise ValueError("base64url 文本不合法。")
    return raw


def push_dir() -> Path:
    from src.common.engines import data_dir

    return data_dir() / "push"


def _store_path() -> Path:
    return push_dir() / "subscriptions.json"


def _key_path() -> Path:
    return push_dir() / "vapid_private.pem"


def _judged_push_dir() -> Path:
    """Push dir itself must not be a symlink (vapid-check).

    A planted ``push -> elsewhere`` link put the VAPID private
    key and subscription store outside the data directory.
    Missing dir is fine (created on first key generation).
    """
    directory = push_dir()
    if directory.is_symlink():
        raise ValueError("推送数据目录是符号链接，拒绝使用。")
    if directory.exists() and not directory.is_dir():
        # A regular file squatting on the push dir crashed
        # vapid_public_key with FileExistsError instead of
        # the neutral ValueError every caller handles
        # (vapid-check b).
        raise ValueError("推送数据目录不是目录，推送不可用。")
    return directory


# --------------------------------------------------------------------------- #
# VAPID 密钥（本地生成，私钥 0600）
# --------------------------------------------------------------------------- #


def _load_private_key_file(path: Path):
    """读存量 VAPID 私钥：损坏/非 EC P-256 一律 ValueError 明说。

    此前损坏文件让 status/vapid-key 直接崩、RSA 密钥在
    vapid_public_key 的 assert 处崩（push-check）。
    """
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    # 符号链接/非普通文件绝不跟随：此前链接目标被 chmod 0600
    # 并当私钥读（push-check-b）；有界读，巨文件不整段载入。
    import stat as _stat

    try:
        mode = os.lstat(path).st_mode
    except OSError as exc:
        raise ValueError("VAPID 私钥文件不可读，推送不可用。") from exc
    if not _stat.S_ISREG(mode):
        raise ValueError(
            "VAPID 私钥不是普通文件，推送不可用；请删除后重新开启推送"
            "生成新密钥（浏览器订阅需重新登记）。")
    try:
        os.chmod(path, 0o600)  # 存量私钥文件权限不对时收紧
    except OSError:
        pass
    try:
        fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            raw_key = os.read(fd, 16385)
        finally:
            os.close(fd)
        if len(raw_key) > 16384:
            raise ValueError("oversized")
        # Exactly one PEM block: trailing junk and a second
        # key block were silently ignored, so the file on
        # disk was not the key actually in use
        # (vapid-check b).
        import re as _re

        if _re.fullmatch(
                rb"-----BEGIN (?:EC )?PRIVATE KEY-----\r?\n"
                rb"(?:[A-Za-z0-9+/=]{1,64}\r?\n)+"
                rb"-----END (?:EC )?PRIVATE KEY-----\r?\n?",
                raw_key) is None:
            raise ValueError("not a single PEM block")
        key = serialization.load_pem_private_key(raw_key, password=None)
    except Exception as exc:  # noqa: BLE001 - 损坏密钥明说不崩
        raise ValueError(
            "VAPID 私钥文件损坏，推送不可用；请删除后重新开启推送生成新密钥"
            "（浏览器订阅需重新登记）。") from exc
    if not isinstance(key, ec.EllipticCurvePrivateKey) or not isinstance(
            key.curve, ec.SECP256R1):
        raise ValueError(
            "VAPID 私钥不是 EC P-256，推送不可用；请删除后重新开启推送"
            "生成新密钥（浏览器订阅需重新登记）。")
    return key


def _load_or_create_private_key():
    from cryptography.hazmat.primitives.asymmetric import ec

    _judged_push_dir()
    path = _key_path()
    if path.is_file() or path.is_symlink():
        return _load_private_key_file(path)
    try:
        _judged_push_dir().mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ValueError("推送数据目录不可创建，推送不可用。") from exc
    _judged_push_dir()
    key = ec.generate_private_key(ec.SECP256R1())
    from cryptography.hazmat.primitives import serialization

    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    # O_EXCL 独占创建：两进程同时首启只有一个落盘，输家读赢家
    # 的密钥，公钥永不分叉（此前 O_TRUNC 互相覆盖，存量订阅
    # 会对着另一把公钥失效）。先以 0600 落盘再写内容。
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return _load_private_key_file(path)
    try:
        view = memoryview(pem)
        while view:
            view = view[os.write(fd, view):]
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
    if not isinstance(numbers, EllipticCurvePublicNumbers):
        raise ValueError("VAPID 私钥不是 EC P-256，推送不可用。")
    raw = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")
    return _b64url(raw)


def _vapid_authorization(audience: str) -> str:
    """Authorization 头（RFC 8292 ``vapid t=<JWT>, k=<公钥>``）。

    py-vapid 是唯一 VAPID 签名权威；共用同一把本地 VAPID 密钥
    （私钥文件不变、公钥不变，存量订阅无需重订）。把已加载的私钥
    对象直接交给 py-vapid，绝不走其 ``from_file``（文件缺失时它会
    自动生成新密钥，会与 ``vapid_public_key()`` 分叉）。
    """
    from py_vapid import Vapid

    from src.common.notify_value import (
        vapid_audience_or_none,
        vapid_authorization_or_none,
    )

    judged_audience = vapid_audience_or_none(audience)
    if judged_audience is None:
        raise ValueError("VAPID audience 不合法，拒绝签名。")
    headers = Vapid(private_key=_load_or_create_private_key()).sign(
        {
            "aud": judged_audience,
            "exp": int(time.time()) + 12 * 3600,
            "sub": vapid_subject(),
        }
    )
    # The signed header is re-judged before it can ride:
    # a signer shape drift must fail here, not at the push
    # service with a token for the wrong audience
    # (vapid-check b).
    judged = vapid_authorization_or_none(
        headers.get("Authorization"), judged_audience)
    if judged is None:
        raise ValueError("VAPID 签名结果不合法，拒绝发送。")
    return judged


# --------------------------------------------------------------------------- #
# RFC 8291 aes128gcm 负载加密（pywebpush 唯一权威，旧手写已删）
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

    pywebpush 是唯一加密权威；``endpoint`` 只供 pywebpush 构造订阅
    对象（encode 不访问该地址），发送路径传真实端点。pywebpush
    缺失时 ImportError fail-closed，不回退手写实现。
    """
    from src.common.notify_value import (
        push_plaintext_or_none,
        push_post_url_or_none,
        push_subscription_keys_or_none,
    )

    clean_plain = push_plaintext_or_none(plaintext)
    clean_keys = push_subscription_keys_or_none(
        {"p256dh": ua_public_b64, "auth": auth_b64})
    clean_endpoint = push_post_url_or_none(endpoint)
    if clean_plain is None or clean_keys is None or clean_endpoint is None:
        raise ValueError("推送加密入参不合法。")
    return _encrypt_payload_pywebpush(
        clean_plain, clean_endpoint,
        clean_keys["p256dh"], clean_keys["auth"])


def decrypt_payload(body: bytes, ua_private_key: Any, auth_b64: str) -> bytes:
    """接收端解密（演练/测试用：证明加密可被标准口径解开）。

    http-ece（pywebpush 栈）是唯一解密权威；缺失时 ImportError
    fail-closed，不回退手写实现。
    """
    import http_ece

    from cryptography.hazmat.primitives.asymmetric import ec

    from src.common.notify_value import (
        push_auth_key_or_none,
        push_ciphertext_or_none,
    )

    clean_body = push_ciphertext_or_none(body)
    clean_auth = push_auth_key_or_none(auth_b64)
    if clean_body is None or clean_auth is None or not isinstance(
            ua_private_key, ec.EllipticCurvePrivateKey) or not isinstance(
            ua_private_key.curve, ec.SECP256R1):
        raise ValueError("推送解密入参不合法。")
    return bytes(
        http_ece.decrypt(
            clean_body,
            private_key=ua_private_key,
            auth_secret=_b64url_decode(clean_auth),
            version="aes128gcm",
        )
    )


# --------------------------------------------------------------------------- #
# 订阅存储 + 开关
# --------------------------------------------------------------------------- #

_LOCK = threading.Lock()


def _store_write_txn():
    """订阅库读改写跨进程写事务（进程内锁只串行化同进程线程）。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(), lock=_LOCK, description="推送订阅库")


def _load_store() -> Dict[str, Any]:
    return _load_store_state()[0]


def _load_store_state() -> tuple:
    """(store, ok): ok False when a present store is corrupt.

    A missing store is a healthy empty one; a present but
    unreadable/corrupt/oversized store must never be
    overwritten with the empty read -- the enable toggle
    wiped every subscription that way (push-check d).
    """
    # 严格有界不跟随链接（push-check-b）：重复键翻开关、NaN、
    # 符号链接库、巨库整段载入一律读空库 fail-closed；严格
    # JSON 委托 atomic_value 唯一权威。
    from src.common.atomic_value import strict_json_loads
    from src.common.notify_value import (
        PUSH_STORE_MAX_BYTES,
    )

    try:
        _judged_push_dir()
        # Regular file only, never blocking: a FIFO squatting
        # on subscriptions.json hung every push read on a
        # blocking open, and a symlink/device is not the
        # store (subscription-check b). The store holds auth
        # secrets, so a stock loose mode tightens on read,
        # the same口径 as the VAPID key file.
        import stat as _stat

        path = _store_path()
        mode = os.lstat(path).st_mode
        if not _stat.S_ISREG(mode):
            return {"enabled": False, "subscriptions": []}, False
        if _stat.S_IMODE(mode) & 0o077:
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
        fd = os.open(str(path),
                     os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                     | getattr(os, "O_NONBLOCK", 0))
        try:
            if not _stat.S_ISREG(os.fstat(fd).st_mode):
                return {"enabled": False, "subscriptions": []}, False
            raw = os.read(fd, PUSH_STORE_MAX_BYTES + 1)
        finally:
            os.close(fd)
        if len(raw) > PUSH_STORE_MAX_BYTES:
            return {"enabled": False, "subscriptions": []}, False
        ok, loaded = strict_json_loads(raw.decode("utf-8"))
        if ok:
            # Exact top-level shape, non-dict stock rows
            # preserved: shadow/unknown fields and filtered
            # rows were silently wiped by the next save
            # (subscription-check b). Judgement stays in
            # notify_value; a refused shape reads corrupt so
            # no write face overwrites the stock file.
            from src.common.notify_value import (
                judged_push_store_or_none)

            judged = judged_push_store_or_none(loaded)
            if judged is not None:
                return judged, True
    except FileNotFoundError:
        return {"enabled": False, "subscriptions": []}, True
    except Exception:  # noqa: BLE001 - 损坏按空库读，不炸推送
        pass
    return {"enabled": False, "subscriptions": []}, False


def _save_store(store: Dict[str, Any]) -> None:
    from src.common.atomic_write import atomic_write_text
    from src.common.notify_value import PUSH_STORE_MAX_BYTES

    _judged_push_dir()
    path = _store_path()
    # Compact form, and never write past the read cap: adding
    # one row to a near-cap store used to succeed and leave a
    # store every later read judged corrupt, losing every
    # subscription (webpush-check b). Refuse before writing;
    # the readable store on disk stays untouched.
    text = json.dumps(store, ensure_ascii=False, separators=(",", ":"))
    if len(text.encode("utf-8")) > PUSH_STORE_MAX_BYTES:
        raise ValueError(
            "推送订阅库已满，拒绝写入；请先注销旧设备或清理订阅库。")
    atomic_write_text(path, text)
    # 订阅库含 auth 密钥，与 VAPID 私钥同口径收紧到 0600（落地修正）。
    try:
        import stat as _stat

        if _stat.S_ISREG(os.lstat(path).st_mode):
            os.chmod(path, 0o600)
    except OSError:
        pass


def push_enabled() -> bool:
    from src.common.notify_value import push_enabled_value

    with _LOCK:
        return push_enabled_value(_load_store().get("enabled"))


def set_push_enabled(enabled: bool) -> Dict[str, Any]:
    from src.common.notify_value import push_enabled_value

    with _store_write_txn():
        store, store_ok = _load_store_state()
        if not store_ok:
            raise ValueError(
                "推送订阅库损坏，拒绝覆盖；请先备份修复订阅库。")
        # 只有规范 True 开：bool("false") 不许把推送打开。
        store["enabled"] = push_enabled_value(enabled)
        _save_store(store)
        from src.common.notify_value import judged_push_rows

        return {"enabled": store["enabled"],
                "subscriptions": len(judged_push_rows(store["subscriptions"]))}


def add_subscription(account: str, subscription: Dict[str, Any]) -> Dict[str, Any]:
    """登记一条浏览器订阅（同账号同 endpoint 覆盖更新密钥）。"""
    from src.common.notify_value import (
        PUSH_SUBSCRIPTIONS_PER_ACCOUNT_MAX,
        judged_push_rows,
        push_account_or_none,
        push_enabled_value,
        push_endpoint_text_or_none,
        push_subscription_keys_or_none,
    )

    clean_account = push_account_or_none(account)
    from src.common.notify_value import push_subscription_shape_or_none

    # Shadow-spelled fields beside the exact ones refuse:
    # a shadow expiry/endpoint was silently ignored into a
    # differently-shaped subscription (push-check d).
    subscription = push_subscription_shape_or_none(subscription)
    if clean_account is None or subscription is None:
        raise ValueError("订阅不完整：账号或订阅格式不对。")
    endpoint = push_endpoint_text_or_none(subscription.get("endpoint")) or ""
    # 解码形状判定（push-check-b）：p256dh 须 65 字节未压缩点、
    # auth 须 16 字节；evil dict/str 钩子与假键一律拒绝。
    clean_keys = push_subscription_keys_or_none(subscription.get("keys"))
    if not endpoint or clean_keys is None:
        raise ValueError("订阅不完整：需要 https endpoint 与 keys.p256dh / keys.auth。")
    p256dh, auth = clean_keys["p256dh"], clean_keys["auth"]
    # 防 SSRF（P1 N2）：不合规 endpoint 拒绝保存（白名单域名 + 443 +
    # DNS 解析公网校验），不进订阅库、更不会被发送路径打到。
    endpoint = validate_push_endpoint(endpoint)
    # Browser expirationTime judged end to end (subscription-
    # check): expired/garbage expiry never registers a
    # subscription that can no longer deliver.
    from src.common.notify_value import (
        judged_push_expiration_fields,
        push_expiration_live,
    )

    expiry_ok, expires = judged_push_expiration_fields(subscription)
    if not expiry_ok or not push_expiration_live(expires):
        raise ValueError("订阅已过期或过期时间不合法，请重新订阅。")
    with _store_write_txn():
        store, store_ok = _load_store_state()
        if not store_ok:
            raise ValueError(
                "推送订阅库损坏，拒绝覆盖；请先备份修复订阅库。")
        if not push_enabled_value(store.get("enabled")):
            raise ValueError("推送总开关还没开：先开启推送，再登记订阅。")
        from src.common.notify_value import (
            canonical_push_endpoint_or_none as _canon)

        matches = _account_matcher(clean_account)
        rows = [
            row
            for row in store["subscriptions"]
            if not (matches(row)
                    and _canon(row.get("endpoint")) == endpoint)
        ]
        mine = sum(1 for row in judged_push_rows(rows)
                   if row["account"] == clean_account)
        if mine >= PUSH_SUBSCRIPTIONS_PER_ACCOUNT_MAX:
            raise ValueError("本账号订阅设备已达上限，先注销旧设备。")
        new_row = {
            "account": clean_account,
            "endpoint": endpoint,
            "keys": {"p256dh": p256dh, "auth": auth},
            "created_at": int(time.time()),
        }
        if expires is not None:
            new_row["expiration_time"] = expires
        rows.append(new_row)
        store["subscriptions"] = rows
        _save_store(store)
        # Scoped count: one account's registration response
        # never reveals other accounts' devices.
        return {"subscriptions": sum(
            1 for row in judged_push_rows(rows)
            if row["account"] == clean_account)}


def remove_subscription(account: str, endpoint: str) -> Dict[str, Any]:
    from src.common.notify_value import push_account_or_none

    clean_account = push_account_or_none(account)
    from src.common.notify_value import canonical_push_endpoint_or_none

    clean_endpoint = canonical_push_endpoint_or_none(endpoint) or ""
    if clean_account is None or not clean_endpoint:
        # 无效注销是 no-op：绝不读改写订阅库（损坏库会被空库
        # 覆盖，push-check）。
        return {"removed": 0}
    with _store_write_txn():
        store, store_ok = _load_store_state()
        if not store_ok:
            # Corrupt store read as empty and remove reported
            # removed=0 while toggle/add honestly refused
            # (subscription-check b): never lie about a
            # subscription that may still be on disk.
            raise ValueError(
                "推送订阅库损坏，拒绝覆盖；请先备份修复订阅库。")
        before = len(store["subscriptions"])
        matches = _account_matcher(clean_account)
        store["subscriptions"] = [
            row
            for row in store["subscriptions"]
            if not (matches(row)
                    and canonical_push_endpoint_or_none(
                        row.get("endpoint")) == clean_endpoint)
        ]
        removed = before - len(store["subscriptions"])
        if removed:
            _save_store(store)
        return {"removed": removed}


def _account_matcher(clean_account: str):
    """Cached stock-row account predicate (webpush-check b).

    Exact spelling is already the judged identity and never
    re-judged per row; shadow spellings reconcile through
    push_account_or_none once per distinct raw spelling.
    Re-judging every row made one send over 20000 garbage
    stock rows take ~13s in principal judgement alone.
    """
    from src.common.notify_value import push_account_or_none

    cache: Dict[str, bool] = {}

    def matches(row: Any) -> bool:
        if type(row) is not dict:
            return False
        raw = row.get("account")
        if type(raw) is not str:
            return False
        if raw == clean_account:
            return True
        judged = cache.get(raw)
        if judged is None:
            judged = push_account_or_none(raw) == clean_account
            if len(cache) < 10000:
                cache[raw] = judged
        return judged

    return matches


def _rows_for_account(account: str) -> List[Dict[str, Any]]:
    """Internal send rows: bad dict rows kept for per-row failure
    counting (stock rows are never silently deleted here).

    Scan-capped at the judged read face's candidate cap: a
    garbage stock store never makes one send scan/count
    without bound (webpush-check b).
    """
    from src.common.notify_value import PUSH_STORE_ROWS_MAX

    with _LOCK:
        rows = list(_load_store()["subscriptions"])
    matches = _account_matcher(account)
    out = []
    for row in rows:
        if matches(row):
            out.append(row)
            if len(out) >= PUSH_STORE_ROWS_MAX:
                break
    return out


def _row_is_account(row: Any, clean_account: str) -> bool:
    """Stock-row account identity, judged (subscription-check).

    A stored " alice " row counted/listed as alice but raw
    equality made remove/send/re-register miss it, duplicating
    the subscription in the store. Every store operation now
    reconciles through the same judged account identity.
    """
    return _account_matcher(clean_account)(row)


def list_subscriptions(account: Optional[str] = None) -> List[Dict[str, Any]]:
    # 对外只给判定白名单副本（push-check-b）：额外 secret 字段
    # 不骑行、重复/垃圾行不计数、调用方改副本不毒化存量。
    from src.common.notify_value import judged_push_rows, push_account_or_none

    with _LOCK:
        rows = judged_push_rows(_load_store()["subscriptions"])
    if account is not None:
        clean = push_account_or_none(account)
        if clean is None:
            return []
        rows = [row for row in rows if row["account"] == clean]
    return rows


def push_status(account: Optional[str] = None) -> Dict[str, Any]:
    with _LOCK:
        store = _load_store()
    from src.common.notify_value import push_account_or_none, push_enabled_value

    from src.common.notify_value import judged_push_rows

    clean = push_account_or_none(account) if account is not None else None
    judged = judged_push_rows(store["subscriptions"])
    mine = (
        len(judged)
        if account is None
        else sum(1 for row in judged
                 if clean is not None and row["account"] == clean)
    )
    enabled = push_enabled_value(store.get("enabled"))
    public_key = ""
    vapid_error = ""
    if enabled:
        try:
            public_key = vapid_public_key()
        except ValueError as exc:
            # 损坏密钥如实浮现，status 本身不崩（push-check）。
            vapid_error = str(exc)
    return {
        "enabled": enabled,
        "backend": push_backend(),
        "subscriptions_here": mine,
        # Account-scoped status never reveals other accounts'
        # device count; unscoped internal status sees all.
        "subscriptions_total": len(judged) if account is None else mine,
        "vapid_public_key": public_key,
        "vapid_error": vapid_error,
        "note": "推送默认关；开启后简报与提醒只推通用文案，不带正文。",
    }


# --------------------------------------------------------------------------- #
# 发送
# --------------------------------------------------------------------------- #

#: 推送 HTTP 发送（可注入，演练用假传输）。
Poster = Callable[[str, bytes, Dict[str, str]], int]


def _default_poster(url: str, body: bytes, headers: Dict[str, str]) -> int:
    from src.common.http_client import http_request
    from src.common.notify_value import (
        judged_push_headers_or_none,
        push_ciphertext_or_none,
        push_post_url_or_none,
        vapid_authorization_or_none,
    )

    clean_url = push_post_url_or_none(url)
    clean_body = push_ciphertext_or_none(body)
    clean_headers = judged_push_headers_or_none(headers)
    if clean_url is None or clean_body is None or clean_headers is None:
        raise ValueError("推送发送入参不合法。")
    # The Authorization must be a VAPID token for this
    # endpoint's own audience: a token signed for one push
    # service replayed to another, garbage and bearer
    # secrets all rode verbatim (vapid-check b).
    origin = parse_absolute_url(clean_url).origin
    if vapid_authorization_or_none(
            clean_headers.get("Authorization"), origin) is None:
        raise ValueError("推送发送入参不合法。")
    url, body, headers = clean_url, clean_body, clean_headers

    # 不跟随重定向：白名单端点 3xx 跳内网是 SSRF 的经典绕法（P1 N2）。
    response = http_request(
        "POST",
        url,
        content=body,
        headers=headers,
        timeout=20,
        follow_redirects=False,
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
    from src.common.notify_value import push_account_or_none, push_payload_or_none

    clean_account = push_account_or_none(account)
    if clean_account is None:
        logger.warning("推送未带归属账号，按 fail-closed 不广播")
        return {"sent": 0, "failed": 0, "reason": "no_account"}
    # 负载判定（notify-check）：标题/正文垃圾拒绝发送；url 只收
    # 同源路径、tag 有界，垃圾 extras 丢弃不带出。
    wire = push_payload_or_none(payload)
    if wire is None:
        return {"sent": 0, "failed": 0, "reason": "invalid_payload"}
    if not push_enabled():
        return {"sent": 0, "failed": 0, "reason": "disabled"}
    rows = _rows_for_account(clean_account)
    if not rows:
        return {"sent": 0, "failed": 0, "reason": "no_subscriptions"}
    post = poster or _default_poster
    plaintext = json.dumps(wire, ensure_ascii=False).encode("utf-8")
    from src.common.notify_value import PUSH_SUBSCRIPTIONS_PER_ACCOUNT_MAX

    sent = failed = 0
    attempts = 0
    dead: List[str] = []
    seen_endpoints = set()
    for row in rows:
        # 存量坏行（缺 endpoint/keys、非字符串）只计本条失败，
        # 绝不拖垮整批发送；同 endpoint 重复行只发一次
        # （push-check：此前 KeyError 崩整批、重复行双发）。
        from src.common.notify_value import (
            canonical_push_endpoint_or_none,
            push_subscription_keys_or_none,
        )

        from src.common.notify_value import push_row_shape_or_none

        # Shadow-field rows never count/list; they must not
        # send either (push-check d).
        row = push_row_shape_or_none(row)
        endpoint = canonical_push_endpoint_or_none(
            row.get("endpoint")) if row is not None else None
        endpoint = endpoint or ""
        keys = push_subscription_keys_or_none(
            row.get("keys")) if row is not None else None
        from src.common.notify_value import (
            judged_push_expiration_fields,
            push_expiration_live,
        )

        expiry_ok, expires = judged_push_expiration_fields(row) \
            if row is not None else (False, None)
        live = expiry_ok and push_expiration_live(expires)
        if not endpoint or endpoint in seen_endpoints or keys is None \
                or not live:
            if endpoint and endpoint in seen_endpoints:
                continue
            failed += 1
            continue
        seen_endpoints.add(endpoint)
        if attempts >= PUSH_SUBSCRIPTIONS_PER_ACCOUNT_MAX:
            # Registration caps an account at this many devices;
            # a tampered stock store must not amplify one send
            # into unbounded signed POSTs (webpush-check b).
            failed += 1
            continue
        attempts += 1
        origin = ""
        try:
            # 发送前复校验（P1 N2）：存量订阅/被篡改的订阅库/DNS
            # rebinding 都在此拦下，不合规绝不发出带 VAPID 的 POST。
            endpoint = validate_push_endpoint(endpoint)
            origin = parse_absolute_url(endpoint).origin
            body = _encrypt_payload_pywebpush(
                plaintext, endpoint, keys["p256dh"], keys["auth"]
            )
            headers = {
                "Authorization": _vapid_authorization(origin),
                "Content-Encoding": "aes128gcm",
                "Content-Type": "application/octet-stream",
                "TTL": "86400",
            }
            code = post(endpoint, body, headers)
        except Exception as exc:  # noqa: BLE001 - 单条失败不拖垮其余订阅
            logger.warning("推送发送失败（%s）：%s", origin, type(exc).__name__)
            failed += 1
            continue
        if type(code) is not int:
            failed += 1
        elif code in (200, 201, 202):
            sent += 1
        elif code in (404, 410):
            dead.append(endpoint)
            failed += 1
        else:
            failed += 1
    if dead:
        with _store_write_txn():
            store, store_ok = _load_store_state()
            if not store_ok:
                return {"sent": sent, "failed": failed,
                        "expired_removed": 0}
            # 只删本账号失效行：同 endpoint 他账号行绝不连带
            # 删除（push-check-b）。
            from src.common.notify_value import (
                canonical_push_endpoint_or_none as _canon_dead)

            matches = _account_matcher(clean_account)
            store["subscriptions"] = [
                row for row in store["subscriptions"]
                if not (matches(row)
                        and _canon_dead(row.get("endpoint")) in dead)
            ]
            try:
                _save_store(store)
            except ValueError:
                # Cleanup must never crash a completed send or
                # write an unreadable store; rows stay for the
                # next send to retry (webpush-check b).
                return {"sent": sent, "failed": failed,
                        "expired_removed": 0}
    return {"sent": sent, "failed": failed, "expired_removed": len(dead)}
