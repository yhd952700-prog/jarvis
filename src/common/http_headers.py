"""大小写不敏感多值 HTTP 头唯一权威单出口（委托 multidict CIMultiDict）。

全球扩展第二十五批分片 A 真替换：此前两处手写 lower-dict——
``src.gateway.view_as`` ASGI scope 头
``{k.decode().lower(): v.decode() for k, v in scope["headers"]}`` 与
``src.observability.api_usage.caller_class``
``{str(k).lower(): str(v) for k, v in dict(headers).items()}``。
探针实测旧缺陷：重复 ``X-Jarvis-View-As`` / ``Authorization`` /
``X-Jarvis-Client`` 静默后写胜出（视角目标/令牌/调用方类别可被
第二头改判）；畸形头对（str 对、元数不对）裸
AttributeError/ValueError 逃逸中间件成 500；CRLF 注入值、空名、
空格名照收；非字符串值 str() 强转冒充合法头。

现大小写不敏感与多值存储委托 multidict（Apache-2.0，锁 7.2.1，
requirements/uv.lock 在册，此前 aiohttp/yarl 链传递依赖 used:no）
``CIMultiDict`` 为唯一权威，本模块只做产品契约外壳 fail-closed：

- 头名须 RFC 9110 token、头值禁 CTL（HTAB 除外），畸形一律
  :class:`HttpHeadersError`，绝不裸异常逃逸、绝不强转冒充。
- ``get`` 只认单值：同名多值且互不相同即冲突报错（安全头重复
  冲突 fail-closed，不后写胜出也不先写胜出）；同值重复（代理
  常见）折叠为一。未被 ``get`` 访问的多值头（cookie 等）合法
  保留，``get_all`` 可取全量。
- ASGI scope 头须 (bytes, bytes) 对序列；映射/对序列面键值须
  str。multidict 延迟导入保冷启动；缺失直接 ``ImportError``，
  绝不回落手写 lower-dict（回落即第二权威）。

不入本出口的同形面（语义不同，维持登记）：starlette
Headers/MutableHeaders 既有框架面、响应头拼装、integrations
出站头脱敏日志（只读展示，非解析权威）。
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Optional, Tuple
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES

__all__ = [
    "MAX_HEADER_COUNT",
    "MAX_HEADER_NAME",
    "MAX_HEADER_VALUE",
    "FORWARDED_IDENTITY_HEADERS",
    "RELAY_IDENTITY_HEADERS",
    "relay_identity_present",
    "HttpHeaders",
    "HttpHeadersError",
    "content_type_main",
    "forwarded_identity_values",
    "headers_from_asgi_scope",
    "headers_from_mapping_or_pairs",
    "parse_host_header",
    "parse_nonneg_int_header",
    "scope_header_conflicts",
]

#: RFC 9110 token（头名字符集）。
_TOKEN_RE = re.compile(r"\A[!#$%&'*+\-.^_`|~0-9A-Za-z]+\Z")
#: 头值禁 CTL（HTAB \x09 除外）与 DEL。
_CTL_RE = re.compile(r"[\x00-\x08\x0a-\x1f\x7f]")
#: 有界（header-check）：头数/名长/值长/总量封顶，巨头不整段拷贝。
MAX_HEADER_COUNT = 1000
MAX_HEADER_NAME = 256
MAX_HEADER_VALUE = 65536
_MAX_HEADER_TOTAL = 4 * 1024 * 1024
_KNOWN_MAPPING_MODULES = {"httpx", "starlette", "multidict", "aiohttp", "requests"}


class HttpHeadersError(ValueError):
    """HTTP 头契约非法或同名多值冲突（fail-closed）。"""


def _validate(name: Any, value: Any) -> Tuple[str, str]:
    # exact 类型：evil str 子类 strip/lower/split/eq 钩子永不跑
    # （header-check）；错误文案不带原名/原值，secret 形不骑行。
    if type(name) is not str or not name or len(name) > MAX_HEADER_NAME \
            or not _TOKEN_RE.match(name):
        raise HttpHeadersError("非法头名")
    if type(value) is not str or len(value) > MAX_HEADER_VALUE \
            or _CTL_RE.search(value):
        raise HttpHeadersError("非法头值")
    import unicodedata

    # C1 控制（\x80-\x9f，ASGI latin-1 obs-text 形）、空白字形
    # （Hangul/Khmer filler、Braille blank）、非字符/未分配
    # （Cn）同拒：隐形第二拼写不照骑（header-check-c，空白
    # 字形集委托 principal 唯一权威）。obs-text é/中文保留。
    from .principal_names import _INVISIBLE_FILLERS

    if any(c in _INVISIBLE_FILLERS
           or (c != "\t" and unicodedata.category(c)
               in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES)
           for c in value):
        raise HttpHeadersError("非法头值")
    # OWS 不是字段值的一部分（RFC 9110），判定面统一剥离，
    # 下游 strip 与否不再口径分裂。
    return name, value.strip(" \t")


def _judged_pairs(pairs: Any) -> Tuple[Tuple[str, str], ...]:
    if type(pairs) not in (list, tuple) or len(pairs) > MAX_HEADER_COUNT:
        raise HttpHeadersError("头对序列非法或超限")
    out = []
    total = 0
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise HttpHeadersError("头对畸形")
        name, value = _validate(pair[0], pair[1])
        total += len(name) + len(value)
        if total > _MAX_HEADER_TOTAL:
            raise HttpHeadersError("头总量超限")
        out.append((name, value))
    return tuple(out)


class HttpHeaders:
    """大小写不敏感多值头只读视图（存储委托 multidict CIMultiDict）。

    读面走判定快照 ``_pairs``（exact 有界），构造后篡改 ``_data``
    不崩不改判（header-check）。
    """

    __slots__ = ("_data", "_pairs")

    def __init__(self, pairs: Iterable[Tuple[str, str]]) -> None:
        from multidict import CIMultiDict

        self._pairs = _judged_pairs(pairs)
        self._data = CIMultiDict(self._pairs)

    def _snapshot(self) -> Tuple[Tuple[str, str], ...]:
        return _judged_pairs(self._pairs)

    @staticmethod
    def _judged_name(name: Any) -> str:
        if type(name) is not str or not name or len(name) > MAX_HEADER_NAME \
                or not _TOKEN_RE.match(name):
            raise HttpHeadersError("非法头名")
        return name.lower()

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """取单值头：缺失回 default；同名多值冲突报错，同值折叠。"""
        wanted = self._judged_name(name)
        values = [v for k, v in self._snapshot() if k.lower() == wanted]
        if not values:
            return default
        if len(set(values)) > 1:
            raise HttpHeadersError("头多值冲突，拒绝猜测")
        return values[0]

    def get_all(self, name: str) -> Tuple[str, ...]:
        wanted = self._judged_name(name)
        return tuple(v for k, v in self._snapshot() if k.lower() == wanted)

    def items(self) -> Tuple[Tuple[str, str], ...]:
        return self._snapshot()

    def __contains__(self, name: str) -> bool:
        try:
            wanted = self._judged_name(name)
        except HttpHeadersError:
            return False
        return any(k.lower() == wanted for k, _ in self._snapshot())

    def __len__(self) -> int:
        return len(self._snapshot())


def headers_from_asgi_scope(scope_headers: Any) -> HttpHeaders:
    """ASGI scope ``headers``（(bytes, bytes) 对序列）→ HttpHeaders。

    None/空序列为空头集；其余畸形（非 exact 容器、非 bytes、
    元数不对、非 token 名、CTL 值、超限）一律 HttpHeadersError。
    """
    if scope_headers is None:
        return HttpHeaders(())
    if type(scope_headers) not in (list, tuple) \
            or len(scope_headers) > MAX_HEADER_COUNT:
        raise HttpHeadersError("ASGI scope 头须有界 (bytes, bytes) 对序列")
    pairs = []
    for pair in scope_headers:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise HttpHeadersError("ASGI scope 头对畸形")
        raw_name, raw_value = pair
        if type(raw_name) is not bytes or type(raw_value) is not bytes \
                or len(raw_name) > MAX_HEADER_NAME \
                or len(raw_value) > MAX_HEADER_VALUE:
            raise HttpHeadersError("ASGI scope 头名/值须有界 bytes")
        pairs.append(
            (raw_name.decode("latin-1"), raw_value.decode("latin-1"))
        )
    return HttpHeaders(pairs)


def headers_from_mapping_or_pairs(headers: Any) -> HttpHeaders:
    """映射或 (str, str) 对序列 → HttpHeaders；None 为空头集。

    exact dict 只读真实内容（evil 子类 items() 钩子不跑）；exact
    list/tuple 对序列；已知框架映射（httpx/starlette/multidict 等）
    有界读 items；其余自定义映射/生成器一律拒绝（二次读耗尽/
    钩子造头，header-check）。键值非 exact str 一律报错。
    """
    if headers is None:
        return HttpHeaders(())
    if isinstance(headers, dict):
        # dict subclass: read real content via dict.items/len so an
        # overridden items() hook never fabricates headers (a32:
        # EvilDict raised instead of reading its real, empty content).
        if dict.__len__(headers) > MAX_HEADER_COUNT:
            raise HttpHeadersError("头数超限")
        return HttpHeaders(list(dict.items(headers)))
    if type(headers) in (list, tuple):
        return HttpHeaders(headers)
    if isinstance(headers, Mapping) and \
            type(headers).__module__.split(".")[0] in _KNOWN_MAPPING_MODULES:
        pairs = []
        for pair in headers.items():
            if len(pairs) > MAX_HEADER_COUNT:
                raise HttpHeadersError("头数超限")
            pairs.append(pair)
        return HttpHeaders(pairs)
    raise HttpHeadersError("头须映射或 (str, str) 对序列")


# ---- 请求头判定扫查（2026-12-26）扩展面 ----
# 此前各面手写切分：Host 头 ``[::1]evil``/``localhost:bad`` 切成
# 回环放行；转发身份只查 XFF/Forwarded，本机反代只设 X-Real-IP
# 等头时远程来源被判本机；multipart 子串匹配升限额档；
# Content-Length/Upload-* 走 int() 照收 ``5_0``/负数/Unicode
# 数字；重复安全头被 Starlette Headers.get 先写胜出静默吞掉。

#: 声称「真实客户端 IP」的转发身份头（XFF/Forwarded 之外）。
#: 本机反代若只设其中之一，远程来源不得因此被判本机；值须按
#: 单跳 IP 与 XFF 同口径校验（回环才放行），不整头拒绝以保
#: 本机反代合法形态。
FORWARDED_IDENTITY_HEADERS = (
    "x-real-ip",
    "cf-connecting-ip",
    "true-client-ip",
    "x-client-ip",
    "x-cluster-client-ip",
    "fastly-client-ip",
)

#: 局域网中继身份头（lan_relay 转发手机请求时写入）。在场即
#: 请求经中继到达、来源是手机不是本机直达：本机判定面
#: （auth 本机会话 / owner 本机门 / 启动状态）一律不读本机，
#: 否则已配对手机借中继回环对端冒充本机（xff-check）。
#: 真本机直达的控制台永不发送这些头。
RELAY_IDENTITY_HEADERS = (
    "x-jarvis-relay",
    "x-jarvis-channel",
    "x-jarvis-device",
    "x-jarvis-client-ip",
)

_HOST_LABEL_RE = re.compile(r"\A[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?\Z")
_DIGITS_RE = re.compile(r"\A[0-9]+\Z")
_HEX_LABEL_RE = re.compile(r"\A0x[0-9a-f]+\Z")


def _canonical_reg_name(host: str) -> Optional[str]:
    """reg-name 规范化：数字形须规范 IPv4、IDN 归 A-label。

    ``127.1`` / ``0177.0.0.1`` / ``0x7f000001`` 等 inet_aton
    简写形在部分解析器里是回环、在白名单比对里是陌生名字，
    两面口径不一致即绕过面，一律拒绝（与 Origin 的 yarl
    权威拒非规范 IP 同口径）。Unicode IDN 归一为浏览器实际
    发送的 A-label（判定归 idna_host 唯一权威）；纯 ASCII
    下划线内网名保留既有口径，不进 IDNA。
    """
    # 伪 A-label（xn--a 等）与残留尾点（双尾点剥一后）：
    # 出站/Origin 面早已拒绝，白名单面照收即假配置且与
    # 请求面分裂（host-check-i，判定归 idna_host）。
    from .idna_host import has_fake_a_label

    if host.endswith(".") or has_fake_a_label(host):
        return None
    labels = host.split(".")
    if all(_DIGITS_RE.match(label) for label in labels):
        import ipaddress

        try:
            return str(ipaddress.IPv4Address(host))
        except ValueError:
            return None
    # 十六进制标签点分形（0x7f.1/127.0x1）inet_aton 读回环、
    # 白名单读陌生名字，同单标签形一律拒绝（header-check-d）。
    if any(_HEX_LABEL_RE.match(label) for label in labels):
        return None
    if not host.isascii():
        from .idna_host import to_ascii_hostname

        try:
            return to_ascii_hostname(host)
        except ValueError:
            return None
    # ASCII 标签超 63 照收是永不命中的白名单条目冒充已配置
    # （IDN 面 idna 编码早已拒绝，host-check-h）。
    if not all(len(label) <= 63 and _HOST_LABEL_RE.match(label)
               for label in labels):
        return None
    return host


def parse_host_header(raw: Any) -> Optional[Tuple[str, str]]:
    """严格解析 Host 头 → ``(host小写, port串或"")``；畸形 None。

    合法形：``reg-name[:port]`` / IPv4[:port] / ``[IPv6][:port]``。
    端口须十进制 0-65535；userinfo/path/空白/多冒号/方括号后
    垃圾/空标签/首尾连字符标签一律拒绝（fail-closed，不切分
    猜测）。尾点 FQDN 归一去掉（``localhost.`` 即 localhost）。
    """
    # exact 类型：evil str 子类 strip/lower 钩子不得造主机
    # （host-check-e）；长度先判，巨头不整段拷贝。
    if type(raw) is not str or len(raw) > 512:
        return None
    # 只剥 OWS（空格/HTAB）：NBSP/表意空格包裹不是 Host 形，
    # strip() 全 Unicode 空白会把第二拼写读成真主机
    # （header-check-c）。折叠拼写（全角/上标/圈号/罗马数字
    # NFKC 折 ASCII、Unicode 句点分隔）与 Origin 同口径拒绝，
    # 不被 IDNA 折成真回环/真主机；真 IDN 保留。
    text = raw.strip(" \t")
    if any(dot in text for dot in ("。", "．", "｡")):
        return None
    # 不可见/default-ignorable 字符被 UTS46 映射剥掉读真主机
    # （BOM/ZWSP 拼 localhost，host-check-h）：判定委托
    # idna_host 唯一权威，ZWNJ 上下文形保留。
    from .idna_host import hostname_has_invisible

    if hostname_has_invisible(text):
        return None
    import unicodedata

    for ch in text:
        if ord(ch) < 128:
            continue
        folded = unicodedata.normalize("NFKC", ch)
        if folded and folded.isascii():
            return None
    text = text.lower()
    if not text or any(c in text for c in " \t\r\n/@#?\\"):
        return None
    port = ""
    if text.startswith("["):
        end = text.find("]")
        if end == -1:
            return None
        host, rest = text[1:end], text[end + 1:]
        if rest:
            if not rest.startswith(":"):
                return None
            port = rest[1:]
        # 方括号内须 IPv6 字面量（含冒号且可解析），返回规范
        # 压缩形：[0:0:…:1] 与 ::1、[::ffff:127.0.0.1] 与
        # Origin 的 ::ffff:7f00:1 必须是同一白名单身份。
        if ":" not in host:
            return None
        import ipaddress

        address, zone_sep, zone = host.partition("%")
        try:
            from .idna_host import canonical_ip_text

            host = canonical_ip_text(ipaddress.IPv6Address(address))
        except ValueError:
            return None
        if zone_sep and not zone:
            return None  # 空 zone 不静默丢弃改身份
        # RFC6874 URI/Host 形 zone 写 %25eth0，与 %eth0 是同一
        # 身份，两形互不命中即白名单假配置（host-check-h）。
        if zone.startswith("25") and len(zone) > 2:
            zone = zone[2:]
        if zone:
            if not re.match(r"^[a-z0-9_.\-]{1,64}$", zone):
                return None
            host = f"{host}%{zone}"
    else:
        if "[" in text or "]" in text or text.count(":") > 1:
            return None
        if ":" in text:
            host, _, port = text.rpartition(":")
        else:
            host = text
        host = host[:-1] if host.endswith(".") else host
        if not host or len(host) > 253:
            return None
        host = _canonical_reg_name(host)
        if host is None:
            return None
    if port:
        if not _DIGITS_RE.match(port) or int(port) > 65535:
            return None
        port = str(int(port))
    elif ":" in text and not text.startswith("["):
        return None  # "localhost:" 空端口畸形
    elif text.startswith("[") and text.endswith(":"):
        return None
    # secret 形主机不入任何白名单/日志面（origin/cors 同口径，
    # host-check-e）：判定委托 redaction 唯一权威。
    from .redaction import contains_secret

    if contains_secret(host):
        return None
    return host, port


def parse_nonneg_int_header(raw: Any) -> Optional[int]:
    """严格非负十进制整数头（Content-Length/Upload-*）。

    只认 ASCII 数字串（OWS 包裹容忍）；符号/下划线/Unicode
    数字/小数/内部空白/超 18 位一律 None，绝不 int() 宽松强转。
    """
    if type(raw) is not str or len(raw) > 32:
        return None
    text = raw.strip(" \t")
    if not text or len(text) > 18 or not _DIGITS_RE.match(text):
        return None
    return int(text)


def content_type_main(raw: Any) -> str:
    """Content-Type 主类型小写（去参数）；畸形/缺失回空串。

    判定须精确等值，禁止子串匹配（参数里塞
    ``x=multipart/form-data`` 不得冒充 multipart）。
    """
    if type(raw) is not str or len(raw) > 8192 or _CTL_RE.search(raw):
        return ""  # 参数区 CTL 照读主类型是注入形（header-check-d）
    main = raw.split(";", 1)[0].strip(" \t").lower()  # OWS only (header-check-c)
    if main.count("/") != 1:
        return ""
    type_, _, subtype = main.partition("/")
    if not _TOKEN_RE.match(type_) or not _TOKEN_RE.match(subtype):
        return ""
    return main


def _identity_value(value: Any) -> Optional[str]:
    """身份头在场判定：exact str 非空回值；非 exact 非空回占位。

    evil str 子类/bytes/int 形值曾读不在场，中继/转发来源可
    借形冒充本机（header-check-d）；占位串使调用方 IP 判定
    fail-closed，绝不跑子类钩子取真值。
    """
    if type(value) is str:
        text = value.strip(" \t")
        return text[:512] if text else None
    if value is None:
        return None
    try:
        present = bool(value)
    except Exception:  # noqa: BLE001 - evil __bool__ 按在场
        present = True
    return "invalid" if present else None


def forwarded_identity_values(getter: Any) -> Tuple[Tuple[str, str], ...]:
    """取在场的转发身份头 ``((name, value), ...)``。

    ``getter`` 为 ``name -> Optional[str]``（如 headers.get）。
    空值视为不在场。
    """
    out = []
    for name in FORWARDED_IDENTITY_HEADERS:
        try:
            value = getter(name)
        except Exception:  # noqa: BLE001 - 取头失败按不在场，调用方另有对端门
            value = None
        # 超长值在场不漏读（header-check-c）：截断回填，
        # 调用方 IP 判定对垃圾 fail-closed，不读本机。
        judged = _identity_value(value)
        if judged is not None:
            out.append((name, judged))
    return tuple(out)


def relay_identity_present(getter: Any) -> bool:
    """中继身份头是否在场（非空值）；取头失败按不在场。"""
    for name in RELAY_IDENTITY_HEADERS:
        try:
            value = getter(name)
        except Exception:  # noqa: BLE001
            value = None
        if _identity_value(value) is not None:
            return True
    return False


def scope_header_conflicts(
    scope_headers: Any, names: Iterable[str]
) -> Tuple[str, ...]:
    """ASGI scope 头中同名多值冲突的安全头名单（小写）。

    Starlette ``Headers.get`` 先写胜出会静默吞掉冲突第二头；
    安全判定面（Host/Origin/XFF 等）须先查冲突 fail-closed。
    同值重复（代理常见）不算冲突。畸形头对忽略（另有解析门）；
    exact 容器/类型（evil lower 钩子不造冲突名，header-check），
    scope 超限 fail-closed 全名单冲突。
    """
    # 名单容器形不静默空（header-check-c）：set/frozenset/
    # 生成器有界消费（65 封顶），非迭代/超限按已收集名单
    # fail-closed 查，不因容器形漏冲突。
    names_overflow = False
    if type(names) in (list, tuple, set, frozenset):
        name_rows = list(names)
        names_overflow = len(name_rows) > 512
        name_rows = name_rows[:512]
    else:
        try:
            name_rows = []
            for row in names:  # type: ignore[union-attr]
                name_rows.append(row)
                if len(name_rows) > 512:
                    names_overflow = True
                    break
        except Exception:  # noqa: BLE001 - 非迭代名单无可查
            return ()
    wanted = {
        n.lower() for n in name_rows[:512]
        if type(n) is str and 0 < len(n) <= MAX_HEADER_NAME
        and _TOKEN_RE.match(n)
    }
    if not wanted or scope_headers is None:
        return ()
    if names_overflow:
        # 名单超限截断曾漏查第 65 名冲突（header-check-d），
        # 超限按已收集名单全冲突 fail-closed。
        return tuple(sorted(wanted))
    if type(scope_headers) not in (list, tuple):
        return tuple(sorted(wanted))
    if len(scope_headers) > MAX_HEADER_COUNT:
        return tuple(sorted(wanted))
    seen: dict = {}
    conflicts = []
    for pair in scope_headers:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            continue
        raw_name, raw_value = pair
        if type(raw_name) is bytes and len(raw_name) <= MAX_HEADER_NAME:
            name = raw_name.decode("latin-1").lower()
        elif type(raw_name) is str and len(raw_name) <= MAX_HEADER_NAME:
            name = raw_name.lower()
        else:
            continue
        if name not in wanted:
            continue
        if type(raw_value) is bytes and len(raw_value) <= MAX_HEADER_VALUE:
            value = raw_value.decode("latin-1").strip(" \t")
        elif type(raw_value) is str and len(raw_value) <= MAX_HEADER_VALUE:
            value = raw_value.strip(" \t")
        else:
            # 超长/非 str 第二值曾跳过漏查冲突（header-check-d）：
            # 安全头出现不可判定值即冲突 fail-closed。
            if name not in conflicts:
                conflicts.append(name)
            continue
        if name in seen and seen[name] != value and name not in conflicts:
            conflicts.append(name)
        seen.setdefault(name, value)
    return tuple(conflicts)
