"""Owner 管理面形状判定唯一权威（admin-check 2026-12-27）。

Owner 白名单（net_guard）此前：extra_hosts 裸串逐字拆、单字
host 假可信；容器 host/条目崩；label/reason 十万字与换行照收
骑文件与审计；host 标签超 63/总长超 253/数字 TLD 照收；
过期解析异常只捕 ValueError、sidecar 不可用即崩管理端点；
存量文件重复条目多份、version="false" 照收、非 UTF-8 崩读面。
本模块只做形状判定，IDN 归一归 idna_host、ISO 解析归 iso_time。
"""
from __future__ import annotations

import ipaddress
import math
import socket
from typing import Any, List, Optional, Tuple

MAX_HOST_TEXT = 512
MAX_HOSTNAME = 253
MAX_HOST_LABEL = 63
MAX_LABEL_TEXT = 200
MAX_REASON_TEXT = 500
MAX_EXTRA_HOSTS = 1000
MAX_ALLOWLIST_FILE_BYTES = 1024 * 1024
MAX_URL_TEXT = 16384
MAX_CONTEXT_TEXT = 64
MAX_PIN_ENTRIES = 64

# bidi/format controls: display spoofing in labels, hosts, contexts.
_BIDI_FORMAT = frozenset(
    "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069\ufeff")


def _has_bidi_format(text: str) -> bool:
    return any(ch in _BIDI_FORMAT for ch in text)


def host_text_or_none(value: Any) -> Optional[str]:
    """主机文本：只认有界真字符串，容器/垃圾读 None 不崩不回吐。"""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_HOST_TEXT:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    if _has_bidi_format(text):
        return None
    return text


def hostname_shape_ok(host: str) -> bool:
    """规范化后主机名形状：总长/标签长/TLD 非纯数字（RFC 1035）。"""
    if not host or len(host) > MAX_HOSTNAME:
        return False
    labels = host.split(".")
    if len(labels) < 2:
        return False
    if any(not label or len(label) > MAX_HOST_LABEL for label in labels):
        return False
    if labels[-1].isdigit():
        return False
    return True


def admin_text_or_none(value: Any, limit: int) -> Optional[str]:
    """label/reason：有界单行真文本，换行/控制符/超限读 None。"""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    if _has_bidi_format(text):
        return None
    # egress-check-b: secret-shaped label/reason/context rode the
    # allowlist file and audit log verbatim.
    from src.common.redaction import contains_secret

    if contains_secret(text):
        return None
    return text


def extra_host_items(value: Any) -> List[str]:
    """补充名单容器判定：裸串是一个条目，绝不逐字拆。"""
    if type(value) is str:
        return [value]
    if type(value) in (list, tuple, set, frozenset):
        return [item for item in list(value)[:MAX_EXTRA_HOSTS]
                if type(item) is str]
    return []


def allowlist_version_ok(value: Any) -> bool:
    """存量文件版本只认真整数 1（True/"1"/"false" 均不认）。"""
    return type(value) is int and value == 1


def url_text_or_none(value: Any) -> Optional[str]:
    """出站 URL 文本：只认有界 exact str、无空白/控制符；垃圾读 None。

    exact 空串返回 ""（调用方既有 no-op 口径），与垃圾 None 区分。
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if len(text) > MAX_URL_TEXT:
        return None
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return text


def context_text_or_default(value: Any) -> str:
    """守卫 context 标签：有界单行 exact 文本，否则中性默认零回吐。"""
    return admin_text_or_none(value, MAX_CONTEXT_TEXT) or "模型服务"


def permit_flag(value: Any) -> bool:
    """放行旗标（allow_loopback/private）：只有真 True 放行。"""
    return value is True


def credential_flag(value: Any) -> bool:
    """带凭据旗标：只有真 False/None 读无凭据，垃圾 fail-closed。"""
    return value is not False and value is not None


def address_objects_or_none(value: Any) -> Optional[list]:
    """pin 地址集：exact list/tuple、有界、每项 exact IP 对象。"""
    if type(value) not in (list, tuple) or len(value) > MAX_PIN_ENTRIES:
        return None
    out = []
    for item in value:
        if type(item) not in (ipaddress.IPv4Address, ipaddress.IPv6Address):
            return None
        out.append(item)
    return out


def pin_record_entries_or_none(
    record: Any, now: float
) -> Optional[List[Tuple[int, str]]]:
    """存量 pin 记录判定：(有限到期, [(族, IP 文本)...]) 且未过期。"""
    if type(record) not in (list, tuple) or len(record) != 2:
        return None
    expires_at, entries = record
    if type(expires_at) not in (int, float) or not math.isfinite(expires_at):
        return None
    if type(now) not in (int, float) or not math.isfinite(now):
        return None
    if now >= expires_at:
        return None
    if type(entries) not in (list, tuple) or not entries:
        return None
    if len(entries) > MAX_PIN_ENTRIES:
        return None
    out: List[Tuple[int, str]] = []
    for entry in entries:
        if type(entry) not in (list, tuple) or len(entry) != 2:
            return None
        family, text = entry
        if family not in (socket.AF_INET, socket.AF_INET6):
            return None
        if type(text) is not str or len(text) > 64:
            return None
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            return None
        if (address.version == 6) != (family == socket.AF_INET6):
            return None
        out.append((family, str(address)))
    return out


def info_address_text_or_none(info: Any) -> Optional[str]:
    """getaddrinfo 条目判定：exact 序列、sockaddr 首项有界 exact 文本。"""
    if type(info) not in (list, tuple) or len(info) < 5:
        return None
    sockaddr = info[4]
    if type(sockaddr) not in (list, tuple) or not sockaddr:
        return None
    text = sockaddr[0]
    if type(text) is not str or not text or len(text) > 64:
        return None
    return text


def judged_address_or_none(value: Any):
    """地址对象判定：只认 exact IPv4/IPv6 对象，子类钩子不跑。

    egress-check-b: classify_address 对垃圾/evil 对象崩且回吐
    property 异常文案；判定不了读 None，调用方 fail-closed。
    """
    if type(value) in (ipaddress.IPv4Address, ipaddress.IPv6Address):
        return value
    return None


def percent_host_ok(host: Any) -> bool:
    """主机百分号判定：编码主机绝不按域名跳过 DNS 层。

    egress-check-b: ``%31%32%37.0.0.1`` / ``127.0.0.1%09`` 不是
    字面量、走代理时整层跳过 DNS，代理/客户端解码后直连回环。
    百分号主机（含 IPv6 zone 形）一律形状拒绝，fail-closed。
    """
    return type(host) is str and "%" not in host


def port_shape_ok(port: Any) -> bool:
    """URL 端口判定：None（未写/空端口）或 1..65535 exact int。"""
    return port is None or (type(port) is int and 1 <= port <= 65535)
