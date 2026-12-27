"""
Base Integration Adapter for Jarvis AI OS.

Provides the abstract base class that all integration adapters must extend,
along with common utilities for authentication, rate limiting, error handling,
and request/response logging.
"""

from __future__ import annotations

import functools
import hashlib
import hmac
import inspect
import logging
import math
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, ClassVar, Dict, Optional, Tuple
from urllib.parse import urljoin

from src.common.integration_value import (
    adapter_name,
    adapter_name_or_none,
    config_int_or_default,
    config_text,
    detail_text,
    metadata_copy,
    probe_value_ok,
    status_count,
    status_moment_or_none,
    status_seconds,
    true_flag,
)
from src.common.rate_value import rate_or_default
from src.common.redaction import redact_log_text
from src.common.redirect_guard import credential_safe_urlopen  # noqa: F401  (适配器重定向凭据唯一权威，redirect-sweep)
from src.common.ttl_cache import BoundedTtlDict  # noqa: F401  (适配器 _cached_* 唯一缓存权威，cache-sweep2)


class AuthType(str, Enum):
    """Supported authentication types."""
    API_KEY = "api_key"
    OAUTH = "oauth"
    BEARER_TOKEN = "bearer_token"
    BASIC_AUTH = "basic_auth"
    WEBHOOK_SECRET = "webhook_secret"
    NONE = "none"


class ConnectionStatus(str, Enum):
    """Connection status enumeration."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


@dataclass
class IntegrationConfig:
    """Configuration for an integration adapter."""
    name: str
    base_url: str
    # 默认 NONE = 未指定：各适配器 __init__ 据此填自声明 auth。
    # 旧默认 API_KEY 使 27 个适配器的默认赋值全成死代码（B28 核销）。
    auth_type: AuthType = AuthType.NONE
    api_key: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    webhook_secret: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    rate_limit_per_minute: int = 60
    rate_limit_per_hour: int = 1000
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # integration-check：名字/地址/凭据容器形状此前照收，
        # list name 进注册表 unhashable 崩、list api_key 进请求头
        # repr 骑行、timeout 字符串迟崩。构造即判定（判定归
        # integration_value 唯一权威）；base_url 空串保留
        # （meta_social 等自声明默认地址）。
        self.name = adapter_name(self.name)
        self.base_url = config_text(
            self.base_url, "base_url") or ""
        if isinstance(self.auth_type, str) and not isinstance(
                self.auth_type, AuthType):
            try:
                self.auth_type = AuthType(self.auth_type.strip())
            except ValueError:
                raise ValueError(
                    "invalid integration config auth_type") from None
        elif not isinstance(self.auth_type, AuthType):
            raise ValueError("invalid integration config auth_type")
        for _field in ("api_key", "client_id", "client_secret",
                       "access_token", "refresh_token", "username",
                       "password", "webhook_secret"):
            setattr(self, _field, config_text(
                getattr(self, _field), _field, limit=8192))
        self.timeout = config_int_or_default(
            self.timeout, 30, 1, 3600)
        self.max_retries = config_int_or_default(
            self.max_retries, 3, 0, 10)
        # extra 可带 transport/checker 注入对象，只浅拷贝防别名；
        # 非 dict 读空（此前 .get 崩适配器构造）。
        self.extra = dict(self.extra) if isinstance(
            self.extra, dict) else {}
        self.normalize_rate_limits()

    def normalize_rate_limits(self) -> None:
        # A NaN limit fails the ``> 0`` gate and silently disables
        # throttling; Inf is never reached; a string crashes the
        # comparison. Invalid lands on the shipped defaults, while
        # explicit 0 stays the documented opt-out (github adapter
        # uses per-hour only). Re-run at check time so mutated
        # config cannot reopen the rate (rate-sweep 2026-12-26).
        self.rate_limit_per_minute = rate_or_default(
            self.rate_limit_per_minute, 60, low=0, high=1000000)
        self.rate_limit_per_hour = rate_or_default(
            self.rate_limit_per_hour, 1000, low=0, high=10000000)


@dataclass
class RateLimitState:
    """Tracks rate limiting state for an adapter."""
    requests_this_minute: int = 0
    requests_this_hour: int = 0
    minute_window_start: float = 0.0
    hour_window_start: float = 0.0
    retry_after: float = 0.0
    last_request_time: float = 0.0


@dataclass
class IntegrationStatus:
    """Status report for an integration adapter."""
    name: str
    status: ConnectionStatus
    is_connected: bool
    uptime_seconds: float
    requests_sent: int
    errors_count: int
    rate_limit_hit_count: int
    last_error: Optional[str] = None
    last_request_at: Optional[float] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # integration-check：status 字符串 "connected" 因 str
        # Enum 相等被计已连接、is_connected="false" 真值、负数/
        # 字符串计数与秘密 last_error 全骑行。构造即清洗：
        # 状态只认枚举/精确值，connected 与 is_connected 不一致
        # 读 ERROR，计数/时刻有界，extra 凭据掩码拷贝。
        self.name = adapter_name_or_none(self.name) or "unknown"
        if isinstance(self.status, str) and not isinstance(
                self.status, ConnectionStatus):
            try:
                self.status = ConnectionStatus(self.status.strip())
            except ValueError:
                self.status = ConnectionStatus.ERROR
        elif not isinstance(self.status, ConnectionStatus):
            self.status = ConnectionStatus.ERROR
        self.is_connected = true_flag(self.is_connected)
        if self.status is ConnectionStatus.CONNECTED \
                and not self.is_connected:
            self.status = ConnectionStatus.ERROR
        if self.status is not ConnectionStatus.CONNECTED:
            self.is_connected = False
        self.uptime_seconds = status_seconds(self.uptime_seconds)
        self.requests_sent = status_count(self.requests_sent)
        self.errors_count = status_count(self.errors_count)
        self.rate_limit_hit_count = status_count(
            self.rate_limit_hit_count)
        self.last_error = detail_text(self.last_error) or None
        self.last_request_at = status_moment_or_none(
            self.last_request_at)
        self.extra = metadata_copy(self.extra)


class IntegrationError(Exception):
    """Base exception for integration errors."""

    def __init__(self, message: str, status_code: Optional[int] = None,
                 response_body: Optional[str] = None,
                 adapter_name: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body
        self.adapter_name = adapter_name


class RateLimitError(IntegrationError):
    """Raised when rate limit is exceeded."""

    def __init__(self, message: str, retry_after: float = 0.0,
                 adapter_name: Optional[str] = None):
        super().__init__(message, status_code=429, adapter_name=adapter_name)
        # Upstream Retry-After is untrusted: NaN reached time.sleep
        # and masked the 429; inf/negative/huge values poisoned the
        # cooldown state. Sanitize at this sole constructor.
        try:
            wait = float(retry_after)
        except (TypeError, ValueError):
            wait = 0.0
        self.retry_after = (
            min(max(wait, 0.0), 3600.0) if math.isfinite(wait) else 0.0)


class AuthenticationError(IntegrationError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed",
                 status_code: Optional[int] = 401,
                 adapter_name: Optional[str] = None):
        super().__init__(message, status_code=status_code, adapter_name=adapter_name)


def _wrap_write_method(method_name: str, fn: Any) -> Any:
    """把一个写方法包上中央审批守卫（S3-4 GATE · D2）。

    守卫口径 fail-closed：执行方法体之前必须经 ``WriteApprovalGate``
    核验一张已批准的审批单（凭单来源见 ``approval_gate`` 的中央强制
    一节）；适配器自带 ``_approval_gate`` 的（Sheets/Meta）让行给其
    方法体内的自有门，不重复判定。被包函数带 ``_approval_gated``
    标记，供 ``write_registry.coverage_report`` 核验绕过数。
    """
    try:
        params = inspect.signature(fn).parameters
        accepts_approval_id = "approval_id" in params or any(
            p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values()
        )
    except (TypeError, ValueError):
        accepts_approval_id = False

    def _check(self: Any, kwargs: Dict[str, Any]) -> None:
        if self.__dict__.get("_approval_gate") is not None:
            return  # 自有门在方法体内 require()，中央守卫让行
        approval_id = kwargs.get("approval_id")
        if approval_id is None:
            from .approval_gate import current_approval_id

            approval_id = current_approval_id()
        gate = self.__dict__.get("_central_approval_gate")
        if gate is None:
            from .approval_gate import default_gate

            gate = default_gate()
            self.__dict__["_central_approval_gate"] = gate
        adapter_name = getattr(getattr(self, "config", None), "name", None)
        gate.require(
            f"{adapter_name}.{method_name}", approval_id, adapter_name=adapter_name
        )

    if inspect.iscoroutinefunction(fn):

        @functools.wraps(fn)
        async def async_wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            _check(self, kwargs)
            if not accepts_approval_id:
                kwargs.pop("approval_id", None)
            return await fn(self, *args, **kwargs)

        async_wrapper._approval_gated = True  # type: ignore[attr-defined]
        return async_wrapper

    @functools.wraps(fn)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        _check(self, kwargs)
        if not accepts_approval_id:
            kwargs.pop("approval_id", None)
        return fn(self, *args, **kwargs)

    wrapper._approval_gated = True  # type: ignore[attr-defined]
    return wrapper


class BaseIntegrationAdapter(ABC):
    """
    Abstract base class for all integration adapters in Jarvis AI OS.

    Provides common interface methods, authentication handling,
    rate limiting, error handling, and request/response logging.

    All concrete integration adapters must extend this class and implement
    the abstract methods.
    """

    #: 本类方法中形似写动词但实为本地配置/查询的豁免名单（登记表口径）。
    READ_OPERATIONS = frozenset({"set_central_approval_gate"})

    def __init__(self, config: IntegrationConfig):
        """
        Initialize the base integration adapter.

        Args:
            config: Integration configuration containing credentials,
                    base URL, rate limits, etc.
        """
        self.config = config
        self._status = ConnectionStatus.DISCONNECTED
        self._connected_at: Optional[float] = None
        self._rate_limit = RateLimitState()
        # check/mark 原子化（ratelimit-sweep 2026-12-26）：39 处
        # 调用点都是 _check_rate_limit() 紧跟 _mark_request()，
        # 无锁时并发线程全部过 check 后才逐个 mark，每分钟上限
        # 在并发下失效。_check 持锁（RLock，含节流 sleep——等待
        # 本就是串行化语义），_mark 计数后释放；check 抛错自释放。
        self._rate_lock = threading.RLock()
        self._rate_reserved = threading.local()
        self._requests_sent: int = 0
        self._errors_count: int = 0
        self._rate_limit_hits: int = 0
        self._last_error: Optional[str] = None
        self._logger = logging.getLogger(
            f"jarvis.integrations.{config.name}"
        )
        self._session: Optional[Any] = None

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """子类定义时按写方法登记表统一包上中央审批守卫（D2 收口）。

        只包本类直接定义、尚未被包过的写方法；继承来的写方法已在
        父类定义时包好。登记/分类口径在 ``write_registry``，不在此
        逐个打补丁。包失败（如登记表不可用）不许静默放行——异常向
        上抛，让问题在导入期暴露，而不是运行时绕过网关。
        """
        super().__init_subclass__(**kwargs)
        from .write_registry import write_methods_of

        for name in write_methods_of(cls):
            fn = cls.__dict__.get(name)
            if not inspect.isfunction(fn):
                continue
            if getattr(fn, "_approval_gated", False):
                continue
            setattr(cls, name, _wrap_write_method(name, fn))

    def set_central_approval_gate(self, gate: Any) -> None:
        """注入中央审批门（测试/受控调用方用）；默认门走审批中心通道。"""
        self.__dict__["_central_approval_gate"] = gate

    # ------------------------------------------------------------------
    # Abstract methods - must be implemented by subclasses
    # ------------------------------------------------------------------

    @abstractmethod
    def connect(self) -> bool:
        """
        Establish connection to the integration service.

        Returns:
            True if connection was successful, False otherwise.

        Raises:
            AuthenticationError: If authentication credentials are invalid.
            IntegrationError: If connection fails for other reasons.
        """
        ...

    # disconnect 声明面（backend-five20 分片 B）：27 个适配器此前
    # 各写一份相同的断开判定（状态置 DISCONNECTED、逐字段重置
    # 身份/缓存/session、打日志、回 True），只差字段清单与日志名。
    # 判定收基类唯一权威，适配器只声明数据：_disconnect_resets
    # 值可为字面量或 dict/list 工厂（每次断开新建容器，不共享）。
    _disconnect_label: ClassVar[Optional[str]] = None
    _disconnect_resets: ClassVar[Dict[str, Any]] = {}

    def disconnect(self) -> bool:
        """Close connection: reset declared session state, return True."""
        self._status = ConnectionStatus.DISCONNECTED
        for field_name, reset in self._disconnect_resets.items():
            setattr(self, field_name, reset() if callable(reset) else reset)
        if self._disconnect_label:
            self._logger.info(
                f"Disconnected from {self._disconnect_label}")
        return True

    def is_connected(self) -> bool:
        """Check whether the adapter is currently connected.

        唯一权威：27 个适配器此前逐字复制
        ``return self._status == ConnectionStatus.CONNECTED``。
        """
        return self._status == ConnectionStatus.CONNECTED

    @abstractmethod
    def get_status(self) -> IntegrationStatus:
        """
        Get the current status of the integration adapter.

        Returns:
            IntegrationStatus with current metrics and state.
        """
        ...

    def _connect_via_token(self) -> bool:
        """Token-only connect 唯一权威（backend-five14）。

        google_sheets / meta_social 此前各写一份逐字相同的
        connect（只验 token 可取，不联网探活）；其余适配器 connect
        带真实探活与身份回填，语义不同，保留各自实现。
        """
        self._status = ConnectionStatus.CONNECTING
        try:
            self._token()
        except IntegrationError:
            self._status = ConnectionStatus.ERROR
            raise
        self._status = ConnectionStatus.CONNECTED
        self._connected_at = time.time()
        return True

    def _test_connection_via_token(self) -> bool:
        """Token-only test_connection 唯一权威（同上）。"""
        try:
            self._token()
            return True
        except Exception:
            return False

    def _probe_connection(self, probe: Callable[[], Any]) -> bool:
        """探活型 test_connection 唯一权威（backend-five15）。

        25 个适配器此前逐字复制同一判定：未连接不探活、探活抛任何
        异常回 False、探活结果真值即结论。各适配器只保留自己的
        探活端点与成功键（lambda 内，连接门通过后才求值）。
        """
        try:
            if not self.is_connected():
                return False
            return probe_value_ok(probe())
        except Exception:
            return False

    @staticmethod
    def _verify_hmac_hex(body: Any, signature: Any, secret: Any) -> bool:
        """HMAC-SHA256 hex 签名校验唯一权威（backend-five15）。

        airtable/asana/brevo/dropbox/linear 此前逐字复制同一判定
        （Slack 硬化口径：畸形签名/空密钥返回 False 不抛异常，常量
        时间比较）。figma/pagerduty/shopify/stripe 签名形态不同
        （时间戳/版本前缀/base64），刻意分离保留各自实现。
        """
        if (
            not isinstance(body, str)
            or not isinstance(signature, str)
            or not signature
            or not isinstance(secret, str)
            or not secret
        ):
            return False
        expected = hmac.new(
            secret.encode("utf-8"),
            body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(
            signature.encode("utf-8"), expected.encode("utf-8"))

    # test_connection 声明面（backend-five20 分片 B）：27 个适配器
    # 此前各写一份薄包装，只差探活端点/成功键。探活判定已在
    # _probe_connection / _test_connection_via_token 单权威，本处
    # 再收声明：适配器只声明数据，基类组装探活。未声明探活面
    # 的子类调用即 NotImplementedError（不假成功）。
    _probe_via_token: ClassVar[bool] = False
    _probe_method: ClassVar[str] = "_api_call"
    _probe_args: ClassVar[Optional[Tuple[Any, ...]]] = None
    _probe_kwargs: ClassVar[Optional[Dict[str, Any]]] = None
    _probe_path: ClassVar[Tuple[str, ...]] = ()
    _probe_key: ClassVar[Optional[str]] = None
    _probe_truthy_key: ClassVar[Optional[str]] = None

    def test_connection(self) -> bool:
        """Test the connection via the declared probe spec."""
        if self._probe_via_token:
            return self._test_connection_via_token()
        if self._probe_args is None:
            raise NotImplementedError(
                f"{type(self).__name__} does not declare a connection probe")

        def probe() -> Any:
            result = getattr(self, self._probe_method)(
                *self._probe_args, **(self._probe_kwargs or {}))
            for key in self._probe_path:
                if not isinstance(result, dict):
                    return False
                result = result.get(key, {})
            if not isinstance(result, dict):
                return False
            if self._probe_truthy_key is not None:
                # Slack ok="false" 此前真值读健康。
                return result.get(self._probe_truthy_key) is True
            # {"id": None} 此前键在即健康。
            return probe_value_ok(result.get(self._probe_key))

        return self._probe_connection(probe)

    # ------------------------------------------------------------------
    # Common utility methods
    # ------------------------------------------------------------------

    def _validate_credentials(self) -> None:
        """
        Pre-flight credential check shared by every adapter.

        S3-3 SHELF verification finding: none of the 27 adapters checked
        for missing credentials locally; a fully empty config was sent to
        the vendor with an empty token and only failed via the server's
        401 mapping.  Every adapter's ``_api_call`` passes through
        ``_check_rate_limit`` before any network I/O, so validating here
        gives all adapters one local, human-readable failure that names
        what is missing, without touching each adapter's transport code.

        The check is deliberately lenient about *which* credential form
        is used (vendors differ): any one of api_key / access_token,
        username+password (or username+api_key, e.g. Zendesk/Confluence
        token-as-password), or an OAuth client_id+client_secret pair
        counts as configured.  Partial configurations (e.g. a Trello key
        without its token) are still left to the vendor's 401 mapping.

        Raises:
            AuthenticationError: If no usable credential is configured
                (and the auth type is not NONE / WEBHOOK_SECRET).
        """
        cfg = self.config
        if cfg.auth_type in (AuthType.NONE, AuthType.WEBHOOK_SECRET):
            return
        if cfg.api_key or cfg.access_token:
            return
        if cfg.username and (cfg.password or cfg.api_key):
            return
        if cfg.client_id and cfg.client_secret:
            return
        if self._external_credentials_present():
            return
        raise AuthenticationError(
            f"{cfg.name}: 没有配置任何凭据，无法调用外部 API。"
            "请先配置 api_key / access_token、username+password，"
            "或 OAuth 的 client_id+client_secret，再重试"
            "（缺凭据时不再把空令牌发给厂商等 401）。",
            adapter_name=cfg.name,
        )

    def _external_credentials_present(self) -> bool:
        """
        Whether credentials are available from a source outside ``config``.

        Adapters that resolve credentials externally (e.g. Meta's vault
        resolver) override this; the shared pre-flight consults it before
        declaring an adapter unconfigured.  Default ``False``: the config
        fields checked in :meth:`_validate_credentials` are the only
        credential source.
        """
        return False

    def _api_call(self, method: str, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  json_body: Optional[Dict[str, Any]] = None,
                  _retry_count: int = 0) -> Any:
        """API call with automatic retry on rate limits（唯一权威）。

        github/gitlab/hubspot/jira/notion/shopify/trello/zendesk 八个
        适配器此前逐字复制此委托；各自只保留 ``_make_request`` 传输面。
        签名/目标不同的 salesforce/discord/slack/wordpress 与 path 式
        适配器刻意分离，保留各自 ``_api_call``。
        """
        return self._call_with_rate_limit_retry(
            lambda: self._make_request(method, path, params, json_body),
            _retry_count,
        )

    def _call_bool(self, method: str, path: str, **kwargs: Any) -> bool:
        """单次 _api_call 成功 True / 任何异常 False 唯一判定。

        backend-five21 收 delete_* 29 处；five22 泛化收其余纯单调用
        面 22 处（remove_*/assign_*/update_*/trigger_*/带 params 的
        wordpress delete_* 等此前漏网逐字复制）。带日志的变体
        （jira delete_attachment）刻意分离，不走本权威。
        """
        try:
            self._api_call(method, path, **kwargs)
            return True
        except Exception:
            return False

    def _delete_bool(self, path: str) -> bool:
        """DELETE 版 _call_bool（backend-five21 公开面保留）。"""
        return self._call_bool("DELETE", path)

    def _path_json_api_call(self, path: str,
                            params: Optional[Dict[str, Any]] = None,
                            data: Optional[Dict[str, Any]] = None,
                            http_method: str = "GET", *,
                            label: str,
                            rate_limit_retry_after: int) -> Dict[str, Any]:
        """path 式 Bearer JSON API 调用唯一实现（backend-five21）。

        airtable/asana 两份 ``_api_call`` 此前逐字复制（仅 label 与
        429 retry_after 不同）；其余 path 式适配器 auth/签名不同
        刻意分离（five11 登记不变）。错误映射与原实现逐字等价。
        """
        import json as _json

        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"

        headers = {
            "Authorization": f"Bearer {self.config.access_token or self.config.api_key or ''}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        body = _json.dumps(data) if data else None
        self._log_request(http_method, url, headers, body)

        try:
            import urllib.error
            import urllib.request

            req = urllib.request.Request(
                url,
                data=body.encode("utf-8") if body else None,
                headers=headers,
                method=http_method,
            )

            with credential_safe_urlopen(
                req, timeout=self.config.timeout
            ) as response:
                response_body = response.read().decode("utf-8")
                self._log_response(
                    http_method, url, response.status, response_body
                )
                return _json.loads(response_body)

        except urllib.error.HTTPError as e:
            response_body = e.read().decode("utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"Rate limited by {label}",
                    retry_after=rate_limit_retry_after,
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                raise self._handle_error(
                    f"Authentication failed: invalid {label} token",
                    status_code=e.code,
                    response_body=response_body,
                )
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=response_body,
            )
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request error: {e}")

    def _call_with_rate_limit_retry(self, call, _retry_count: int = 0):
        """限流重试唯一权威（backend-five11 分片D 收敛）。

        github/gitlab/hubspot/jira/notion/shopify/trello/zendesk 八个
        适配器的 ``_api_call`` 此前逐字重复同一重试判断（salesforce /
        wordpress 同判断、调用目标不同）。判断只此一处：RateLimitError
        且未超 ``config.max_retries`` 时等 ``min(retry_after, 60)``
        （<=0 时指数退避 ``2 ** _retry_count``）后重试，超限原样抛。
        """
        try:
            max_retries = max(0, min(10, int(self.config.max_retries)))
        except (TypeError, ValueError, OverflowError):
            max_retries = 3
        try:
            return call()
        except RateLimitError as e:
            if _retry_count < max_retries:
                wait_time = min(e.retry_after, 60)
                if not math.isfinite(wait_time) or wait_time <= 0:
                    wait_time = min(60.0, float(2 ** min(_retry_count, 16)))
                self._logger.info(
                    "Rate limited, retrying in %.1fs (attempt %d/%d)",
                    wait_time, _retry_count + 1, max_retries,
                )
                time.sleep(wait_time)
                return self._call_with_rate_limit_retry(
                    call, _retry_count=_retry_count + 1
                )
            raise

    def _check_rate_limit(self) -> None:
        depth = getattr(self._rate_reserved, "depth", 0)
        self._rate_lock.acquire()
        self._rate_reserved.depth = depth + 1
        try:
            self._check_rate_limit_locked()
        except BaseException:
            self._rate_reserved.depth = depth
            self._rate_lock.release()
            raise

    def _check_rate_limit_locked(self) -> None:
        """
        Check rate limits and throttle if necessary.

        Also runs the shared credential pre-flight
        (:meth:`_validate_credentials`): every adapter calls this at the
        top of its ``_api_call``, so it is the single funnel through
        which all outbound integration requests pass.

        Raises:
            RateLimitError: If rate limit has been exceeded and
                            retry-after is too long.
            AuthenticationError: If no credential is configured at all.
        """
        self._validate_credentials()
        self.config.normalize_rate_limits()
        now = time.time()

        # Reset minute window if needed
        if now - self._rate_limit.minute_window_start >= 60:
            self._rate_limit.minute_window_start = now
            self._rate_limit.requests_this_minute = 0

        # Reset hour window if needed
        if now - self._rate_limit.hour_window_start >= 3600:
            self._rate_limit.hour_window_start = now
            self._rate_limit.requests_this_hour = 0

        # Check retry-after cooldown (NaN state from an untrusted
        # upstream header must not silently bypass the cooldown).
        if not math.isfinite(self._rate_limit.retry_after):
            self._rate_limit.retry_after = 0.0
        if self._rate_limit.retry_after > now:
            wait_time = self._rate_limit.retry_after - now
            if wait_time > 10:
                raise RateLimitError(
                    f"Rate limited, retry after {wait_time:.1f}s",
                    retry_after=wait_time,
                    adapter_name=self.config.name,
                )
            time.sleep(wait_time)

        # Check per-minute limit
        if (self.config.rate_limit_per_minute > 0
                and self._rate_limit.requests_this_minute
                >= self.config.rate_limit_per_minute):
            self._rate_limit_hits += 1
            wait_time = 60 - (now - self._rate_limit.minute_window_start)
            if wait_time > 0:
                if wait_time > 30:
                    raise RateLimitError(
                        "Per-minute rate limit exceeded",
                        retry_after=wait_time,
                        adapter_name=self.config.name,
                    )
                time.sleep(wait_time)
                self._rate_limit.minute_window_start = time.time()
                self._rate_limit.requests_this_minute = 0

        # Check per-hour limit
        if (self.config.rate_limit_per_hour > 0
                and self._rate_limit.requests_this_hour
                >= self.config.rate_limit_per_hour):
            self._rate_limit_hits += 1
            wait_time = 3600 - (now - self._rate_limit.hour_window_start)
            raise RateLimitError(
                "Per-hour rate limit exceeded",
                retry_after=wait_time,
                adapter_name=self.config.name,
            )

    def _mark_request(self) -> None:
        """Record that a request has been made for rate limiting.

        与 _check_rate_limit 配对释放预留锁；无预留的直接调用
        （存量面）仍只计数，不误放他人的锁。
        """
        now = time.time()
        self._rate_limit.requests_this_minute += 1
        self._rate_limit.requests_this_hour += 1
        self._rate_limit.last_request_time = now
        self._requests_sent += 1
        depth = getattr(self._rate_reserved, "depth", 0)
        if depth > 0:
            self._rate_reserved.depth = depth - 1
            self._rate_lock.release()

    def _set_rate_limit_cooldown(self, seconds: Any, *,
                                 global_limit: bool = False) -> float:
        """Record an upstream cooldown, bounded/finite (retry sweep).

        Discord/Slack reset headers are untrusted: NaN bypassed the
        cooldown check and a huge value parked the adapter for
        years. Returns the sanitized wait actually recorded.
        """
        try:
            wait = float(seconds)
        except (TypeError, ValueError):
            wait = 0.0
        if not math.isfinite(wait):
            wait = 0.0
        wait = min(max(wait, 0.0), 3600.0)
        deadline = time.time() + wait
        if global_limit:
            self._global_rate_limit = deadline
        else:
            self._rate_limit.retry_after = deadline
        return wait

    def _log_request(self, method: str, url: str,
                     headers: Optional[Dict[str, str]] = None,
                     body: Optional[Any] = None) -> None:
        """
        Log an outgoing request.

        Args:
            method: HTTP method (GET, POST, etc.)
            url: Full request URL.
            headers: Request headers (redacted for security).
            body: Request body (truncated).
        """
        safe_headers = {}
        if headers:
            for key, value in headers.items():
                if key.lower() in {"authorization", "x-api-key", "cookie"}:
                    safe_headers[key] = "***REDACTED***"
                else:
                    safe_headers[key] = value

        body_str = ""
        if body is not None:
            try:
                body_str = redact_log_text(str(body))[:500]
            except Exception:
                body_str = "<binary>"

        self._logger.debug(
            "Request: %s %s | headers=%s | body=%s",
            method, url, safe_headers, body_str,
        )

    def _log_response(self, method: str, url: str,
                      status_code: int,
                      response_body: Optional[str] = None) -> None:
        """
        Log an incoming response.

        Args:
            method: HTTP method used for the request.
            url: Request URL.
            status_code: HTTP response status code.
            response_body: Response body (truncated).
        """
        body_str = ""
        if response_body:
            body_str = redact_log_text(response_body)[:500]

        log_level = logging.INFO if status_code < 400 else logging.WARNING
        self._logger.log(
            log_level,
            "Response: %s %s -> %d | body=%s",
            method, url, status_code, body_str,
        )

    def _build_url(self, path: str) -> str:
        """Build a full URL from a path (same-origin only).

        绝对链接此前原样直通且请求带本适配器凭据——上游分页
        next 链接/调用方传入的跨源 URL 会把 Bearer/Basic 凭据
        发给任意主机（url-sweep）。绝对链接只许与 base_url
        同源（scheme+host+有效端口，url_parse 权威判定）；
        scheme-relative、反斜杠、控制字符一律拒绝。
        """
        text = str(path or "")
        if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in text) \
                or "\\" in text:
            raise IntegrationError(
                "API path contains whitespace/control/backslash",
                adapter_name=self.config.name)
        # Dot segments escape the base path via urljoin (../admin);
        # quoted IDs encode dots (%2E%2E) and never arrive literal.
        # %2e spellings are the same segment to upstream normalizers.
        from urllib.parse import unquote as _unquote
        _path_part = text.split("?", 1)[0].split("#", 1)[0]
        if any(_unquote(seg) in (".", "..")
               for seg in _path_part.split("/")):
            raise IntegrationError(
                "API path contains dot segment",
                adapter_name=self.config.name)
        if "://" in text or text.startswith("//"):
            from src.common.url_parse import UrlParseError, parse_absolute_url

            try:
                target = parse_absolute_url(
                    text, allowed_schemes=("http", "https"))
                base = parse_absolute_url(
                    self.config.base_url, allowed_schemes=("http", "https"))
            except UrlParseError as exc:
                raise IntegrationError(
                    f"API URL rejected: {exc.reason}",
                    adapter_name=self.config.name) from exc
            if target.origin != base.origin or target.has_userinfo:
                raise IntegrationError(
                    "API URL is cross-origin; refusing to send "
                    "adapter credentials there",
                    adapter_name=self.config.name)
            return text
        joined = urljoin(
            self.config.base_url.rstrip("/") + "/", text.lstrip("/"))
        # file:/etc/passwd、ftp:evil、http:evil 等无 :// 的
        # scheme 形经 urljoin 原样直通（origin-check 实证）：
        # 拼接结果必须与 base 同源 http(s)，否则带凭据的
        # 请求会打到非 http(s)/跨源目标。
        from src.common.origin_value import urls_same_origin

        if not urls_same_origin(self.config.base_url, joined):
            raise IntegrationError(
                "API URL is cross-origin; refusing to send "
                "adapter credentials there",
                adapter_name=self.config.name)
        return joined

    def _get_auth_headers(self) -> Dict[str, str]:
        """
        Build authentication headers based on config auth_type.

        Returns:
            Dictionary of authentication headers.
        """
        headers: Dict[str, str] = {}

        if self.config.auth_type == AuthType.API_KEY and self.config.api_key:
            headers["X-API-Key"] = self.config.api_key

        elif self.config.auth_type == AuthType.BEARER_TOKEN:
            token = self.config.access_token or self.config.api_key
            if token:
                headers["Authorization"] = f"Bearer {token}"

        elif self.config.auth_type == AuthType.BASIC_AUTH:
            import base64
            username = self.config.username or ""
            password = self.config.password or ""
            credentials = f"{username}:{password}".encode("utf-8")
            encoded = base64.b64encode(credentials).decode("utf-8")
            headers["Authorization"] = f"Basic {encoded}"

        return headers

    def _handle_error(self, message: str,
                      status_code: Optional[int] = None,
                      response_body: Optional[str] = None) -> IntegrationError:
        """
        Create and log an integration error.

        Args:
            message: Error message.
            status_code: HTTP status code if applicable.
            response_body: Response body if applicable.

        Returns:
            IntegrationError instance.
        """
        self._errors_count += 1
        self._last_error = message
        self._logger.error(
            "Integration error: %s (status=%s)", message, status_code
        )
        return IntegrationError(
            message,
            status_code=status_code,
            response_body=response_body,
            adapter_name=self.config.name,
        )

    def _build_status(self, extra: Optional[Dict[str, Any]] = None) -> IntegrationStatus:
        """
        Build an IntegrationStatus from current state.

        Args:
            extra: Additional status fields to include.

        Returns:
            IntegrationStatus instance.
        """
        uptime = 0.0
        if self._connected_at is not None:
            uptime = time.time() - self._connected_at

        return IntegrationStatus(
            name=self.config.name,
            status=self._status,
            is_connected=self.is_connected(),
            uptime_seconds=uptime,
            requests_sent=self._requests_sent,
            errors_count=self._errors_count,
            rate_limit_hit_count=self._rate_limit_hits,
            last_error=self._last_error,
            last_request_at=self._rate_limit.last_request_time or None,
            extra=extra or {},
        )

    #: __repr__ 附加字段（标签, 属性名）清单，子类绑定（backend-five19）：
    #: 11 个适配器此前逐字复制同一 __repr__ 仅 user/account 属性名
    #: 不同。medium（@username 计算）/stripe（live/test 计算）刻意
    #: 分离保留覆写。
    _repr_extras: tuple = ()

    def __repr__(self) -> str:
        extras = "".join(
            f" {label}={getattr(self, attr, None) or 'unknown'}"
            for label, attr in self._repr_extras
        )
        return (
            f"<{self.__class__.__name__} name={self.config.name} "
            f"status={self._status.value}{extras}>"
        )


class HmacHexWebhookMixin:
    """HMAC-SHA256 hex webhook 校验面唯一权威（backend-five19）。

    airtable/asana/brevo/dropbox/linear 此前各保留一份逐字相同的
    verify_webhook 薄包装（仅厂商参数名不同，调用方全位置传参）。
    判定走 BaseIntegrationAdapter._verify_hmac_hex 唯一权威；
    figma/pagerduty/shopify/stripe 签名形态不同，刻意分离不继承
    本 mixin，避免给无关适配器扩厂商 API 面。
    """

    def verify_webhook(self, request_body: str, signature: str,
                       secret: str) -> bool:
        """Verify a webhook HMAC-SHA256 hex signature (fail-closed)."""
        return self._verify_hmac_hex(request_body, signature, secret)  # type: ignore[attr-defined]
