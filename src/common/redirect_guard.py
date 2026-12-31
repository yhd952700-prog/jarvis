"""重定向凭据唯一权威（redirect-sweep，2026-12-26）。

urllib 默认把全部请求头原样复制到重定向目标：适配器带
Authorization / X-Api-Key / PRIVATE-TOKEN 等凭据头请求厂商 API，
厂商（或被攻陷的端点）一个 302 就能把凭据送去任意主机。
httpx 只剥 Authorization/Cookie，自定义凭据头照带（实测
0.28.1）。本模块是全仓唯一的「重定向时凭据怎么办」判定：

- 同源重定向（scheme+host+有效端口全同）：头原样保留；
  http→https 同主机升级亦保留（httpx 同口径）。
- 跨源重定向：剥全部凭据类头（Authorization/Cookie 及名字含
  token/key/secret/signature/auth/password/credential/session
  段的自定义头）与原源校验器（If-None-Match/If-Modified-Since），
  其余头（Accept/版本头等）保留，下载类跨源跳转照常工作。
- https→http 降级且请求带凭据头：一律拒绝（凭据不得明文
  上网）；``refuse_downgrade=True`` 的面（RSS/证据深读）无
  凭据也拒绝，保 TLS 完整性旧口径。
- 重定向目标带 userinfo、或 scheme 非 http/https（如 ftp）：
  一律拒绝。
- ``same_origin_only=True``（OAuth token 交换/吊销、同步 HMAC
  证明等 body/证明不可外送的面）：跨源重定向一律拒绝。
- 拒绝以 ``HTTPError`` 抛出，保调用方既有状态码错误映射，
  不返回 None 让 opener 把 None 当响应。

子类可覆写 :meth:`validate_target` 做逐跳 SSRF 复检
（RSS/联网检索/证据深读既有守卫），判定仍只此一处。
"""

from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

import urllib.error
import urllib.request
from typing import Any, Callable, Optional
from urllib.parse import urljoin
from src.common.policy_value import MAGIC_LINK_PAIR

__all__ = [
    "CredentialSafeRedirectHandler",
    "check_redirect",
    "credential_safe_urlopen",
    "is_credential_header",
    "is_origin_bound_header",
]

#: 名字段命中即凭据类（按非字母数字切段、影子折叠后比对）。
_CREDENTIAL_SEGMENTS = frozenset({
    "authorization", "authorisation", "authentication", "auth",
    "token", "secret", "password", "passwd", "passphrase",
    "passcode", "passkey", "pwd", "credential", "signature",
    "session", "cookie", "apikey", "key", "bearer", "jwt", "otp",
    "totp", "hotp", "mfa", "2fa", "hmac", "pat", "mnemonic",
    "pin", "dsn", "csrf", "xsrf", "csrftoken", "xsrftoken",
    # redirect-check-d：pass/sig/cred/authenticate 同义词段。
    "pass", "sig", "cred", "authenticate",
    # guard-check-d: license/activation credential segments.
    "license", "activation",
    # 粘连拼写（无分隔符/camelCase 的整段形）。
    "authtoken", "accesstoken", "refreshtoken", "idtoken",
    "sessionid", "sessionkey", "secretkey", "privatekey",
    "clientsecret", "bearertoken", "apisecret", "appsecret",
    "signingkey", "encryptionkey", "masterkey", "recoverycode",
    "backupcode", "verificationcode", "onetimecode", "invitecode",
    "seedphrase", "sharedaccesssignature",
})
#: 相邻段组合命中（单段本身不算凭据，如 code/seed/phrase）。
_CREDENTIAL_PAIRS = frozenset({
    ("recovery", "code"), ("backup", "code"),
    ("verification", "code"), ("one", "time"), ("time", "code"),
    ("invite", "code"), ("seed", "phrase"),
    # guard-check-d: connection-string/database-url and
    # reset-code/magic-link credential pairs.
    ("connection", "string"), ("database", "url"),
    ("reset", "code"), MAGIC_LINK_PAIR,
})
#: 整名命中（段判定覆盖不到的）。
_CREDENTIAL_NAMES = frozenset({
    "authorization", "proxy-authorization", "cookie", "api-key",
    "x-api-key", "apikey",
})
#: 原源头：跨源必须剥（校验器是原源的；Referer 带原源
#: 路径/查询，跨源只许剥净，不照带）。
_ORIGIN_BOUND_NAMES = frozenset({
    "if-none-match", "if-modified-since", "if-match",
    "if-unmodified-since", "if-range", "referer", "referrer",
    # redirect-check-d：Origin/Host 是原源的，跨源照带使目标
    # 误认原源/虚拟主机混淆；Forwarded/X-Forwarded-*/X-Real-IP/
    # Via 是转发身份，跨源照带即冒充；逐跳头属原连接，跨源
    # 新连接照带可干扰目标代理判定。一律跨源剥。
    "origin", "host", "forwarded", "x-forwarded-host",
    "x-forwarded-for", "x-forwarded-proto", "x-forwarded-port",
    "x-real-ip", "via", "connection", "proxy-connection", "te",
    "trailer", "transfer-encoding", "upgrade", "keep-alive",
})


def is_credential_header(name) -> bool:
    """头名是否凭据类（跨源重定向必须剥）。

    段判定按 camelCase 与任意非字母数字分隔切段（authToken /
    X.Auth.Token），影子折叠委托 principal_names 权威（全角/
    同形/零宽拼写是同一头名，redirect-check-c 实证），复数与
    数字后缀归一（tokens/token2）；非字符串头名读 False，
    不 str() 化 repr 冒充。
    """
    segments = _header_segments(name)
    if not segments:
        return False
    if "-".join(segments) in _CREDENTIAL_NAMES:
        return True
    if any(s in _CREDENTIAL_SEGMENTS for s in segments):
        return True
    return any(pair in _CREDENTIAL_PAIRS
               for pair in zip(segments, segments[1:]))


def _header_segments(name) -> list:
    """头名判定段：camelCase 切分→影子折叠→非字母数字切段。

    每段剥数字后缀与复数 s（cookies→cookie）；判定专用，
    不改写实际发送的头名。
    """
    from src.common.guard_value import guard_header_name_or_empty
    from src.common.principal_names import shadow_fold_text

    name = guard_header_name_or_empty(name)
    if not name:
        return []
    import re

    # Guard-check-d: QP-encoded header names (X-Api=2DKey,
    # Refer=65r) evaded credential/origin-bound judgement;
    # decode =XX for classification only, never rewrite
    # the sent name.
    if "=" in name:
        name = re.sub(
            r"=([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), name)
    spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", "-", name)
    folded = shadow_fold_text(spaced)
    segments = []
    for seg in re.split(r"[^a-z0-9]+", folded):
        if not seg:
            continue
        seg = seg.rstrip("0123456789") or seg
        if seg.endswith("ies") and len(seg) > 3:
            # cookies→cookie、companies→company 两形都认。
            seg = seg[:-1] if seg[:-3] + "y" not in \
                _CREDENTIAL_SEGMENTS else seg[:-3] + "y"
            if seg == "cookie" or seg[:-1] + "y" in \
                    _CREDENTIAL_SEGMENTS:
                pass
            elif seg.endswith("ie"):
                seg = seg[:-2] + "y"
        elif seg.endswith("s") and not seg.endswith("ss") \
                and len(seg) > 1:
            seg = seg[:-1]
        segments.append(seg)
    return segments


def is_origin_bound_header(name) -> bool:
    """原源头（校验器/Referer 是原源的，跨源剥；影子拼写同判）。"""
    return "-".join(_header_segments(name)) in _ORIGIN_BOUND_NAMES


def check_redirect(old_url, new_url, *, has_credential=False,
                   has_body=False, same_origin_only=False,
                   refuse_downgrade=False):
    """重定向判定唯一权威（urllib/httpx 两面同判）。

    返回 ``(same_origin, refusal_reason)``：reason 非 None 即
    拒绝跟随。same_origin 含 http->https 同端口升级（归
    origin_value，跨端口升级是跨源）。降级 https->http 带
    凭据头或保留 body（307/308）一律拒绝，凭据/body 不得
    明文上网；userinfo/非 http(s) 目标一律拒绝。
    """
    from src.common.guard_value import guard_bool, guard_url_or_none

    has_credential = guard_bool(has_credential)
    has_body = guard_bool(has_body)
    same_origin_only = guard_bool(same_origin_only)
    refuse_downgrade = guard_bool(refuse_downgrade)
    old_url = guard_url_or_none(old_url)
    new_url = guard_url_or_none(new_url)
    old = _origin_of(old_url) if old_url is not None else None
    new = _origin_of(new_url) if new_url is not None else None
    if old is None or new is None:
        return False, "重定向目标不合法，已拒绝跟随"
    if new[3].has_userinfo:
        return False, "重定向目标不合法，已拒绝跟随"
    from src.common.origin_value import urls_same_origin

    same_origin = urls_same_origin(old_url, new_url, allow_upgrade=True)
    if same_origin_only and not same_origin:
        return same_origin, "重定向跨源，已拒绝跟随（凭据面只许同源）"
    downgrade = old[0] == "https" and new[0] == "http"
    if downgrade and (refuse_downgrade or has_credential or has_body):
        return same_origin, "重定向从 https 降级到 http，已拒绝跟随"
    return same_origin, None


def _origin_of(url: str) -> Optional[tuple]:
    """(scheme, host, effective_port) 或 None（不可解析/无 host）。"""
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(url, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        return None
    if not parsed.host_ascii:
        return None
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return (parsed.scheme, parsed.host_ascii.lower(), port, parsed)


class CredentialSafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """凭据安全重定向：跨源剥凭据头，降级/userinfo/非 http 拒绝。"""

    def __init__(self, *, same_origin_only: bool = False,
                 refuse_downgrade: bool = False,
                 refusal_error: Optional[Callable[[str], Exception]] = None,
                 ) -> None:
        if type(same_origin_only) is not bool \
                or type(refuse_downgrade) is not bool:
            raise TypeError("redirect flags must be bool")
        if refusal_error is not None and not callable(refusal_error):
            raise TypeError("refusal_error must be callable or None")
        super().__init__()
        self._same_origin_only = same_origin_only
        self._refuse_downgrade = refuse_downgrade
        # 领域面（RSS/证据）保既有错误类型；默认 HTTPError 保状态映射。
        self._refusal_error = refusal_error

    def _refuse(self, req, code, headers, fp, message):
        if self._refusal_error is not None:
            raise self._refusal_error(message)
        raise urllib.error.HTTPError(req.full_url, code, message, headers, fp)

    def validate_target(self, url: str) -> None:
        """逐跳复检钩子（SSRF 守卫子类覆写）；默认放行。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from src.common.guard_value import guard_url_or_none

        judged_newurl = guard_url_or_none(newurl)
        judged_full = guard_url_or_none(
            getattr(req, "full_url", None))
        if judged_newurl is None or judged_full is None:
            self._refuse(req, code, headers, fp,
                         "重定向目标不合法，已拒绝跟随")
        target = urljoin(judged_full, judged_newurl)
        if _origin_of(judged_full) is None or _origin_of(target) is None:
            self._refuse(req, code, headers, fp,
                         "重定向目标不合法，已拒绝跟随")
        # 逐跳复检先行：领域守卫的错误类型/文案优先于通用拒绝。
        self.validate_target(target)
        has_credential = any(
            is_credential_header(name) for name, _ in req.header_items())
        same_origin, refusal = check_redirect(
            judged_full, target, has_credential=has_credential,
            has_body=(code in (307, 308)
                      and getattr(req, "data", None) is not None),
            same_origin_only=self._same_origin_only,
            refuse_downgrade=self._refuse_downgrade)
        if refusal is not None:
            self._refuse(req, code, headers, fp, refusal)
        new_req = super().redirect_request(
            req, fp, code, msg, headers, target)
        if new_req is not None and not same_origin:
            for name in list(new_req.headers):
                if (is_credential_header(name)
                        or is_origin_bound_header(name)):
                    new_req.remove_header(name)
            for name in list(new_req.unredirected_hdrs):
                if (is_credential_header(name)
                        or is_origin_bound_header(name)):
                    del new_req.unredirected_hdrs[name]
        return new_req


def credential_safe_urlopen(request: Any, timeout: Optional[float] = None,
                            *, same_origin_only: bool = False,
                            refuse_downgrade: bool = False):
    """``urllib.request.urlopen`` 的凭据安全等价出口。

    调用形状与 urlopen 一致（Request 或 URL 字符串、timeout），
    响应/HTTPError/URLError 语义不变，只换重定向判定。
    """
    if timeout is not None and (
            type(timeout) not in (int, float)
            or timeout != timeout or timeout in (float("inf"),)
            or timeout < 0):
        raise ValueError("timeout must be a finite non-negative number")
    if type(request) is not str and not isinstance(
            request, urllib.request.Request):
        raise ValueError("request must be a URL string or Request")
    opener = urllib.request.build_opener(CredentialSafeRedirectHandler(
        same_origin_only=same_origin_only,
        refuse_downgrade=refuse_downgrade))
    return opener.open(request, timeout=timeout)
