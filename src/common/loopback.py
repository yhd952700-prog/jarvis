"""回环绑定判定唯一权威（backend-five10 分片D 收敛）。

此前 desktop.service / gateway.__main__ / gateway.remote_access 各写一份
同义判定（remote_access 版多 lower + 去方括号）。本模块是唯一实现；
三处保留原名转出，调用方与 monkeypatch 面不变。

注意与 ``src.dual_engine.protocol.is_loopback_host`` 的区别：那是 sidecar
栅栏的严格字面 IP 判定（不认 localhost 名字，防 DNS 混淆），语义不同，
不合并。
"""
from __future__ import annotations

import ipaddress

_LOOPBACK_NAMES = ("127.0.0.1", "localhost", "::1", "[::1]")


def is_loopback_host(host: str) -> bool:
    """绑定地址是否只覆盖本机回环（名字或字面 IP）。"""
    value = (host or "").strip().lower()
    if value in _LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(value.strip("[]")).is_loopback
    except ValueError:
        return False
