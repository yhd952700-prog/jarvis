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

import urllib.error
import urllib.request
from typing import Any, Callable, Optional
from urllib.parse import urljoin

__all__ = [
    "CredentialSafeRedirectHandler",
    "credential_safe_urlopen",
    "is_credential_header",
]

#: 名字段命中即凭据类（按 -/_ 切段小写比对）。
_CREDENTIAL_SEGMENTS = frozenset({
    "authorization", "auth", "token", "secret", "password", "passwd",
    "credential", "credentials", "signature", "session", "cookie",
    "apikey",
})
#: 整名命中（段判定覆盖不到的）。
_CREDENTIAL_NAMES = frozenset({
    "authorization", "proxy-authorization", "cookie", "api-key",
    "x-api-key", "apikey",
})
#: 原源校验器：跨源必须剥（ETag/Last-Modified 是原源的）。
_ORIGIN_BOUND_NAMES = frozenset({"if-none-match", "if-modified-since"})


def is_credential_header(name: str) -> bool:
    """头名是否凭据类（跨源重定向必须剥）。"""
    lowered = str(name or "").strip().lower()
    if lowered in _CREDENTIAL_NAMES:
        return True
    segments = [s for s in lowered.replace("_", "-").split("-") if s]
    if any(s in _CREDENTIAL_SEGMENTS for s in segments):
        return True
    # *-key（X-Api-Key / Idempotency-Key 等）跨源一律剥，宁严勿漏。
    return bool(segments) and segments[-1] == "key"


def _origin_of(url: str) -> Optional[tuple]:
    """(scheme, host, effective_port) 或 None（不可解析/无 host）。"""
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(url, allowed_schemes=("http", "https"))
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
        target = urljoin(req.full_url, newurl)
        old = _origin_of(req.full_url)
        new = _origin_of(target)
        if old is None or new is None:
            self._refuse(req, code, headers, fp,
                         "重定向目标不合法，已拒绝跟随")
        # 逐跳复检先行：领域守卫的错误类型/文案优先于通用拒绝。
        self.validate_target(target)
        if new[3].has_userinfo:
            self._refuse(req, code, headers, fp,
                         "重定向目标不合法，已拒绝跟随")
        # 同源判定归 origin_value：http→https 升级须同端口
        # （默认端口对或同端口），跨端口升级是跨源、凭据
        # 不保留（此前只比主机，8080→8443 照带凭据）。
        from src.common.origin_value import urls_same_origin

        same_origin = urls_same_origin(
            req.full_url, target, allow_upgrade=True)
        if self._same_origin_only and not same_origin:
            self._refuse(req, code, headers, fp,
                         "重定向跨源，已拒绝跟随（凭据面只许同源）")
        downgrade = old[0] == "https" and new[0] == "http"
        has_credential = any(
            is_credential_header(name) for name, _ in req.header_items())
        if downgrade and (self._refuse_downgrade or has_credential):
            self._refuse(req, code, headers, fp,
                         "重定向从 https 降级到 http，已拒绝跟随")
        new_req = super().redirect_request(
            req, fp, code, msg, headers, target)
        if new_req is not None and not same_origin:
            for name in list(new_req.headers):
                if (is_credential_header(name)
                        or name.lower() in _ORIGIN_BOUND_NAMES):
                    new_req.remove_header(name)
            for name in list(new_req.unredirected_hdrs):
                if (is_credential_header(name)
                        or name.lower() in _ORIGIN_BOUND_NAMES):
                    del new_req.unredirected_hdrs[name]
        return new_req


def credential_safe_urlopen(request: Any, timeout: Optional[float] = None,
                            *, same_origin_only: bool = False,
                            refuse_downgrade: bool = False):
    """``urllib.request.urlopen`` 的凭据安全等价出口。

    调用形状与 urlopen 一致（Request 或 URL 字符串、timeout），
    响应/HTTPError/URLError 语义不变，只换重定向判定。
    """
    opener = urllib.request.build_opener(CredentialSafeRedirectHandler(
        same_origin_only=same_origin_only,
        refuse_downgrade=refuse_downgrade))
    return opener.open(request, timeout=timeout)
