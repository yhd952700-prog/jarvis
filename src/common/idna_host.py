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

import idna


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
    if isinstance(address, ipaddress.IPv4Address):
        return str(address)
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
    value = (host or "").strip().lower().rstrip(".")
    if not value:
        raise ValueError("hostname is empty")
    try:
        return canonical_ip_text(ipaddress.ip_address(value))
    except ValueError:
        pass
    try:
        return idna.encode(value, uts46=True).decode("ascii")
    except (idna.IDNAError, UnicodeError) as exc:
        raise ValueError(f"invalid hostname: {exc}") from exc
