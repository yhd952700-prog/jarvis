"""authority URL 校验解析唯一权威（yarl，全球扩展第二十批分片 A）。

旧面四处各写一套 ``urllib.parse.urlparse`` 校验（security
InputValidator.validate_url、model_hub oauth 端点、tasks webpush
endpoint、upgrade 更新源）。urlparse 只做宽容切分、不做合法性判定：
坏端口（:99999 / :abc，访问 ``.port`` 才抛、oauth 面从不访问）、
空格主机、换行/制表注入、反斜杠 authority 混淆、
999.999.999.999 与 127.1 / 0x7f.1 / 2130706433 等非规范 IP 形式、
空标签域名、非法百分号转义全部照收，靠各调用方后续白名单/DNS
偶然拦截，校验层本身不 fail-closed。

本模块是全仓唯一的「authority URL 校验解析」出口：

1. 解析/归一归 yarl（``URL``，Apache-2.0，已在锁 1.25.1）——
   scheme/host 小写、IDN 归一、默认端口、IPv6 压缩都由库判定，
   不再手写切分。yarl 缺失直接 ImportError，绝不回落 urlparse
   手写面（回落即第二权威）。
2. yarl 本身是宽容解析器（会修补 %zz、抹掉空 userinfo/fragment、
   接受空格主机），外壳补 fail-closed 门：空白/控制字符/反斜杠
   一律拒绝，百分号转义必须合法，显式端口必须 1-65535 的十进制，
   空 userinfo/空 fragment 按在场识别（调用方策略据此拒绝），
   空用户名带密码拒绝。
3. 主机名合法性归既有 idna_host 权威（UTS46 A-label）；IP 字面量
   直通，非规范 IP 形式（整数/十六进制/八进制/短写/越界四段）
   一律拒绝——它们是 SSRF 身份混淆的经典入口。含下划线的 ASCII
   内网主机名保留旧契约（idna 不收下划线，此类主机不进 IDNA）。
4. 只做解析判定，不做策略：scheme 白名单经 ``allowed_schemes``
   传入，userinfo/fragment/私网/DNS/域名白名单仍归调用方既有
   策略与错误文案。非法一律抛 ``UrlParseError``（带 ``reason`` /
   ``scheme`` 机读字段），绝不猜测修补后放行。
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from typing import Optional, Sequence

from src.common.idna_host import to_ascii_hostname

#: URL 长度上限（validate_url 旧契约 2048 只管该面；单出口给
#: oauth/webpush/upgrade 留足余量，超长一律 fail-closed）。
_MAX_URL_LENGTH = 16384

_DEFAULT_PORTS = {"http": 80, "https": 443, "ws": 80, "wss": 443, "ftp": 21}
_SCHEME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*)://")
_SCHEME_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]{0,31}$")
_PERCENT_RE = re.compile(r"%(?![0-9A-Fa-f]{2})")
# returnurl-check: bidi controls / surrogates never ride a judged URL
# (yarl silently drops surrogates, percent-encodes bidi into
# normalized while raw keeps the spoofing text).
_BIDI_OR_SURROGATE = frozenset(
    chr(c) for c in (
        0x061C, 0x200E, 0x200F,
        *range(0x202A, 0x202F), *range(0x2066, 0x206A)))


def _judged_schemes(allowed_schemes) -> Optional[frozenset]:
    """allowed_schemes exact shape; garbage raises UrlParseError.

    Bare str would iterate into characters, evil entries hook
    lower(), None entries crashed with AttributeError, and an
    unbounded iterable was walked whole (returnurl-check).
    """
    if allowed_schemes is None:
        return None
    if type(allowed_schemes) not in (list, tuple) \
            or len(allowed_schemes) > 32:
        raise UrlParseError(
            "scheme_not_allowed", "allowed_schemes shape is invalid")
    judged = set()
    for entry in allowed_schemes:
        if type(entry) is not str or not _SCHEME_NAME_RE.match(entry):
            raise UrlParseError(
                "scheme_not_allowed", "allowed_schemes shape is invalid")
        judged.add(entry.lower())
    return frozenset(judged)


# 非规范 IPv4 形式：纯数字/十六进制标签拼成的点分串或单整数。
_NUMERIC_LABEL_RE = re.compile(r"^(?:0[xX][0-9A-Fa-f]+|[0-9]+)$")


class UrlParseError(ValueError):
    """URL 校验解析失败（fail-closed）。``reason`` 为机读分类。"""

    def __init__(self, reason: str, message: str, *, scheme: str = "") -> None:
        super().__init__(message)
        self.reason = reason
        self.scheme = scheme


@dataclass(frozen=True)
class ParsedUrl:
    raw: str
    normalized: str
    scheme: str
    host: str
    host_ascii: str
    port: Optional[int]
    explicit_port: Optional[int]
    username: Optional[str]
    password: Optional[str]
    has_userinfo: bool
    has_fragment: bool
    fragment: str
    path: str
    query_string: str
    is_ip: bool

    @property
    def origin(self) -> str:
        host = f"[{self.host_ascii}]" if ":" in self.host_ascii else self.host_ascii
        if self.explicit_port is not None and (
            self.explicit_port != _DEFAULT_PORTS.get(self.scheme)
        ):
            return f"{self.scheme}://{host}:{self.explicit_port}"
        return f"{self.scheme}://{host}"


def _load_yarl_url():
    # 延迟导入保冷启动（input_sanitizer 是广导入面）；缺失不回落。
    from yarl import URL

    return URL


def parse_absolute_url(
    raw: str, *, allowed_schemes: Optional[Sequence[str]] = None
) -> ParsedUrl:
    """解析并校验一个带 authority 的绝对 URL；非法抛 UrlParseError。"""
    # returnurl-check: exact str only -- an evil subclass len()
    # hook bypassed the length cap and strip()/lower() hooks in
    # origin/cors callers forged a different identity.
    if type(raw) is not str or not raw:
        raise UrlParseError("empty", "URL is empty")
    if len(raw) > _MAX_URL_LENGTH:
        raise UrlParseError("too_long", "URL is too long")
    if any(ch in _BIDI_OR_SURROGATE or 0xD800 <= ord(ch) <= 0xDFFF
           for ch in raw):
        raise UrlParseError(
            "whitespace_or_control", "URL contains bidi/surrogate text")
    judged_schemes = _judged_schemes(allowed_schemes)
    # 空白/控制字符/反斜杠：浏览器与下游客户端对它们的解释不一致
    # （换行注入、\ 当 / 的 authority 混淆），一律拒绝不修补。
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw):
        raise UrlParseError("whitespace_or_control", "URL contains whitespace/control")
    if "\\" in raw:
        raise UrlParseError("backslash", "URL contains backslash")
    if _PERCENT_RE.search(raw):
        raise UrlParseError("bad_percent_escape", "URL has invalid percent escape")

    match = _SCHEME_RE.match(raw)
    if not match:
        # 无 scheme:// 前缀（相对路径、scheme-relative、javascript: 等）。
        scheme = raw.split(":", 1)[0].lower() if ":" in raw else ""
        if judged_schemes is not None and scheme not in judged_schemes:
            raise UrlParseError(
                "scheme_not_allowed", f"URL scheme {scheme!r} not allowed",
                scheme=scheme,
            )
        raise UrlParseError("missing_authority", "URL is missing scheme://authority",
                            scheme=scheme)
    scheme = match.group(1).lower()
    if judged_schemes is not None and scheme not in judged_schemes:
        raise UrlParseError(
            "scheme_not_allowed", f"URL scheme {scheme!r} not allowed", scheme=scheme
        )

    rest = raw[match.end():]
    authority = re.split(r"[/?#]", rest, maxsplit=1)[0]
    if not authority:
        raise UrlParseError("missing_host", "URL is missing host", scheme=scheme)
    has_userinfo = "@" in authority
    hostport = authority.rsplit("@", 1)[-1]
    if has_userinfo:
        userinfo = authority.rsplit("@", 1)[0]
        if userinfo.startswith(":"):
            raise UrlParseError(
                "empty_username", "URL userinfo has empty username", scheme=scheme
            )
    # 显式端口外壳门：yarl 对空端口静默抹掉，须先识别。
    explicit_port: Optional[int] = None
    if hostport.startswith("["):
        closing = hostport.find("]")
        if closing < 0:
            raise UrlParseError("bad_host", "URL host is invalid", scheme=scheme)
        tail = hostport[closing + 1:]
        if tail:
            # origin-check-e: ASCII digits only -- circled/superscript
            # digits pass isdigit() but crash int(); fullwidth/Arabic
            # digits fold to a real port (second spelling).
            if not tail.startswith(":") or not tail[1:].isascii() \
                    or not tail[1:].isdigit() \
                    or len(tail[1:]) > 10:
                raise UrlParseError("bad_port", "URL port is invalid", scheme=scheme)
            explicit_port = int(tail[1:])
    elif ":" in hostport:
        port_text = hostport.rsplit(":", 1)[1]
        if not port_text.isascii() or not port_text.isdigit() \
                or len(port_text) > 10:
            raise UrlParseError("bad_port", "URL port is invalid", scheme=scheme)
        explicit_port = int(port_text)
    if explicit_port is not None and not 1 <= explicit_port <= 65535:
        raise UrlParseError("bad_port", "URL port out of range", scheme=scheme)

    url_cls = _load_yarl_url()
    try:
        url = url_cls(raw)
    except ValueError as exc:
        raise UrlParseError("invalid", f"Invalid URL: {exc}", scheme=scheme) from exc

    try:
        raw_host = (url.host or "").lower()
    except (ValueError, UnicodeError) as exc:
        # 伪 A-label（xn--a 等）让 yarl host 解码抛
        # UnicodeError 裸崩攻击者 Origin（host-check-i）。
        raise UrlParseError(
            "bad_host", "URL host is invalid", scheme=scheme) from exc
    if raw_host.endswith(".."):
        raise UrlParseError("bad_host", "URL host is invalid", scheme=scheme)
    host = raw_host.rstrip(".")
    if not host:
        raise UrlParseError("missing_host", "URL is missing host", scheme=scheme)
    if "%" in host:
        # 百分号编码主机 / IPv6 zone id（fe80::1%eth0）一律拒绝。
        raise UrlParseError("bad_host", "URL host is invalid", scheme=scheme)

    is_ip = False
    host_ascii = host
    try:
        _parsed_ip = ipaddress.ip_address(host)
    except ValueError:
        labels = host.split(".")
        if all(_NUMERIC_LABEL_RE.match(label) for label in labels):
            # 999.999.999.999 / 127.1 / 0x7f.1 / 2130706433 / 0177.0.0.1：
            # 不是合法 IPv4、也不是域名，是身份混淆形式。
            raise UrlParseError(
                "bad_host", "URL host is a non-canonical IP form", scheme=scheme
            )
        if "_" in host and host.isascii():
            # 内网下划线主机名保留旧契约；标签形状仍须合法，
            # 伪 A-label 不借下划线面照骑（host-check-i）。
            from .idna_host import has_fake_a_label

            if has_fake_a_label(host) or any(
                not label or label.startswith("-") or label.endswith("-")
                or len(label) > 63
                for label in labels
            ) or len(host) > 253:
                raise UrlParseError("bad_host", "URL host is invalid", scheme=scheme)
            host_ascii = host
        else:
            try:
                host_ascii = to_ascii_hostname(host)
            except ValueError as exc:
                raise UrlParseError(
                    "bad_host", f"URL host is invalid: {exc}", scheme=scheme
                ) from exc
    else:
        is_ip = True
        # yarl/CPython mapped-IPv6 text is version-dependent;
        # host_ascii is the identity surface, canonicalize it.
        from .idna_host import canonical_ip_text

        host_ascii = canonical_ip_text(_parsed_ip)

    return ParsedUrl(
        raw=raw,
        normalized=str(url),
        scheme=scheme,
        host=host,
        host_ascii=host_ascii,
        port=explicit_port if explicit_port is not None else _DEFAULT_PORTS.get(scheme),
        explicit_port=explicit_port,
        username=url.user,
        password=url.password,
        has_userinfo=has_userinfo,
        has_fragment="#" in raw,
        fragment=url.fragment or "",
        path=url.path or "",
        query_string=url.query_string or "",
        is_ip=is_ip,
    )
