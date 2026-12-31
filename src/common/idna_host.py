"""IDN 主机名归一唯一权威（idna，全球扩展第十一批分片 B）。

旧面是两处 stdlib IDNA2003 编解码器（ai/net_guard 主机名归一、
tasks/webpush endpoint 校验）。IDNA2003 的 nameprep 映射与现行
IDNA2008/UTS46 不一致，实测三类身份错位：

- ``faß.de`` 被映射成 ``fass.de``——另一个注册域名。白名单比对的
  是 fass.de，httpx/idna 实际建连的却是 xn--fa-hia.de，比对对象
  与连接目标不是同一个域名。
- 词尾 sigma ``ς.gr`` 与 ``σ.gr`` 同映射 ``xn--4xa.gr``，两个
  域名撞同一白名单身份。
- ZWJ 被静默剥离（``a\\u200db.com`` -> ``ab.com``），空格 /
  下划线 / 连字符首尾 / 伪 A-label 全部放行。

本模块是全仓唯一的「主机名 -> ASCII（A-label）」出口，判定写死：

1. 去首尾空白、小写、去末尾的点（与旧面逐字等价的预处理）。
2. IP 字面量（IPv4/IPv6）直通返回，不进 IDNA——IP 不是域名，
   公网性判定归调用方既有逻辑。
3. 其余走 ``idna.encode(..., uts46=True)``（UTS46 非过渡映射，
   与浏览器/httpx 的建连域名一致）；非法主机名抛 ValueError
   fail-closed，绝不猜测修补。

调用方保留各自错误契约：net_guard 非法回落小写原样由后续校验
拒绝，webpush 非法抛中文 ValueError。
"""

from __future__ import annotations

import ipaddress
import unicodedata

import idna

from .principal_names import _INVISIBLE_FILLERS
from .policy_value import JOINER_CHARS


def hostname_has_invisible(text: str) -> bool:
    """不可见/default-ignorable 字符拼的主机名第二拼写判定。

    UTS46 映射会把 BOM/ZWSP/WJ/SHY/变体选择符等静默剥掉，
    ``local<ZWSP>host`` 归一成真 ``localhost``——白名单比对
    与日志看到的是两个拼写、同一身份（host-check-h）。空白
    字形集委托 principal 唯一权威；ZWNJ/ZWJ 是 IDN 上下文
    合法字符（波斯语域名）保留，其余 Cf 一律算不可见。
    """
    for ch in text:
        code = ord(ch)
        if ch in _INVISIBLE_FILLERS or ch in "\u034f\u17b4\u17b5" \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF:
            return True
        if ch not in JOINER_CHARS \
                and unicodedata.category(ch) == "Cf":
            return True
    return False


def has_fake_a_label(host: str) -> bool:
    """``xn--`` 标签不是真 A-label 的判定（host-check-i）。

    ``xn--a`` / ``xn--abc`` / ``xn--invalid_punycode`` /
    ``xn--n3h`` 过不了 UTS46 编码：出站面 ``to_ascii_hostname``
    早已拒绝，Host 白名单/proxy 面只查 ASCII 标签形状照收，
    同一拼写进 Origin/URL 面让 yarl 解码抛 UnicodeError
    裸崩。真 A-label 编码往返同形；下划线内网名不带
    ``xn--`` 前缀不受影响。
    """
    for label in host.lower().split("."):
        if not label.startswith("xn--"):
            continue
        try:  # nosemgrep: jarvis-swallow-exception-return-success -- True=fake label present, caller rejects (fail-closed)
            encoded = idna.encode(label, uts46=True).decode("ascii")
        except (idna.IDNAError, UnicodeError):
            return True
        if encoded != label:
            return True
    return False


def canonical_ip_text(address) -> str:
    """Version-independent canonical IP text.

    ``str(IPv6Address)`` changed across CPython releases for
    IPv4-mapped addresses (``::ffff:7f00:1`` vs the dotted
    ``::ffff:127.0.0.1`` on newer 3.12), so a Host whitelist entry
    and an Origin parsed on different interpreters -- or a test
    pinned to one form -- silently became different identities
    (CI 52037203160 host/origin).  Format the groups ourselves:
    lowercase hex, no leading zeros, longest zero run (>=2, first
    wins) compressed.  IPv4 keeps dotted decimal.
    """
    if type(address) is ipaddress.IPv4Address:
        return str(address)
    if type(address) is not ipaddress.IPv6Address:
        raise ValueError("address must be an IP address")
    groups = [int(address) >> shift & 0xFFFF
              for shift in range(112, -1, -16)]
    best_start, best_len = -1, 0
    start = None
    for i, group in enumerate(groups + [1]):
        if group == 0 and start is None:
            start = i
        elif group != 0 and start is not None:
            if i - start > best_len:
                best_start, best_len = start, i - start
            start = None
    if best_len < 2:
        return ":".join(format(g, "x") for g in groups)
    left = ":".join(format(g, "x") for g in groups[:best_start])
    right = ":".join(
        format(g, "x") for g in groups[best_start + best_len:])
    return f"{left}::{right}"


def to_ascii_hostname(host: str) -> str:
    """主机名归一为 ASCII A-label 形式；非法抛 ValueError。

    空串同样抛 ValueError（空主机名不是合法主机名）；需要空值
    语义的调用方先自行判空。
    """
    # 只剥 OWS：NBSP/表意空格包裹不是主机名形，strip() 全
    # Unicode 空白会把第二拼写读成真主机（host-check-h）。
    # 只剥一个尾点：双尾点是空标签，ASCII/Origin 面早已
    # 拒绝，rstrip 全剥让 IDN 双尾点读真主机（host-check-i）。
    value = (host or "").strip(" \t").lower()
    if value.endswith("."):
        value = value[:-1]
    if value.endswith("."):
        raise ValueError("hostname has an empty label")
    if not value:
        raise ValueError("hostname is empty")
    # 不可见第二拼写拒绝在 Host 白名单面（parse_host_header
    # 委托 hostname_has_invisible）；出站建连面 UTS46 映射与
    # 浏览器一致，既有等价口径不改（host-check-h）。
    try:
        return canonical_ip_text(ipaddress.ip_address(value))
    except ValueError:
        pass
    try:
        return idna.encode(value, uts46=True).decode("ascii")
    except (idna.IDNAError, UnicodeError) as exc:
        raise ValueError(f"invalid hostname: {exc}") from exc
