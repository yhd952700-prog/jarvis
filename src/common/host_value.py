"""主机守卫形状判定唯一权威（host-check 2026-12-26）。

Host 白名单条目此前在 ``gateway.main.HostGuardMiddleware``
构造时只 strip+lower：``LocalHost:8080`` / ``[::1]:8080`` /
``localhost.`` 配置了却永不命中请求 Host 的规范形，
``*`` / ``http://…`` 垃圾条目原样入集（看着像放行、实际
永不匹配，运维误判已配置）。请求 Host 本身的解析归
``common.http_headers.parse_host_header``，IDN 归一归
``common.idna_host``，本模块只做白名单条目与 IP 字面量
放行的产品契约外壳，与请求面同一规范形比对。
"""
from __future__ import annotations

import ipaddress
import re
from typing import Any, Optional, Set

from .http_headers import parse_host_header
from .idna_host import canonical_ip_text
from .remote_value import string_items

#: 白名单条目封顶：配置垃圾无界入集是内存面，超限截断后
#: 其余条目不生效（fail-closed，不整表放行）。
MAX_ALLOWED_HOSTS = 1000


def normalize_allowed_host(value: Any) -> Optional[str]:
    """白名单条目 → 与请求 Host 相同的规范形；垃圾读 None。

    接受 ``name`` / ``name:port`` / ``[IPv6][:port]`` / 裸
    IPv6 / IDN Unicode；``*``、通配、URL 形、坏端口、
    非规范数字主机（127.1 等）一律 None 不入集。
    """
    # exact 类型：evil str 子类 strip 钩子不得造白名单条目
    # （host-check-e）；长度先判。
    if type(value) is not str or len(value) > 512:
        return None
    # 只剥 OWS 与请求面同口径：NBSP/表意空格包裹条目读真
    # 主机而请求同形拒绝，两面分裂（host-check-h）。
    text = value.strip(" \t")
    if not text:
        return None
    if ":" in text and not text.startswith("["):
        # 裸 IPv6 字面量（::1 / ::ffff:127.0.0.1）规范化；
        # zone 身份与方括号形同口径保留，丢 zone 即扩宽到
        # 无 zone 请求（host-check-e）。name:port 形解析失败
        # 后落 Host 头解析。
        address, zone_sep, zone = text.partition("%")
        try:
            host = canonical_ip_text(ipaddress.IPv6Address(address))
        except ValueError:
            pass
        else:
            if zone_sep:
                # RFC6874 %25eth0 与 %eth0 同一身份（host-check-h）。
                if zone.startswith("25") and len(zone) > 2:
                    zone = zone[2:]
                if not re.match(r"^[A-Za-z0-9_.\-]{1,64}$", zone):
                    return None
                return f"{host}%{zone.lower()}"
            return host
    parsed = parse_host_header(text)
    return parsed[0] if parsed else None


def allowed_host_set(value: Any) -> Set[str]:
    """容器判定：裸字符串是一个条目，只收规范化成功的条目。

    有界扫 10000 原始行、收集至 1000 distinct：垃圾/重复/
    非字符串前缀不藏真条目（host-check-h）。"""
    hosts: Set[str] = set()
    for item in string_items(value, scan=10000, collect=10000):
        if item in hosts:
            continue
        host = normalize_allowed_host(item)
        if host:
            hosts.add(host)
            if len(hosts) >= MAX_ALLOWED_HOSTS:
                break
    return hosts


def is_ip_literal_host(host: Any) -> bool:
    """可放行的 IP 字面量 Host（显式通配绑定时）。

    未指定（0.0.0.0/::）与组播地址不是任何客户端的真实
    访问目标，出现在 Host 里只可能是伪造，不放行；非规范
    数字形（0177.0.0.1）同 parse_host_header 口径拒绝。
    """
    # exact 类型 + % 只认 IPv6 zone 形：127.0.0.1%evil 此前
    # 切分后读 IP 字面量放行，与 Host 解析面分裂（host-check-e）。
    if type(host) is not str or not host or len(host) > 512:
        return False
    address, zone_sep, zone = host.partition("%")
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return False
    # zone 大小写与 RFC6874 %25 形与解析面同身份
    # （host-check-h）：解析面归一小写/%eth0，本面不读假。
    if zone.startswith("25") and len(zone) > 2:
        zone = zone[2:]
    if zone_sep and (
        parsed.version != 6
        or not re.match(r"^[A-Za-z0-9_.\-]{1,64}$", zone)
    ):
        return False
    if canonical_ip_text(parsed) != address:
        return False
    return not (parsed.is_unspecified or parsed.is_multicast)
