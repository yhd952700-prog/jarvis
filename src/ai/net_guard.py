"""运行时出站目标校验（模型网关）。

保存/测试时校验只能证明"那一刻"的目标是安全的；真正的请求发生在之后，
攻击面有两种：

* 保存时是公网域名，运行时该域名 302 到 ``169.254.169.254``；
* 保存时解析到公网 IP，运行时 DNS 变成私网地址（DNS rebinding）。

因此这里提供一个**每次请求前**都可调用的校验，并配合关闭 SDK 的自动重定向：
判断分三层顺序执行，任一层拒绝即停：

* 第 0 层形状：只许 ``http/https``；带 Key 时只许 ``https``（http 仅限本机
  Ollama/本地推理端口）；URL 里不许带用户名/密码。任何白名单都绕不过。
* 第 1 层身份：精确主机名比对内置可信厂商（``TRUSTED_VENDOR_HOSTS``）
  与 Owner 白名单（``data/net_guard_allowlist.json``，只 Owner 能改）。
  禁止子串匹配；国际化域名先转 punycode。
* 第 2 层地址：解析结果分三类——A 类（回环、RFC1918、链路本地、未指定、
  组播）永远拦；B 类（非 RFC1918 但 ``is_private``/``is_reserved`` 为真的段，
  如 ``198.18.0.0/15``、``100.64.0.0/10``）只在第 1 层通过时放行；C 类
  （``is_global``）正常放行。解析失败保持 fail-closed。

第 3 层传输环境：调用方传入本次请求是否真的走代理（``proxied`` 参数，
依据 HTTP 客户端实际用的代理配置，见 :func:`request_uses_proxy`）。
走代理时本地 DNS 答案不是连接目标——域名主机跳过第 2 层；IP 字面量
主机永远走第 2 层（字面量地址本身就是连接目标，代理也改不了它）。
``proxied=None`` 表示判断不出，按不走代理处理（fail-closed）。

例外（运营者已配置的本机推理，窄口子，保持不变）：
回环只对 Ollama/本地推理端口放行；``allow_private_service=True`` 且
目标是 ``OLLAMA_BASE_URL`` 指向的 Ollama 时，RFC1918 私网地址放行
（局域网另一台机器上的 Ollama）——链路本地/组播/未指定地址不在此例外内。

DNS rebinding（TOCTOU）
----------------------
校验通过后，解析结果会按线程固定下来（TTL 见 ``_PIN_TTL_SECONDS``）；
同一线程里 SDK 建连时再次调用 ``socket.getaddrinfo`` 只会拿到已经校验过
的地址，而不是重新查询 DNS。这样"校验时公网、建连时私网"的切换窗口被
消掉。pin 过期后下一次校验重新解析并按本次策略复检，长驻线程池不会
拿着陈旧解析永远放行。异常消息保持中性中文，不携带上游响应体或解析
到的内网 IP。
"""
from __future__ import annotations

import builtins
import ipaddress
import logging
import os
import re
import socket
import threading
import time
from datetime import date, datetime
from pathlib import Path
from typing import Collection, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from src.common.admin_value import (
    MAX_ALLOWLIST_FILE_BYTES,
    MAX_LABEL_TEXT,
    MAX_REASON_TEXT,
    admin_text_or_none,
    address_objects_or_none,
    allowlist_entry_keys_ok,
    allowlist_version_ok,
    context_text_or_default,
    credential_flag,
    egress_hostname_shape_ok,
    embedded_ipv4_addresses,
    embedded_ipv4_or_none,
    extra_host_items,
    host_text_or_none,
    hostname_shape_ok,
    info_address_text_or_none,
    internal_hostname_shape,
    judged_address_or_none,
    percent_host_ok,
    permit_flag,
    port_shape_ok,
    pin_record_entries_or_none,
    url_text_or_none,
)
from src.common.idna_host import to_ascii_hostname
from src.common.iso_time import parse_iso_datetime
from src.common.refresh_value import allowlist_cache_or_none
from src.common.policy_value import HTTP_SCHEMES, HTTP_SCHEME_PREFIXES

_logger = logging.getLogger(__name__)


class RuntimeTargetRejected(RuntimeError):
    """目标地址违反运行时出站策略。消息可直接展示给用户。

    ``kind`` 供调用方区分拒绝原因（不进用户文案，只做程序内分支）：
    ``scheme`` / ``credential`` / ``key_http`` / ``hostname`` /
    ``dns_failed`` / ``address_class_a`` / ``address_class_b_untrusted`` /
    ``address_invalid``。
    """

    def __init__(self, message: str, *, kind: str = "address_rejected") -> None:
        super().__init__(message)
        self.kind = kind


# 内置可信厂商主机名（精确匹配，唯一源头）。改动走代码评审。
# Ollama 本地不进此表，走本地推理例外。
TRUSTED_VENDOR_HOSTS = frozenset(
    {
        "api.deepseek.com",  # DeepSeek
        "integrate.api.nvidia.com",  # NVIDIA Nemotron
        "api.openai.com",  # OpenAI
        "api.anthropic.com",  # Anthropic
        "generativelanguage.googleapis.com",  # Google Gemini
        "api.moonshot.cn",  # Moonshot（Kimi 国内）
        "api.moonshot.ai",  # Moonshot（Kimi 海外）
        "dashscope.aliyuncs.com",  # 通义千问 DashScope
        "open.bigmodel.cn",  # 智谱 GLM
        "ark.cn-beijing.volces.com",  # 豆包 / 火山方舟
    }
)

#: Owner 白名单文件：文件名 + 覆盖环境变量（路径覆盖，不是名单覆盖）。
ALLOWLIST_FILENAME = "net_guard_allowlist.json"
ALLOWLIST_FILE_ENV = "JARVIS_NET_GUARD_ALLOWLIST_FILE"
#: Owner 白名单上限条数（设计稿 §4.2）。
ALLOWLIST_MAX_ENTRIES = 50

#: A 类网络：永远拦。注意 ``100.64.0.0/10``（CGNAT）不在此列，它是 B 类。
_CLASS_A_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),  # 回环
    ipaddress.ip_network("10.0.0.0/8"),  # RFC1918
    ipaddress.ip_network("172.16.0.0/12"),  # RFC1918
    ipaddress.ip_network("192.168.0.0/16"),  # RFC1918
    ipaddress.ip_network("169.254.0.0/16"),  # 链路本地（含元数据地址）
    ipaddress.ip_network("0.0.0.0/8"),  # 未指定 / 本网
    ipaddress.ip_network("224.0.0.0/4"),  # 组播
    ipaddress.ip_network("240.0.0.0/4"),  # 保留（含 255.255.255.255 广播）
    ipaddress.ip_network("::1/128"),  # IPv6 回环
    ipaddress.ip_network("::/128"),  # IPv6 未指定
    ipaddress.ip_network("fe80::/10"),  # IPv6 链路本地
    ipaddress.ip_network("fc00::/7"),  # IPv6 唯一本地
    ipaddress.ip_network("ff00::/8"),  # IPv6 组播
    # admin-check-b: deprecated site-local read class C (is_global).
    ipaddress.ip_network("fec0::/10"),  # IPv6 站点本地（已废弃）
)

#: B 类网络：非 RFC1918 但非公网的段。显式列出是必要的：
#: 本机 Python 里 ``100.64.1.2`` 的 ``is_private`` 与 ``is_reserved`` 全是
#: False（``is_global`` 也是 False），只靠标志位会漏判成 C 类。
_CLASS_B_NETWORKS = (
    (ipaddress.ip_network("198.18.0.0/15"), "benchmarking-198.18/15"),
    (ipaddress.ip_network("100.64.0.0/10"), "cgnat-100.64/10"),
    (ipaddress.ip_network("192.0.0.0/24"), "ietf-protocol-192.0.0/24"),
    (ipaddress.ip_network("192.0.2.0/24"), "test-net-1-192.0.2/24"),
    (ipaddress.ip_network("198.51.100.0/24"), "test-net-2-198.51.100/24"),
    (ipaddress.ip_network("203.0.113.0/24"), "test-net-3-203.0.113/24"),
    (ipaddress.ip_network("192.88.99.0/24"), "6to4-relay-192.88.99/24"),
    (ipaddress.ip_network("2001:db8::/32"), "documentation-2001:db8/32"),
    # admin-check-b: ORCHIDv2/documentation read class C (is_global
    # in this Python) though neither is a global unicast destination.
    (ipaddress.ip_network("2001:20::/28"), "orchidv2-2001:20/28"),
    (ipaddress.ip_network("3fff::/20"), "documentation-3fff/20"),
)

#: A 类里运营者已配置的 LAN Ollama 例外只豁免 RFC1918 段（见模块注释）。
_RFC1918_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)
# 已知本地推理服务的回环端口：这些端口放行，其余回环端口按 SSRF 拒绝。
LOCAL_INFERENCE_PORTS = frozenset({11434, 1234, 8000, 8080})


def _normalize_host(host: Optional[str]) -> str:
    """主机名归一化：小写、去首尾空白、去末尾的点、IDN 转 punycode。

    端口不参与身份判定（调用方已用 ``urlparse().hostname`` 去掉端口）。
    非法主机名原样返回小写形式，由后续校验拒绝。
    """
    # admin-check: container/huge/control-char host judged, never crash.
    text = host_text_or_none(host)
    value = text.lower().rstrip(".") if text else ""
    if not value:
        return value
    try:
        # IDN 归一唯一权威 idna（UTS46，src/common/idna_host）：
        # stdlib IDNA2003 会把 faß.de 映射成另一个域名 fass.de，
        # 白名单比对对象与实际建连域名不一致，已退役。
        return to_ascii_hostname(value)
    except ValueError:
        return value


def _is_ip_literal(host: str) -> bool:
    # 非规范数字形态也是字面量：走代理时跳过 DNS 层的前提是
    # 「域名」，2130706433 这类形态代理会直连回环，必须走第 2 层。
    # 结辩：True 在此是「按 IP 字面量处理」，非法数字形态走第 2 层
    # SSRF 拦截是 fail-closed，不是谎报成功。
    # nosemgrep: jarvis-swallow-exception-return-success
    try:
        return literal_ip_address(host) is not None
    except ValueError:
        return True


_NUMERIC_HOST_RE = re.compile(
    r"(?:0[xX][0-9a-fA-F]+|[0-9]+)"
    r"(?:\.(?:0[xX][0-9a-fA-F]+|[0-9]+))*")


def literal_ip_address(host: Optional[str]):
    """字面 IP 唯一权威：规范形 + inet_aton 数字形态。

    ``2130706433`` / ``0xc0a80001`` / ``127.1`` / ``127.0x1`` /
    ``0177.0.0.1`` 等形态 ipaddress 不认，但系统解析器与浏览器
    会当 IP 建连——守卫只认规范形即 SSRF 绕过面（url-sweep
    实证浏览器 route guard 放行 3232235521=192.168.0.1）。
    非字面主机名返回 None；数字形态但非法（999.1）抛 ValueError
    让调用方 fail-closed。IPv4-mapped IPv6 按 IPv4 返回。
    """
    text = host_text_or_none(host)
    value = text.strip("[]").lower().rstrip(".") if text else ""
    if not value:
        return None
    try:
        return _coerce_address(ipaddress.ip_address(value))
    except ValueError:
        pass
    if _NUMERIC_HOST_RE.fullmatch(value):
        try:
            return ipaddress.ip_address(socket.inet_aton(value))
        except OSError as exc:
            raise ValueError(f"invalid numeric host: {value!r}") from exc
    return None


def _classify_address(address) -> Tuple[str, str]:
    """把解析地址分成 A（永远拦）/ B（可信才放）/ C（正常放）。

    返回 ``(类别, 段名)``；段名只用于日志与审计，不记具体 IP。
    判定顺序：A（显式网络 + 标志位）→ B（显式网络 + 标志位）→ C；
    既非 A 也非 B、但 ``is_global`` 为 False 的未知地址按 B 处理
    （向可信收敛，不默认放行）。
    """
    judged = judged_address_or_none(address)
    if judged is None:
        # egress-check-b: garbage/evil-subclass address crashed and
        # echoed property exception text; unreadable reads class A.
        return "A", "invalid"
    # egress-check-c: NAT64/6to4/compatible embedding metadata/
    # loopback/RFC1918 read class B and trusted DNS rode it in;
    # classify by the embedded IPv4 (sole authority admin_value).
    embedded = embedded_ipv4_addresses(judged)
    if embedded:
        # egress-check-d: Teredo embeds server+external; worst wins.
        ranked = sorted((_classify_address(item) for item in embedded),
                        key=lambda item: "ABC".index(item[0]))
        return ranked[0]
    address = judged
    for network in _CLASS_A_NETWORKS:
        if address.version == network.version and address in network:
            if address.is_loopback:
                return "A", "loopback"
            if address.is_link_local:
                return "A", "link-local"
            if address.is_multicast:
                return "A", "multicast"
            if address.is_unspecified:
                return "A", "unspecified"
            if any(
                address.version == net.version and address in net
                for net in _RFC1918_NETWORKS
            ):
                return "A", f"rfc1918-{network}"
            return "A", str(network)
    if (
        address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_unspecified
    ):
        return "A", "loopback" if address.is_loopback else (
            "link-local" if address.is_link_local else (
                "multicast" if address.is_multicast else "unspecified"
            )
        )
    for network, name in _CLASS_B_NETWORKS:
        if address.version == network.version and address in network:
            return "B", name
    if any(getattr(address, flag) for flag in ("is_private", "is_reserved")):
        return "B", "reserved-private"
    if address.is_global:
        return "C", "global"
    return "B", "non-global-unknown"


def classify_address(address) -> Tuple[str, str]:
    """公开版地址分类（A/B/C），供保存时校验与浏览器工具复用同一口径。

    保存时校验（``gateway.models._assert_url_allowed``）与运行时校验
    （:func:`assert_safe_runtime_target`）必须同源：同一主机在保存时被
    拦、运行时却放行（或反之）就是缺陷（验收 D1）。各调用方只决定
    B 类是否放行（可信厂商/白名单/代理），分类本身只有这一份。
    """
    return _classify_address(address)


def normalize_host(host: Optional[str]) -> str:
    """公开版主机名归一化，与 :func:`is_trusted_host` 内部口径一致。"""
    return _normalize_host(host)


def _log_decision(
    *,
    host: str,
    layer: int,
    decision: str,
    ip_class: str,
    context: str,
    proxied: Optional[bool],
) -> None:
    """记一条守卫裁决日志：只有归一化主机名与类别，没有具体 IP 与凭据。"""
    _logger.info(
        "net_guard host=%s layer=%s decision=%s ip_class=%s context=%s proxied=%s",
        host,
        layer,
        decision,
        ip_class,
        context,
        proxied,
    )


# ---------------------------------------------------------------------------
# Owner 白名单（配置文件，运行时可改，只 Owner 能改——写接口在网关侧）
# ---------------------------------------------------------------------------

_ALLOWLIST_CACHE: Dict[str, object] = {
    "path": None,
    "mtime": None,
    "size": None,
    "hosts": frozenset(),
    "entries": [],
}
_ALLOWLIST_LOCK = threading.Lock()


def allowlist_path() -> str:
    """Owner 白名单文件路径（数据目录；环境变量只覆盖路径）。

    优先级：``JARVIS_NET_GUARD_ALLOWLIST_FILE`` > ``JARVIS_DATA_DIR`` >
    仓库 ``data/``。与账号设置文件同一约定（``resolve_store_path``）。
    """
    from ..common.data_paths import repo_root, resolve_store_path

    return resolve_store_path(
        ALLOWLIST_FILENAME,
        repo_root() / "data" / ALLOWLIST_FILENAME,
        env_var=ALLOWLIST_FILE_ENV,
    )


def validate_allowlist_entry(entry: object) -> Tuple[Optional[Dict[str, Optional[str]]], Optional[str]]:
    """校验一条 Owner 白名单条目；合法返回 ``(规范化条目, None)``。

    规则（设计稿 §4.2）：``host`` 必填，只能是单个主机名（小写、无 scheme、
    无路径、无端口、无 ``*`` 通配符、无 IP 字面量、无 ``.example.com``
    后缀写法）；``label``/``reason`` 必填；``expires_at`` 可空（``YYYY-MM-DD``
    或 ISO 时间）。返回的条目只含 ``host``/``label``/``reason``/
    ``expires_at`` 四个字段。
    """
    if type(entry) is not dict:
        return None, "条目必须是对象"
    # egress-check-e: shadow duplicate keys (fullwidth/case host)
    # silently ignored beside the exact key; whole entry refused.
    if not allowlist_entry_keys_ok(entry):
        return None, "条目字段形状不合法"
    # admin-check-b: evil str-subclass keys ran eq hooks on .get()
    # and crashed the admin endpoint; exact-str-key view only.
    entry = {key: value for key, value in entry.items()
             if type(key) is str}
    raw_host = entry.get("host")
    # admin-check-b: megabyte padding was strip-copied/scanned first.
    if type(raw_host) is not str or len(raw_host) > 1536 \
            or not raw_host.strip():
        return None, "host 必填"
    host = _normalize_host(raw_host)
    if (
        "://" in raw_host
        or "/" in raw_host
        or ":" in raw_host
        or "*" in raw_host
        or host.startswith(".")
        or ".." in host
        or " " in host
    ):
        return None, "host 只能是单个主机名，不能带 scheme、路径、端口、通配符或后缀写法"
    if host in ("localhost",) or host.endswith(".localhost"):
        return None, "localhost 不需要也不允许加入白名单"
    # egress-check-e: internal-suffix names resolve inside a proxy;
    # allowlisting one resurrects the proxied DNS-layer skip for
    # metadata/LAN names (localhost was already refused).
    if internal_hostname_shape(host):
        return None, "内网主机名不允许加入白名单"
    if _is_ip_literal(host):
        return None, "host 不能是 IP 地址"
    if host in TRUSTED_VENDOR_HOSTS:
        return None, "该域名已在内置可信厂商列表里，无需添加"
    labels = host.split(".")
    # admin-check: label>63 / total>253 / numeric TLD judged here.
    if not hostname_shape_ok(host) or any(
        not all(ch.isalnum() or ch == "-" for ch in label) or label.startswith("-") or label.endswith("-")
        for label in labels
    ):
        return None, "host 不是合法主机名"
    # admin-check: unbounded/newline label+reason rode file and audit.
    label = admin_text_or_none(entry.get("label"), MAX_LABEL_TEXT)
    reason = admin_text_or_none(entry.get("reason"), MAX_REASON_TEXT)
    if label is None:
        return None, "label 必填（写清这是什么端点）"
    if reason is None:
        return None, "reason 必填（写清为什么要加）"
    expires_at = entry.get("expires_at")
    if expires_at is not None:
        if type(expires_at) is not str or len(expires_at) > 1088 \
                or not expires_at.strip():
            return None, "expires_at 须为空或日期"
        # admin-check: sidecar/parse failure is invalid, never a 500;
        # an already-expired entry must not add as fake success.
        if _expiry_moment(expires_at.strip()) is None:
            return None, "expires_at 不是合法日期"
        if _entry_expired({"expires_at": expires_at.strip()}):
            return None, "expires_at 已过期"
    return (
        {
            "host": host,
            "label": label,
            "reason": reason,
            "expires_at": (expires_at.strip() if type(expires_at) is str else None),
        },
        None,
    )


def _expiry_moment(raw: object) -> Optional[datetime]:
    """过期时刻判定：垃圾/解析失败读 None，绝不崩管理面。"""
    if type(raw) is not str or len(raw) > 1088 or not raw.strip():
        return None
    text = raw.strip()
    if len(text) > 64:
        return None
    try:
        moment = parse_iso_datetime(text)
    except Exception:  # noqa: BLE001 - sidecar down = invalid, not 500
        try:
            moment = datetime.combine(
                date.fromisoformat(text), datetime.min.time())
        except Exception:  # noqa: BLE001
            return None
    if type(moment) is not datetime:
        return None
    if moment.tzinfo is None:
        # naive 是用户写的本地墙钟：按本地时区在该日期的偏移盖章
        # （ZoneInfo 算 DST），不能拿今天的固定偏移快照套未来日期。
        try:
            from src.tasks.reminder_time import local_timezone

            moment = moment.replace(tzinfo=local_timezone())
        except Exception:  # noqa: BLE001
            return None
    return moment


def _entry_expired(entry: Dict[str, Optional[str]], *, now: Optional[datetime] = None) -> bool:
    # admin-check: tampered entry/now shapes fail closed, never crash
    # and never resurrect an entry.
    if type(entry) is not dict:
        return True
    # admin-check-b: evil key eq hooks crashed the expiry read.
    raw = next((value for key, value in entry.items()
                if type(key) is str and key == "expires_at"), None)
    # egress-check-e: evil str-subclass raw ran its eq hook on == "".
    if raw is None or (type(raw) is str and raw == ""):
        return False
    moment = _expiry_moment(raw)
    if moment is None:
        return True  # 解析不出的过期时间按已失效处理
    # egress-check-e: evil datetime-subclass now ran tzinfo hooks.
    if type(now) is not datetime:
        now = datetime.now().astimezone()
    elif now.tzinfo is None:
        try:
            from src.tasks.reminder_time import local_timezone

            now = now.replace(tzinfo=local_timezone())
        except Exception:  # noqa: BLE001
            now = datetime.now().astimezone()
    return moment <= now


def _load_owner_allowlist_uncached(path: str) -> Tuple[Set[str], List[Dict[str, Optional[str]]]]:
    """读一次白名单文件并校验；文件缺失/损坏一律按空名单 fail-closed。"""
    # admin-check: container path / non-UTF8 / huge file / fake
    # version / duplicate entries judged, never crash or double-count.
    if not isinstance(path, (str, os.PathLike)):
        return set(), []
    try:
        with open(path, "rb") as handle:
            raw_bytes = handle.read(MAX_ALLOWLIST_FILE_BYTES + 1)
    except FileNotFoundError:
        return set(), []
    except (OSError, ValueError, TypeError) as exc:
        _logger.error(
            "net_guard allowlist unreadable error=%s", type(exc).__name__)
        return set(), []
    if len(raw_bytes) > MAX_ALLOWLIST_FILE_BYTES:
        _logger.error("net_guard allowlist oversized; empty allowlist")
        return set(), []
    try:
        raw = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        _logger.error("net_guard allowlist not utf-8; empty allowlist")
        return set(), []
    # egress-check-b: duplicate JSON keys last-wins flipped the
    # entries/host; strict parse (dup keys / NaN rejected) fail-closed.
    from src.common.atomic_value import strict_json_loads

    ok, payload = strict_json_loads(raw)
    if not ok:
        _logger.error(
            "net_guard allowlist corrupt error=%s; empty allowlist",
            "strict-json",
        )
        return set(), []
    if not isinstance(payload, dict) or not allowlist_version_ok(
            payload.get("version")):
        _logger.error("net_guard allowlist bad version; empty allowlist")
        return set(), []
    entries = payload.get("entries")
    if not isinstance(entries, list):
        _logger.error(
            "net_guard allowlist corrupt error=%s; empty allowlist",
            "entries is not a list",
        )
        return set(), []
    hosts: Set[str] = set()
    valid: List[Dict[str, Optional[str]]] = []
    # admin-check-b: slicing the first 50 let expired/invalid stock
    # rows block every valid entry after them; scan bounded rows
    # until the valid cap is actually reached.
    for item in entries[:1000]:
        if len(valid) >= ALLOWLIST_MAX_ENTRIES:
            break
        normalized, error = validate_allowlist_entry(item)
        if error is not None or normalized is None:
            _logger.warning("net_guard allowlist entry skipped error=%s", error)
            continue
        if normalized["host"] in hosts:
            continue
        if _entry_expired(normalized):
            continue
        hosts.add(normalized["host"])
        valid.append(normalized)
    return hosts, valid


def load_owner_allowlist() -> Tuple[Set[str], List[Dict[str, Optional[str]]]]:
    """Owner 白名单（mtime 缓存；文件改动后下次请求即生效，不用重启）。

    返回 ``(生效主机名集合, 规范化条目列表)``。文件损坏时记错并返回空集。
    """
    path = allowlist_path()
    try:
        stat = Path(path).stat()
        mtime, size = stat.st_mtime_ns, stat.st_size
    except OSError:
        mtime, size = None, None
    with _ALLOWLIST_LOCK:
        if (
            _ALLOWLIST_CACHE.get("path") == path
            and _ALLOWLIST_CACHE.get("mtime") == mtime
            and _ALLOWLIST_CACHE.get("size") == size
        ):
            cached = allowlist_cache_or_none(
                _ALLOWLIST_CACHE.get("hosts"),
                _ALLOWLIST_CACHE.get("entries"))
            if cached is not None:
                return cached
            # Garbage cache shape: reload from file (fail-closed),
            # never split a bare-string hosts into characters.
        hosts, entries = _load_owner_allowlist_uncached(path)
        _ALLOWLIST_CACHE.update(
            {"path": path, "mtime": mtime, "size": size, "hosts": frozenset(hosts), "entries": entries}
        )
        return set(hosts), list(entries)


def refresh_owner_allowlist() -> None:
    """写接口保存后主动刷新缓存（下次请求即用新名单）。"""
    with _ALLOWLIST_LOCK:
        _ALLOWLIST_CACHE.update({"path": None, "mtime": None, "size": None, "hosts": frozenset(), "entries": []})


def get_owner_allowlist_hosts() -> Set[str]:
    """当前生效的 Owner 白名单主机名集合（供调用方与诊断用）。"""
    hosts, _ = load_owner_allowlist()
    return hosts


def is_trusted_host(host: Optional[str], *, extra_hosts: Optional[Collection[str]] = None) -> bool:
    """第 1 层身份：精确主机名是否在可信名单里（内置厂商 + Owner 白名单）。

    ``extra_hosts`` 是调用方本次传入的补充名单（如测试）；不做后缀匹配，
    不做子串匹配。
    """
    normalized = _normalize_host(host)
    if not normalized:
        return False
    if normalized in TRUSTED_VENDOR_HOSTS:
        return True
    # admin-check: bare-string extra_hosts char-split made "a" trusted.
    if extra_hosts:
        if any(_normalize_host(item) == normalized
               for item in extra_host_items(extra_hosts)):
            return True
    return normalized in get_owner_allowlist_hosts()


def request_uses_proxy(
    url: str, *, explicit_proxy: Optional[str] = None, trust_env: bool = True
) -> bool:
    """按 HTTP 客户端实际会用的代理配置，判断本次请求是否真的走代理。

    调用方必须把自己真实的传输配置传进来（显式 ``proxy`` / 是否读环境变量），
    本函数只做判断，不猜配置：

    * 显式代理 → 走代理（回环与本机地址除外，代理绕过它们没有意义）；
    * 否则读环境代理（``urllib.request.getproxies()``，与 ``web_research`` 同款
      先例）：有**对应 scheme** 的代理且主机不在 bypass 清单里 → 走代理。
      不做跨 scheme 回退：urllib ``ProxyHandler`` 与 httpx ``trust_env``
      都只按 scheme 取代理，只有 ``HTTP_PROXY`` 时 https 请求实际直连，
      判成走代理会把 SSRF 的 DNS 层整层跳过。``ALL_PROXY`` 同理不计
      （urllib 不用它；httpx 调用方至多多做一次 DNS 校验，fail-closed）；
    * 否则 → 不走代理。判断不出（配置含糊）时调用方应按不走代理处理。

    ``NO_PROXY`` 按最宽口径判绕过（见 :func:`_no_proxy_bypasses`）：
    任一客户端（urllib/httpx）会绕过的写法都算绕过，宁可多做 DNS 校验。
    """
    text = url_text_or_none(url)
    if not text:
        return False
    try:
        parsed = urlparse(text)
        host = (parsed.hostname or "").lower()
        scheme = (parsed.scheme or "").lower()
    except ValueError:
        return False
    if not host or not percent_host_ok(host):
        return False
    if _host_is_loopback(host):
        return False
    from src.common.proxy_value import proxy_url_or_none

    # egress-check-e: an explicit empty/garbage proxy means the
    # client direct-connects or fails; falling back to the env
    # proxy judged "proxied" and skipped the DNS layer.
    if explicit_proxy is not None:
        return proxy_url_or_none(explicit_proxy) is not None
    if trust_env is not True:
        return False
    try:
        import urllib.request

        proxies = urllib.request.getproxies()
        # Garbage env proxy: the client direct-connects or fails, so
        # the guard must not skip its DNS layer as "proxied".
        if proxy_url_or_none(proxies.get(scheme)) is None:
            return False
        return not _no_proxy_bypasses(host, proxies.get("no") or "")
    except Exception:  # noqa: BLE001 - 代理判断本身异常按不走代理处理
        return False


def _no_proxy_bypasses(host: str, no_proxy: str) -> bool:
    """``NO_PROXY`` 是否让任一在用客户端对 ``host`` 绕过代理。

    判定唯一权威 ``src.common.proxy_value.no_proxy_bypasses``
    （proxy-check 收敛：urllib/httpx 并集 + CIDR/scheme 形条目，
    宽绕过 fail-closed）。本名保留供既有调用方。
    """
    from src.common.proxy_value import no_proxy_bypasses

    return no_proxy_bypasses(host, no_proxy)


_PIN_STATE = threading.local()
_REAL_GETADDRINFO = getattr(socket.getaddrinfo, "_jarvis_real", socket.getaddrinfo)

#: pin 有效期。``getaddrinfo`` 不返回 DNS TTL，只能自定上限：60 秒足够
#: 覆盖「校验 → 建连」的 TOCTOU 窗口（含重定向逐跳与连接回退），又不让
#: 长驻线程池拿着陈旧解析跨请求永远放行——过期后下一次校验重新解析。
_PIN_TTL_SECONDS = 60.0
#: 每线程 pin 上限，防长驻线程无界累积；超限淘汰最早钉住的。
_PIN_MAX_ENTRIES = 256
#: pin 时钟（测试可注入假时钟）。
_pin_clock = time.monotonic


def _normalize(value: Optional[str]) -> str:
    text = url_text_or_none(value)
    return text.rstrip("/") if text else ""


def local_ollama_urls() -> set:
    """本机 Ollama 的已知地址（含配置覆盖）。"""
    configured = url_text_or_none(
        os.environ.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_HOST") or ""
    ) or ""
    if configured and not configured.startswith(HTTP_SCHEME_PREFIXES):
        configured = f"http://{configured}"
    urls = {"http://127.0.0.1:11434", "http://localhost:11434"}
    if configured:
        urls.add(configured)
    return {_normalize(url) for url in urls}


def is_local_ollama(raw: Optional[str]) -> bool:
    """是否指向本机 Ollama（原生端口或它的 OpenAI 兼容 ``/v1`` 入口）。"""
    value = _normalize(raw)
    if value in local_ollama_urls():
        return True
    return value.endswith("/v1") and value[: -len("/v1")] in local_ollama_urls()


def coerce_ip_address(address):
    """嵌入 IPv4 的 IPv6 形按嵌入 IPv4 判定（唯一权威 admin_value）。"""
    embedded = embedded_ipv4_or_none(address)
    return embedded if embedded is not None else address


_coerce_address = coerce_ip_address


def _host_is_loopback(host: Optional[str]) -> bool:
    text = host_text_or_none(host)
    if not text:
        return False
    value = text.strip("[]").lower().rstrip(".")
    if value == "localhost" or value.endswith(".localhost"):
        return True
    try:
        address = literal_ip_address(value)
    except ValueError:
        return False
    return bool(address is not None and address.is_loopback)


def is_loopback_target(raw: Optional[str]) -> bool:
    """``raw`` 的主机是否为本机回环（不限制端口）。

    只用于"provider=ollama + 带 Key + http"这一种合法组合：Ollama 可以监听
    任意自定义端口，不能因为端口不在白名单就判定为 SSRF 攻击。
    """
    text = url_text_or_none(raw)
    if not text:
        return False
    try:
        return _host_is_loopback(urlparse(text).hostname)
    except ValueError:
        return False


def is_local_inference_port(raw: Optional[str]) -> bool:
    """回环主机 + 已知本地推理端口（Ollama/LM Studio/vLLM/llama.cpp）。"""
    text = url_text_or_none(raw)
    if not text:
        return False
    try:
        parsed = urlparse(text)
    except ValueError:
        return False
    # egress-check-d: ftp:// loopback read as local inference.
    if parsed.scheme not in HTTP_SCHEMES:
        return False
    if not _host_is_loopback(parsed.hostname):
        return False
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:
        return False
    return port in LOCAL_INFERENCE_PORTS


def is_local_inference_target(raw: Optional[str]) -> bool:
    """``raw`` 是否属于允许回环的本地推理目标。

    覆盖：Ollama 已知地址（含 ``OLLAMA_BASE_URL``）、回环 + 已知推理端口。
    Docker API（2375）、管理面（80/443）等任意回环端口不在白名单内。
    """
    return is_local_ollama(raw) or is_local_inference_port(raw)


def is_local_service_target(raw: Optional[str]) -> bool:
    """``raw`` 是否指向本机/本局域网服务（用于**代理绕过**，不是安全校验）。

    ``localhost``、回环、``0.0.0.0``、私网/链路本地 IP 都按本地服务处理：
    这些地址走系统代理既没有意义，还会把"服务没启动"变成代理返回的 5xx。
    公网域名（哪怕解析到内网）不在此列——解析结果会变，交给
    :func:`assert_safe_runtime_target` 在每次请求前判定。
    """
    text = url_text_or_none(raw)
    if not text:
        return False
    try:
        parsed = urlparse(text)
        host = parsed.hostname
    except ValueError:
        return False
    if not host:
        return False
    value = host.strip().strip("[]").lower().rstrip(".")
    if value == "localhost" or value.endswith(".localhost"):
        return True
    try:
        address = literal_ip_address(value)
    except ValueError:
        return False
    if address is None:
        return False
    return bool(
        address.is_loopback
        or address.is_unspecified
        or address.is_private
        or address.is_link_local
    )


def _pin_key(host) -> str:
    """pin 键归一：与身份判定同口径（小写、去尾点、IDN 转 punycode）。

    校验时 URL 里是 Unicode 主机名、建连时客户端按 punycode 查询（或
    反之、或带尾点）都必须命中同一 pin，否则查不到 pin 就回落真实
    DNS，校验过的地址形同虚设。
    """
    text = host_text_or_none(host)
    return _normalize_host(text.strip("[]")) if text else ""


def _live_pin_entries(host) -> Optional[List[Tuple[int, str]]]:
    """当前线程对 ``host`` 未过期的 pin 条目；无/已过期返回 ``None``。"""
    pins = getattr(_PIN_STATE, "pins", None)
    if type(pins) is not dict or host is None:
        return None
    key = _pin_key(host)
    if not key:
        return None
    return pin_record_entries_or_none(pins.get(key), _pin_clock())


def _pinned_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    """带线程级固定的 ``socket.getaddrinfo``。

    只改写**已校验过且未过期**的主机名；其他查询与未经校验的线程走
    系统解析。已钉住的主机绝不回落真实 DNS——哪怕请求的地址族不在
    pin 里（校验时只有 IPv4、建连时问 AF_INET6）：回落拿到的将是
    未校验地址。无匹配地址族时按系统解析无此族答案的语义抛
    ``gaierror``，fail-closed。
    """
    entries = _live_pin_entries(host)
    if entries:
        # egress-check-c: evil family/port/type hooks crashed or
        # rode the pinned sockaddr; judge exact shapes fail-closed.
        if builtins.type(family) not in (int, socket.AddressFamily) or family not in (
                0, socket.AF_UNSPEC, socket.AF_INET, socket.AF_INET6):
            raise socket.gaierror(socket.EAI_NONAME, "bad address family")
        # egress-check-d: create_connection passes SOCK_STREAM
        # (SocketKind enum) and service-name/None ports; judge the
        # real shapes, convert service names like the system does,
        # and never ignore evil/huge flags.
        if port is None:
            port = 0
        elif builtins.type(port) is str and 0 < len(port) <= 32 \
                and all(ch.isascii() and (ch.isalnum() or ch == "-")
                        for ch in port):
            try:
                port = socket.getservbyname(port)
            except OSError:
                raise socket.gaierror(
                    socket.EAI_NONAME, "bad port") from None
        if builtins.type(port) is not int or not 0 <= port <= 65535:
            raise socket.gaierror(socket.EAI_NONAME, "bad port")
        if builtins.type(type) not in (int, socket.SocketKind) \
                or not 0 <= int(type) <= 65535 \
                or builtins.type(proto) is not int \
                or not 0 <= proto <= 65535 \
                or builtins.type(flags) is not int \
                or not 0 <= flags <= 65535:
            raise socket.gaierror(socket.EAI_NONAME, "bad socket type")
        results = []
        for address_family, address_text in entries:
            if family not in (0, socket.AF_UNSPEC, address_family):
                continue
            if address_family == socket.AF_INET6:
                sockaddr = (address_text, port, 0, 0)
            else:
                sockaddr = (address_text, port)
            results.append(
                (
                    address_family,
                    type or socket.SOCK_STREAM,
                    proto or socket.IPPROTO_TCP,
                    "",
                    sockaddr,
                )
            )
        if results:
            return results
        raise socket.gaierror(
            socket.EAI_NONAME,
            "pinned host has no validated address for requested family",
        )
    return _REAL_GETADDRINFO(host, port, family, type, proto, flags)


_pinned_getaddrinfo._jarvis_real = _REAL_GETADDRINFO
_pinned_getaddrinfo._jarvis_pinned = True
if not getattr(socket.getaddrinfo, "_jarvis_pinned", False):
    socket.getaddrinfo = _pinned_getaddrinfo


def _pin_resolution(host: str, addresses) -> None:
    """把本次校验过的地址固定到当前线程（覆盖该主机上次的固定）。

    顺手清掉已过期条目并封顶总数，长驻线程不无界累积。
    """
    judged = address_objects_or_none(addresses)
    key = _pin_key(host)
    if judged is None or not key:
        return
    entries = []
    seen = set()
    for address in judged:
        address_family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
        entry = (address_family, str(address))
        if entry not in seen:
            seen.add(entry)
            entries.append(entry)
    now = _pin_clock()
    existing = getattr(_PIN_STATE, "pins", None)
    current = {
        name: record
        for name, record in (existing.items() if type(existing) is dict else ())
        if type(name) is str
        and pin_record_entries_or_none(record, now) is not None
    }
    current[key] = (now + _PIN_TTL_SECONDS, entries)
    while len(current) > _PIN_MAX_ENTRIES:
        current.pop(next(iter(current)))
    _PIN_STATE.pins = current


def pin_validated_resolution(host: str, addresses) -> None:
    """公开版 pin：调用方已按更严口径校验过的解析结果钉到本线程。

    供 enterprise_apps 等自有分类口径（只许 C 类）的面复用同一
    pin 机制，适配器建连时 getaddrinfo 只拿到校验过的地址。
    """
    _pin_resolution(host, addresses)


def assert_safe_runtime_target(
    base_url: Optional[str],
    *,
    context: str = "模型服务",
    allow_private_service: bool = False,
    allow_loopback: bool = False,
    has_credential: bool = False,
    allowlist: Optional[Collection[str]] = None,
    proxied: Optional[bool] = None,
) -> None:
    """每次真实请求前校验 ``base_url``；不安全时抛 ``RuntimeTargetRejected``。

    三层顺序执行，任一层拒绝即停（见模块注释）：

    * 第 0 层形状：``http``/``https``、无 URL 内嵌凭据、带 Key 时 ``https``
      （http 仅限本机 Ollama/本地推理端口）；
    * 第 1 层身份：``allowlist``（调用方补充）+ 内置可信厂商 + Owner 白名单；
    * 第 2 层地址：A 类永远拦；B 类只在第 1 层通过时放行（记警告日志）；
      C 类正常放行。多地址混合时任一 A 类即整次拒绝。
    * 第 3 层传输：``proxied=True`` 且主机是域名时跳过第 2 层（本地 DNS
      答案不是连接目标）；IP 字面量主机永远走第 2 层；``proxied=None``
      按不走代理处理（fail-closed）。

    校验通过后解析结果会被线程级固定，后续同主机的 ``getaddrinfo`` 不再
    重新查询，消除 DNS rebinding 的 TOCTOU 窗口。

    ``allow_private_service=True`` 只给 Ollama provider 用：它允许
    ``OLLAMA_BASE_URL`` 指向的**这台机器运营者自己配置的** Ollama 服务
    （可能是局域网里的另一台机器）。本轮收窄：只豁免 RFC1918 私网地址，
    链路本地/组播/未指定地址不在此例外内。其他 provider 不得借它打开私网。
    """
    context = context_text_or_default(context)
    allow_private_service = permit_flag(allow_private_service)
    allow_loopback = permit_flag(allow_loopback)
    has_credential = credential_flag(has_credential)
    if base_url is None:
        return
    value = url_text_or_none(base_url)
    if value is None:
        raise RuntimeTargetRejected(
            f"{context}地址形状不合法，已拒绝请求。", kind="hostname")
    if not value:
        return
    try:
        parsed = urlparse(value)
    except ValueError:
        raise RuntimeTargetRejected(
            f"{context}地址形状不合法，已拒绝请求。", kind="hostname"
        ) from None
    if parsed.scheme not in HTTP_SCHEMES:
        raise RuntimeTargetRejected(
            f"{context}地址只支持 http/https，已按安全策略拒绝。",
            kind="scheme",
        )
    # egress-check-d: empty userinfo (https://@host) is still userinfo.
    if parsed.username or parsed.password or "@" in parsed.netloc:
        raise RuntimeTargetRejected(
            f"{context}地址不能包含用户名或密码，请把凭据单独填在 Key 里。",
            kind="credential",
        )
    if (
        has_credential
        and parsed.scheme == "http"
        and not (
            is_local_inference_port(value)
            or (allow_loopback and is_loopback_target(value))
        )
    ):
        raise RuntimeTargetRejected(
            f"{context}带 Key 时必须使用 https；http 明文只允许本机 "
            "Ollama/本地推理端口（11434/1234/8000/8080）。",
            kind="key_http",
        )
    host = parsed.hostname
    if not host or not percent_host_ok(host):
        raise RuntimeTargetRejected(
            f"{context}地址缺少合法主机名，已拒绝请求。",
            kind="hostname",
        )
    try:
        written_port = parsed.port
    except ValueError:
        written_port = -1
    if not port_shape_ok(written_port):
        # egress-check-b: :99999/:443abc/:0 rode the proxied DNS
        # skip (port only read on the direct path); shape layer
        # judges the written port before any layer skip.
        raise RuntimeTargetRejected(
            f"{context}地址端口不合法，已拒绝请求。",
            kind="hostname",
        )
    normalized_host = _normalize_host(host)
    trusted = is_trusted_host(normalized_host, extra_hosts=allowlist)
    host_is_literal = _is_ip_literal(normalized_host)
    if not host_is_literal and not egress_hostname_shape_ok(normalized_host):
        # egress-check-c: malformed/shadow hostname rode the proxied
        # DNS skip; shape layer judges labels before any layer skip.
        raise RuntimeTargetRejected(
            f"{context}地址缺少合法主机名，已拒绝请求。",
            kind="hostname",
        )
    if proxied is True and not host_is_literal and not trusted \
            and internal_hostname_shape(normalized_host) \
            and not (allow_loopback or is_local_inference_target(value)
                     or (allow_private_service and is_local_ollama(value))):
        # egress-check-c: internal/metadata names resolve inside
        # the proxy; untrusted internal names never skip DNS layer.
        raise RuntimeTargetRejected(
            f"{context}地址指向内网主机名，已按安全策略拒绝。",
            kind="hostname",
        )
    if proxied is True and not host_is_literal:
        # 第 3 层：走代理时本地 DNS 答案不是连接目标，跳过第 2 层。
        _log_decision(
            host=normalized_host,
            layer=3,
            decision="skip_dns",
            ip_class="-",
            context=context,
            proxied=True,
        )
        return
    skip_private = allow_private_service and is_local_ollama(value)
    loopback_permitted = allow_loopback or is_local_inference_target(value)
    # pin 命中时本次解析拿到的就是钉住地址集：按本次策略复检即可，
    # 不刷新 TTL——否则请求间隔小于 TTL 的忙线程 pin 永不过期，
    # DNS 变更永远不复检。
    had_live_pin = _live_pin_entries(host) is not None
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError, ValueError):
        raise RuntimeTargetRejected(
            f"{context}地址当前无法解析，已停止请求；请检查主机名或网络。",
            kind="dns_failed",
        ) from None
    if type(infos) not in (list, tuple) or not infos or len(infos) > 64:
        raise RuntimeTargetRejected(
            f"{context}地址解析结果异常，已停止请求。",
            kind="address_invalid",
        )
    validated = []
    worst_class = "C"
    worst_segment = "global"
    for info in infos:
        info_text = info_address_text_or_none(info)
        try:
            if info_text is None:
                raise ValueError("bad info")
            address = _coerce_address(ipaddress.ip_address(info_text))
        except ValueError:
            raise RuntimeTargetRejected(
                f"{context}地址解析结果异常，已停止请求。",
                kind="address_invalid",
            ) from None
        ip_class, segment = _classify_address(address)
        effective = embedded_ipv4_or_none(address) or address
        if effective.is_loopback:
            if not loopback_permitted:
                _log_decision(
                    host=normalized_host,
                    layer=2,
                    decision="deny",
                    ip_class="A-loopback",
                    context=context,
                    proxied=proxied,
                )
                raise RuntimeTargetRejected(
                    f"{context}地址指向本机回环，已按 SSRF 策略拒绝；"
                    "只有 Ollama/本地推理端口允许回环。",
                    kind="address_class_a",
                )
            validated.append(address)
            continue
        if ip_class == "A":
            if skip_private and any(
                effective.version == net.version and effective in net
                for net in _RFC1918_NETWORKS
            ):
                # 运营者已配置的 LAN Ollama（窄口子，见模块注释）。
                validated.append(address)
                worst_class, worst_segment = "A", f"rfc1918-allowed:{segment}"
                continue
            _log_decision(
                host=normalized_host,
                layer=2,
                decision="deny",
                ip_class=f"A-{segment}",
                context=context,
                proxied=proxied,
            )
            raise RuntimeTargetRejected(
                f"{context}地址指向内网/本机，已按安全策略拒绝。",
                kind="address_class_a",
            )
        if ip_class == "B":
            if skip_private:
                validated.append(address)
                worst_class, worst_segment = "B", segment
                continue
            if not trusted:
                _log_decision(
                    host=normalized_host,
                    layer=2,
                    decision="deny",
                    ip_class=f"B-{segment}",
                    context=context,
                    proxied=proxied,
                )
                raise RuntimeTargetRejected(
                    f"{context}地址解析到了运营商保留段，且域名不在可信名单里；"
                    "Owner 可在设置里加白名单，或直接手填模型名。",
                    kind="address_class_b_untrusted",
                )
            _logger.warning(
                "net_guard host=%s layer=2 decision=allow ip_class=B-%s "
                "context=%s proxied=%s trusted_vendor_or_allowlist",
                normalized_host,
                segment,
                context,
                proxied,
            )
            validated.append(address)
            worst_class, worst_segment = "B", segment
            continue
        validated.append(address)
    if not had_live_pin:
        _pin_resolution(host, validated)
    _log_decision(
        host=normalized_host,
        layer=2,
        decision="allow",
        ip_class=f"{worst_class}-{worst_segment}" if worst_class != "C" else "C-global",
        context=context,
        proxied=proxied,
    )


def resolve_connection_target(
    base_url: Optional[str],
    *,
    context: str = "模型服务",
    allow_private_service: bool = False,
    allow_loopback: bool = False,
    has_credential: bool = False,
    allowlist: Optional[Collection[str]] = None,
    proxied: Optional[bool] = None,
) -> list:
    """为实际建连取回**已校验**的地址列表；拿不到就拒绝（fail-closed）。

    供 HTTP 传输层（见 ``providers._guarded_transport_cls``）在建连前调用，
    让"守卫钉住/校验过的解析结果"成为唯一建连依据，而不是依赖 SDK 建连时
    恰好再次命中 ``socket.getaddrinfo`` 钉住：

    * 每次都走 :func:`assert_safe_runtime_target` 按**本次**策略参数
      （回环/私网放行、带 Key、allowlist）复检：pin 命中时复检对象是
      钉住的地址集、不重新查询 DNS（同名漂移/校验后翻转都动不了连接
      目标），但上一次校验的放行口径绝不串扰到这一次——例如本机推理
      口径钉住的回环地址，换一个不允许回环的调用方必须被拒绝；
    * pin 已过期/未钉住 → 重新解析、校验、钉住后返回。

    走代理时（``proxied=True`` 且主机是域名）：本地 DNS 不是连接目标，
    返回空列表——调用方保留主机名交由代理转发，不做 IP 改写。
    IP 字面量主机即使走代理也照常校验并返回钉住地址。

    返回条目形如 ``[(AF_INET, "1.2.3.4"), ...]``，顺序与解析结果一致，调用
    方按序逐个尝试（与 ``socket.create_connection`` 相同的回退语义）。校验
    不通过（解析失败/私网/回环未放行/带 Key http）时抛
    :class:`RuntimeTargetRejected`，调用方必须中止连接，不得退回自行解析。
    """
    context = context_text_or_default(context)
    if base_url is None:
        return []
    value = url_text_or_none(base_url)
    if value is None:
        raise RuntimeTargetRejected(
            f"{context}地址形状不合法，已拒绝请求。", kind="hostname")
    if not value:
        return []
    try:
        parsed = urlparse(value)
    except ValueError:
        raise RuntimeTargetRejected(
            f"{context}地址形状不合法，已拒绝请求。", kind="hostname"
        ) from None
    host = parsed.hostname
    if not host or not percent_host_ok(host):
        raise RuntimeTargetRejected(
            f"{context}地址缺少合法主机名，已拒绝请求。",
            kind="hostname",
        )
    if proxied is True and not _is_ip_literal(_normalize_host(host)):
        # 走代理：先过第 0 + 第 1 层（域名身份与形状），第 2 层跳过。
        assert_safe_runtime_target(
            value,
            context=context,
            allow_private_service=allow_private_service,
            allow_loopback=allow_loopback,
            has_credential=has_credential,
            allowlist=allowlist,
            proxied=True,
        )
        return []
    assert_safe_runtime_target(
        value,
        context=context,
        allow_private_service=allow_private_service,
        allow_loopback=allow_loopback,
        has_credential=has_credential,
        allowlist=allowlist,
        proxied=proxied,
    )
    entries = _live_pin_entries(host)
    if not entries:
        # assert 成功后必已钉住；到不了这里，兜底按 fail-closed 处理。
        raise RuntimeTargetRejected(
            f"{context}地址未取得已校验的连接目标，已停止请求。",
            kind="address_invalid",
        )
    return list(entries)
