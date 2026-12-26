"""回环绑定判定唯一权威（backend-five10 分片D 收敛）。

此前 desktop.service / gateway.__main__ / gateway.remote_access 各写一份
同义判定（remote_access 版多 lower + 去方括号）。本模块是唯一实现；
三处保留原名转出，调用方与 monkeypatch 面不变。gateway.main 的
``_is_loopback_address`` 亦委托本模块（remote-check-b 收敛第二份判定）。

注意与 ``src.dual_engine.protocol.is_loopback_host`` 的区别：那是 sidecar
栅栏的严格字面 IP 判定（不认 localhost 名字，防 DNS 混淆），语义不同，
不合并。

形状判定（remote-check-b）：非字符串一律不是回环（不崩、不 str() 化）；
``localhost.`` 尾点、IPv4-mapped IPv6、zone id、inet_aton 简写形
（``127.1`` / ``0x7f000001``，绑定时解析器真认）读回环——此前读成
“对外绑定”，会误开 LAN Origin 白名单。方括号只认成对包住 IPv6 的
``[::1]``；``[[::1]]`` / ``127.0.0.1]`` / ``[127.0.0.1]`` 等畸形
不读回环。
"""
from __future__ import annotations

import ipaddress
import re
import socket

_LOOPBACK_NAMES = ("localhost", "localhost.")
# inet_aton 简写形只可能是数字/十六进制/点组成的串；先用形状门挡住
# 名字，再让 inet_aton 解码（它对 '127.999' 等按 127/8 解码，与绑定
# 时解析器口径一致）。
_NUMERIC_HOST = re.compile(r"^[0-9a-fx.]+$")
_ZONE = re.compile(r"^[A-Za-z0-9_.\-]{1,64}$")


def is_loopback_host(host: object) -> bool:
    """绑定地址是否只覆盖本机回环（名字或字面 IP）。"""
    if not isinstance(host, str):
        return False
    value = host.strip().lower()
    if not value or len(value) > 255:
        return False
    if value in _LOOPBACK_NAMES:
        return True
    if value.startswith("[") or value.endswith("]"):
        # 方括号只认 [IPv6] 成对形。
        if not (value.startswith("[") and value.endswith("]")
                and value.count("[") == 1 and value.count("]") == 1):
            return False
        value = value[1:-1]
        if ":" not in value:
            return False
    if "%" in value:
        value, _, zone = value.partition("%")
        if not _ZONE.match(zone):
            return False
    try:
        parsed = ipaddress.ip_address(value)
    except ValueError:
        parsed = None
    if parsed is not None:
        if isinstance(parsed, ipaddress.IPv6Address) \
                and parsed.ipv4_mapped is not None:
            return parsed.ipv4_mapped.is_loopback
        return parsed.is_loopback
    if _NUMERIC_HOST.match(value) and any(c.isdigit() for c in value):
        try:
            packed = socket.inet_aton(value)
        except OSError:
            return False
        return ipaddress.IPv4Address(packed).is_loopback
    return False
