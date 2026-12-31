"""httpx 同步客户端唯一出口（backend-five14 分片 C 建，global28 B16 扩面）。

此前 google_drive / google_workspace 各写一份逐字相同的
``_client(transport)``（timeout=20.0，transport 供测试注入假
上游）。本模块是唯一实现，两模块以 ``_client = httpx_client``
别名保留历史名。

global28 B16 把 pipelines APISource/APISink、observability
WebhookSink、distribution etcd 适配器四处 ``requests`` 生产调用
收敛到这里：一次性请求走 :func:`http_request`，长连接池
（etcd）走 :func:`httpx_client`。等价口径：旧 ``requests``
默认跟随重定向，httpx 默认不跟——迁移面显式
``follow_redirects=True``；``httpx_client`` 本身默认仍为
``False``，google 两模块行为不变。httpx 延迟导入，冷导入不付费。

global29 B16 收剩余四簇（ai/providers 含流式、ai/model_discovery、
voice/providers、tasks/webpush）：单出口扩 ``follow_redirects`` /
``trust_env`` / ``data`` / ``files`` / ``content`` 与流式
:func:`http_stream`，不造第二出口。旧面等价口径：
``allow_redirects=False`` → ``follow_redirects=False``（SSRF 门不变）；
``proxies={"http": None, "https": None}`` 直连 → ``trust_env=False``；
未显式禁代理面保持读环境代理（``trust_env=True`` 默认）。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES

logger = logging.getLogger(__name__)

__all__ = ["httpx_client", "http_request", "http_stream"]


def _credential_safe_client_class():
    """httpx.Client 子类：跨源重定向剥全部凭据类头。

    httpx 本身只剥 Authorization/Cookie，X-Api-Key 等自定义凭据头
    跨源照带（0.28.1 实测）；判定归 redirect_guard 唯一权威。
    https→http 降级同剥（httpx 对 Authorization 已剥，自定义头
    在此补齐）。同源/http→https 同主机升级保留。
    """
    import httpx

    from src.common.redirect_guard import (
        check_redirect,
        is_credential_header,
        is_origin_bound_header,
    )

    class _CredentialSafeClient(httpx.Client):
        def _build_redirect_request(self, request, response):
            new_request = super()._build_redirect_request(request, response)
            # 判定归 redirect_guard 唯一权威，与 urllib 面同判：
            # 此前自写同源判定，http->https 跨端口升级照带
            # X-Api-Key、降级/userinfo/ftp 目标照跟、原源校验器
            # 跨源不剥（redirect-check-b 实证）。
            has_body = (
                response.status_code in (307, 308)
                and (request.headers.get("transfer-encoding") is not None
                     or request.headers.get("content-length")
                     not in (None, "0")))
            same_origin, refusal = check_redirect(
                str(request.url), str(new_request.url),
                has_credential=any(
                    is_credential_header(name) for name in request.headers),
                has_body=has_body)
            if refusal is not None:
                raise httpx.HTTPError(refusal, request=request)
            if not same_origin:
                for name in list(new_request.headers):
                    if (is_credential_header(name)
                            or is_origin_bound_header(name)):
                        del new_request.headers[name]
            return new_request

    return _CredentialSafeClient


def httpx_client(
    transport: Any = None,
    *,
    timeout: float = 20.0,
    follow_redirects: bool = False,
    trust_env: bool = True,
    base_url: Any = None,
    headers: Any = None,
    auth: Any = None,
    proxy: Any = None,
):
    import httpx

    from src.common.http_value import (
        http_auth_or_raise,
        http_headers_or_raise,
        http_timeout_or_raise,
        http_transport_or_raise,
        http_url_or_raise,
    )

    kwargs: Dict[str, Any] = {
        # 超时形状判定归 http_value：None 无限挂、NaN/负数/bool
        # 此前照收（httpx-check 实证）。
        "timeout": http_timeout_or_raise(timeout),
        # 旗标只认真 True：「false」真值此前照样跟随重定向/读
        # 环境代理（redirect-check-b 实证）。
        "follow_redirects": follow_redirects is True,
        "trust_env": trust_env is True,
    }
    if transport is not None:
        kwargs["transport"] = http_transport_or_raise(transport)
    if base_url is not None:
        kwargs["base_url"] = http_url_or_raise(base_url)
    if headers is not None:
        kwargs["headers"] = http_headers_or_raise(headers)
    if auth is not None:
        kwargs["auth"] = http_auth_or_raise(auth)
    if proxy is not None:
        # proxy-check: explicit proxy surface judged via proxy_value;
        # garbage raises instead of silently direct-connecting, and
        # transport+proxy raises instead of silently ignoring proxy.
        from src.common.proxy_value import proxy_url_or_none

        judged = proxy_url_or_none(proxy)
        if judged is None:
            raise ValueError("invalid proxy URL")
        if transport is not None:
            raise ValueError("proxy and transport are mutually exclusive")
        kwargs["proxy"] = judged
    try:
        return _credential_safe_client_class()(**kwargs)
    except httpx.InvalidURL:
        # 环境代理变量畸形（如 NO_PROXY 含 [::1]，requests/urllib 可容忍、
        # httpx 建代理挂载即抛 InvalidURL）与目标服务无关；按
        # mcp_adapter 先例改直连再试，调用方仍按原口径 fail-closed。
        # 不记录环境变量值（可能含代理凭据）。
        logger.warning(
            "httpx env proxy config unparsable; falling back to direct client"
        )
        return _credential_safe_client_class()(**{**kwargs, "trust_env": False})


def _judged_json(value, _depth=0, _budget=None):
    """json 载荷 exact/有界判定并回清洗副本（原输入不二次读）。

    evil dict items()/子类、巨 int、surrogate/bidi、NaN/inf、
    无界节点此前照交 httpx 序列化（巨 int 崩、evil 造载荷）。
    合法密钥字段为调用方意图，不在此拒。
    """
    import math
    import unicodedata

    if _budget is None:
        _budget = [100000]
    _budget[0] -= 1
    if _budget[0] < 0 or _depth > 100:
        raise ValueError("http json payload too large")
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        if value.bit_length() > 256:
            raise ValueError("http json payload integer too large")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("http json payload must be finite")
        return value
    if type(value) is str:
        if len(value) > 1048576 or any(
                unicodedata.category(ch) in FORMAT_SURROGATE_CATEGORIES
                for ch in value):
            raise ValueError("invalid http json text")
        return value
    if type(value) is dict:
        out = {}
        for key, item in value.items():
            if type(key) is not str or len(key) > 8192 or any(
                    unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
                    for ch in key):
                raise ValueError("invalid http json key")
            out[key] = _judged_json(item, _depth + 1, _budget)
        return out
    if type(value) in (list, tuple):
        return [_judged_json(v, _depth + 1, _budget) for v in value]
    raise TypeError("invalid http json payload")


def _request_kwargs(headers, params, json, data, files, content):
    from src.common.http_value import (
        http_headers_or_raise,
        http_params_or_raise,
    )

    kwargs: Dict[str, Any] = {}
    if headers:
        kwargs["headers"] = http_headers_or_raise(headers)
    if params is not None:
        kwargs["params"] = http_params_or_raise(params)
    if json is not None:
        kwargs["json"] = _judged_json(json)
    if data is not None:
        if type(data) is dict or type(data) in (list, tuple):
            form: Dict[str, Any] = {}
            for key, value in http_params_or_raise(data):
                form.setdefault(key, []).append(value)
            kwargs["data"] = {k: v[0] if len(v) == 1 else v
                              for k, v in form.items()}
        elif type(data) in (str, bytes, bytearray):
            if len(data) > 268435456:
                raise ValueError("http data too large")
            kwargs["data"] = bytes(data) if type(data) is bytearray else data
        else:
            raise TypeError("invalid http data")
    if files is not None:
        if type(files) is dict:
            items = list(files.items())
        elif type(files) in (list, tuple):
            items = list(files)
        else:
            raise TypeError("invalid http files")
        if len(items) > 1000:
            raise ValueError("too many http files")
        judged_files = []
        for item in items:
            if type(item) not in (list, tuple) or len(item) != 2 \
                    or type(item[0]) is not str or not item[0]:
                raise TypeError("invalid http files")
            judged_files.append((item[0], item[1]))
        kwargs["files"] = judged_files
    if content is not None:
        if type(content) not in (bytes, bytearray, str):
            raise TypeError("invalid http content")
        if len(content) > 268435456:
            raise ValueError("http content too large")
        kwargs["content"] = (
            bytes(content)
            if type(content) is bytearray else content)
    return kwargs


def http_request(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, Any]] = None,
    json: Any = None,
    data: Any = None,
    files: Any = None,
    content: Any = None,
    timeout: float = 20.0,
    transport: Any = None,
    follow_redirects: bool = True,
    trust_env: bool = True,
    proxy: Any = None,
):
    """一次性同步 HTTP 请求（旧 ``requests.request`` 的等价单出口）。

    默认跟随重定向（requests 默认）；SSRF 门面显式
    ``follow_redirects=False``。``params``/``json``/``data``/
    ``files``/``content`` 为 ``None`` 时不发送对应部分，与
    requests 一致。状态码不自动抛错，调用方按原口径
    ``raise_for_status()`` 或查 ``status_code``；传输失败原样
    抛出，由调用方 fail-closed 翻译。
    """
    from src.common.http_value import (
        http_method_or_raise,
        http_url_or_raise,
    )

    method = http_method_or_raise(method)
    url = http_url_or_raise(url)
    kwargs = _request_kwargs(headers, params, json, data, files, content)
    with httpx_client(
        transport,
        timeout=timeout,
        follow_redirects=follow_redirects,
        trust_env=trust_env,
        proxy=proxy,
    ) as client:
        return client.request(method, url, **kwargs)


class _HttpStreamResponse:
    """流式响应包装：``close()`` 同时关响应与客户端。

    旧 ``requests`` 流式面靠 ``response.close()`` 归还连接、取消
    令牌绑定同一回调；httpx 需 client 与 response 同关。此包装
    保调用形状：``status_code``/``headers`` 直读，``text``/
    ``content``/``json()`` 先 ``read()``（httpx 未读抛
    ResponseNotRead，requests 无此态），``iter_lines()`` 逐行。
    也可作上下文管理器用。
    """

    def __init__(self, client, stream_cm, response):
        self._client = client
        self._stream_cm = stream_cm
        self._response = response
        self._closed = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def close(self):
        # close-check: _closed="false" faked closed; garbage
        # client/stream crashed close. Only real True is closed.
        from src.common.close_value import close_quietly, closed_flag
        if closed_flag(getattr(self, "_closed", False)):
            return
        self._closed = True
        cm = getattr(self, "_stream_cm", None)
        exit_cm = getattr(cm, "__exit__", None)
        if callable(exit_cm):
            try:
                exit_cm(None, None, None)
            except Exception:  # noqa: BLE001 - close never echoes
                pass
        close_quietly(getattr(self, "_client", None))

    @property
    def status_code(self):
        return self._response.status_code

    @property
    def headers(self):
        return self._response.headers

    @property
    def text(self):
        self._response.read()
        return self._response.text

    @property
    def content(self):
        self._response.read()
        return self._response.content

    def read(self):
        return self._response.read()

    def json(self):
        self._response.read()
        return self._response.json()

    def iter_lines(self):
        return self._response.iter_lines()

    def raise_for_status(self):
        self._response.read()
        return self._response.raise_for_status()


def http_stream(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, Any]] = None,
    json: Any = None,
    data: Any = None,
    files: Any = None,
    content: Any = None,
    timeout: float = 20.0,
    transport: Any = None,
    follow_redirects: bool = True,
    trust_env: bool = True,
    proxy: Any = None,
) -> _HttpStreamResponse:
    """流式同步 HTTP 请求（旧 ``requests.post(stream=True)`` 等价单出口）。

    响应体不预读：``status_code`` 先可见，``iter_lines()`` 逐行
    产出；调用方必须 ``close()``（或用上下文管理器），连接确定性
    归还。传输失败在打开时原样抛出，由调用方 fail-closed 翻译。
    """
    from src.common.http_value import (
        http_method_or_raise,
        http_url_or_raise,
    )

    method = http_method_or_raise(method)
    url = http_url_or_raise(url)
    kwargs = _request_kwargs(headers, params, json, data, files, content)
    client = httpx_client(
        transport,
        timeout=timeout,
        follow_redirects=follow_redirects,
        trust_env=trust_env,
        proxy=proxy,
    )
    stream_cm = client.stream(method, url, **kwargs)
    try:
        response = stream_cm.__enter__()
    except BaseException:
        client.close()
        raise
    return _HttpStreamResponse(client, stream_cm, response)
