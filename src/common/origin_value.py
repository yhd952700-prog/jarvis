"""Origin 判定唯一权威（origin-check 2026-12-26）。

此前 Origin 解析散在 gateway.main / a2a / auth 三处同形手写，
回环判定 auth 与 owner_data 又各写一份：

* ``[::1]evil`` / ``[localhost]evil`` 方括号垃圾被手写切分
  读成回环（X-Forwarded-For 跳可伪造成本机），owner_data
  还把 Starlette 合成对端 ``testclient`` 读本机；反之
  ``localhost.`` / IPv4-mapped 回环被误拒；
* 回环 Origin 只认 127.0.0.1/localhost/::1 三字面量，
  mapped / 127.0.0.2 同端口同源写被误杀，与 auth
  本机会话（任意回环 IP）口径分裂；
* 重定向 http→https 升级只比主机不比端口，跨端口跨源
  仍保留凭据、``same_origin_only`` 面同样放行。

本模块只做 Origin 判定：解析归 url_parse（yarl）唯一权威，
回环归 loopback 唯一权威。Origin 必须是 RFC 6454 序列化形
``http(s)://host[:port]``（配置面尾随 ``/`` 兼容保留）；
userinfo/path/query/fragment/``null``/非 http(s) 一律
fail-closed。CORS 配置面判定仍归 cors_value（浏览器序列化
形、默认端口省略），请求面完整来源比对归本模块
（缺省端口显式化），两面不合并。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import EMPTY_OR_ROOT_URL_PATHS

import ipaddress
import re
import unicodedata
from typing import Any, Optional

from .loopback import is_loopback_host
from .redaction import contains_secret
from .url_parse import ParsedUrl, UrlParseError, parse_absolute_url

_AUTHORITY_TAIL = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://[^/?#]*([/?#].*)?$")


def _host_refused(host_ascii: str) -> bool:
    """主机拒绝判定：空/secret/拆分 secret/未指定地址。

    origin-check-c: 拆分 secret 形主机（s_k-…）此前
    contains_secret 不命中照进 canonical Origin，与
    Referer 面委托拆分 secret 权威口径分裂；未指定
    地址判定 urls_same_origin 面此前缺席。判定只此
    一处，各面共用。
    """
    if not host_ascii or contains_secret(host_ascii):
        return True
    from src.common.auth_value import _split_secret

    if _split_secret(host_ascii):
        return True
    try:
        return ipaddress.ip_address(host_ascii).is_unspecified
    except ValueError:
        return False


_UNICODE_DOTS = ("\u3002", "\uff0e", "\uff61")


def _folded_authority_refused(authority: str) -> bool:
    """UTS46 兼容折叠第二身份拒绝（origin-check-e）。

    全角/上标/圈号数字、罗马数字 ⅼ、表意句点拼的
    127.0.0.1/localhost/example 被 IDNA 折成真回环/真
    主机照进 canonical Origin；浏览器序列化形永不这样
    写。判据：authority 主机里任一非 ASCII 字符 NFKC
    折成纯 ASCII 字母/数字/连字符，或用 Unicode 句点
    分隔，即第二拼写拒绝。真 IDN（münchen/café/中文，
    NFKC 不折 ASCII）保留。方括号 IPv6 内非 ASCII 同拒。
    """
    hostport = authority.rsplit("@", 1)[-1]
    if hostport.startswith("["):
        closing = hostport.find("]")
        host = hostport[1:closing] if closing >= 0 else hostport
        return not host.isascii()
    host = hostport.rsplit(":", 1)[0] if ":" in hostport else hostport
    if any(dot in host for dot in _UNICODE_DOTS):
        return True
    for ch in host:
        if ord(ch) < 128:
            continue
        folded = unicodedata.normalize("NFKC", ch)
        if folded and all(
                c.isascii() and (c.isalnum() or c == "-")
                for c in folded):
            return True
    return False


def _url_authority(raw: str) -> str:
    rest = raw.split("://", 1)[-1]
    return re.split(r"[/?#]", rest, maxsplit=1)[0]


def parse_origin_or_none(value: Any) -> Optional[ParsedUrl]:
    """严格解析 Origin；非法/``null``/垃圾读 None。"""
    # returnurl-check: exact str -- evil strip() forged origins.
    # origin-check-b: length gate before strip (no huge copy).
    if type(value) is not str or len(value) > 512:
        return None
    # origin-check-c: 只剥 OWS（空格/Tab）-- Python strip
    # 把 NBSP/U+3000/VT/FF/CR/LF 填充的影子 Origin 读成
    # 真来源，Referer/Sec-Fetch/relay 面早已 OWS-only。
    raw = value.strip(" \t")
    if not raw:
        return None
    if _folded_authority_refused(_url_authority(raw)):
        return None
    # yarl 会把 /./ 归一成 /，原始尾巴先判：只许空或单个 /。
    match = _AUTHORITY_TAIL.match(raw)
    if not match or match.group(1) not in (None, "/"):
        return None
    try:
        parsed = parse_absolute_url(
            raw, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        return None
    if (parsed.has_userinfo or parsed.has_fragment
            or parsed.query_string
            or parsed.path not in EMPTY_OR_ROOT_URL_PATHS):
        return None
    # origin-check-b: secret-shaped host never enters the
    # allowed-origins set or logs as a canonical origin.
    # cors-check-b: unspecified address (0.0.0.0 / ::) is not a
    # real origin -- it is not loopback either, so production
    # loopback filtering kept it in CORS/trusted-host lists.
    if _host_refused(parsed.host_ascii):
        return None
    return parsed


def canonical_origin_or_empty(value: Any) -> str:
    """Origin → ``scheme://host:port``（缺省端口显式化）。"""
    parsed = parse_origin_or_none(value)
    if parsed is None:
        return ""
    host = parsed.host_ascii
    if ":" in host:  # IPv6 字面量拼接还原方括号
        host = f"[{host}]"
    return f"{parsed.scheme}://{host}:{parsed.port}"


def origin_host_or_empty(value: Any) -> str:
    """Origin 主机名（A-label）；非法读空串。"""
    parsed = parse_origin_or_none(value)
    return parsed.host_ascii if parsed is not None else ""


def loopback_origin_or_none(value: Any) -> Optional[ParsedUrl]:
    """http 回环 Origin（任意回环形，归 loopback 权威）。"""
    parsed = parse_origin_or_none(value)
    if parsed is None or parsed.scheme != "http":
        return None
    if not is_loopback_host(parsed.host_ascii):
        return None
    return parsed


def loopback_client_value(value: Any) -> bool:
    """对端/转发跳/Host 值是否回环（loopback 唯一权威）。

    ``testclient`` 是 Starlette 合成对端、不是真回环，
    与 auth 本机会话口径一致永不读本机。
    """
    return is_loopback_host(value)


def same_origin_as_host(origin: Any, host_header: Any) -> bool:
    """Origin 与 Host 头是否同源（host + 有效端口全等）。

    Host 头无 scheme，有效端口按 Origin scheme 缺省归一；
    任一解析失败 fail-closed。
    """
    parsed = parse_origin_or_none(origin)
    if (parsed is None or type(host_header) is not str
            or len(host_header) > 512):
        return False
    host = host_header.strip(" \t")
    if not host or _folded_authority_refused(host):
        return False
    try:
        parsed_host = parse_absolute_url(f"{parsed.scheme}://{host}")
    except UrlParseError:
        return False
    if (parsed_host.has_userinfo or parsed_host.has_fragment
            or parsed_host.query_string
            or parsed_host.path not in EMPTY_OR_ROOT_URL_PATHS
            or _host_refused(parsed_host.host_ascii)):
        return False
    return (parsed.host_ascii == parsed_host.host_ascii
            and parsed.port == parsed_host.port)


def referer_same_origin_as_host(value: Any, host_header: Any, *,
                                allow_https: Any = False) -> bool:
    """Referer 与 Host 是否同源（Referer 解析唯一权威）。

    路径/查询可带；userinfo/fragment 拒绝（浏览器 Referer
    永不带，出现即伪造）。影子空（NBSP/表意空格等非 OWS
    空白）、Cf/Cs/Co/Cn/Zl/Zp 与非 ASCII 空格、secret 或
    分隔拆分 secret 形路径/查询一律不读同源——此前只判
    主机 secret，同源 Referer 路径里骑 secret/Cf 照放行，
    csrf 面还另写一份解析与本权威分裂。café/中文路径保留。
    """
    if type(value) is not str or len(value) > 8192:
        return False
    raw = value.strip(" \t")
    if not raw:
        return False
    if any(unicodedata.category(ch) in
           ("Cf", "Cs", "Co", "Cn", "Zl", "Zp")
           or (unicodedata.category(ch) == "Zs" and ch != " ")
           for ch in raw):
        return False
    if _folded_authority_refused(_url_authority(raw)):
        return False
    # origin-check-e: 编码 secret 第二拼写 -- 百分/双重百分/
    # 命名实体/Unicode 连字符拼的 secret 此前两判定都不命中
    # 照骑同源 Referer。解码（有界三轮）+ 实体 + 连字符折叠
    # 后同判；café 百分编码解码后仍是 café，保留。
    import html as _html
    from urllib.parse import unquote as _unquote

    decoded = raw
    for _ in range(3):
        nxt = _html.unescape(_unquote(decoded))
        if nxt == decoded:
            break
        decoded = nxt
    decoded = re.sub(
        "[\u2010-\u2015\u2212\uff0d]", "-", decoded)
    if contains_secret(raw) or contains_secret(decoded):
        return False
    from src.common.auth_value import _split_secret
    if _split_secret(raw) or _split_secret(decoded):
        return False
    # 整 URL compact 会把主机数字粘到路径 secret 前躲过拆分
    # 判定（s_k-… 明文路径此前也照骑）；按段同判。
    if any(_split_secret(seg) for seg in
           re.split(r"[^A-Za-z0-9._\-]+", decoded) if seg):
        return False
    schemes = HTTP_SCHEMES if allow_https is True else ("http",)
    try:
        parsed = parse_absolute_url(raw, allowed_schemes=schemes)
    except UrlParseError:
        return False
    if (parsed.has_userinfo or parsed.has_fragment
            or not parsed.host_ascii):
        return False
    host = parsed.host_ascii
    if ":" in host:
        host = f"[{host}]"
    return same_origin_as_host(
        f"{parsed.scheme}://{host}:{parsed.port}", host_header)


def http_same_origin_as_host(value: Any, host_header: Any, *,
                             allow_path: bool = False) -> bool:
    """http Origin/Referer 与 Host 是否同源（中继面口径）。

    中继只服务 http：https 来源不读自家（既有契约）。
    ``allow_path`` 时按 Referer 判定（路径/查询可带，
    userinfo/fragment/secret 形主机拒绝）；否则按 Origin
    序列化形判定。判定全归本权威，relay 不再手写字符串
    等值比 authority（无效端口/垃圾同串曾读自家，默认
    端口省略/尾点/IPv6 规范形真自家曾误拒）。
    """
    if allow_path is True:
        return referer_same_origin_as_host(value, host_header)
    parsed_origin = parse_origin_or_none(value)
    if parsed_origin is None or parsed_origin.scheme != "http":
        return False
    return same_origin_as_host(value, host_header)


def loopback_origin_allowed(origin: Any, listen_port: Any,
                            client_host: Any) -> bool:
    """回环写放行：来源/端口/对端三者同时成立。

    端口只认 exact int（bool/float/evil int/字符串不猜）；
    此前 gateway.main 手写等值，``True`` 对 1 端口、
    ``8080.0`` 对 8080 照放行。
    """
    if type(listen_port) is not int \
            or not 1 <= listen_port <= 65535:
        return False
    if not is_loopback_host(client_host):
        return False
    parsed = loopback_origin_or_none(origin)
    return parsed is not None and parsed.port == listen_port


def same_origin_loopback_allowed(
        origin: Any, raw_host: Any, client_host: Any, *,
        forwarded: Any = False,
        docker_gateway_enabled: Any = False) -> bool:
    """桌面壳同源回环写放行（判定归本权威）。

    Origin 与 Host 同为回环且同端口；对端须回环，Docker
    网关例外须显式开启（exact True）+ 无转发（exact
    False）+ RFC1918 私有对端。evil strip 钩子/容器
    raw_host 不造回环 Host、不崩面。
    """
    if type(raw_host) is not str or len(raw_host) > 512:
        return False
    if not is_loopback_host(client_host):
        if forwarded is not False \
                or docker_gateway_enabled is not True \
                or type(client_host) is not str \
                or len(client_host) > 512:
            return False
        try:
            # origin-check-c: 对端地址不剥空白，填充形不是
            # ASGI 对端、读垃圾 fail-closed。
            addr = ipaddress.ip_address(client_host)
        except ValueError:
            return False
        if not any(
            addr in ipaddress.ip_network(net)
            for net in ("10.0.0.0/8", "172.16.0.0/12",
                        "192.168.0.0/16")
        ):
            return False
    parsed = loopback_origin_or_none(origin)
    if parsed is None:
        return False
    host = loopback_origin_or_none(
        "http://" + raw_host.strip(" \t"))
    if host is None:
        return False
    return parsed.port == host.port


def urls_same_origin(old: Any, new: Any, *,
                     allow_upgrade: bool = False) -> bool:
    """两 URL 是否同源（scheme+host+有效端口全等）。

    ``allow_upgrade`` 时 http→https 同主机升级算同源，但
    端口必须同源：默认端口对（80→443）或同端口；
    跨端口升级是跨源，凭据不得保留。
    """
    try:
        old_parsed = parse_absolute_url(
            old, allowed_schemes=HTTP_SCHEMES)
        new_parsed = parse_absolute_url(
            new, allowed_schemes=HTTP_SCHEMES)
    except (UrlParseError, TypeError):
        return False
    # origin-check-c: userinfo/secret/未指定主机与
    # parse_origin 同口径拒绝 -- 此前两 URL 同读同源，
    # 凭据保留面与 Origin 面判定分裂。
    if old_parsed.has_userinfo or new_parsed.has_userinfo:
        return False
    if _folded_authority_refused(_url_authority(old)) \
            or _folded_authority_refused(_url_authority(new)):
        return False
    if _host_refused(old_parsed.host_ascii) \
            or _host_refused(new_parsed.host_ascii):
        return False
    if old_parsed.host_ascii != new_parsed.host_ascii:
        return False
    if old_parsed.scheme == new_parsed.scheme:
        return old_parsed.port == new_parsed.port
    # origin-check-b: exact True only -- "false" is truthy.
    if allow_upgrade is not True:
        return False
    if old_parsed.scheme != "http" or new_parsed.scheme != "https":
        return False
    return (old_parsed.port == new_parsed.port
            or (old_parsed.port == 80 and new_parsed.port == 443))


__all__ = [
    "canonical_origin_or_empty",
    "http_same_origin_as_host",
    "loopback_client_value",
    "loopback_origin_allowed",
    "loopback_origin_or_none",
    "origin_host_or_empty",
    "parse_origin_or_none",
    "referer_same_origin_as_host",
    "same_origin_as_host",
    "same_origin_loopback_allowed",
    "urls_same_origin",
]
