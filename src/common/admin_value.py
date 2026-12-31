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
import itertools
import math
import socket
import unicodedata
from typing import Any, List, Optional, Tuple
from src.common.policy_value import JOINER_CHARS, true_bool as _true_bool
from src.common.policy_value import FORMAT_SURROGATE_SEPARATOR_CATEGORIES
permit_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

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


def _has_invisible_shadow(text: str, *, allow_emoji_vs: bool = False) -> bool:
    """隐形影子字符：Cf/Zl/Zp/CGJ/tag/非字符/变体选择符。

    egress-check-c: ZWSP/WJ/CGJ/VS/tag 插入把同一视觉主机/标签拆成
    影子拼写（IDNA 剥离后与可信名收敛、审计面却原样呈现）。
    ZWNJ/ZWJ 合法人名保留；emoji 变体选择符只在正文面保留。
    """
    for index, ch in enumerate(text):
        if ch in JOINER_CHARS:
            continue
        code = ord(ch)
        if unicodedata.category(ch) in FORMAT_SURROGATE_SEPARATOR_CATEGORIES \
                or ch == "\u034f" \
                or 0xE0000 <= code <= 0xE007F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return True
        if "\ufe00" <= ch <= "\ufe0f":
            if allow_emoji_vs is True and index and ord(text[index - 1]) > 0x7F:
                continue
            return True
    return False


def host_text_or_none(value: Any) -> Optional[str]:
    """主机文本：只认有界真字符串，容器/垃圾读 None 不崩不回吐。"""
    if type(value) is not str or len(value) > MAX_HOST_TEXT + 1024:
        # egress-check-d: unbounded padding strip-copied/scanned first.
        return None
    text = value.strip()
    if not text or len(text) > MAX_HOST_TEXT:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    if _has_bidi_format(text) or _has_invisible_shadow(text):
        return None
    if any(ch.isspace() for ch in text):
        return None
    return text


def hostname_shape_ok(host: str) -> bool:
    """规范化后主机名形状：总长/标签长/TLD 非纯数字（RFC 1035）。"""
    if type(host) is not str or not host or len(host) > MAX_HOSTNAME:
        return False
    labels = host.split(".")
    if len(labels) < 2:
        return False
    for label in labels:
        # admin-check-b: underscore/unicode labels passed the shape
        # authority alone; normalized hosts are ASCII LDH labels.
        if not label or len(label) > MAX_HOST_LABEL \
                or label.startswith("-") or label.endswith("-") \
                or not all(ch.isascii() and (ch.isalnum() or ch == "-")
                           for ch in label):
            return False
    if labels[-1].isdigit():
        return False
    return True


def egress_hostname_shape_ok(host: Any) -> bool:
    """出站规范化主机名形状（单标签亦判形，内网判定另见下）。

    egress-check-c: ``example..com``/``-bad-.example.com``/
    ``exa_mple.com`` 走代理时跳过 DNS 层整层放行，代理/客户端
    归一口径与守卫不一致即绕过面；形状层先判标签字符与边缘。
    """
    if type(host) is not str or not host or len(host) > MAX_HOSTNAME:
        return False
    labels = host.split(".")
    for label in labels:
        if not label or len(label) > MAX_HOST_LABEL:
            return False
        if label.startswith("-") or label.endswith("-"):
            return False
        if not all(ch.isascii() and (ch.isalnum() or ch == "-")
                   for ch in label):
            return False
    if len(labels) >= 2 and labels[-1].isdigit():
        return False
    return True


_INTERNAL_SUFFIXES = (
    ".local", ".lan", ".internal", ".intranet", ".corp", ".home",
    ".home.arpa", ".onion", ".localhost",
)


def internal_hostname_shape(host: Any) -> bool:
    """内网主机名形状：单标签或内网后缀（代理在内网解析即 SSRF）。

    egress-check-c: ``metadata.google.internal``/``instance-data``/
    ``foo.local`` 走代理跳过 DNS 层，代理侧解析到元数据/内网；
    未被 Owner/调用方显式信任时不得借代理跳层。
    """
    if type(host) is not str or not host:
        return False
    # admin-check-b: case/trailing-dot spellings read non-internal
    # at the authority itself, whatever the caller normalized.
    value = host.lower().rstrip(".")
    if not value or "." not in value:
        return True
    return value.endswith(_INTERNAL_SUFFIXES)


def admin_text_or_none(value: Any, limit: int) -> Optional[str]:
    """label/reason：有界单行真文本，换行/控制符/超限读 None。"""
    if type(value) is not str or type(limit) is not int \
            or not 1 <= limit <= 10000 or len(value) > limit + 1024:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    # egress-check-d: pure combining marks / punctuation is no label.
    if not any(ch.isalnum() for ch in text):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    if _has_bidi_format(text) or _has_invisible_shadow(
            text, allow_emoji_vs=True):
        return None
    # admin-check-b: NFD/NBSP spellings were shadow label identities;
    # canonical NFC + Zs folding, one presentation per label. Runs
    # after the control/invisible checks so folding cannot launder
    # a newline or line-separator into a single-line label.
    text = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in unicodedata.normalize("NFC", text)).split(" "))
    text = " ".join(part for part in text.split(" ") if part)
    if not text or len(text) > limit:
        return None
    # egress-check-b: secret-shaped label/reason/context rode the
    # allowlist file and audit log verbatim. egress-check-c: a
    # space/NBSP-split secret reassembles past the exact scan.
    from src.common.redaction import contains_secret

    # egress-check-d: combining-mark-split secret reassembles too.
    # admin-check-b: separator-split (sk-/ token, sk-. token) too.
    # egress-check-e: any punctuation separator (sk-\, sk:, sk|,
    # sk~ ...) reassembles the same way; keep only alnum + hyphen.
    compact = "".join(
        ch for ch in unicodedata.normalize("NFKC", text)
        if ch.isalnum() or ch == "-")
    if contains_secret(text) or contains_secret(compact):
        return None
    # admin-check-b: whole-text compaction destroys the word
    # boundary contains_secret needs (MITsk-... reads benign);
    # adjacent-token windows reassemble the split secret alone.
    tokens = "".join(
        ch if (ch.isalnum() or ch == "-") else " "
        for ch in unicodedata.normalize("NFKC", text)
        if ch not in JOINER_CHARS
        and not unicodedata.category(ch).startswith("M")).split()
    for start in range(len(tokens)):
        joined = ""
        for token in tokens[start:start + 4]:
            joined += token
            if contains_secret(" " + joined):
                return None
    return text


def extra_host_items(value: Any) -> List[str]:
    """补充名单容器判定：裸串是一个条目，绝不逐字拆。"""
    if type(value) is str:
        return [value]
    if type(value) in (list, tuple, set, frozenset):
        # egress-check-d: never materialize the whole container first.
        return [item for item in itertools.islice(value, MAX_EXTRA_HOSTS)
                if type(item) is str]
    return []


def allowlist_version_ok(value: Any) -> bool:
    """存量文件版本只认真整数 1（True/"1"/"false" 均不认）。"""
    return type(value) is int and value == 1


_ALLOWLIST_ENTRY_KEYS = ("host", "label", "reason", "expires_at")


def allowlist_entry_keys_ok(entry: Any) -> bool:
    """白名单条目键判定：影子重复键整份拒绝。

    egress-check-e: ``host`` + 全角 ``ｈost`` / ``HOST`` 并存时
    读面只认 exact 键、影子键静默忽略——同一条目两个身份，
    审计/呈现与判定不一致。影子折叠归 principal 唯一权威；
    未知 exact 键仍透传忽略，键数/键长有界扫描。
    """
    if type(entry) is not dict or len(entry) > 128:
        return False
    from src.common.principal_names import shadow_fold_text

    known_folds = {shadow_fold_text(key) for key in _ALLOWLIST_ENTRY_KEYS}
    seen_folds = set()
    for key in entry:
        if type(key) is not str or len(key) > 128:
            return False
        folded = "".join(shadow_fold_text(key).split())
        if folded in seen_folds:
            return False
        seen_folds.add(folded)
        if folded in known_folds and key not in _ALLOWLIST_ENTRY_KEYS:
            return False
    return True


def url_text_or_none(value: Any) -> Optional[str]:
    """出站 URL 文本：只认有界 exact str、无空白/控制符；垃圾读 None。

    exact 空串返回 ""（调用方既有 no-op 口径），与垃圾 None 区分。
    """
    if type(value) is not str or len(value) > MAX_URL_TEXT + 1024:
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


def credential_flag(value: Any) -> bool:
    """带凭据旗标：只有真 False/None 读无凭据，垃圾 fail-closed。"""
    return value is not False and value is not None


def address_objects_or_none(value: Any) -> Optional[list]:
    """pin 地址集：exact list/tuple、非空有界、每项 exact IP 对象。

    egress-check-c: 空集照 pin 会覆盖已校验 pin，建连时查不到
    pin 回落真实 DNS，校验过的地址形同虚设。
    """
    if type(value) not in (list, tuple) or not value \
            or len(value) > MAX_PIN_ENTRIES:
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
    # egress-check-c: a tampered far-future expiry pinned forever;
    # legit pins live 60s, allow generous clock skew only.
    if expires_at > now + 300:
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
        # egress-check-c: evil int-subclass family ran its eq hook
        # in the tuple membership test and crashed the lookup.
        if type(family) not in (int, socket.AddressFamily) \
                or family not in (socket.AF_INET, socket.AF_INET6):
            return None
        # admin-check-b: zone-id text rode the pin sockaddr verbatim
        # while the pinned scope stayed 0; percent forms refused.
        if type(text) is not str or len(text) > 64 or "%" in text:
            return None
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            return None
        if (address.version == 6) != (family == socket.AF_INET6):
            return None
        judged = (int(family), str(address))
        if judged not in out:
            out.append(judged)
    return out or None


def info_address_text_or_none(info: Any) -> Optional[str]:
    """getaddrinfo 条目判定：exact 序列、sockaddr 首项有界 exact 文本。"""
    if type(info) not in (list, tuple) or len(info) < 5:
        return None
    sockaddr = info[4]
    if type(sockaddr) not in (list, tuple) or not sockaddr:
        return None
    text = sockaddr[0]
    # admin-check-b: only IP-literal text is an address; secret or
    # zone-id sockaddr text read as an address downstream.
    if type(text) is not str or not text or len(text) > 64 or "%" in text:
        return None
    try:
        ipaddress.ip_address(text)
    except ValueError:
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


_NAT64_WELL_KNOWN = ipaddress.ip_network("64:ff9b::/96")
_NAT64_LOCAL_USE = ipaddress.ip_network("64:ff9b:1::/48")


def embedded_ipv4_addresses(value: Any) -> Tuple[Any, ...]:
    """全部嵌入 IPv4（Teredo 服务器+外部端点两枚，其余一枚）。

    egress-check-d: ISATAP 接口标识嵌入回环读 C 类、SIIT translated
    与 Teredo 嵌入元数据读 B 类（可信 DNS 可骑行）；与 mapped/6to4/
    NAT64/compatible 同归本权威，分类按最严一枚。
    """
    judged = judged_address_or_none(value)
    if judged is None or judged.version != 6:
        return ()
    number = int(judged)
    if number >> 96 == 0x20010000:  # Teredo 2001:0000::/32
        external = ipaddress.IPv4Address((~number) & 0xFFFFFFFF)
        server = ipaddress.IPv4Address((number >> 64) & 0xFFFFFFFF)
        return (external, server)
    single = embedded_ipv4_or_none(judged)
    return (single,) if single is not None else ()


def embedded_ipv4_or_none(value: Any):
    """嵌入 IPv4 的 IPv6 形判定唯一权威：mapped/6to4/NAT64/compatible。

    egress-check-c: NAT64/6to4/compatible 嵌入元数据/回环/RFC1918
    此前在 net_guard 读 B 类，可信域名 DNS 翻到嵌入形即放行并
    pin；discovery 面已按嵌入判定，两面必须同源。非嵌入读 None。
    """
    judged = judged_address_or_none(value)
    if judged is None or judged.version != 6:
        return None
    embedded = judged.ipv4_mapped or judged.sixtofour
    number = int(judged)
    if embedded is None and number >> 32 == 0xFFFF0000:
        # SIIT translated ::ffff:0:a.b.c.d
        embedded = ipaddress.IPv4Address(number & 0xFFFFFFFF)
    if embedded is None and (number >> 32) & 0xFFFFFFFF == 0x00005EFE:
        # ISATAP interface identifier 0000:5efe:a.b.c.d
        embedded = ipaddress.IPv4Address(number & 0xFFFFFFFF)
    if embedded is None and number >> 96 == 0x20010000:
        # Teredo external endpoint (low 32 bits XOR all-ones).
        embedded = ipaddress.IPv4Address((~number) & 0xFFFFFFFF)
    if embedded is None and judged in _NAT64_LOCAL_USE:
        # admin-check-b: RFC 6052 /48 embedding puts the IPv4 at
        # bits 48..79, not the low 32; low-32 extraction read a
        # metadata/loopback embed as the global suffix (class C).
        embedded = ipaddress.IPv4Address((number >> 48) & 0xFFFFFFFF)
    if embedded is None and judged in _NAT64_WELL_KNOWN:
        embedded = ipaddress.IPv4Address(number & 0xFFFFFFFF)
    if embedded is None and int(judged) >> 32 == 0 and int(judged) > 1:
        embedded = ipaddress.IPv4Address(int(judged) & 0xFFFFFFFF)
    return embedded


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
