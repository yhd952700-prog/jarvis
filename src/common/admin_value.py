"""Owner 管理面形状判定唯一权威（admin-check 2026-12-27）。

Owner 白名单（net_guard）此前：extra_hosts 裸串逐字拆、单字
host 假可信；容器 host/条目崩；label/reason 十万字与换行照收
骑文件与审计；host 标签超 63/总长超 253/数字 TLD 照收；
过期解析异常只捕 ValueError、sidecar 不可用即崩管理端点；
存量文件重复条目多份、version="false" 照收、非 UTF-8 崩读面。
本模块只做形状判定，IDN 归一归 idna_host、ISO 解析归 iso_time。
"""
from __future__ import annotations

from typing import Any, List, Optional

MAX_HOST_TEXT = 512
MAX_HOSTNAME = 253
MAX_HOST_LABEL = 63
MAX_LABEL_TEXT = 200
MAX_REASON_TEXT = 500
MAX_EXTRA_HOSTS = 1000
MAX_ALLOWLIST_FILE_BYTES = 1024 * 1024


def host_text_or_none(value: Any) -> Optional[str]:
    """主机文本：只认有界真字符串，容器/垃圾读 None 不崩不回吐。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_HOST_TEXT:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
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
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return text


def extra_host_items(value: Any) -> List[str]:
    """补充名单容器判定：裸串是一个条目，绝不逐字拆。"""
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set, frozenset)):
        return [item for item in list(value)[:MAX_EXTRA_HOSTS]
                if isinstance(item, str)]
    return []


def allowlist_version_ok(value: Any) -> bool:
    """存量文件版本只认真整数 1（True/"1"/"false" 均不认）。"""
    return type(value) is int and value == 1
