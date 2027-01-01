"""远程面形状判定唯一权威（remote-check-b 2026-12-26）。

远程模式 / 监听端口 / Tailscale 探测 / LAN 地址 / 对外绑定判定此前散在
``gateway.remote_access`` 与 ``gateway.main`` 各写一份，形状垃圾会崩
（list host/mode、NaN 探测超时）、假报（端口 99999/true 拼进远程 URL、
存量非 dict 设置报 source=persisted）、或误宽（localhost./127.1 读成
对外绑定开 LAN Origin、空 host 原样透传给 uvicorn 等于绑全部网卡）。

回环判定本身仍归 ``common.loopback`` 唯一权威，本模块委托之，不重做。

Numeric verdicts (listen_port/probe_timeout) live in
the TS core ``remote.value``
(sidecar/src/remote-value-judgement.ts, dual344 A);
this module keeps probes only (kind plus int/float
repr, string codepoints). Mode/IP/host text stays
local. Core unavailable: port reads None, timeout
reads the caller default, fail closed. Former
Python numeric verdicts deleted.
"""
from __future__ import annotations

import ipaddress
import math
import os
import stat
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .loopback import is_loopback_host
from src.common.policy_value import LOOPBACK_HOSTS as _LOOPBACK_BACKEND_HOSTS
from src.common.policy_value import NUMERIC_KIND_NAMES

REMOTE_MODES = ("off", "tailscale")
_WILDCARD_HOSTS = ("0.0.0.0", "::", "[::]", "*")


def remote_mode_or_none(value: Any) -> Optional[str]:
    """远程模式只认 off/tailscale 字符串；垃圾读 None（调用方按 off）。"""
    if type(value) is not str or len(value) > 32:
        return None
    mode = value.strip().lower()
    return mode if mode in REMOTE_MODES else None


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr / codepoints.

    Only true int/float/str shapes carry facts (bool
    and containers are invalid, as before)."""
    if value is None:
        return {"kind": "none", "int": None,
                "float": None, "text": None}
    if type(value) is bool:
        return {"kind": "bool", "int": None,
                "float": None, "text": None}
    if type(value) is int:
        text = str(value)
        int_fact = text if len(text.lstrip("-")) <= 19 else (
            "overflow_neg" if value < 0 else "overflow_pos")
        try:
            float_fact = repr(float(value))
        except OverflowError:
            float_fact = "overflow"
        return {"kind": "int", "int": int_fact,
                "float": float_fact, "text": None}
    if type(value) is float:
        return {"kind": "float", "int": None,
                "float": repr(value), "text": None}
    if type(value) is str:
        stripped = value.strip()
        points = [ord(ch) for ch in stripped] \
            if len(stripped) <= 1024 else None
        return {"kind": "str", "int": None,
                "float": None, "text": points}
    return {"kind": "invalid", "int": None,
            "float": None, "text": None}


_PORT_VALUE_RE = re.compile(r"[1-9][0-9]{0,4}")
_TIMEOUT_VALUE_RE = re.compile(
    r"[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?")
_FACT_KINDS = {
    "listen_port": frozenset({"int", "str"}),
    "probe_timeout": frozenset(NUMERIC_KIND_NAMES),
}


def remote_verdict_or_none(
        method: Any, verdict: Any,
        params: Any = None) -> Optional[Dict[str, Any]]:
    """Only TS-core true verdict shapes survive backfill.

    The core emits exactly ``{"ok": bool, "value": str|None}``:
    a port string 1..65535 or a clamped timeout string
    0.1..30, and ``ok`` only for fact kinds that can carry
    one. Tampered verdicts (port 99999/0/-5, timeout
    nan/inf/9999, extra secret keys, ``ok="false"``) read
    None -- garbage never becomes a listen port or an
    unbounded probe wait, and ``abc`` never crashes int().
    """
    if type(method) is not str or method not in _FACT_KINDS:
        return None
    if type(verdict) is not dict \
            or set(dict.keys(verdict)) != {"ok", "value"}:
        return None
    ok = dict.get(verdict, "ok")
    raw = dict.get(verdict, "value")
    if type(ok) is not bool:
        return None
    if not ok:
        return {"ok": False, "value": None} if raw is None else None
    if type(raw) is not str:
        return None
    if isinstance(params, dict):
        fact = dict.get(params, "value")
        if type(fact) is dict:
            kind = dict.get(fact, "kind")
            if kind not in _FACT_KINDS[method]:
                return None
    if method == "listen_port":
        if _PORT_VALUE_RE.fullmatch(raw) is None \
                or int(raw) > 65535:
            return None
    else:
        if _TIMEOUT_VALUE_RE.fullmatch(raw) is None:
            return None
        number = float(raw)
        if not math.isfinite(number) \
                or not 0.1 <= number <= 30.0:
            return None
    return {"ok": True, "value": raw}


def _judge(method: str, value: Any):
    from src.dual_engine.remote_value_judgement import judge

    params = {"value": _fact(value)}
    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    judged = remote_verdict_or_none(method, verdict, params)
    if judged is None or judged["ok"] is not True:
        return None
    return judged["value"]


def listen_port_or_none(value: Any) -> Optional[int]:
    """监听端口只认真整数或纯数字串 1..65535。

    bool/float/list/``8_080``/``+8080``/99999 一律读 None——宁可不拼
    远程 URL、不放行 Origin，也不猜一个端口。判定在 TS 核。
    """
    raw = _judge("listen_port", value)
    return None if raw is None else int(raw)


def probe_timeout(value: Any, default: float = 5.0) -> float:
    """探测超时有限判定：垃圾回默认，有限值钳制 0.1..30 秒。

    默认值本身也判定：inf/负数/容器默认照回会让 subprocess 超时
    挂死或崩，垃圾默认读出厂 5 秒。
    """
    raw = _judge("probe_timeout", value)
    if raw is None:
        raw = _judge("probe_timeout", default)
    if raw is not None:
        return float(raw)
    # Core unavailable: read the caller default (module contract),
    # clamped to the same 0.1..30 window.  Previously this fell
    # back to a hard 5s, so a caller budgeting 30s for a slow CLI
    # start under CI load got its probe killed at 5s and read []
    # (tailscale_probe_only_cgnat).  A garbage default still
    # reads the factory 5s, never an unbounded wait.
    if type(default) in (int, float) and math.isfinite(default):
        return min(30.0, max(0.1, float(default)))
    return 5.0


def ipv4_or_none(value: Any) -> Optional[str]:
    """只认规范 IPv4 字符串，返回规范形；垃圾读 None。"""
    if type(value) is not str or len(value) > 45:
        return None
    try:
        parsed = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    return str(parsed) if isinstance(parsed, ipaddress.IPv4Address) else None


def lan_ipv4_or_none(value: Any) -> Optional[str]:
    """可进 Host 白名单 / LAN Origin 的本机 IPv4。

    回环/链路本地/组播/未指定/保留地址不进名单——``0.0.0.0`` 进名单
    等于把 ``Host: 0.0.0.0`` 与 ``http://0.0.0.0:端口`` Origin 放行。
    """
    ip = ipv4_or_none(value)
    if ip is None:
        return None
    parsed = ipaddress.IPv4Address(ip)
    if (parsed.is_loopback or parsed.is_link_local or parsed.is_multicast
            or parsed.is_unspecified or parsed.is_reserved):
        return None
    return ip


_PRIVATE_LAN_NETWORKS = tuple(ipaddress.ip_network(cidr) for cidr in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "100.64.0.0/10",  # CGNAT / Tailscale-style overlay bind
))


def private_lan_ipv4_or_none(value: Any) -> Optional[str]:
    """可绑定的局域网 IPv4：只认 RFC1918 + CGNAT。

    ``is_private`` 还含 0.0.0.0/TEST-NET/保留段——0.0.0.0 进来
    等于绑全部网卡，文档网段绑了也打不开，一律读 None
    （lan-check）。公网/回环/链路本地/组播/主机名同读 None。
    """
    ip = ipv4_or_none(value)
    if ip is None:
        return None
    parsed = ipaddress.IPv4Address(ip)
    if any(parsed in network for network in _PRIVATE_LAN_NETWORKS):
        return ip
    return None


def lan_subnet_or_none(value: Any) -> Optional[str]:
    """存量网段：只认私有/CGNAT IPv4 网络，0.0.0.0/0 与公网读 None。"""
    if type(value) is not str or len(value) > 64:
        return None
    try:
        network = ipaddress.ip_network(value.strip(), strict=False)
    except ValueError:
        return None
    if network.version != 4:
        return None
    if any(network.subnet_of(parent)
           for parent in _PRIVATE_LAN_NETWORKS):
        return str(network)
    return None


def lan_host_or_none(value: Any, *,
                     allow_wildcard: bool = False,
                     allow_loopback: bool = False) -> Optional[str]:
    """中继监听地址判定：默认只认私有/CGNAT IPv4。

    CLI 显式运行可放行通配（0.0.0.0/::/空）与回环（本机测试），
    网关开关 inline 绑定一律不放行——只绑一个局域网地址。
    公网 IP / 主机名 / 容器永远读 None。
    """
    private = private_lan_ipv4_or_none(value)
    if private is not None:
        return private
    if type(value) is str:
        host = value.strip()
        if allow_wildcard is True and host in ("", "0.0.0.0", "::"):
            return host
        if allow_loopback is True and host in _LOOPBACK_BACKEND_HOSTS:
            return host
    return None


def external_bind(value: Any) -> bool:
    """监听地址是否对外绑定（通配或非回环）；空/垃圾形状读 False。"""
    if type(value) is not str:
        return False
    host = value.strip().lower()
    if not host:
        return False
    if host in _WILDCARD_HOSTS:
        return True
    return not is_loopback_host(host)


def string_items(value: Any, scan: int = 1000,
                 collect: int = 1000) -> List[str]:
    """容器判定：裸字符串是一个条目（不逐字拆），只收 exact 字符串项。

    扫描封顶 1000、单项封顶 8192：存量巨表不无界物化，evil 子类
    钩子永不跑（lan-check-b）。调用方判定后还要去重/过滤时传
    更大 scan/collect，垃圾/重复/非字符串前缀不藏真条目
    （host-check-h）；参数只认有界 exact int，垃圾回默认。"""
    if type(scan) is not int or not 1 <= scan <= 100000:
        scan = 1000
    if type(collect) is not int or not 1 <= collect <= 100000:
        collect = 1000
    if type(value) is str:
        return [value] if len(value) <= 8192 else []
    if type(value) in (list, tuple):
        out: List[str] = []
        for item in list(value)[:scan]:
            if type(item) is str and len(item) <= 8192:
                out.append(item)
                if len(out) >= collect:
                    break
        return out
    return []


def loopback_backend_or_none(host: Any, port: Any):
    """中继后端目标判定：exact 回环主机 + exact 真整数端口。

    evil eq 子类冒充回环、篡改成局域网主机时读 None——中继共享
    密钥与设备令牌绝不发给非回环目标（lan-check-b）。"""
    if type(host) is not str or host not in _LOOPBACK_BACKEND_HOSTS:
        return None
    if type(port) is not int or not 1 <= port <= 65535:
        return None
    return (host, port)


def bounded_text_file_or_none(path: Any, max_bytes: Any) -> Optional[str]:
    """有界读普通文件：符号链接/非普通/超限/坏编码一律 None。

    设置/设备/令牌文件被换成符号链接时不跟随读界外内容，巨文件
    不无界读入（lan-check-b）。"""
    if type(max_bytes) is not int or not 1 <= max_bytes <= 64 * 1024 * 1024:
        return None
    try:
        target = Path(path) if type(path) is str else path
        if not isinstance(target, Path) or target.is_symlink():
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) \
            | getattr(os, "O_BINARY", 0)
        fd = os.open(target, flags)
    except (OSError, ValueError, TypeError):
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, max_bytes + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                return None
            chunks.append(chunk)
        return b"".join(chunks).decode("utf-8")
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    finally:
        os.close(fd)


_LOG_SENSITIVE = ("secret", "password", "token", "api_key", "apikey",
                  "authorization", "cookie", "pair_code", "code")


def judged_log_record(record: Any) -> Dict[str, Any]:
    """访问日志判定：敏感键丢弃、secret 形值脱敏、非有限数丢弃。

    evil dict/子类钩子永不跑，日志不骑行令牌（lan-check-b）。"""
    if type(record) is not dict:
        return {}
    from .redaction import contains_secret

    out: Dict[str, Any] = {}
    for key in list(dict.keys(record))[:20]:
        if type(key) is not str or not key or len(key) > 50:
            continue
        lower = key.lower()
        if any(word in lower for word in _LOG_SENSITIVE):
            continue
        value = dict.get(record, key)
        if type(value) is str:
            text = value[:500]
            out[key] = "[redacted]" if contains_secret(text) else text
        elif type(value) is int and abs(value) <= 10 ** 12:
            out[key] = value
        elif type(value) is float and math.isfinite(value):
            out[key] = value
    return out


_TAILSCALE_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def tailscale_ipv4_or_none(value: Any) -> Optional[str]:
    """只认 Tailscale 虚拟 IPv4（CGNAT 100.64.0.0/10）。

    ``tailscale ip`` / 网卡枚举返回的公网或局域网地址不是 Tailscale
    地址：照收会把公网 IP 拼进远程 URL、进 Host 白名单与证书 SAN。
    """
    ip = ipv4_or_none(value)
    if ip is None:
        return None
    return ip if ipaddress.IPv4Address(ip) in _TAILSCALE_CGNAT else None


_LISTEN_HOST_RE = re.compile(r"[a-z0-9._\-:%\[\]*]+")


def listen_host_or_none(value: Any) -> Optional[str]:
    """监听主机只认有界主机名/IP 字面形；垃圾读 None。

    带空格/控制符/``@``/``/``/端口的 env 值不是监听地址：照收会
    骑行进状态响应并读成对外绑定误开 LAN 放行。
    """
    if type(value) is not str or len(value) > 255:
        return None
    host = value.strip().lower()
    if not host or _LISTEN_HOST_RE.fullmatch(host) is None:
        return None
    if host.count(":") == 1:
        return None  # host:port 不是监听主机（IPv6 多冒号/方括号形保活）
    if "[" in host or "]" in host:
        # 方括号只认成对包住 IPv6 的 [::1] 形，未配对不透传绑定。
        if not (host.startswith("[") and host.endswith("]")
                and host.count("[") == 1 and host.count("]") == 1):
            return None
        inner = host[1:-1]
    else:
        inner = host
    if ":" in inner:
        try:
            parsed = ipaddress.ip_address(inner.split("%", 1)[0])
        except ValueError:
            return None
        if not isinstance(parsed, ipaddress.IPv6Address):
            return None
    elif "%" in inner:
        return None  # zone 只属于 IPv6 字面量
    return host


def tailscale_addresses_or_empty(value: Any) -> List[str]:
    """Tailscale 地址表判定：exact list/tuple、只收 CGNAT、去重封顶 16。

    网卡枚举/CLI 探针的原始结果不直接进 Host 白名单/证书 SAN：
    无界表（实测 16384 条）会把白名单撑爆，垃圾项不骑行。
    """
    if type(value) not in (list, tuple):
        return []
    found: List[str] = []
    for item in list(value)[:256]:
        ip = tailscale_ipv4_or_none(item)
        if ip is not None and ip not in found:
            found.append(ip)
            if len(found) >= 16:
                break
    return found


def tailscale_cli_addresses(exe: Any, timeout: Any = 10.0) -> List[str]:
    """有界跑 ``tailscale ip``（只读），返回 CGNAT 地址表。

    此前三份拷贝都 ``capture_output`` 无界捕获：假/坏 tailscale
    狂喷输出会把网关状态接口的内存吃光。现 stdout 封顶 64KiB
    （超限杀进程、整表拒绝）、stderr 丢弃、超时判定；未安装/
    未登录/非零退出一律空表，不编地址。
    """
    if type(exe) is not str or not exe or len(exe) > 4096 \
            or "\x00" in exe:
        return []
    # Judge the timeout BEFORE spawning: probe_timeout may call the
    # sidecar, and that latency must not eat the wait budget of an
    # already-running probe (CI load killed the fake CLI -> []).
    timeout_s = probe_timeout(timeout, default=timeout)
    try:
        proc = subprocess.Popen(
            [exe, "ip"], stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL)
    except (OSError, ValueError):
        return []
    chunks: List[bytes] = []
    overflow = []

    def _reader() -> None:
        total = 0
        try:
            while True:
                chunk = proc.stdout.read1(8192) \
                    if proc.stdout is not None else b""
                if not chunk:
                    return
                total += len(chunk)
                if total > 65536:
                    overflow.append(True)
                    proc.kill()
                    return
                chunks.append(chunk)
        except (OSError, ValueError):
            return

    reader = threading.Thread(target=_reader, daemon=True)
    reader.start()
    # ci36: one deadline for process + reader drain.  The old
    # fixed 5s join silently used a partial table when the
    # reader thread was starved under CI load (CGNAT line
    # already printed, result []); a still-draining reader
    # after the grace window refuses the table whole.
    deadline = time.monotonic() + timeout_s
    try:
        proc.wait(timeout=max(0.1, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        return []
    reader.join(timeout=max(5.0, deadline - time.monotonic()) + 10.0)
    if reader.is_alive():
        return []
    # ci34: output past the 64KiB cap refuses the whole table
    # (tailscale-check); a flood within the cap still yields
    # its early CGNAT lines (remote-check, ~40KiB of lines).
    if overflow or proc.returncode != 0:
        return []
    text = b"".join(chunks).decode("utf-8", errors="replace")
    return tailscale_addresses_or_empty(text.splitlines()[:64])


_GROUP_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def judged_overlay_peer_access(source_group, dest_group, protocol,
                               port, policies, posture_passed):
    """Overlay peer access judgement (NetBird audit 2026-12-29).

    NetBird-style group policies are deny-by-default: a peer may
    reach another only through an enabled policy naming the exact
    source group, destination group, protocol and a bounded port
    list, and only when device posture checks passed.  The
    auto-created Default all-to-all policy never grants on its
    own, unbounded "all ports" never grants, and garbage reads
    None and never allows.
    """
    if type(source_group) is not str or type(dest_group) is not str \
            or not _GROUP_NAME.match(source_group) \
            or not _GROUP_NAME.match(dest_group) \
            or type(protocol) is not str or protocol not in ("tcp", "udp") \
            or type(port) is not int or not 1 <= port <= 65535 \
            or type(policies) not in (list, tuple) \
            or len(policies) > 1000:
        return None
    parsed = []
    for policy in policies:
        if type(policy) is not dict:
            return None
        src = policy.get("source")
        dst = policy.get("destination")
        proto = policy.get("protocol")
        ports = policy.get("ports")
        enabled = policy.get("enabled")
        if type(src) is not str or type(dst) is not str \
                or type(proto) is not str or proto not in ("tcp", "udp") \
                or type(enabled) is not bool:
            return None
        if src != "*" and not _GROUP_NAME.match(src):
            return None
        if dst != "*" and not _GROUP_NAME.match(dst):
            return None
        if not (type(ports) is str and ports == "all"):
            if type(ports) not in (list, tuple) or not ports \
                    or len(ports) > 256 or any(
                        type(p) is not int or not 1 <= p <= 65535
                        for p in ports):
                return None
        parsed.append((src, dst, proto, ports, enabled))
    if posture_passed is not True:
        return "refuse_posture_failed"
    wildcard_match = False
    unbounded_match = False
    for src, dst, proto, ports, enabled in parsed:
        if not enabled or proto != protocol:
            continue
        if src == "*" or dst == "*":
            if (src in ("*", source_group)
                    and dst in ("*", dest_group)
                    and (ports == "all" or port in ports)):
                wildcard_match = True
            continue
        if src != source_group or dst != dest_group:
            continue
        if ports == "all":
            unbounded_match = True
            continue
        if port in ports:
            return "allow_policy"
    if unbounded_match:
        return "refuse_unbounded_ports"
    if wildcard_match:
        return "refuse_default_all_policy"
    return "deny_no_policy"


def overlay_peer_may_reach(source_group, dest_group, protocol,
                           port, policies, posture_passed):
    return judged_overlay_peer_access(
        source_group, dest_group, protocol, port, policies,
        posture_passed) == "allow_policy"
