"""
Main FastAPI Application for Jarvis Gateway

Provides the unified entry point for all services with:
- Lifecycle management (startup/shutdown)
- Middleware stack (CORS, compression, tracing)
- Unified exception handling
- Router inclusion
"""

import time
import logging
import os
import sys
import threading
import uuid as _uuid
from _thread import start_new_thread as _start_new_thread
from contextlib import asynccontextmanager

# 启动阶段计时：必须最先导入（它持有进程内最早的时钟基准 T0）。
from .startup_profile import (
    mark as _startup_mark,
    mark_ready as _startup_ready,
    begin_run as _startup_begin_run,
    report as _startup_report,
    background_started as _bg_started,
    background_step as _bg_step,
    background_finished as _bg_finished,
)

_startup_mark("src.gateway.main 开始导入（接下来是 FastAPI / security / metrics）")
# 上一行 mark 必须先于下面这些导入执行：它持有进程内最早的时钟基准 T0，
# 启动耗时统计以此为起点。因此这些导入不能移到文件顶部，逐行 E402 是有意为之。
from pathlib import Path  # noqa: E402
from typing import Any, Dict, Optional  # noqa: E402
import asyncio  # noqa: E402

from fastapi import FastAPI, Request, APIRouter, Depends  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.middleware.gzip import GZipMiddleware  # noqa: E402
from fastapi.responses import JSONResponse, PlainTextResponse  # noqa: E402
from fastapi.encoders import jsonable_encoder  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from starlette.exceptions import HTTPException as StarletteHTTPException  # noqa: E402

# 注意：``..security`` 包根 **不在** 顶层导入（R2 冷启瘦身 #2）。包根会连带
# 拉起 encryption / authentication / authorization 全家（importtime 实测
# 累计约 1.8s），而本模块顶层并不直接用它：唯一的 ``get_jwt_handler``
# 使用点在 lifespan 内，已改为函数内惰性导入（与相邻 api_keys 的写法一致）。
from ..common.env_parse import env_clamped_float  # noqa: E402
from ..common.throttle_value import judged_proxies as _judged_trusted_proxies  # noqa: E402
from ..common.rate_value import clamped_rate as _clamped_rate  # noqa: E402
from ..common.size_value import size_or_default as _size_or_default  # noqa: E402
from ..common.remote_value import (  # noqa: E402
    external_bind as _external_bind,
    lan_ipv4_or_none as _lan_ipv4_or_none,
    listen_host_or_none as _listen_host_or_none,
    listen_port_or_none as _listen_port_or_none,
    string_items as _string_items,
)
from ..common.origin_value import (  # noqa: E402
    canonical_origin_or_empty as _canonical_origin,
    loopback_origin_allowed as _loopback_origin_allowed_value,
    origin_host_or_empty as _origin_host,
    parse_origin_or_none as _parse_origin_value,
    same_origin_loopback_allowed as _same_origin_loopback_value,
)
from ..common.host_value import (  # noqa: E402
    allowed_host_set as _allowed_host_set,
    is_ip_literal_host as _is_ip_literal_host,
    normalize_allowed_host as _normalize_allowed_host,
)
from ..common.cors_value import (  # noqa: E402
    cors_config_entry as _cors_entry,
    cors_flag_or_default as _cors_flag,
    cors_shadow_key_present as _cors_shadow_key,
    cors_unknown_key_present as _cors_unknown_key,
    cors_max_age_or_default as _cors_max_age,
    normalize_cors_headers as _normalize_cors_headers,
    normalize_cors_methods as _normalize_cors_methods,
    normalize_cors_origins as _normalize_cors_origins,
)
from ..common.json_codec import deep_merge as _deep_merge  # noqa: E402
from ..common.input_guard import (  # noqa: E402
    body_model_from_field,
    field_label_from_info,
    translate_validation_error,
    trim_for_error,
)
from ..brand import BRAND_LOCKUP  # noqa: E402
from ..common.startup_manifest import startup_thread  # noqa: E402
from .warmup_schedule import (  # noqa: E402
    get_request_activity as _get_request_activity,
    lower_current_thread_priority as _lower_bg_thread_priority,
    run_steps_with_yield as _run_steps_with_yield,
    wait_for_idle_window as _wait_for_idle_window,
    wait_for_thread as _wait_for_bg_thread,
)
from ..version import APP_VERSION  # noqa: E402
# resource_steward 顶层导入（CA③）：模块本身零副作用、只依赖标准库，
# logging 中间件每请求直调 holder，不再在事件循环上内联 import 等
# 导入锁（后台插件/预热导入同链时冻结全循环，L06 实证）。
from ..ai.resource_steward import (  # noqa: E402
    note_owner_activity as _note_owner_activity,
)
from src.common.bool_value import parse_bool, parse_bool_or_none  # noqa: E402
# 注意：``..observability.tracing``（OpenTelemetry SDK，实测约 0.3s）**不在**
# 顶层导入 —— 追踪只服务可观测性，不属于"登录/对话/模型配置"的就绪条件。
# 它在 lifespan 末尾随后台预热一起初始化，失败会告警并出现在 /v1/startup。

# HTTP request metrics (families declared in ``src/observability/metrics.py``).
# Historically these were never fed, so ``/v1/metrics/prometheus`` exported their
# families with **zero per-request samples** -- a scrape looked instrumented while
# carrying no request data. ``logging_middleware`` still feeds them with real
# traffic; endpoint labels come from the matched route template (see
# ``record_http_request``) so dynamic ids cannot grow metric cardinality.
#
# 延迟导入：``import prometheus_client`` 会在导入期构造 PlatformCollector，
# 其中的 ``platform.system()`` 在 Windows 上要拉起一次 ``cmd /c ver``，实测
# 单独吃掉 0.5–1.1s（高负载下更久），而它只服务 /v1/metrics/prometheus。
# 改为后台预热（见 ``_warm_chat_stack``）：就绪前不付这笔成本。
# 但 /v1/metrics 的 http 段（计数+延迟窗）不依赖 prometheus：轻量
# http_latency 模块顶层导入，中间件从第一个请求起如实计数——此前
# 延迟窗随 prometheus 一起推迟，预热未完成时 http 段恒 0（监控失明）。
from ..observability.http_latency import (  # noqa: E402
    endpoint_template as _http_endpoint_template,
    http_prometheus_recorder as _http_prometheus_recorder,
    metric_collector_getter as _metric_collector_getter,
    record_http_latency as _record_http_latency,
)

# recorder/collector 接线唯一权威在 http_latency holder：metrics
# 模块一被 import（exporter 抓取或下面预热步，任一先到）即注册，
# 中间件每请求读 holder。这里只记预热步是否已尝试导入，供
# /v1/ready 区分「预热中」与「导入永久失败」（health.py）。
_metrics_import_attempted = False


def _ensure_http_metrics() -> None:
    """预热步：导入 prometheus 指标模块（幂等，失败不抛）。

    import 本身即完成 recorder/collector 注册（metrics.py 尾部）；
    exporter 若已先抓取过，本步只是缓存命中。
    """
    global _metrics_import_attempted
    if _metrics_import_attempted:
        return
    _metrics_import_attempted = True
    try:  # pragma: no cover - depends on the optional prometheus_client package
        from ..observability import metrics as _metrics_module  # noqa: F401
    except Exception:  # metrics unavailable; exporter 503s, holder stays None
        pass


logger = logging.getLogger(__name__)
_startup_mark("main 顶层依赖导入完成（fastapi / security / prometheus metrics）")

# api_usage holder（CA③）：observability 包根较重，不顶层导入；
# lifespan 启动段预载 enqueue/flush 函数引用进 holder，logging
# 中间件每请求只读 holder 入队（有界队列单写者，SQLite 写不在
# 事件循环），绝不内联 import 等导入锁。holder 为 None = 预载
# 失败/未跑 lifespan，中间件跳过计数（启动段已响亮告警）。
_api_usage_enqueue = None
_api_usage_flush = None


def _preload_api_usage() -> bool:
    """lifespan 预载 api_usage 并启动观察时钟+单写者线程。"""
    global _api_usage_enqueue, _api_usage_flush
    from ..observability.api_usage import (
        enqueue_api_usage,
        flush_api_usage,
        start_observation,
    )

    _api_usage_enqueue = enqueue_api_usage
    _api_usage_flush = flush_api_usage
    return start_observation()


def _reset_lifespan_events(app) -> tuple[threading.Event, threading.Event]:
    """每轮 lifespan 换新 background_stop / first_screen_served 事件。

    同 app 二次 lifespan（同进程重启）绝不复用上一轮 Event 对象
    再 clear()：上一轮延后线程（排程器 grace / 预热空闲窗，
    shutdown 未 join）捕获的是旧对象，clear 会让它们见未停而
    复活、与新一轮双跑；first_screen 不复位则重启后首屏门
    失效、重导入链不再等本轮首屏。换新对象后旧对象保持置位
    （旧线程停手），app.state 指向本轮对象（console 静态面
    动态读 app.state 置位首屏，落到本轮事件）。本轮闭包必须
    捕获返回的引用，不得再动态读 app.state——否则下一轮
    重启时旧线程又会读到新事件。
    """
    stop = threading.Event()
    first_screen = threading.Event()
    app.state.background_stop = stop
    app.state.first_screen_served = first_screen
    return stop, first_screen


# 后台重活空闲窗参数单源（预热 H片F）：插件激活/指标评估延后
# （CA①）与对话链预热共用同一组 env 与默认值，绝不另造第二套。
def _warmup_grace_seconds() -> float:
    return env_clamped_float("JARVIS_WARMUP_GRACE_S", 10.0, 0.0,
                             logger=logger)


def _warmup_idle_delay_seconds() -> float:
    return env_clamped_float("JARVIS_WARMUP_IDLE_DELAY_S", 120.0, 0.0,
                             logger=logger)


def _warmup_quiet_seconds() -> float:
    return env_clamped_float("JARVIS_WARMUP_QUIET_S", 10.0, 0.0,
                             logger=logger)


def _warmup_max_defer_seconds() -> float:
    return env_clamped_float("JARVIS_WARMUP_MAX_DEFER_S", 600.0, 0.0,
                             logger=logger)


def _warmup_deferral_enabled() -> bool:
    return _warmup_grace_seconds() > 0 and _warmup_idle_delay_seconds() > 0


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_CONFIG_DIR = _PROJECT_ROOT / "config"

#: Comma-separated override for ``server.cors.allow_origins``.
CORS_ORIGINS_ENV = "JARVIS_CORS_ALLOW_ORIGINS"
#: Comma-separated override for the Host allow-list (防 DNS rebinding)。
#: 不设时按"回环 + 实际绑定地址 + CORS 白名单域名"推导，绝不含 ``*``。
TRUSTED_HOSTS_ENV = "JARVIS_TRUSTED_HOSTS"

_CORS_DEFAULT_ORIGINS = ["http://localhost:3000", "http://localhost:5173"]

#: 永远可信的本机主机名。``testserver`` 是 Starlette TestClient 的默认 Host，
#: 不是可被公网 DNS 解析的名字（DNS rebinding 用不到它），只在非生产放行。
_LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")


def hostname_of(value: str) -> str:
    """把 ``Host`` / URL / origin 里的主机名规范化（去端口、去方括号、小写）。

    ``[::1]:8080`` -> ``::1``；``LocalHost:5173`` -> ``localhost``。
    """
    # 判定归 http_headers 唯一权威：畸形 Host（[::1]evil /
    # localhost:bad / 多冒号等）回空串，调用方 Host 闸门 400，
    # 不再手写切分把畸形切成回环主机放行。
    from ..common.http_headers import parse_host_header

    parsed = parse_host_header(value or "")
    return parsed[0] if parsed else ""


def _forwarded_identity_present(headers) -> bool:
    """XFF/Forwarded 之外的转发身份头（X-Real-IP 等）是否在场。"""
    from ..common.http_headers import forwarded_identity_values

    return bool(forwarded_identity_values(headers.get))


def _parse_origin(origin: str):
    """Origin 严格解析单出口：判定归 origin_value 唯一权威
    （origin-check 收敛 main/a2a/auth 三处同形手写）。"""
    return _parse_origin_value(origin)


def _origin_hostname(origin: str) -> str:
    """从 Origin URL 取主机名（A-label）；非法/``null`` 返回空串。"""
    return _origin_host(origin)


def canonical_origin(origin: str) -> str:
    """把 Origin 规范成 ``scheme://host:port``（缺省端口显式化）；
    非法返回空串。判定归 origin_value：完整来源精确比对，
    只比主机名会让同主机异端口/异协议绕过写守卫。"""
    return _canonical_origin(origin)


def resolve_listen_port() -> int | None:
    """本次进程真正监听的端口（用于放行同端口回环 Origin）。

    端口来源按优先级：启动器写入的 ``JARVIS_LISTEN_PORT``（桌面壳
    ``--port 8137`` 走这里，``PORT`` 并不存在）、单端口平台的 ``PORT``、
    以及旧的 ``JARVIS_API_PORT``。读不到合法值就返回 ``None``：宁可不放行
    回环写请求，也不猜一个端口给所有来源开口。
    """
    for name in ("JARVIS_LISTEN_PORT", "PORT", "JARVIS_API_PORT"):
        raw = os.environ.get(name) or ""
        if not raw.strip():
            continue
        # 端口判定归 remote_value：8_080/+8080/99999 不猜。
        port = _listen_port_or_none(raw)
        if port is not None:
            return port
    return None


def _is_loopback_address(value: object) -> bool:
    # 回环判定归 common.loopback 唯一权威，不再手写第二份
    # （localhost. 尾点 / IPv4-mapped / inet_aton 简写形同口径）。
    from ..common.loopback import is_loopback_host

    return is_loopback_host(value)


def loopback_origin_allowed(
    origin: str, listen_port: int | None, client_host: str
) -> bool:
    """回环写请求放行判定：来源、端口、对端三者同时成立。

    * ``client_host`` 必须是本机回环地址（远端进程即使伪造 Origin 也不放行）；
    * Origin 必须是 http + 回环主机名；
    * Origin 端口必须等于本次实际监听端口 —— 不能因为主机是 127.0.0.1
      就对所有端口永久开口。
    """
    # 判定归 origin_value 唯一权威（exact int 端口，
    # bool/float/evil int 不猜；回环形归 loopback 权威）。
    return _loopback_origin_allowed_value(
        origin, listen_port, client_host)


def development_loopback_origins() -> list:
    """开发态**显式**列出的回环 Origin（精确到端口；生产环境不注入）。

    精确匹配意味着端口必须逐个列出：``http://127.0.0.1:9999`` 不在名单里，
    写请求就是 403。默认端口（80/443）同样要显式写进名单才会放行。
    """
    http_ports: list = []
    for candidate in (
        os.environ.get("JARVIS_LISTEN_PORT"),
        os.environ.get("PORT"),
        os.environ.get("JARVIS_API_PORT"),
        "8080",
        "3000",
        "5173",
    ):
        # 端口先判定：垃圾 env 不拼进 Origin（8080@evil 形 userinfo）。
        port = _listen_port_or_none(candidate)
        if port is not None and port not in http_ports:
            http_ports.append(port)
    tls_ports: list = []
    for candidate in (os.environ.get("JARVIS_TLS_PORT"), "8443"):
        port = _listen_port_or_none(candidate)
        if port is not None and port not in tls_ports:
            tls_ports.append(port)

    origins: list = []
    for scheme, ports in (("http", http_ports), ("https", tls_ports)):
        for port in ports:
            for host in ("127.0.0.1", "localhost", "[::1]"):
                origins.append(f"{scheme}://{host}:{port}")
    return origins


def _lan_ipv4_addresses() -> list:
    """本机非回环 IPv4 地址（显式对外绑 0.0.0.0 时用于 Host 白名单）。"""
    import socket

    found: list = []

    def _accept(ip: object) -> None:
        # LAN 地址判定归 remote_value：0.0.0.0/保留/垃圾不进白名单。
        judged = _lan_ipv4_or_none(ip)
        if judged is not None and judged not in found:
            found.append(judged)

    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except OSError:
        infos = []
    for info in infos or []:
        try:
            _accept(info[4][0])
        except (TypeError, IndexError, KeyError):
            continue
    if not found:
        # 主机名常常只解析到回环（例如 /etc/hosts 里 hostname -> 127.0.1.1），
        # 此时仅靠 getaddrinfo 会漏掉真实网卡，手机端反而连不上。退而枚举网卡。
        try:
            import psutil

            interfaces = psutil.net_if_addrs()
            for addrs in interfaces.values() \
                    if isinstance(interfaces, dict) else []:
                if not isinstance(addrs, (list, tuple)):
                    continue
                for addr in addrs:
                    if getattr(addr, "family", None) == socket.AF_INET:
                        _accept(getattr(addr, "address", None))
        except Exception:  # noqa: BLE001 - 枚举是尽力而为，失败即返回已有的结果
            pass
    # 7-2 远程访问：Tailscale 虚拟地址（100.64/10）也要进白名单，否则手机
    # 经 Tailscale IP 访问会被 Host 校验 400。getaddrinfo 常常只返回局域网
    # 地址、漏掉 Tailscale 虚拟网卡，所以这里总是额外补一份（探测不到时
    # 返回空列表，不影响原有行为）。
    try:
        from .remote_access import tailscale_ipv4_addresses

        for ip in tailscale_ipv4_addresses():
            _accept(ip)
    except Exception:  # noqa: BLE001 - 探测失败时只影响远程访问，不影响局域网
        pass
    return found


def resolve_listen_host() -> str:
    """本次进程真正绑定的地址（``__main__._run`` 会写 ``JARVIS_LISTEN_HOST``）。"""
    raw = os.environ.get("JARVIS_LISTEN_HOST") or os.environ.get("HOST") or ""
    # 垃圾监听主机读空（不对外绑定），判定归 remote_value 唯一权威。
    return _listen_host_or_none(raw) or ""


def external_bind_enabled() -> bool:
    """是否显式绑了非回环地址（``0.0.0.0`` / ``::`` / 指定网卡 IP）。

    只有对外绑定才需要放行局域网来源的写请求：默认的 ``127.0.0.1`` 根本
    收不到局域网连接，给 LAN Origin 开口只会扩大攻击面。
    """
    # 对外绑定判定归 remote_value（与 remote_access 同口径）。
    return _external_bind(resolve_listen_host())


def _is_ip_literal(value: str) -> bool:
    """``Host`` / Origin 里的主机名是否为 IP 字面量（而非域名）。

    判定归 host_value 唯一权威：手写 strip("[]") 会把
    ``[[1.2.3.4]]`` 切成 IP，未指定/组播地址也不算可放行
    的访问目标。
    """
    return _is_ip_literal_host(value)


def lan_write_origins(listen_port: int | None) -> frozenset:
    """对外绑定时自动放行的局域网写来源：「本机 LAN IP + 实际监听端口」。

    手机/平板访问的是 ``http://<本机局域网 IP>:<端口>``，浏览器随后带着
    同源的 ``Origin`` 发写请求（登录、发消息、改设置）。这些来源不可能
    提前写进配置白名单，而要求用户手改配置正是「手机端不可用」的根因。
    这里按**完整来源**（协议 + 主机 + 端口）精确生成，不会退化成 ``*``。

    地址枚举是尽力而为（多网卡/主机名解析不全时可能缺项）；同源比对由
    ``HostGuardMiddleware._lan_origin_allowed`` 用请求自身的 ``Host`` 兜底。
    """
    port = _listen_port_or_none(listen_port)
    if port is None or not external_bind_enabled():
        return frozenset()
    origins = set()
    for ip in _lan_ipv4_addresses():
        value = canonical_origin(f"http://{ip}:{port}")
        if value:
            origins.add(value)
    return frozenset(origins)


def resolve_trusted_hosts(allow_origins: list, production: bool) -> list:
    """推导 Host 白名单：回环 + 实际绑定地址 + 已配置的 CORS 域名。

    DNS rebinding 的手法是让恶意域名解析到 127.0.0.1，浏览器随后带着
    ``Host: evil.example.com`` 发请求。只允许本机名字即可挡住它；这里**不使用
    ``*``**。显式对外绑定（``HOST=0.0.0.0`` / 指定网卡）时把该地址与局域网
    IPv4 加进来，避免"能启动但所有请求 400"。``JARVIS_TRUSTED_HOSTS`` 可覆盖
    这份推导（例如自定义反代域名）。
    """
    raw = (os.environ.get(TRUSTED_HOSTS_ENV) or "").strip(" \t")
    if raw:
        # 条目归一归 host_value：裸 ::1 / IDN Unicode 可用，
        # * / 127.1 等垃圾不入集（不静默冒充已配置）。有界扫
        # 10000 段收集至 1000 distinct，垃圾/重复前缀不藏
        # 真条目（host-check-h）。
        hosts: list = []
        seen: set = set()
        for item in raw.split(",", 10000)[:10000]:
            host = _normalize_allowed_host(item)
            if host and host not in seen:
                seen.add(host)
                hosts.append(host)
                if len(hosts) >= 1000:
                    break
        return hosts

    hosts = list(_LOOPBACK_HOSTS)
    # testserver 只在明确非生产时放行；production 垃圾值
    # （None/0/"false"）fail-closed 不加。
    if production is False:
        hosts.append("testserver")
    # 裸字符串是一个 origin（不逐字拆）；非字符串项不 str() 化成 repr 主机。
    # 垃圾/重复前缀不藏真 origin 主机（host-check-h）。
    for origin in _string_items(allow_origins, scan=10000, collect=10000):
        name = _origin_hostname(origin)
        if name and name not in hosts:
            hosts.append(name)
            if len(hosts) >= 1000:
                break

    listen = (
        os.environ.get("JARVIS_LISTEN_HOST") or os.environ.get("HOST") or ""
    ).strip(" \t").lower()
    if listen in ("0.0.0.0", "::", "[::]", "*"):
        hosts.extend(_lan_ipv4_addresses())
        try:
            import socket

            name = _normalize_allowed_host(socket.gethostname())
            if name:
                hosts.append(name)
        except OSError:  # pragma: no cover - hostname lookup is best-effort
            pass
    elif listen:
        name = _normalize_allowed_host(listen)
        if name:
            hosts.append(name)
    return [h for h in dict.fromkeys(hosts) if h]


def _read_yaml(path: Path) -> Dict[str, Any]:
    # yaml_value sole authority: bounded, no aliases/dup keys, neutral.
    from src.common.yaml_value import read_yaml_mapping

    return read_yaml_mapping(path)


_RUNTIME_CONFIG_CACHE: Any = None
_RUNTIME_CONFIG_CACHE_KEY: Any = None


def _runtime_config_cache_key() -> Any:
    """Fingerprint of everything ``load_runtime_config`` depends on.

    R2 cold-start fix #7: the entry point (``__main__.resolve_timeout_options``)
    and ``get_app()`` each used to re-read and re-parse the YAML config in the
    same process. The cache key covers the relevant env vars and the config
    files' (mtime, size), so a repeated call in one process reuses the loaded
    config, while any real change (env or file) still reloads.
    """
    from src.common.yaml_value import environment_name as _env_name

    environment = _env_name(os.environ.get("APP_ENV"))
    stamps = []
    for name in ("default.yaml", f"{environment}.yaml"):
        path = _CONFIG_DIR / name
        try:
            stat = path.stat()
            stamps.append((name, stat.st_mtime_ns, stat.st_size))
        except OSError:
            stamps.append((name, None, None))
    return (
        os.environ.get("APP_ENV"),
        os.environ.get(CORS_ORIGINS_ENV),
        os.environ.get("JARVIS_HTTP_DOCS"),
        os.environ.get(TRUSTED_HOSTS_ENV),
        os.environ.get("JARVIS_LISTEN_HOST"),
        os.environ.get("HOST"),
        tuple(stamps),
    )


def load_runtime_config() -> Dict[str, Any]:
    """Return the runtime config, loading it at most once per process.

    The result is cached keyed by :func:`_runtime_config_cache_key`; callers
    must treat the returned dict as read-only (all current callers only read).
    """
    global _RUNTIME_CONFIG_CACHE, _RUNTIME_CONFIG_CACHE_KEY
    key = _runtime_config_cache_key()
    if _RUNTIME_CONFIG_CACHE is not None and _RUNTIME_CONFIG_CACHE_KEY == key:
        return _RUNTIME_CONFIG_CACHE
    _RUNTIME_CONFIG_CACHE = _load_runtime_config_uncached()
    _RUNTIME_CONFIG_CACHE_KEY = key
    return _RUNTIME_CONFIG_CACHE


def _normalize_plugins_config(
    plugins_cfg: Dict[str, Any], sandbox_cfg: Dict[str, Any]
) -> Dict[str, Any]:
    """归一化 ``plugins`` 配置切片（R5-10）。

    非法值记日志并回退默认，绝不静默忽略、绝不崩启动：
    - ``dir``：非空字符串，否则默认 ``"src/plugins"``；
    - ``auto_start`` / ``sandbox.enabled``：
      布尔（字符串按 true/false 词表解析）；
    - ``sandbox.timeout_seconds``：正整数秒，否则默认 30。
    已移除的键（``signature_verification`` / ``memory_limit_mb`` /
    ``cpu_limit``）若仍出现，记一条 warning 说明其已被移除且不生效——
    签名校验没有实现过，内存/CPU 上限无法在进程内强制执行。
    """
    removed = [key for key in ("signature_verification", "marketplace_enabled") if key in plugins_cfg]
    removed += [
        key for key in ("memory_limit_mb", "cpu_limit") if key in sandbox_cfg
    ]
    if removed:
        logger.warning(
            "插件配置项 %s 已移除，不再生效（签名校验无实现；"
            "内存/CPU 上限无法在进程内强制执行）",
            ", ".join(removed),
        )

    def _as_bool(raw: Any, default: bool) -> bool:
        parsed = parse_bool_or_none(raw)
        if parsed is not None:
            return parsed
        if raw is not None:
            logger.warning("插件配置布尔值非法（%r），已回退默认 %s", raw, default)
        return default

    def _as_timeout(raw: Any, default: int = 30) -> int:
        # Shape judgement (sandbox-check): int(inf) used to crash
        # config load (OverflowError), bool read as 1s, and a huge
        # value became effectively no timeout. Garbage takes the
        # default; huge clamps to the config ceiling.
        from src.common.sandbox_value import (
            MAX_CONFIG_TIMEOUT_SECONDS, bounded_positive_int)
        value = bounded_positive_int(
            raw, high=MAX_CONFIG_TIMEOUT_SECONDS)
        if value is None:
            if raw is not None:
                logger.warning(
                    "plugins.sandbox.timeout_seconds 非法（%r），已回退默认 %ss",
                    raw,
                    default,
                )
            return default
        return value

    dir_raw = plugins_cfg.get("dir")
    if isinstance(dir_raw, str) and dir_raw.strip():
        dir_value = dir_raw.strip()
    else:
        if dir_raw is not None:
            logger.warning("plugins.dir 非法（%r），已回退默认 src/plugins", dir_raw)
        dir_value = "src/plugins"

    return {
        "dir": dir_value,
        "auto_start": _as_bool(plugins_cfg.get("auto_start"), True),
        "sandbox": {
            "enabled": _as_bool(sandbox_cfg.get("enabled"), True),
            "timeout_seconds": _as_timeout(
                sandbox_cfg.get("timeout_seconds"), 30
            ),
        },
    }


def _rate_limit_per_minute(value: Any) -> int:
    """Global per-client rate from config, never crashing startup.

    Shipped default is 0 = global budget off (the protected-path
    limiter still runs); explicit 0 keeps that opt-out. A junk /
    NaN / Inf / bool / negative value used to crash ``int()`` at
    config load or silently disable the budget, and a huge value
    made the bucket effectively unlimited. Invalid lands on the
    shipped 0, finite values clamp to a bounded rate
    (rate-sweep 2026-12-26).
    """
    return _clamped_rate(value, default=0, low=0, high=1000000)


def _load_runtime_config_uncached() -> Dict[str, Any]:
    """Load ``config/default.yaml`` + ``config/{APP_ENV}.yaml`` (deep merge).

    ``ConfigManager`` only reads ``configs/*.yml`` and its parser cannot express
    nested lists, so the gateway's real HTTP settings (CORS, docs) previously
    lived in the YAML files but were never read: the code fell back to
    ``allow_origins=["*"]``. This loader is the missing bridge.

    Returns the ``server``/``app`` slices the gateway actually consumes, plus a
    normalised ``environment`` string and the ``allow_origins`` override.
    """
    from src.common.yaml_value import environment_name as _env_name

    environment = _env_name(os.environ.get("APP_ENV"))
    document = _read_yaml(_CONFIG_DIR / "default.yaml")
    document = _deep_merge(document, _read_yaml(_CONFIG_DIR / f"{environment}.yaml"))

    app_cfg = document.get("app") if isinstance(document.get("app"), dict) else {}
    # The env var is authoritative; the file value only fills the gap.
    environment = _env_name(
        os.environ.get("APP_ENV") or app_cfg.get("environment"))

    # 插件配置切片（R5-10）：此前 plugins.* 只存在于 YAML，没有任何代码
    # 读取；现在归一化后返回，供发现（dir/auto_start）、沙箱（sandbox.*）、
    # 沙箱真正消费（手写市场已删，技能分享见 skill_share）。非法值记日志并回退默认。
    plugins_cfg = (
        document.get("plugins") if isinstance(document.get("plugins"), dict) else {}
    )
    sandbox_cfg = (
        plugins_cfg.get("sandbox")
        if isinstance(plugins_cfg.get("sandbox"), dict)
        else {}
    )
    plugins = _normalize_plugins_config(plugins_cfg, sandbox_cfg)

    server_cfg = document.get("server") if type(document.get("server")) is dict else {}
    # cors-check-b: exact dict only -- evil dict get hooks.
    cors_cfg = server_cfg.get("cors") if type(server_cfg.get("cors")) is dict else {}
    # cors-check-d/e: a shadow Server/CORS section was
    # ignored and the explicit restriction widened back to
    # shipped defaults (localhost origins, token headers,
    # credentials on); shadow section reads explicit-empty,
    # fail closed.  An explicit non-dict server/cors
    # section (``cors: false``) and an unknown key inside
    # the closed cors set (``allow_origin`` singular) are
    # the same explicit garbage -- never defaults.
    if _cors_shadow_key(document, "server") or \
            _cors_shadow_key(server_cfg, "cors") or \
            ("server" in document
             and type(document.get("server")) is not dict) or \
            ("cors" in server_cfg
             and type(server_cfg.get("cors")) is not dict) or \
            _cors_unknown_key(cors_cfg):
        cors_cfg = {
            "enabled": False, "allow_origins": [],
            "allow_methods": [], "allow_headers": [],
            "allow_credentials": False, "max_age": 0,
        }
    rate_cfg = (
        server_cfg.get("rate_limit")
        if isinstance(server_cfg.get("rate_limit"), dict)
        else {}
    )
    limits_cfg = (
        server_cfg.get("limits") if isinstance(server_cfg.get("limits"), dict) else {}
    )

    raw_origins = os.environ.get(CORS_ORIGINS_ENV)
    # cors-check-c/d: explicitly configured origins that all
    # filter out must not widen back to localhost defaults;
    # a shadow allow-origins key is explicit too (value
    # withheld by cors_value, fail closed empty).  OWS
    # padding only -- shadow-whitespace padding must reach
    # the origin authority unswallowed (origin-check-c).
    origins_explicit, origins_value = _cors_entry(
        cors_cfg, "allow_origins")
    cors_origins_explicit = bool(raw_origins) or origins_explicit
    if raw_origins:
        # cors-check-e: no raw split cap -- 10001 junk
        # entries hid a trailing "*" from the production
        # startup refusal; normalize prescreens junk rows.
        raw_origin_items = [
            item.strip(" \t")
            for item in raw_origins.split(",")
            if item.strip(" \t")]
    else:
        raw_origin_items = origins_value
    production = environment == "production"
    # CORS 条目判定归 cors_value：归一浏览器序列化形
    # （大写 host/默认端口/尾随斜杠配置了却永不命中），
    # null/path/userinfo/垃圾不入名单（null 带凭据可读）。
    # 通配 * 永不入名单：production 保留标记供启动拒绝，
    # 非生产丢弃——Starlette 对 * + credentials 会反射
    # 任意 Origin，默认 development 同样危险。
    allow_origins, cors_wildcard = _normalize_cors_origins(
        raw_origin_items)
    if cors_wildcard and production:
        allow_origins = ["*"]
    elif cors_wildcard:
        logger.warning(
            "CORS allow_origins='*' 已丢弃：通配 + 凭据会反射"
            "任意来源，请显式列出前端域名")

    # 接口文档（/docs、/redoc、/openapi.json）是完整的路由与参数侦察面。
    # 默认按生产处理：没有**显式**开发开关时一律关闭。显式开关有两种：
    #   * APP_ENV=development / testing（环境变量显式声明）；
    #   * JARVIS_HTTP_DOCS=1（单独临时打开，不改变其他运行配置）。
    # 未设置 APP_ENV 时即使 config/default.yaml 写着 development，也不开会话
    # —— 安装版与源码直跑都默认关闭。
    # flag-check-b: canonical switch word -- a shadow
    # explicit "false" must not fall through to dev-env
    # docs-on; shadow true/false read as themselves.
    from ..common.env_parse import truthy_in

    explicit_env = os.environ.get("APP_ENV") or ""
    raw_docs = os.environ.get("JARVIS_HTTP_DOCS") or ""
    if truthy_in(raw_docs, {"1", "true", "yes", "on"}):
        http_docs = True
    elif truthy_in(raw_docs, {"0", "false", "no", "off"}):
        http_docs = False
    else:
        http_docs = truthy_in(
            explicit_env, {"development", "testing"})
    http_docs = bool(http_docs and not production)

    if not allow_origins:
        if production:
            # 生产不注入 localhost 开发来源：同源部署根本不需要 CORS，
            # 跨域部署则必须显式列名单（宁可跨域不可用，也不下发开发白名单）。
            logger.warning(
                "No server.cors.allow_origins configured in production; "
                "cross-origin consoles will be refused (same-origin is unaffected)"
            )
        elif cors_origins_explicit:
            logger.warning(
                "Configured server.cors.allow_origins all invalid; "
                "cross-origin consoles will be refused "
                "(not widening to localhost defaults)"
            )
        else:
            logger.warning(
                "No server.cors.allow_origins configured; falling back to localhost "
                "development origins (%s)", ", ".join(_CORS_DEFAULT_ORIGINS),
            )
            allow_origins = list(_CORS_DEFAULT_ORIGINS)

    if production:
        # 生产即便配置文件里残留开发来源，也不把它们下发给浏览器。
        # 回环判定归 loopback 唯一权威：mapped ::ffff:7f00:1 /
        # 127.0.0.2 / localhost. 同样是回环，不只认三字面量。
        allow_origins = [
            origin
            for origin in allow_origins
            if not _is_loopback_address(_origin_hostname(origin))
        ]

    listen = (
        os.environ.get("JARVIS_LISTEN_HOST") or os.environ.get("HOST") or ""
    ).strip().lower()
    # CORS max_age 判定归 cors_value 唯一权威（exact 类型，
    # evil int/str 钩子不绕界、不造数字串）。
    # cors-check-d: shadow max-age is explicit zero, never
    # the shipped 600 widening the preflight cache.
    max_age_explicit, max_age_value = _cors_entry(
        cors_cfg, "max_age")
    cors_max_age = _cors_max_age(max_age_value) \
        if max_age_value is not None else (
            0 if max_age_explicit else _cors_max_age(None))
    # cors-check-c/d: explicitly configured methods/headers
    # that all filter out stay empty -- widening back to the
    # shipped defaults (incl. Authorization/token headers)
    # would silently undo the operator's restriction; a
    # shadow allow-methods/allow-headers key is explicit too.
    methods_explicit, methods_value = _cors_entry(
        cors_cfg, "allow_methods")
    cors_methods = _normalize_cors_methods(methods_value)
    if not cors_methods and not methods_explicit:
        cors_methods = ["GET", "POST", "PUT", "PATCH",
                        "DELETE", "OPTIONS"]
    headers_explicit, headers_value = _cors_entry(
        cors_cfg, "allow_headers")
    cors_headers = _normalize_cors_headers(headers_value)
    if not cors_headers and not headers_explicit:
        cors_headers = [
            "Authorization",
            "Content-Type",
            "X-Request-Id",
            "X-Jarvis-Token",
            "X-Jarvis-View-As",
            "X-Liuhao-Token",  # 旧头回退：已安装旧控制台仍发
            "X-Liuhao-View-As",  # 旧头回退
            # 桌面端一次性证明（取恢复码 / 重置密码各一枚）
            "X-Jarvis-Local-Proof",
            "X-Jarvis-Reset-Proof",
        ]
    return {
        "environment": environment,
        "production": production,
        "http_docs": http_docs,
        # 插件配置切片（R5-10）：dir / auto_start /
        # sandbox{enabled, timeout_seconds}，非法值已归一化并记日志。
        "plugins": plugins,
        # Host 头白名单（防 DNS rebinding）；不含 ``*``。
        "trusted_hosts": resolve_trusted_hosts(allow_origins, production),
        # 显式对外绑 0.0.0.0 时无法枚举"所有可达域名"，但 IP 字面量访问必须
        # 放行（容器/局域网都靠 IP 访问）。DNS rebinding 用的是域名，所以放行
        # IP 字面量不会削弱这道闸；域名仍需进白名单（JARVIS_TRUSTED_HOSTS）。
        "host_guard_allow_ip_literals": listen in ("0.0.0.0", "::", "[::]", "*"),
        "cors": {
            "enabled": _cors_flag(cors_cfg, "enabled", True),
            "allow_origins": allow_origins,
            # 容器判定：裸字符串是一个条目，不逐字拆。
            "allow_methods": cors_methods,
            "allow_headers": cors_headers,
            "allow_credentials": _cors_flag(cors_cfg, "allow_credentials", True),
            "max_age": cors_max_age,
        },
        # 真正挂到 ASGI 的限流面。默认只覆盖 chat / goals：这两个面成本高、
        # 且是写操作集中区；其它路由要加需显式写进配置（避免"全局限流"
        # 突然把健康探针/指标采集也卡住）。
        "rate_limit": {
            "enabled": parse_bool(rate_cfg.get("enabled", True), True),
            "paths": _string_items(rate_cfg.get("paths")) or ["/v1/chat", "/v1/goals"],
        },
        # 请求体上限与全局单 IP 限流。此前 ``server.limits.*`` 只存在于
        # YAML，没有任何代码读取；现在由 BodyLimitMiddleware /
        # GlobalRateLimitMiddleware 真正执行。
        # 尺寸判定唯一权威：坏值（负/NaN/inf/bool）落 shipped
        # 默认上限，绝不落 0=无限；显式 0 仍是关闭上限的 opt-out。
        "limits": {
            "max_body_bytes": _size_or_default(
                (limits_cfg or {}).get("max_body_bytes"), 10 * 1024 * 1024
            ),
            "max_upload_bytes": _size_or_default(
                (limits_cfg or {}).get("max_upload_bytes"), 50 * 1024 * 1024
            ),
            "max_backup_bytes": _size_or_default(
                (limits_cfg or {}).get("max_backup_bytes"), 256 * 1024 * 1024
            ),
            "rate_limit_per_minute": _rate_limit_per_minute(
                (limits_cfg or {}).get("rate_limit_per_minute")
            ),
        },
        # proxy-check: bare string is one entry (never per-character),
        # non-string items dropped, never str()-ified into networks.
        # proxy-check-b: exact bounded entries via throttle_value
        # (bare string one entry, subclass iteration never runs).
        "trusted_proxies": list(_judged_trusted_proxies(
            server_cfg.get("trusted_proxies"))),
        # ``idle_seconds`` 由 ``__main__.py`` 映射为 uvicorn 的
        # ``timeout_keep_alive``（真实生效）；``read_seconds/write_seconds``
        # 是套接字级 deadline，uvicorn 不提供对应参数，启动时会显式告警
        # “未在应用层启用”，不允许静默装作已生效。
        "timeouts": dict(server_cfg.get("timeouts") or {}),
    }


def uvicorn_timeout_kwargs(runtime: Dict[str, Any]) -> Dict[str, Any]:
    """Map ``server.timeouts`` onto uvicorn kwargs that actually exist.

    ``idle_seconds`` is the keep-alive/idle socket timeout and maps onto
    ``timeout_keep_alive`` — implemented, not decorative. ``read_seconds`` /
    ``write_seconds`` are per-socket read/write deadlines that uvicorn does not
    expose as options; they must be configured at the reverse proxy or socket
    layer. :func:`unenforced_timeouts` names them so startup can say so out
    loud instead of leaving them looking active.
    """
    # timeout-check-b: non-dict timeouts crashed .get(); idle
    # inf crashed int() at startup; huge/bool read as keep-alive.
    # Judged via timeout_value, garbage reads unconfigured.
    from ..common.timeout_value import timeout_seconds_or_none

    timeouts = runtime.get("timeouts") if isinstance(runtime, dict) else None
    if not isinstance(timeouts, dict):
        timeouts = {}
    kwargs: Dict[str, Any] = {}
    idle = timeout_seconds_or_none(
        timeouts.get("idle_seconds"), high=86400.0)
    if idle is not None:
        kwargs["timeout_keep_alive"] = max(1, int(idle))
    return kwargs


def unenforced_timeouts(runtime: Dict[str, Any]) -> list:
    """``server.timeouts.*`` keys configured but not enforceable in-app."""
    timeouts = runtime.get("timeouts") if isinstance(runtime, dict) else None
    if not isinstance(timeouts, dict):
        return []
    return [name for name in ("read_seconds", "write_seconds") if timeouts.get(name)]


#: 写方法/安全方法跨站判定归 csrf_value 唯一权威
#: （csrf-check），此处不再留第二份方法表。


class OverloadGuardMiddleware:
    """满载快速失败闸（D-1）。

    慢模型调用会把 anyio 的 40 个同步 token 占满，此时新来的同步请求只能无限
    排队：客户端看到的是"卡住"，而不是"忙"。本中间件在请求进入业务线程池
    **之前**计数，超过 ``max_in_flight`` 立刻返回 503 + 中文原因 + Retry-After，
    让调用方（控制台/探针/客户端）在一秒内拿到确定答复，而不是陪跑几十分钟。

    探针（``/v1/health``、``/v1/ready``、``/v1/metrics``、``/v1/metrics/prometheus``）
    永不参与计数：它们要么是纯内存路径，要么在独立探针线程池里跑并自带超时，
    满载时仍能如实回答"服务还活着"。

    FULLMARKS Phase 2（负载 shedding）：旧行为对除探针外的**全部**路径一律
    503，审批决定同样会被挡住。现在经 ``LoadShedder``（``load_shed.py``）
    分流——关键路径（探针 + 审批决定类 POST）**不计入在途、不被 cap 挡**，
    满载时仍 200；非关键路径（后台导出、审计查询/导出、统计、聊天等）在
    三路信号（并发 / 导出池队列深度 / RSS）任一超阈时显性 503
    （``load_shed`` 体 + ``Retry-After`` + ``X-Jarvis-Load-Shed``），
    负载回落后自动恢复。审计"写"是内部 checkpointer 写库，不走 HTTP，
    不受 shedding 影响。
    """

    EXEMPT_PATHS = frozenset(
        {"/v1/health", "/v1/ready", "/v1/metrics", "/v1/metrics/prometheus"}
    )

    def __init__(self, app, max_in_flight: int = 150, shedder=None):
        self.app = app
        from ..common.limit_value import clamped_limit
        self.max_in_flight = clamped_limit(max_in_flight, default=150, high=10000)
        self._in_flight = 0
        self._lock = threading.Lock()
        # 未传 shedder 时按环境变量建默认实例（测试直接构造时亦可用）；
        # 生产接线在 create_app 里传已接导出池 pending 的单例。
        if shedder is None:
            from .load_shed import get_load_shedder

            shedder = get_load_shedder()
        self.shedder = shedder

    async def __call__(self, scope, receive, send):
        # gateway-check c: garbage scope/path/method shapes pass
        # through judged (unhashable path used to crash the guard).
        from ..common.gateway_value import method_label, path_label, scope_or_none

        judged_scope = scope_or_none(scope)
        if judged_scope is None or judged_scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        judged_path = path_label(judged_scope.get("path"))
        judged_method = method_label(judged_scope.get("method"))
        if judged_path in self.EXEMPT_PATHS or judged_method == "OPTIONS":
            await self.app(scope, receive, send)
            return

        # 真实请求活跃打点（探针已在上面豁免）：后台预热靠它判定
        # 空闲窗，用户在用时不启动/不续跑重导入（H片F）。
        _get_request_activity().note()

        # 关键路径（审批决定类 POST）：不计入在途、不被任何 cap/shed 挡。
        from .load_shed import classify, shed_response_body

        path = judged_path
        method = judged_method or "GET"
        if classify(path, method) == "critical":
            await self.app(scope, receive, send)
            return

        # 非关键路径：先同步在途数，再跑 shed 判定（三信号任一超阈即 shed）。
        # gateway-check c: a crashing/garbage shedder must neither
        # 500 the request nor fake a shed; the in-flight cap below
        # still guards. Verdict/retry shapes judged in gateway_value.
        from ..common.gateway_value import retry_after_seconds, shed_verdict

        try:
            with self._lock:
                self.shedder.set_in_flight(self._in_flight)
            shed, shed_reason = shed_verdict(
                self.shedder.should_shed(path, method))
        except Exception:  # noqa: BLE001 - shedder fault reads no-shed
            shed, shed_reason = (False, "unknown")
        retry_after = retry_after_seconds(
            getattr(self.shedder, "retry_after", None))
        if shed:
            import json

            body = json.dumps(
                shed_response_body(
                    shed_reason or "in_flight",
                    retry_after,
                    self.max_in_flight,
                ),
                ensure_ascii=False,
            ).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": 503,
                    "headers": [
                        (b"content-type", b"application/json; charset=utf-8"),
                        (
                            b"retry-after",
                            str(retry_after).encode("ascii"),
                        ),
                        (b"x-jarvis-load-shed", b"1"),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        with self._lock:
            over = self._in_flight >= self.max_in_flight
            if not over:
                self._in_flight += 1
        if over:
            import json

            body = json.dumps(
                {
                    "status": "busy",
                    "status_label": "繁忙",
                    "reason": "too_many_in_flight",
                    "user_message": (
                        "系统繁忙：当前在途请求已达上限，请求未被排队，"
                        "请 1 秒后重试。服务本身仍在运行。"
                    ),
                    "max_in_flight": self.max_in_flight,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": 503,
                    "headers": [
                        (b"content-type", b"application/json; charset=utf-8"),
                        (b"retry-after", b"1"),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        try:
            await self.app(scope, receive, send)
        finally:
            with self._lock:
                self._in_flight -= 1


#: 计入"用户请求错误率"之外的探针/运维面（``record_request(is_probe=True)``）。
#: 这些端点的 503 意思是"服务正忙于回答探针"，不是"用户请求失败"；混入
#: ``error_rate_percent`` 会造出假 CRITICAL（实测 50.0% / 25.0%）。
#: Prometheus 的 ``http_requests_total`` 仍按 endpoint 记录，探针失败不会被静音。
PROBE_ONLY_PATHS = frozenset(
    OverloadGuardMiddleware.EXEMPT_PATHS
    | {"/v1/ready/subsystems", "/v1/production/preflight"}
)


class LoopStallWatchdog:
    """事件循环停滞看门狗（D-1 取证与告警）。

    它不修复任何东西，只保证"僵死"不再无声：事件循环超过 ``threshold`` 秒
    没有心跳，就写一条 ERROR，并在前 ``max_dumps`` 次附上全线程栈
    （``faulthandler`` 从看门狗线程直接调用，不需要信号，也不会被卡住的
    事件循环阻塞）。栈写进 stderr，也就是网关日志——下次长跑再僵死时，
    日志里直接有"谁占着事件循环"。
    """

    def __init__(self, threshold: float = 15.0, max_dumps: int = 3):
        # 判定归 heartbeat_value：inf 阈值等于关停滞检测、容器崩看护线程。
        from src.common.heartbeat_value import (
            stall_max_dumps, stall_threshold_seconds)
        self.threshold = stall_threshold_seconds(threshold)
        self.max_dumps = stall_max_dumps(max_dumps)
        self._beat = time.monotonic()
        # FULLMARKS Phase 4：与 monotonic 心跳同源的墙钟时间戳，供
        # /v1/metrics 的 watchdog 段读取（看护心跳时间）。进程刚起、尚未
        # 跑过第一次心跳时为 None，调用方据此报未知态，绝不编一个时间。
        self._beat_wall: float | None = None
        self._stop = threading.Event()
        self._thread = None
        self._task = None

    async def _heartbeat(self) -> None:
        import asyncio

        while not self._stop.is_set():
            self._beat = time.monotonic()
            self._beat_wall = time.time()
            await asyncio.sleep(0.5)

    def last_heartbeat(self) -> dict:
        """看护心跳快照：墙钟时间 + 距今秒数；未起跳时两者皆为 None。"""
        from src.common.heartbeat_value import heartbeat_wall_or_none
        wall = heartbeat_wall_or_none(self._beat_wall)
        if wall is None:
            return {
                "last_heartbeat_at": None,
                "last_heartbeat_age_seconds": None,
                "status": "unknown",
            }
        age = max(0.0, time.time() - wall)
        return {
            "last_heartbeat_at": time.strftime(
                "%Y-%m-%dT%H:%M:%S", time.localtime(wall)
            ),
            "last_heartbeat_age_seconds": round(age, 1),
            # 心跳停跳超过阈值即视为停滞（与 _watch 的判定同一阈值）。
            "status": "stalled" if age >= self.threshold else "ok",
        }

    @staticmethod
    def _dump_redacted() -> None:
        """取一次全线程栈并走脱敏 logging 通道写出（R4 F-REDAC）。

        ``faulthandler.dump_traceback`` 原样直写 stderr 会把完整本地路径
        （含 OS 用户名）打进原始 stdout 日志（#28-3：3 次转储 232 行），
        绕过只覆盖 logging 管道的脱敏。``faulthandler`` 要求真文件描述符，
        ``io.StringIO`` 不可用；改用创建即取消链接的临时文件
        （``TemporaryFile``，盘上无路径、进程结束即消失），读回后用
        ``redact_log_text`` 折叠全部绝对路径，再经 ``logger.error`` 写出
        —— 日志里只剩 ``<本地路径>/文件名``，与结构化日志同一口径。
        诊断或脱敏任一步失败都不让原始栈外泄，也不拖垮看门狗。
        """
        try:
            import faulthandler
            import tempfile

            from src.common.redaction import redact_log_text

            with tempfile.TemporaryFile(
                mode="w+", encoding="utf-8", errors="replace"
            ) as tmp:
                faulthandler.dump_traceback(file=tmp, all_threads=True)
                tmp.seek(0)
                raw = tmp.read()
        except Exception:  # pragma: no cover - 诊断失败不能拖垮看门狗
            return
        try:
            redacted = redact_log_text(raw)
        except Exception:  # noqa: BLE001 - 脱敏失败也不让原始栈外泄
            redacted = "<线程栈已折叠：脱敏失败，未输出原始内容>"
        if redacted.strip():
            logger.error("事件循环停滞线程栈（已脱敏）：\n%s", redacted)

    def _watch(self) -> None:
        dumps = 0
        last_log = 0.0
        while not self._stop.wait(1.0):
            stalled = time.monotonic() - self._beat
            if stalled < self.threshold:
                continue
            if dumps < self.max_dumps:
                dumps += 1
                self._dump_redacted()
            now = time.monotonic()
            if now - last_log >= self.threshold:
                last_log = now
                logger.error(
                    "事件循环已停滞 %.1f 秒（阈值 %.0fs）：异步请求处理被"
                    "同步调用占住，见随后线程栈。",
                    stalled,
                    self.threshold,
                )
                # FULLMARKS Phase 4：崩溃前兆（事件循环停滞）是关键事件。
                try:
                    from ..logging_config import log_event

                    log_event(
                        logger, "loop.stalled",
                        f"事件循环已停滞 {stalled:.1f} 秒（阈值 {self.threshold:.0f}s）",
                        level=logging.ERROR,
                        stalled_seconds=round(stalled, 1),
                        threshold_seconds=float(self.threshold),
                    )
                except Exception:  # noqa: BLE001 - 事件失败不拖垮看门狗
                    pass

    def start(self) -> None:
        import asyncio

        if self._thread is not None and self._thread.is_alive():
            return
        # stop() 置位的事件必须清掉，否则重起后心跳/看护线程立刻
        # 退出却无人知（假运行，close-reopen2）。
        self._stop.clear()
        self._beat = time.monotonic()
        self._task = asyncio.get_running_loop().create_task(self._heartbeat())
        self._thread = threading.Thread(
            target=self._watch, name="jarvis-loop-watchdog", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            self._task = None
        self._thread = None


def install_nonblocking_worker_start() -> bool:
    """让 anyio 的同步工作线程"启动但不等待启动完成"（D-1 根治）。

    为什么必须这么做
    ----------------
    ``anyio`` 在**事件循环线程上**按需创建线程池工作线程，走的是
    ``threading.Thread.start()``，而其中 ``self._started.wait()`` **没有超时**。
    2026-11-07 的实测（`post30` 之后的 `rss8h`，见
    ``docs/operations/soak-report-2026-11-08.md`` §12.7）：宿主 CPU 100% 时，
    新线程在 bootstrap 阶段卡住不再推进，事件循环就**永久**停在
    ``Thread.start`` 里，``/v1/health``、``/v1/metrics``、``/v1/ready`` 全部
    停摆 967 秒以上，看门狗每 15 秒告警却无法自愈，只能重启。

    同一时刻 ``jarvis-diag`` 线程也卡在**同一行**（``ThreadingMixIn`` 也是
    每个连接 ``Thread.start``），诊断口因此失联 —— 这不是某一把业务锁，
    而是**进程级的"新线程跑不起来"**。既有线程照常运行（看门狗一直在写日志），
    所以也不是 GIL 饥饿。

    补丁做什么
    ----------
    只替换 anyio 自己的 ``WorkerThread.start``：线程照常创建、任务照常入队，
    唯独省掉"等新线程真正跑起来"这一步。这样即使线程创建停滞，最多是**触发
    它的那一个请求**拿不到结果（按满载策略由外层限流/超时收口），事件循环和
    探针接口继续工作 —— 从"整站僵死"降级为"个别变慢/503"。

    返回是否安装成功；任何失败只记日志，绝不阻断启动。
    """

    try:
        from anyio._backends import _asyncio as _anyio_asyncio
    except Exception:  # pragma: no cover - 依赖缺失时保持原行为
        logger.warning("anyio 线程池非阻塞启动补丁不可用（导入失败）", exc_info=True)
        return False

    worker_cls = getattr(_anyio_asyncio, "WorkerThread", None)
    if worker_cls is None:  # pragma: no cover - anyio 版本变化
        logger.warning("anyio WorkerThread 不存在，跳过非阻塞启动补丁")
        return False
    if getattr(worker_cls, "_jarvis_nonblocking_start", False):
        return True

    limbo_lock = getattr(threading, "_active_limbo_lock", None)
    limbo = getattr(threading, "_limbo", None)
    if limbo_lock is None or limbo is None:  # pragma: no cover - CPython 内部结构变化
        logger.warning("threading 内部结构缺失，跳过非阻塞启动补丁")
        return False

    def _start(self) -> None:  # type: ignore[no-untyped-def]
        if self._started.is_set():
            raise RuntimeError("threads can only be started once")
        with limbo_lock:
            limbo[self] = self
        try:
            _start_new_thread(self._bootstrap, ())
        except Exception:
            with limbo_lock:
                limbo.pop(self, None)
            raise

    worker_cls.start = _start
    worker_cls._jarvis_nonblocking_start = True
    logger.info("anyio 线程池已切换为“启动不阻塞事件循环”（D-1 护栏）")
    return True


async def warm_default_executor(count: int | None = None) -> int:
    """把事件循环**默认线程池**的线程在启动时就全部建好。

    为什么：``asyncio.to_thread`` / ``loop.run_in_executor(None, ...)`` 的线程也是
    "第一次 submit 才创建"，而创建发生在**事件循环线程**上，走的仍是
    ``threading.Thread.start()`` → ``self._started.wait()``。这与 §12.8 里 anyio
    的卡点是**同一个机制**：本仓库在异步端点里用 ``asyncio.to_thread`` 做文档
    解析（``src/api/routes/knowledge.py``），满载时同样可能把循环卡在建线程上。

    ``ThreadPoolExecutor`` 的线程数**不会超过** ``max_workers``：只要启动时（CPU
    空闲）把全部线程建满，运行期这条路径就再也不会新建线程。返回预建线程数；
    失败只记日志，不阻断启动。

    注意：不能只连续 submit 一组空任务 —— 空闲的 worker 会被复用
    （``_adjust_thread_count`` 的 ``_idle_semaphore``），线程数不会涨到 N。
    这里让 N 个任务都在栅栏上同时阻塞，迫使执行器真的建出 N 条线程，再一起放行。
    """
    try:
        import asyncio
        import threading

        loop = asyncio.get_running_loop()
        workers = max(1, int(count or min(32, (os.cpu_count() or 1) + 4)))
        gate = threading.Barrier(workers)

        def _hold() -> None:
            try:
                gate.wait(5.0)
            except threading.BrokenBarrierError:  # pragma: no cover - 线程被系统拒绝
                pass

        await asyncio.gather(
            *[loop.run_in_executor(None, _hold) for _ in range(workers)]
        )
        executor = getattr(loop, "_default_executor", None)
        return len(executor._threads) if executor is not None else workers
    except Exception:  # pragma: no cover - 预热失败不影响服务
        logger.warning("默认线程池预热失败（不影响启动）", exc_info=True)
        return 0


class HostGuardMiddleware:
    """Host 白名单 + 写请求 Origin 校验（纵深防御，纯 ASGI）。

    1) **Host**：只放行白名单里的主机名（去端口、大小写不敏感、支持 IPv6）。
       陌生 Host 返回 400。这是 DNS rebinding 的第一道闸：恶意域名解析到
       127.0.0.1 后，浏览器发来的请求就是 ``Host: evil.example.com``。
       WebSocket scope 同样过 Host 闸门（2026-11-14 D 组修复：A2a 把
       ``/v1/a2a/ws/status`` 挂进网关后，WS 路由不再是“不存在所以安全”；
       伪造 Host 的 WS 握手发 ``websocket.close`` 1008 拒绝，不到达内层应用。
       WS 握手 Origin 同样过闸（websocket-check：端点删除后
       _ws_viewer 无调用方，闸门不查则跨站直连握手 CSWSH；
       判定归 websocket_value，无 Origin 本机客户端靠令牌）。
    2) **Origin**：写方法若带 ``Origin`` 且与白名单**完整来源**（scheme +
       host + port）不完全一致，直接 403 并写安全日志。**不按主机名回落**：
       IP 字面量或同主机不同端口/协议都不是同源。不能只靠 CORS —— CORS 只
       限制"浏览器能不能读到响应"，一个被放行的简单请求其副作用在服务端
       已经发生（CSRF 的经典盲区）。
    """

    def __init__(
        self,
        app,
        allowed_hosts,
        allowed_origins=(),
        allow_ip_literals=False,
        loopback_port=None,
        lan_bind=False,
        lan_port=None,
    ):
        self.app = app
        # 裸字符串是一个条目（不逐字拆成单字母主机）；条目归一
        # 归 host_value（LocalHost:8080/[::1]:8080/localhost./
        # IDN 与请求 Host 同规范形），垃圾条目不入集。
        self.allowed_hosts = _allowed_host_set(allowed_hosts)
        # 只保留**完整** Origin；裸主机名/IP/``*`` 不会被当成来源白名单。
        self.allowed_origins = set()
        # 垃圾/重复前缀不藏真 origin（host-check-h）。
        for item in _string_items(allowed_origins, scan=10000,
                                  collect=10000):
            value = canonical_origin(item)
            if value:
                self.allowed_origins.add(value)
                if len(self.allowed_origins) >= 1000:
                    break
        self.allow_ip_literals = allow_ip_literals is True
        # 本次实际监听端口：仅用于"本机回环 + 同端口"这一条放行依据。
        self.loopback_port = _listen_port_or_none(loopback_port)
        # 对外绑定时的 LAN 来源：本机 IP + 实际端口（精确来源，不含 ``*``）。
        self.lan_bind = lan_bind is True
        self.lan_port = _listen_port_or_none(lan_port) if self.lan_bind else None
        self.lan_origins = lan_write_origins(self.lan_port)
        # 判定快照（host-check-e）：构造后篡改公开属性/evil set
        # __contains__ 恒真不得扩宽放行，读面只认快照。
        self._judged_hosts = frozenset(self.allowed_hosts)
        self._judged_origins = frozenset(self.allowed_origins)
        self._judged_ip_literals = self.allow_ip_literals
        self._judged_loopback_port = self.loopback_port
        self._judged_lan_bind = self.lan_bind
        self._judged_lan_port = self.lan_port
        self._judged_lan_origins = frozenset(self.lan_origins)

    def _host_allowed(self, host: str) -> bool:
        if host in self._judged_hosts:
            return True
        if not self._judged_ip_literals:
            return False
        # 未指定/组播 IP 不是真实访问目标，不因通配绑定放行。
        return _is_ip_literal_host(host)

    def _origin_allowed(self, origin: str, client_host: str = "") -> bool:
        """完整来源精确匹配；本机回环同端口来源额外放行。"""
        value = canonical_origin(origin)
        if value and value in self._judged_origins:
            return True
        return loopback_origin_allowed(origin, self._judged_loopback_port, client_host)

    def _same_origin_loopback_allowed(
        self, origin: str, raw_host: str, client_host: str,
        forwarded: bool = False,
    ) -> bool:
        """桌面壳同源写请求放行：Origin 与 Host 同为回环且同端口。

        真机故障（2026-12-14 创建账户 403）：放行只依赖启动时写入的
        ``JARVIS_LISTEN_PORT``，该值与实际监听端口不一致（或 app 在 env
        写入前已建好）时，本机控制台的写请求被误杀。同源判定改以请求
        本身为据：浏览器无法伪造 ``Origin``，跨站页面的 Origin 与 Host
        必然不同；再叠加 TCP 对端必须是回环，公网来源不放宽。

        Docker 部署例外（与 auth.local_session 同一 opt-in、同一残余
        风险口径）：prod compose 只绑宿主回环发布端口，容器内看到的
        对端是 docker 桥网关（RFC1918 私有）而非回环；显式开启
        ``JARVIS_LOCAL_SESSION_DOCKER_GATEWAY=1`` 且无转发头时，私有
        对端 + 回环 Origin/Host 同端口视为宿主本机直达。默认关；
        带 X-Forwarded-For/Forwarded（经反代）一律不走这条路。
        Deployed run 50828387688 的 console 403 即缺这一条：本机会话
        已放行、写请求 Origin 守卫仍误杀，工作台加载不出来。
        """
        # 判定归 origin_value 唯一权威（evil strip 钩子/容器
        # raw_host 不造回环 Host、不崩面；forwarded/docker
        # 开关 exact 判定）；env 读取留在本层。
        return _same_origin_loopback_value(
            origin, raw_host, client_host,
            forwarded=forwarded,
            docker_gateway_enabled=os.environ.get(
                "JARVIS_LOCAL_SESSION_DOCKER_GATEWAY", ""
            ).strip() == "1")

    def _lan_origin_allowed(self, origin: str, raw_host: str) -> bool:
        """对外绑定时，放行「本机 LAN IP + 实际端口」的同源写请求。

        两条依据，都是**完整来源**精确比对：

        1. 命中启动时枚举的本机局域网地址（``lan_write_origins``）；
        2. Origin 的主机与本次请求的 ``Host`` 完全一致、且是 IP 字面量、端口
           等于实际监听端口 —— 覆盖主机名解析枚举不到的多网卡/虚拟网卡。

        浏览器无法凭空伪造 ``Origin``（它就等于页面来源）；跨站页面带来的
        ``Origin`` 与 ``Host`` 必然不同，所以第 2 条不会把 ``*`` 放开。
        """
        if not self._judged_lan_bind or not self._judged_lan_port:
            return False
        value = canonical_origin(origin)
        if not value:
            return False
        if value in self._judged_lan_origins:
            return True
        host = hostname_of(raw_host)
        if not host or not _is_ip_literal(host):
            return False
        if _origin_hostname(origin) != host:
            return False
        # IPv6 主机重拼 Origin 须还原方括号，否则恒不相等、
        # LAN IPv6 同源写请求被误杀。
        authority = f"[{host}]" if ":" in host else host
        return value == canonical_origin(
            f"http://{authority}:{self._judged_lan_port}")

    async def __call__(self, scope, receive, send):
        if scope.get("type") not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        websocket = scope.get("type") == "websocket"
        # client 形状判定：只认 (host, port) 序列首项字符串，
        # 字典/字符串/垃圾读空（fail-closed 且拒绝日志不崩）。
        client = scope.get("client")
        client_host = (
            client[0] if isinstance(client, (tuple, list)) and client
            and isinstance(client[0], str) else ""
        )
        # 重复安全头冲突 fail-closed（HTTP 与 WS 同口径）：
        # Headers.get 先写胜出会静默吞掉冲突第二头，与
        # http_headers 权威多值冲突口径一致。转发身份头同查，
        # 否则冲突第二值被 get 异常吞掉读不在场。
        from ..common.http_headers import (
            FORWARDED_IDENTITY_HEADERS,
            HttpHeadersError,
            headers_from_asgi_scope,
            scope_header_conflicts,
        )
        from ..common.websocket_value import (
            WS_CONFLICT_HEADERS as _WS_CONFLICT_HEADERS,
            websocket_handshake_allowed,
        )

        conflicts = scope_header_conflicts(
            scope.get("headers"),
            ("host", "origin", "x-forwarded-for", "forwarded",
             "x-forwarded-host", "x-forwarded-proto",
             "x-forwarded-port", "sec-fetch-site",
             # bearer-check: 令牌头同查——重复 Authorization/
             # X-Jarvis-Token 不同值此前过闸，下游先写胜出与
             # 前置网关读法可不一致（令牌歧义）。
             "authorization", "x-jarvis-token", "x-liuhao-token",
             # csrf-check: 重复 Referer 冲突同查，无 Origin
             # 写闸读 Referer 判跨站，歧义头不直达。
             # referer-check: referrer 拼写同查同判。
             "referer", "referrer",
             "x-jarvis-metrics-token")
            + FORWARDED_IDENTITY_HEADERS
            + _WS_CONFLICT_HEADERS,
        )
        # 畸形头对走 http_headers 权威判定，拒绝不崩 500。
        headers = None
        if not conflicts:
            try:
                headers = headers_from_asgi_scope(scope.get("headers"))
            except HttpHeadersError:
                headers = None
        if conflicts or headers is None:
            logger.warning(
                "SECURITY_REJECTED reason=conflicting_headers method=%s "
                "path=%s client=%s",
                scope.get("method"), scope.get("path"), client_host,
            )
            if websocket:
                await send({"type": "websocket.close", "code": 1008})
            else:
                response = PlainTextResponse(
                    "Conflicting headers", status_code=400)
                await response(scope, receive, send)
            return
        raw_host = headers.get("host", "") or ""
        host = hostname_of(raw_host)
        if not host or not self._host_allowed(host):
            # WebSocket 伪造 Host 发 websocket.close 1008 拒绝，
            # 不到达内层应用；HTTP 400。
            logger.warning(
                "SECURITY_REJECTED reason=untrusted_host method=%s path=%s "
                "host=%r client=%s",
                "WS" if websocket else scope.get("method"),
                scope.get("path"), raw_host, client_host,
            )
            if websocket:
                await send({"type": "websocket.close", "code": 1008})
            else:
                response = PlainTextResponse(
                    "Invalid host header", status_code=400)
                await response(scope, receive, send)
            return
        if websocket:
            # WS 握手 Origin 闸（websocket-check）：带 Origin
            # 须同源或白名单/回环/LAN 放行，跨站/null 拒绝；
            # 无 Origin 本机客户端靠端点令牌，Sec-Fetch-Site
            # 明示 cross-site 例外 fail-closed。
            ws_origin = headers.get("origin")
            forwarded = bool(
                headers.get("x-forwarded-for")
                or headers.get("forwarded")
                or headers.get("x-forwarded-host")
                or headers.get("x-forwarded-proto")
                or headers.get("x-forwarded-port")
                or _forwarded_identity_present(headers))
            allowlisted = bool(ws_origin) and (
                self._origin_allowed(ws_origin, client_host)
                or self._same_origin_loopback_allowed(
                    ws_origin, raw_host, client_host,
                    forwarded=forwarded)
                or self._lan_origin_allowed(ws_origin, raw_host))
            if not websocket_handshake_allowed(
                ws_origin, raw_host,
                headers.get("sec-fetch-site"),
                allowlisted=allowlisted,
                referer=headers.get("referer"),
                referrer=headers.get("referrer"),
            ):
                logger.warning(
                    "SECURITY_REJECTED reason=cross_site_websocket "
                    "path=%s client=%s",
                    scope.get("path"), client_host,
                )
                await send({"type": "websocket.close", "code": 1008})
                return
            await self.app(scope, receive, send)
            return

        # method/Origin/Referer/Sec-Fetch 跨站写判定归
        # csrf_value 唯一权威（csrf-check：无 Origin 时
        # Referer 外站、Sec-Fetch same-site/影子拼写此前
        # 照写，网关从不读 Referer）；白名单/回环/LAN
        # 放行在此算好 exact bool 传入。
        from ..common.csrf_value import csrf_write_rejected

        raw_method = scope.get("method")
        method = raw_method.strip().upper() \
            if isinstance(raw_method, str) else ""
        origin = headers.get("origin")
        forwarded = bool(
            headers.get("x-forwarded-for")
            or headers.get("forwarded")
            or headers.get("x-forwarded-host")
            or headers.get("x-forwarded-proto")
            or headers.get("x-forwarded-port")
            or _forwarded_identity_present(headers))
        origin_allowlisted = bool(origin) and bool(
            self._origin_allowed(origin, client_host)
            or self._same_origin_loopback_allowed(
                origin, raw_host, client_host, forwarded=forwarded)
            or self._lan_origin_allowed(origin, raw_host))
        if csrf_write_rejected(
            raw_method, origin, headers.get("referer"),
            headers.get("sec-fetch-site"), raw_host,
            origin_allowlisted=origin_allowlisted,
            referrer=headers.get("referrer"),
        ):
            logger.warning(
                "SECURITY_REJECTED reason=cross_site_write method=%s path=%s "
                "origin=%r client=%s",
                method, scope.get("path"), origin, client_host,
            )
            response = JSONResponse(
                status_code=403,
                content={
                    "error": "origin_not_allowed",
                    "detail": "跨站写请求被拒绝：Origin 不在白名单内。",
                },
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


# ==================== Routers =============
# Health router —— 用 health.py 的真实实现，**不要**在这里另建一个同名 router。
#
# 这里曾经声明 ``health_router = APIRouter(prefix="/v1")`` 并在 lifespan 里挂两个
# trivial 端点（``{"status": "ok"}`` / ``{"status": "ready"}``）。由于名字相同，
# 看起来像"健康检查已接入"，实际上：
#   * health.py 的 router 从未被 include —— 整份真实实现（/v1/ready 的五项依赖
#     检查：api_key_manager / jwt_handler / rbac_manager / encryption_manager /
#     rate_limiter）是彻底不可达的死代码；
#   * 监控拿到的是一个无论子系统死活都回答 "ready" 的探针。
# 即"健康检查说谎"那一类缺陷的完整版。现在直接复用权威实现。
from .health import health_router  # noqa: E402

# API router (will include all service endpoints)
api_router = APIRouter(prefix="/v1", tags=["api"])


# ==================== Startup/Shutdown =============

def _enforce_startup_data_gate() -> None:
    """启动门禁：数据目录由更高 schema 版本写入时拒绝启动。

    为什么在 lifespan 的第一个动作：任何安全管理器、内核生命周期与后台
    预热都还没开始，拒绝时进程直接退出，不会留下半套初始化。判断本身
    兼容优先（标记缺失/损坏一律放行），见 ``src/upgrade/startup_guard.py``。
    """
    from ..logging_config import resolve_data_dir
    from ..upgrade.startup_guard import StartupDataBlocked, check_startup_data

    gate = check_startup_data(resolve_data_dir())
    if gate.message:
        print(gate.message, file=sys.stderr)
        logger.warning(gate.message)
    if not gate.ok:
        raise StartupDataBlocked(gate)


def _enforce_startup_migration() -> None:
    """启动自动迁移：主库落后 head 时先备份、迁移、验收，失败回滚并中止。

    为什么在门禁之前、lifespan 的第一个动作：任何存储/内核都还没打开
    主库，迁移失败才能干净回滚；门禁读的是 data-schema.json 标记，与
    alembic 修订是两套口径，迁移先行不冲突。已在 head / 全新安装时
    零动作放行。实现与口径见 ``src/upgrade/startup_migration.py``
    （S3-1 立规 docs/UPGRADE-MIGRATION-ROLLBACK.md）。
    """
    from ..logging_config import resolve_data_dir
    from ..upgrade.startup_migration import (
        StartupMigrationBlocked,
        ensure_data_migrated,
    )

    try:
        outcome = ensure_data_migrated(resolve_data_dir())
    except StartupMigrationBlocked as exc:
        print(str(exc), file=sys.stderr)
        logger.error(str(exc))
        raise
    if outcome.action == "migrated" or outcome.action == "unversioned_migrated":
        logger.info(
            "启动迁移完成：%s -> %s（备份 %s）",
            outcome.from_revision, outcome.to_revision, outcome.backup_dir,
        )


def _scheduler_retry_budget_seconds() -> float:
    """排程器握手耗尽后换新实例重试的总预算（秒）。

    R6 Fix-S：默认 300s。单次 ``start()`` 本身最多 3 次 × 15s 握手预算，
    预算内循环阻塞解除即成功，不必重拉网关。``JARVIS_SCHEDULER_RETRY_S``
    可覆盖（0 = 不重试，保持 R4 行为：一次失败即报 unhealthy）。
    """
    return env_clamped_float("JARVIS_SCHEDULER_RETRY_S", 300.0, 0.0,
                             logger=logger)


def _scheduler_retry_pause_seconds() -> float:
    """两次重试启动之间的等待（秒），默认 5s。``JARVIS_SCHEDULER_RETRY_PAUSE_S`` 可覆盖。"""
    return env_clamped_float("JARVIS_SCHEDULER_RETRY_PAUSE_S", 5.0, 0.0,
                             logger=logger)


def _start_scheduler_with_retry(
    *,
    loop: asyncio.AbstractEventLoop,
    stop_event: threading.Event,
    retry_budget_s: float = 300.0,
    retry_pause_s: float = 5.0,
    host_factory=None,
    on_retry=None,
    clock=time.monotonic,
    sleep=time.sleep,
):
    """换新实例重试排程器启动，直到跑起来 / 让位 / 真失败 / 预算耗尽 / 关停。

    返回 ``(host, outcome)``：outcome 为 running（已托管）/ yield（按配置
    不托管或另一进程在跑，不是故障）/ failed（真失败或预算耗尽，host 带
    start_error）/ stopped（关停信号已置位）。

    只重试握手耗尽（``handshake_exhausted``，事件循环一时繁忙）：配置无
    效、构建失败、锁异常等真失败一次即返，不烧预算。每次重试都用全新
    ``HostedLocalScheduler`` 实例 -- 旧实例的锁已释放、task 已取消，
    复用它只会把旧失败带回来。``on_retry`` 在每次重试等待前回调
    ``on_retry(attempt, elapsed_s)``，供调用方延长 ready 的启动截止时间。
    """
    # schedule-check-d: inf budget/negative pause/handshake
    # "false" looped forever. Judged params, flag only true True.
    from src.common.scheduler_value import (
        MAX_RETRY_BUDGET, MAX_RETRY_PAUSE, retry_seconds)

    retry_budget_s = retry_seconds(retry_budget_s, 300.0, MAX_RETRY_BUDGET)
    retry_pause_s = retry_seconds(retry_pause_s, 5.0, MAX_RETRY_PAUSE)
    if host_factory is None:
        from ..tasks.scheduler_host import HostedLocalScheduler

        host_factory = HostedLocalScheduler
    started_at = clock()
    attempt = 0
    while True:
        attempt += 1
        host = host_factory()
        try:
            ok = host.start(loop=loop)
        except Exception:  # noqa: BLE001 - start() 自身异常按真失败处理
            logger.exception("本地排程器启动异常（第 %d 次尝试）", attempt)
            return host, "failed"
        if ok:
            if attempt > 1:
                logger.warning("本地排程器第 %d 次尝试后启动成功", attempt)
            return host, "running"
        if not isinstance(getattr(host, "start_error", None), str) \
                or not host.start_error:
            return host, "yield"
        if getattr(host, "handshake_exhausted", False) is not True:
            return host, "failed"
        elapsed = clock() - started_at
        if stop_event.is_set():
            return host, "stopped"
        if elapsed + retry_pause_s >= retry_budget_s:
            logger.warning(
                "本地排程器重试预算耗尽（%.0f 秒，第 %d 次尝试仍握手失败）：%s",
                elapsed,
                attempt,
                host.start_error,
            )
            return host, "failed"
        logger.warning(
            "本地排程器第 %d 次启动因事件循环繁忙未完成（%s），%.0f 秒后用全新实例重试"
            "（重试预算剩余 %.0f 秒）",
            attempt,
            host.start_error,
            retry_pause_s,
            retry_budget_s - elapsed,
        )
        if on_retry is not None:
            on_retry(attempt, elapsed)
        sleep(retry_pause_s)
        if stop_event.is_set():
            return host, "stopped"


def _lazy_routes_enabled() -> bool:
    # 直读环境变量：env_flag 走 sidecar 判定，sidecar 未起时 fail-closed
    # 会让冷启动开关永不生效（2026-12-29 实测）。
    return os.environ.get(
        "JARVIS_LAZY_ROUTES", "").strip().lower() in ("1", "true", "yes", "on")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management for the gateway."""

    # Paperclip drain 闸 startup 开闸：同进程重启/测试多实例防上次
    # shutdown 关闸残留，yield 前先开；失败只记日志不阻断启动。
    try:
        from ..integrations.paperclip.task_dispatch import (
            open_process_run_admission,
        )

        open_process_run_admission()
    except Exception:  # noqa: BLE001 - 开闸失败不阻断启动
        logger.warning("dispatch admission open failed", exc_info=True)

    # 先把数据升到当前版本，再把"能不能读这份数据"定下来，最后谈初始化。
    _enforce_startup_migration()
    _enforce_startup_data_gate()

    # 冷启动改进（2026-12-29，228s 健康实测）：下面五组回填/清扫全部
    # 幂等且失败不阻断启动，却在 lifespan yield 前同步跑、堵住 health。
    # JARVIS_LAZY_ROUTES 开时移后台线程，健康先活；默认关行为不变。
    def _deferred_startup_backfills() -> None:
        # 身份回填启动迁移：employee/技能绑定/任务台账/org 四个
        # backfill + team/budget/memory 收敛，全部幂等、有变更才
        # 备份、单步失败不阻断启动（旧兼容读路径仍在，下次重试）。
        try:
            from ..workbench.identity_startup import run_identity_backfills

            # 成功 INFO 由 run_identity_backfills 函数内单点打（计数/
            # 耗时，o-observ），此处不重复打行。
            run_identity_backfills()
        except Exception:  # noqa: BLE001 - 回填失败不阻断启动
            logger.warning("identity backfill startup migration failed", exc_info=True)

        # 草稿 shingle 存量回填：旧草稿（有指纹、无 shingle）指纹锚定
        # 补 shingle，改写同证据 linking 对存量同样生效。幂等、有变更
        # 才备份、失败自动回滚且不阻断启动（下次启动重试）；
        # JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL=0 可关。草稿 auto flag
        # 默认关口径不变——回填不产草稿、不建卡、不改审核态。
        try:
            from .skill_draft_auto import backfill_evidence_shingles

            # 成功 INFO 由 backfill_evidence_shingles 函数内单点打
            # （只记计数/耗时，不记备份全路径，o-observ）。
            _shingle_result = backfill_evidence_shingles()
            if _shingle_result.get("error"):
                logger.warning(
                    "草稿 shingle 存量回填失败已回滚：%s",
                    _shingle_result["error"],
                )
        except Exception:  # noqa: BLE001 - 回填失败不阻断启动
            logger.warning(
                "skill draft shingle backfill startup failed", exc_info=True)

        # 有界清扫上一次进程被强杀 / 断电后留在临时目录里的自产产物（升级暂存、
        # 自检沙箱、恢复 staging、提醒脚本）。只认本程序命名模式 + pid 已退出 +
        # 超过保留期；失败只记 debug，绝不阻断启动。
        try:
            from ..common.temp_sweep import run_startup_temp_sweep

            run_startup_temp_sweep()
        except Exception:  # noqa: BLE001 - 清扫失败不影响启动
            logger.debug("启动临时产物清扫跳过", exc_info=True)

        # claim 后台 sweeper 启动装配：网关零流量也定期回收崩溃残留
        # 过期 claimed + 终态行保留清理，不等首个权限/vault 请求
        # 触发 get_service。失败只记类型不阻断启动（懒对账兜底）。
        try:
            from .permission_center_api import get_service as _pc_service

            _pc_service()
        except Exception as _exc:  # noqa: BLE001 - 不阻断启动
            logger.warning(
                "claim sweeper startup assembly failed: %s",
                type(_exc).__name__)

        # 回填备份保留清理（n-retention）：备份只由上方启动回填
        # 产生，故挂同一启动装配入口（不另起定时器；审计表清理
        # 在 claim sweeper 周期内）。默认保留 90 天/每组最多 5
        # 份，最新一份与 7 天宽限内永不删；清理记审计留痕
        # （只记 basename/理由/参数）。失败只记类型不阻断启动。
        try:
            from ..workbench.identity_startup import (
                run_backfill_backup_retention,
            )

            # 成功 INFO 由 run_backfill_backup_retention 函数内单点
            # 打（计数/理由/参数/耗时，o-observ），此处只记审计。
            _backup_result = run_backfill_backup_retention()
            if _backup_result.get("purged"):
                try:
                    from .permission_center_api import (
                        get_service as _audit_service,
                    )

                    _audit_service().record_backfill_backup_purge(
                        _backup_result["purged"],
                        _backup_result["retention_days"],
                        _backup_result["max_count"])
                except Exception as _exc:  # noqa: BLE001 - 留痕失败不阻断
                    logger.warning(
                        "backfill backup purge audit failed: %s",
                        type(_exc).__name__)
        except Exception as _exc:  # noqa: BLE001 - 不阻断启动
            logger.warning(
                "backfill backup retention failed: %s",
                type(_exc).__name__)

    if _lazy_routes_enabled():
        threading.Thread(
            target=_deferred_startup_backfills,
            name="jarvis-lazy-backfills", daemon=True).start()
    else:
        _deferred_startup_backfills()

    # Startup
    _startup_run_id = _startup_begin_run()
    logger.info("Starting Jarvis Gateway...")
    try:
        from ..build_info import build_info_line as _build_info_line

        logger.info("Jarvis build: %s", _build_info_line())
    except Exception:  # noqa: BLE001 - 构建信息日志失败不阻断启动
        logger.warning("构建信息读取失败（忽略）", exc_info=True)

    # D-1 护栏：必须在任何请求进入线程池之前装好。它只影响 anyio 的工作线程
    # 启动方式（不再在事件循环里无限等新线程跑起来），失败也不阻断启动。
    install_nonblocking_worker_start()

    # 探针线程池同样在启动时就建好全部线程，避免"第一个 /v1/health 请求"
    # 在事件循环里现场 Thread.start（与上面同一个卡点）。
    # health-next4(2026-12-29真测): lifespan入口段0.92-1.28s含探针池
    # 预热(循环线程上4次Thread.start)+默认池barrier gather在yield前
    # await; 预热fail-open非门禁, lazy开时探针池进后台线程、默认池改
    # 任务不await, health先活(D-1补丁本身保持同步, 上面已装)。默认关
    # 同步/await不变。

    def _warm_probe_pool() -> None:
        try:
            from .health import warm_probe_pool

            warm_probe_pool()
        except Exception:  # pragma: no cover - 预热失败不影响服务
            logger.warning("探针线程池预热调用失败（忽略）", exc_info=True)

    if _lazy_routes_enabled():
        threading.Thread(
            target=_warm_probe_pool,
            name="jarvis-lazy-pool-warm", daemon=True).start()
        # 默认线程池同理：asyncio.to_thread（知识库文档解析）的线程若在
        # 满载时现场创建，会走同一个卡点。启动时建满，运行期就不再新建；
        # lazy下改任务后台建满，不在yield前await barrier。
        asyncio.get_running_loop().create_task(warm_default_executor())
        _startup_mark("线程池预热延后后台（lazy）")
    else:
        _warm_probe_pool()
        await warm_default_executor()
    _startup_mark("lifespan 启动开始")
    # 每次启动都是一份新的降级清单：上一次进程的失败不能污染 /v1/startup。
    try:
        from ..observability.boot_report import reset_degraded as _reset_degraded

        _reset_degraded()
    except Exception:  # noqa: BLE001
        pass

    # 196/legacy 运行时调用观察时钟：启动即建库写 observation_started_at，
    # 零登记面流量时观察窗也如实走动（惰性建库曾致时钟永不启动，
    # 2026-12-20 分片 A 审计）。fail-open，失败只告警不阻断启动。
    try:
        # holder 预载（CA③）：中间件只读 holder 入队，不内联 import。
        if not _preload_api_usage():
            logger.warning("api usage observation clock failed to start")
    except Exception:  # noqa: BLE001 - 观察绝不阻断启动
        logger.warning("api usage observation start failed", exc_info=True)

    # 后台重活空闲窗 gate（CA①）：插件激活与指标评估此前就绪前即起，
    # 与首屏/登录//ui2/ 同窗争导入锁/GIL（Windows L04 点火者）。
    # 现在与对话链预热共用同一空闲窗机制（首屏 grace + 最短推迟 +
    # 请求静默 + 封顶放行，参数单源模块级 _warmup_*），并串行等
    # 预热链收尾——同一时刻只有一条重导入链。关停即放弃（False）。
    # 事件先于插件/指标线程创建，后段复用同一对象（关停置位能唤醒）。
    # 每轮换新事件对象（见 _reset_lifespan_events）：同 app 二次
    # lifespan 时旧对象保持置位停住上一轮延后线程，本轮插件/
    # 指标/预热/排程器捕获本轮引用，首屏门按本轮首屏重新等。
    _lifespan_stop, _lifespan_first_screen = _reset_lifespan_events(app)

    def _wait_background_idle_window(stop_event, *, label: str) -> bool:
        _lower_bg_thread_priority()
        if not _warmup_deferral_enabled():
            return not stop_event.is_set()
        started = time.monotonic()
        grace_deadline = started + _warmup_grace_seconds()
        while not _lifespan_first_screen.is_set():
            if stop_event.is_set():
                return False
            remaining = grace_deadline - time.monotonic()
            if remaining <= 0:
                break
            stop_event.wait(min(0.25, remaining))
        if stop_event.wait(0.5):
            return False
        outcome = _wait_for_idle_window(
            _get_request_activity(),
            min_delay_seconds=_warmup_idle_delay_seconds(),
            quiet_seconds=_warmup_quiet_seconds(),
            max_defer_seconds=_warmup_max_defer_seconds(),
            stop_event=stop_event,
        )
        logger.info(
            "%s idle-window wait done: %s after %.1fs",
            label, outcome, time.monotonic() - started,
        )
        if outcome == "stopped" or stop_event.is_set():
            return False
        warm_thread = getattr(app.state, "chat_warmup_thread", None)
        if warm_thread is not None:
            # 串行化：等预热重导入链收尾再跑本链；超时放行（低优先级
            # + 让出兜底），预热卡死不能把插件/指标无限饿死。
            _wait_for_bg_thread(
                warm_thread,
                stop_event=stop_event,
                timeout_seconds=180.0 + _warmup_idle_delay_seconds(),
            )
        return not stop_event.is_set()

    # Initialize security managers
    from ..security.api_keys import get_api_key_manager as _get_key_mgr
    key_mgr = _get_key_mgr()
    logger.info(f"API Key Manager initialized: {key_mgr.get_key_stats()['total']} keys")

    # 惰性导入：security 包根不在顶层导入（见文件头注释，R2 冷启瘦身 #2）。
    from ..security import get_jwt_handler as _get_jwt_handler

    _get_jwt_handler()
    logger.info("JWT Handler initialized")

    # S3-4 GATE · D3：适配器类生产预注册自举。此前 29 个适配器类在
    # 生产代码中从未预注册，registry 货架实际不可达；启动时在此统一
    # 自举进全局单例。失败只记日志不阻断启动（适配器按需连接，注册
    # 失败时对应 key 在 create_and_register 会如实报 KeyError）。
    # health-next3(2026-12-29真测): 密钥/JWT/RBAC段+5.30s含本自举
    # (27适配器类发现导入链); fail-open非门禁, lazy开时等就绪事件
    # 后台跑(自举完成前create_and_register如实KeyError), 默认关同步不变。
    def _bootstrap_integrations() -> None:
        try:
            from ..integrations.registry import bootstrap_global_registry

            _booted = bootstrap_global_registry()
            logger.info(
                "Integration registry bootstrapped: %d adapter classes",
                len(_booted.discover_adapter_classes()),
            )
            _startup_mark("集成注册表自举完成")
        except Exception:  # noqa: BLE001 - 自举失败不阻断网关启动
            logger.warning("Integration registry bootstrap failed", exc_info=True)

    if _lazy_routes_enabled():
        def _deferred_integrations() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _bootstrap_integrations()

        threading.Thread(target=_deferred_integrations,
                         name="jarvis-lazy-integrations",
                         daemon=True).start()
        _startup_mark("集成注册表自举延后后台（lazy）")
    else:
        _bootstrap_integrations()

    # 2026-11-12: legacy RBACManager deleted (un-wired dead code; the
    # account-tree scope is the only authorization mainline). A leftover
    # on-disk rbac.json is ignored, never consulted; it is kept on disk
    # for one more major version so the Owner can confirm its removal.
    from ..common.data_paths import resolve_store_path as _resolve_store_path

    for _rbac_candidate in (
        Path(_resolve_store_path("rbac.json", Path.home() / ".jarvis" / "rbac.json")),
        Path.home() / ".jarvis" / "rbac.json",
    ):
        if _rbac_candidate.exists():
            logger.info("检测到未使用的 rbac.json，已忽略（旧 RBAC 未参与任何判定）: %s", _rbac_candidate)
            break

    # RBAC 主线就是账号树（2026-11-12 起，legacy RBACManager 已删，见上）：
    # 这里物化身份管理器并读一次账号根，确认授权主线可用，再打点。
    # 与就绪探针的 account_tree / rbac_manager 检查是同一调用；身份存储
    # 本身损坏时这里直接抛错导致启动失败——与后面“身份存储加载完成”
    # 处的原有行为一致，只是提前到密钥/JWT 初始化之后，让打点名副其实。
    from ..kernels.identity import get_identity_manager as _get_id_mgr

    _id_mgr = _get_id_mgr()
    _id_mgr.account_root()

    _startup_mark("密钥 / JWT / RBAC 初始化完成")

    # 主密钥文件 ACL 强校验（启动期，失败必须可见）：老装机留下的 master.key
    # 可能仍是继承 ACL（Users / CodexSandboxUsers 可读）。这里在密钥初始化之后
    # 做一次读检查，需要时自愈；失败登记 degraded，/v1/startup 与
    # evt=startup.degraded 同源可见，绝不静默 pass。
    try:
        from ..observability.boot_report import add_degraded as _add_degraded
        from ..security.encryption import ensure_master_key_permissions

        _acl_ok, _acl_state, _acl_path = ensure_master_key_permissions()
        if _acl_ok:
            if _acl_state == "tightened":
                logger.warning(
                    "主密钥文件 ACL 过宽，已自动收紧为仅当前用户：%s", _acl_path
                )
            else:
                logger.info("主密钥文件 ACL 校验通过（%s）：%s", _acl_state, _acl_path)
        else:
            _add_degraded(
                "master_key_acl",
                str(_acl_path or ""),
                f"master.key ACL 收紧后复核仍不通过（{_acl_state}），"
                "其他主体仍可读取",
                "degraded: 检查数据目录/文件是否只读或 ACL 不可写，"
                "以当前用户身份修复后重启；详见 /v1/startup.degraded",
            )
            logger.error(
                "MASTER KEY ACL CHECK FAILED -- %s 仍可被其他主体读取（%s）",
                _acl_path,
                _acl_state,
            )
    except Exception as _acl_exc:  # noqa: BLE001 - 校验失败必须登记，不能静默
        try:
            from ..observability.boot_report import add_degraded as _add_degraded

            _add_degraded(
                "master_key_acl",
                "",
                f"{type(_acl_exc).__name__}: {_acl_exc}",
                "degraded: 主密钥 ACL 无法校验；检查 pywin32 安装与"
                "数据目录可读性后重启",
            )
        except Exception:  # noqa: BLE001 - 登记失败也不能阻断启动
            pass
        logger.error("MASTER KEY ACL CHECK FAILED: %s", _acl_exc, exc_info=True)

    # 旧 .env 里的 AI_PROVIDER_* 配置迁移成一条可编辑模型记录（只做一次）。
    # 迁移不覆盖任何已有数据；失败只记日志，绝不阻断启动。
    # health-next3: 围栏段+3.71s含本迁移导入链; 增强能力非启动前置,
    # lazy开时等就绪事件后台跑, 默认关同步不变。
    def _migrate_legacy_model_config() -> None:
        try:
            from ..ai.model_config import migrate_env_config_to_store

            migrate_env_config_to_store()
            _startup_mark("旧模型配置迁移完成")
        except Exception:  # noqa: BLE001 - 迁移是增强能力，不是启动前置条件
            logger.warning("legacy model config migration failed", exc_info=True)

    if _lazy_routes_enabled():
        def _deferred_model_config() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _migrate_legacy_model_config()

        threading.Thread(target=_deferred_model_config,
                         name="jarvis-lazy-model-config",
                         daemon=True).start()
        _startup_mark("旧模型配置迁移延后后台（lazy）")
    else:
        _migrate_legacy_model_config()

    # UBX-005: install the production executor fence AND bind a process-wide
    # executor lease *before* any in-process kernel action runs (identity
    # seeding, kernel lifecycle init below). This is the boot wiring that makes
    # arming ``JARVIS_EXECUTOR_FENCE=on`` survivable: without the bound lease,
    # every fenced ``@kernel_action`` raised ``PolicyDeniedError`` at boot (the
    # old "0/24 checks, RC=1" crash) because bootstrap / service actions run with
    # no executor identity bound. Installing + binding here -- ahead of the first
    # fenced call -- guarantees the lease is valid against the REAL fence object
    # and lets legitimate in-process actions pass while every call is still
    # validated (token / expiry / liveness / epoch / replay / capability scope).
    try:
        from ..kernels.execution.fence import (
            attach_default_executor_fence,
            establish_process_executor_lease,
            executor_fence_armed,
            record_default_fence_failure,
            record_default_fence_success,
        )

        _fence = attach_default_executor_fence()
        record_default_fence_success()
        logger.info(
            "Executor fence installed (backend=%s, max_executors=%s)",
            os.environ.get("JARVIS_DISTRIBUTED_LEASE_BACKEND", "sqlite"),
            getattr(_fence.lease, "max_executors", None),
        )
        # Arm the gate only when the operator opted in (JARVIS_EXECUTOR_FENCE=on);
        # when armed, bind one stable lease so in-process actions satisfy the
        # default-DENY gate. The gate stays un-armed (pass-through) otherwise, so
        # the boot behaviour is byte-identical to before for operators who do not
        # set it.
        if executor_fence_armed():
            establish_process_executor_lease()
            logger.info(
                "Executor fence gate ARMED; process lease bound (boot survives)"
            )
    except Exception as _fence_exc:  # noqa: BLE001 - must be loud, must not crash boot
        from ..common.atomic_write import describe_storage_failure, is_storage_failure

        if is_storage_failure(_fence_exc):
            logger.error(
                "执行器围栏未能安装：%s 当前降级运行，自主动作将在无围栏模式下执行"
                "（有风险）。请清理磁盘空间或解除数据目录只读后重启网关。",
                describe_storage_failure(
                    _fence_exc, os.environ.get("JARVIS_DATA_DIR", ".")
                ),
            )
        else:
            logger.error(
                "EXECUTOR FENCE INSTALL FAILED -- autonomous actions will run "
                "UN-FENCED (fail-open risk): %s",
                _fence_exc, exc_info=True,
            )
        try:
            from ..kernels.execution.fence import record_default_fence_failure

            record_default_fence_failure(_fence_exc)
        except Exception:  # noqa: BLE001 - recording must never mask the boot failure
            logger.error(
                "Failed to record the executor-fence install failure: %s",
                _fence_exc, exc_info=True,
            )
        # flag-check-b: shadow true must still require the
        # fence (ad-hoc table served un-fenced).
        from ..common.env_parse import truthy_in

        if truthy_in(
                os.environ.get("JARVIS_REQUIRE_EXECUTOR_FENCE", ""),
                ("1", "true", "yes", "on")):
            # fail-closed: refuse to serve autonomous actions un-fenced.
            raise RuntimeError(
                "EXECUTOR FENCE REQUIRED (JARVIS_REQUIRE_EXECUTOR_FENCE=1) "
                f"but the default executor fence could not be attached: "
                f"{type(_fence_exc).__name__}: {_fence_exc}"
            ) from _fence_exc

    _startup_mark("执行器围栏安装完成")

    # Policy Controlled: surface the kernel enforcement selection at boot.
    # A mistyped selection is fail-loud (parse_spec raises, which would reject
    # every HIGH/CRITICAL action), so it must never be discovered only at the
    # first such call -- say it here, at ERROR level, first.
    from ..kernels._enforcement import describe as _enforcement_snapshot
    _enf = _enforcement_snapshot()
    if _enf["config_error"]:
        logger.error(
            "KERNEL POLICY ENFORCEMENT CONFIG ERROR -- %s=%r :: %s "
            "(HIGH/CRITICAL kernel actions will be REJECTED) policy_enforced=%s",
            _enf["env_var"], _enf["spec"], _enf["config_error"], True,
        )
    elif _enf["enabled"]:
        logger.warning(
            "Kernel policy enforcement ARMED: %s=%r -> %s policy_enforced=%s",
            _enf["env_var"], _enf["spec"], ", ".join(_enf["enforced_actions"]),
            True,
        )
    else:
        logger.info(
            "Kernel policy enforcement off (%s unset) -- record-only / L1 "
            "policy_enforced=%s",
            _enf["env_var"], False,
        )

    # Log at WARNING when nobody can approve, not INFO: uvicorn's default
    # logging config leaves non-uvicorn loggers at WARNING, so an INFO line
    # here would be invisible in exactly the deployment that needs it. "Zero
    # humans" is a legitimate state but never a quiet one -- otherwise it is
    # discovered only when a HIGH/CRITICAL action is first attempted.
    _startup_mark("策略执法快照完成")
    from ..kernels.identity import get_identity_manager, is_human_identity
    _identity_manager = get_identity_manager()
    _store = _identity_manager.describe_store()
    _humans = sorted(
        identity.principal
        for identity in _identity_manager.list_identities()
        if is_human_identity(identity)
    )
    _startup_mark("身份存储加载完成", humans=len(_humans))
    if _humans:
        logger.info(
            "Human identity store: %s @ %s -- %d registered human(s): %s",
            _store["backend"],
            _store["location"] or "(unconfigured)",
            len(_humans),
            ", ".join(_humans),
        )
    else:
        logger.warning(
            "Human identity store: %s @ %s -- 0 registered humans, so NOBODY "
            "CAN APPROVE a HIGH/CRITICAL action (fail-closed, OD-010). "
            "Register one with scripts/register_human_identity.py",
            _store["backend"],
            _store["location"] or "(unconfigured)",
        )

    # 恢复码安全收紧的启动面：
    # * 旧版明文交接文件原地转成 DPAPI 密文（失败保留原文件等下轮重试）；
    # * 复核交接文件的实际 ACL（Windows 上 chmod 不算数）；
    # * 远程恢复开关打开时必须留下明确日志。
    try:
        from . import recovery_handoff

        _handoff_migration = recovery_handoff.migrate_legacy_plaintext(_identity_manager)
        _startup_mark("恢复码交接迁移完成", legacy=_handoff_migration)
        for _handoff_problem in recovery_handoff.handoff_selfcheck():
            logger.warning("恢复码交接自检未通过：%s", _handoff_problem)
        if recovery_handoff.remote_recovery_enabled():
            logger.warning(
                "已允许非本机恢复（%s=1）：远程来源可以调用 "
                "/v1/accounts/recovery/reset。",
                recovery_handoff.REMOTE_RECOVERY_ENV,
            )
    except Exception as _handoff_exc:  # noqa: BLE001 - 启动面失败不阻断服务
        logger.error("恢复码交接启动处理失败：%s", _handoff_exc, exc_info=True)

    # 本机恢复码交接的进程级证明：DACL 只授予当前用户的命名管道（POSIX
    # 为 0600 Unix socket）。桌面端从这里申请一次性令牌，HTTP 接口只认令牌，
    # 不再把“来自 127.0.0.1”当成“本人”。启动失败不阻断服务，但自愈日志要响。
    try:
        from . import local_proof

        local_proof.start_broker()
        app.state.local_proof_broker = True
        logger.info("本机恢复证明通道已启动（%s）", local_proof.channel_name())
        if not local_proof.trusted_launch():
            logger.warning(
                "开发模式：未设置 %s=1，首次注册不要求桌面端证明，"
                "也不会校验 HTTP 对端是否与网关同用户。"
                "请从桌面壳/启动器进入生产使用。",
                local_proof.TRUSTED_LAUNCH_ENV,
            )
            # 只写日志不够：直接 `python -m src.gateway` 的人未必会去翻日志文件，
            # 而这条放宽的正是“谁能抢先注册本机唯一根账号”，必须一眼看见。
            print("!" * 62)
            print(
                f"!! 警告：开发模式（未设置 {local_proof.TRUSTED_LAUNCH_ENV}=1）。"
            )
            print("!! 首次注册不要求桌面端一次性证明，也不校验调用者与本机是否同一")
            print("!! Windows 账户 —— 本机任何进程都可能抢先注册掉第一个账号。")
            print("!! 正式使用请从贾维斯桌面窗口/启动器进入。")
            print("!" * 62)
    except Exception as _proof_exc:  # noqa: BLE001
        app.state.local_proof_broker = False
        logger.error("本机恢复证明通道启动失败：%s", _proof_exc, exc_info=True)

    # 凭据包导出同样默认只接受本机来源；开关打开时启动日志必须写清楚。
    try:
        from .account_backup import REMOTE_EXPORT_ENV, remote_export_enabled

        if remote_export_enabled():
            logger.warning(
                "已允许非本机备份导出（%s=1）：远程来源可以调用 "
                "/v1/owner/backup/export。",
                REMOTE_EXPORT_ENV,
            )
    except Exception as _export_exc:  # noqa: BLE001 - 启动面失败不阻断服务
        logger.error("备份导出开关自检失败：%s", _export_exc, exc_info=True)

    # 0.1.0 老记忆 -> 账号记忆：启动时先做一次幂等迁移（放在身份加载之后，
    # 归属才能落到正确的根主体）。失败不阻断启动，下次访问记忆页会重试。
    # health-next2(2026-12-29真测): 该段同步堵lifespan yield前4.76s
    # (health26.4s最大单段); 迁移幂等+锁+访问重试, lazy开时等就绪事件
    # 后台跑, 默认关同步不变。
    def _migrate_legacy_memory() -> None:
        try:
            from .account_memory import ensure_legacy_memory_migrated

            _legacy_memory = ensure_legacy_memory_migrated()
            _startup_mark(
                "老记忆迁移完成",
                ran=bool(_legacy_memory.get("ran")),
                entries=int(_legacy_memory.get("entries", 0) or 0),
                ttl_refreshed=int(_legacy_memory.get("ttl_refreshed", 0) or 0),
            )
        except Exception as _legacy_exc:  # noqa: BLE001 - 迁移可重试，不能阻断服务启动
            from ..common.atomic_write import describe_storage_failure, is_storage_failure

            if is_storage_failure(_legacy_exc):
                logger.error(
                    "老记忆迁移未完成：%s 迁移会在下次启动时自动重试，不影响本次启动。",
                    describe_storage_failure(
                        _legacy_exc, os.environ.get("JARVIS_DATA_DIR", ".")
                    ),
                )
            else:
                logger.error(
                    "legacy memory migration failed: %s", _legacy_exc, exc_info=True
                )
            _startup_mark("老记忆迁移失败", error=str(_legacy_exc))

    if _lazy_routes_enabled():
        def _deferred_legacy_memory() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _migrate_legacy_memory()

        threading.Thread(target=_deferred_legacy_memory,
                         name="jarvis-lazy-legacy-memory",
                         daemon=True).start()
        _startup_mark("老记忆迁移延后后台（lazy）")
    else:
        _migrate_legacy_memory()

    # 注意：这里**不**再注册 /v1/health 与 /v1/ready。
    #
    # 历史上 lifespan 里注册过两个 trivial 版本
    # （``{"status": "ok"}`` / ``{"status": "ready"}``），它们把 health.py 的
    # 真实探针整个盖掉了 —— 因为 FastAPI 0.141 的 ``include_router`` 是惰性
    # 包装（``_IncludedRouter``），后注册的同路径路由会生效。后果是真实的就绪
    # 检查（api_key_manager / jwt_handler / rbac_manager / encryption_manager /
    # rate_limiter 五项）成了**永远不可达的死代码**，而所有监控看到的是一个
    # 无论子系统死活都回答 "ready" 的探针 —— 正是"健康检查说谎"那一类缺陷。
    #
    # 现在只保留 health.py 的实现：/v1/health = liveness（恒 200），
    # /v1/ready = 真实依赖检查（子系统不健康时如实返回 503 + errors）。
    # 实测健康状态下二者行为与旧实现一致（ready / 200），差别只在真出问题时。

    # Drive the 14-kernel lifecycle protocol into the real runtime.
    #
    # This is the missing driver: ``src.kernels._registry.initialize_all()`` /
    # ``shutdown_all()`` existed but were NEVER called anywhere in src/ or
    # scripts/ (verified by grep). Without this, every kernel's ``lifecycle``
    # flag stays at UNINITIALIZED forever while the kernel is actually serving
    # requests -- a lying indicator light. Now the runtime genuinely drives it.
    #
    # ``initialize_all()`` only touches instances that *already exist* (it never
    # creates one -- the registry's hard constraint). At cold start only the
    # singletons materialized above (e.g. identity) are present, so it drives
    # those to READY and honestly reports the rest as skipped_not_present /
    # no_canonical_instance. Per-kernel failures are recorded (never swallowed)
    # and surfaced below loudly.
    # health-next2: _registry 顶层导入14个内核包, 与老记忆段同属重导入链;
    # 只延后老记忆会把成本转移到这里(真测+4.91s), 两段一起延后。
    # 报告未落前 /v1/ready kernels 如实 unhealthy, health先活。
    def _drive_kernel_lifecycle() -> None:
        from ..kernels._registry import initialize_all, snapshot as kernel_snapshot

        _startup_mark("内核生命周期 initialize_all 开始")
        _init_report = initialize_all()
        _startup_mark("内核生命周期 initialize_all 完成")
        _init_initialized = _init_report.get("initialized", [])
        _init_skipped = _init_report.get("skipped_not_present", [])
        _init_no_canonical = _init_report.get("no_canonical_instance", [])
        _init_errors = _init_report.get("errors", [])
        # 同一份启动报告交给 /v1/ready 的聚合检查项（kernels）。快照只收录启动时
        # 已存在的实例：之后由请求路径创建的惰性单例天然停在 UNINITIALIZED，不能
        # 当成故障，否则每次开机都会 503。这里只记录事实，不重新驱动内核。
        app.state.kernel_lifecycle_report = {
            "initialized": _init_initialized,
            "skipped_not_present": _init_skipped,
            "no_canonical_instance": _init_no_canonical,
            "errors": _init_errors,
            "snapshot": kernel_snapshot(),
        }
        if _init_errors:
            # 失败必须响：绝不静默吞异常（这是本项目反复出现的失败模式）。
            logger.error(
                "KERNEL LIFECYCLE INIT DEGRADED -- %d kernel(s) failed to "
                "initialize: %s",
                len(_init_errors),
                _init_errors,
            )
        logger.info(
            "Kernel lifecycle: initialized=%s, skipped_not_present=%s, "
            "no_canonical_instance=%s, errors=%d",
            _init_initialized, _init_skipped, _init_no_canonical, len(_init_errors),
        )
        if _init_errors:
            # 明确上报降级：启动仍可继续，但把"部分内核未就绪"这个事实高亮出来，
            # 绝不假装一切正常。运维 / 主权主体可在 /v1/kernels 看到真实状态。
            logger.warning(
                "Gateway started in DEGRADED kernel lifecycle state: %d kernel(s) "
                "did not reach READY. See KERNEL LIFECYCLE INIT DEGRADED above.",
                len(_init_errors),
            )

        logger.info("Gateway startup complete")

    if _lazy_routes_enabled():
        def _deferred_kernel_lifecycle() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _drive_kernel_lifecycle()

        threading.Thread(target=_deferred_kernel_lifecycle,
                         name="jarvis-lazy-kernels",
                         daemon=True).start()
        _startup_mark("内核生命周期延后后台（lazy）")
    else:
        _drive_kernel_lifecycle()

    # NOTE: the executor fence is installed and the process lease is bound
    # EARLIER in this lifespan (before any in-process kernel action runs), so
    # arming JARVIS_EXECUTOR_FENCE=on is survivable at boot. A second install
    # here would replace the fence object and invalidate the already-bound lease,
    # so the late install block was intentionally removed. See the UBX-005 block
    # near the top of this lifespan.

    # health159根因(2026-12-29真测): 执行→告警绑定10.2s+生产告警规则26.5s
    # 同步堵在lifespan yield前, health等全跑完才活(159s@load8-10)。两段均
    # 幂等fail-safe不门禁就绪, lazy开时后台线程, 默认关同步不变。
    def _install_alert_wiring() -> None:
        # OB-closed-loop: wire REAL execution-failure events to the REAL alert
        # subsystem. Without this, execution failures never produced alerts (the
        # alert engine existed but was never driven). Idempotent and fail-safe;
        # a failure must be loud but must not crash boot.
        try:
            from ..observability.alerts.execution_binding import (
                install_execution_alert_binding,
            )

            install_execution_alert_binding()
            logger.info(
                "Execution->alert binding installed (real dispatch to store + console)"
            )
        except Exception as _alert_exc:  # noqa: BLE001 - loud, never crash boot
            logger.error(
                "EXECUTION->ALERT BINDING FAILED -- execution failures will NOT "
                "produce alerts (observability closed loop broken): %s",
                _alert_exc,
                exc_info=True,
            )

        _startup_mark("执行→告警绑定完成")
        # Register the production alert RULES into the store at boot. The rules are
        # all enabled=False (their metric emitters are not wired yet) -- this makes
        # their honest status visible via GET /v1/alerts/rules instead of leaving
        # the registry empty. Idempotent and fail-safe.
        try:
            from ..observability.alerts import install_production_rules
            install_production_rules()
            logger.info("Production alert rules registered (enabled=True; real metric emitters now wired)")
        except Exception as _rules_exc:  # noqa: BLE001 - loud, never crash boot
            from ..common.atomic_write import StorageWriteError

            if isinstance(_rules_exc, StorageWriteError):
                # 磁盘满/只读/无权限是**预期内的环境故障**：给中文可行动提示，
                # 不打印英文堆栈；启动继续，对话等其它能力不受影响。
                logger.error(
                    "生产告警规则未能保存，/v1/alerts/rules 将为空（不影响对话）：%s",
                    _rules_exc,
                )
            else:
                logger.error(
                    "INSTALL PRODUCTION ALERT RULES FAILED -- /v1/alerts/rules will be empty: %s",
                    _rules_exc,
                    exc_info=True,
                )
        _startup_mark("生产告警规则注册完成")

    # C2 audit-chain checkpointer: start the ONLY producer of verification
    # checkpoints. Without this, `verify_incremental` / `verify_rolling` have no
    # production caller, so `checkpoint_count` stays 0 forever and /v1/ready
    # reports `evidence_status="unverified"` permanently -- an honest gap that
    # can never close on its own, and "verified" decays into "we verified it
    # once, on an unknown date".
    #
    # Precedence: AUDIT_DB_PATH wins and is resolved FIRST, before any other
    # consumer of the audit store can construct it. The gap path is created ONLY
    # when AUDIT_DB_PATH is explicitly set; when it is unset we skip outright --
    # no thread, no file, and above all NO write to the default project-root
    # store. That default is the frozen HC-01 evidence store, and a background
    # thread must never be the thing that appends to it.
    #
    # Idempotent (start() returns the running worker) and fail-safe: a failure
    # is logged loudly and boot continues. This deliberately does NOT gate
    # readiness -- `unverified` must not 503 the deployment, because that would
    # pull every instance out of rotation with no mechanism to advance coverage.
    _audit_db_path = os.environ.get("AUDIT_DB_PATH")
    if not _audit_db_path:
        logger.warning(
            "AUDIT CHECKPOINTER SKIPPED -- AUDIT_DB_PATH is not set. The audit "
            "chain will NOT be checkpointed, so /v1/ready evidence_status stays "
            "'unverified'. Set AUDIT_DB_PATH to a volume path to enable it "
            "(the default project-root store is frozen evidence and is never "
            "written by this background thread)."
        )
    else:
        # ``start_background_verifier`` 是**惰性**解析 store 的：线程启动后才发现
        # 库打不开，而旧代码已经打印了 "Audit checkpointer started"。实测（损坏
        # 的 audit.db）日志里同时出现 "started" 与 "file is not a database"，
        # 互相矛盾。所以先真打开一次审计库；打不开就不启动、也不打印 started。
        _audit_store_opened = False
        try:
            from ..kernels.audit import get_audit_store

            get_audit_store()
            _audit_store_opened = True
        except Exception as _audit_exc:  # noqa: BLE001 - 降级必须响，但不能崩启动
            logger.error(
                "AUDIT CHECKPOINTER NOT STARTED -- 审计库打不开，本次运行不会写"
                "检查点（原因见上面的 evt=db.open.failed）: %s",
                _audit_exc,
            )
        if _audit_store_opened:
            try:
                from ..reliability.checkpointer import (
                    estimate_verify_seconds,
                    start_background_verifier,
                )

                _checkpointer = start_background_verifier()
                app.state.audit_checkpointer = _checkpointer
                # ``estimate_verify_seconds`` is a MODULE-LEVEL function, not a
                # BackgroundVerifier method (see checkpointer.py:73; the class's own
                # start() calls it the same way). Calling it off the instance raised
                # AttributeError *after* start() had already launched the thread and
                # mounted it on app.state -- so the handler below logged "FAILED TO
                # START ... evidence_status stays 'unverified'" while the
                # checkpointer was in fact running. A false failure claim does the
                # same damage as a false success: it trains people to ignore this
                # line. Any future edit must keep this a module-level call.
                logger.info(
                    "Audit checkpointer started (segment=%s events, interval=%ss, "
                    "rolling every %s ticks, ~%ss/tick) against AUDIT_DB_PATH=%s",
                    _checkpointer.segment_events,
                    _checkpointer.incremental_interval_sec,
                    _checkpointer.rolling_every_n_ticks,
                    round(estimate_verify_seconds(_checkpointer.segment_events), 3),
                    _audit_db_path,
                )
            except Exception as _ckpt_exc:  # noqa: BLE001 - loud, never crash boot
                logger.error(
                    "AUDIT CHECKPOINTER FAILED TO START -- the audit chain will not "
                    "be checkpointed and evidence_status stays 'unverified': %s",
                    _ckpt_exc, exc_info=True,
                )
    _startup_mark("审计 checkpointer 启动完成")

    if _lazy_routes_enabled():
        threading.Thread(target=_install_alert_wiring,
                         name="jarvis-lazy-alerts", daemon=True).start()
    else:
        _install_alert_wiring()

    # Plugin loader (Top-3 #2): register the built-in, loadable plugins so that
    # GET /v1/plugins and the Apps surface have at least one real, activatable
    # entry. Idempotent and fail-safe — never crash boot.
    # health-next12b(2026-12-29真测): 内置插件注册段148ms同步堵就绪
    # (发现同步、激活已后台; kernels.plugin隔离导入1.27s墙钟)。
    # 插件只服务/v1/plugins与Apps面, 非登录/健康前置, 且本就fail-safe;
    # lazy开时等就绪事件后台注册(注册完成前插件面如实为空/pending),
    # 默认关同步不变。围栏/认证核心保持同步。
    def _register_builtin_plugins() -> None:
        try:
            from src.kernels.plugin import register_builtin_plugins

            # realfix2-A：发现同步、激活后台。60 个盘上插件同步激活实测占
            # 冷启动 47.5s（240 次审计 fsync commit 串行堵在端口打开前）；
            # 后台激活语义不变，就绪不再等它，状态见 plugin_auto_start_status。
            # CA①：后台线程不再就绪前即起连跑——先等预热同款空闲窗
            # （gate），再逐个激活、插件间让出（默认 0.3s，与预热步间
            # 让出同口径）；延后期间 status=pending+deferred 如实暴露。
            register_builtin_plugins(
                auto_start_background=True,
                auto_start_gate=lambda: _wait_background_idle_window(
                    _lifespan_stop, label="plugin auto-start"),
                auto_start_yield_seconds=env_clamped_float(
                    "JARVIS_PLUGIN_AUTO_START_YIELD_S", 0.3, 0.0,
                    logger=logger),
            )
            logger.info("Built-in plugins registered (Apps surface enabled)")
            _startup_mark("内置插件注册完成")
        except Exception as _plugin_exc:  # noqa: BLE001 - loud, never crash boot
            logger.error(
                "REGISTER BUILTIN PLUGINS FAILED -- /v1/plugins will be empty: %s",
                _plugin_exc,
                exc_info=True,
            )

    if _lazy_routes_enabled():
        def _deferred_plugins() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _register_builtin_plugins()

        threading.Thread(target=_deferred_plugins,
                         name="jarvis-lazy-plugins", daemon=True).start()
        _startup_mark("内置插件注册延后后台（lazy）")
    else:
        _register_builtin_plugins()

    # OB / blocker #3: drive the REAL metrics -> alert evaluation loop.
    # install_production_rules() now registers *enabled* rules and
    # MetricCollector produces real values for all 6 metric names, so this
    # daemon thread genuinely closes the loop: collect_snapshot() every 15s,
    # then AlertManager.evaluate_all(snapshot). Fail-safe: any iteration error
    # is logged and never crashes the loop or boot. The stop Event is set in
    # the shutdown half of this lifespan.
    try:
        _metrics_stop = threading.Event()
        app.state.metrics_evaluator_stop = _metrics_stop

        def _metrics_evaluator() -> None:
            # CA①：指标评估与插件激活同窗延后——先等预热同款空闲窗
            # 再导入 prometheus/首轮评估，不与首屏/登录争导入锁/GIL；
            # 延后期间 system-health 规则未评估（日志如实），封顶
            # 放行保证最终启动，关停即放弃。
            if not _wait_background_idle_window(
                    _metrics_stop, label="metrics evaluator"):
                logger.info(
                    "metrics evaluator skipped: gateway shut down "
                    "during idle-window wait")
                return
            # 导入放在线程体内：prometheus_client 约为 0.5–1.1s，不能占用
            # 就绪前的 lifespan 时间；线程晚几百毫秒启动不影响 15s 评估节奏。
            try:
                from ..observability.metrics import get_metric_collector
                from ..observability.alerts import get_alert_manager

                collector = get_metric_collector()
                manager = get_alert_manager()
            except Exception as _eval_import_exc:  # noqa: BLE001
                logger.error(
                    "METRICS EVALUATOR LOOP FAILED TO START -- system-health "
                    "rules will stay inactive: %s",
                    _eval_import_exc,
                    exc_info=True,
                )
                return
            while not _metrics_stop.is_set():
                try:
                    snapshot = collector.collect_snapshot()
                    manager.evaluate_all(snapshot)
                except Exception as _eval_exc:  # noqa: BLE001 - never kill loop
                    logger.error(
                        "METRICS EVALUATOR ITERATION FAILED: %s",
                        _eval_exc, exc_info=True,
                    )
                # Interruptible wait so shutdown is responsive.
                _metrics_stop.wait(15.0)

        _spec = startup_thread("metrics_evaluator")
        _metrics_thread = threading.Thread(
            target=_metrics_evaluator, name=_spec.thread_name,
            daemon=_spec.daemon
        )
        _metrics_thread.start()
        app.state.metrics_evaluator_thread = _metrics_thread
        logger.info(
            "Metrics evaluator scheduled (idle-window deferred; "
            "then 15s interval, enabled system-health rules)"
        )
    except Exception as _eval_start_exc:  # noqa: BLE001 - loud, never crash boot
        logger.error(
            "METRICS EVALUATOR LOOP FAILED TO START -- system-health rules will "
            "NOT be evaluated (observability closed loop broken): %s",
            _eval_start_exc, exc_info=True,
        )
    _startup_mark("指标评估循环启动完成")

    # 首屏的**第一个**静态响应是 ``StaticFiles.get_response`` 的首次调用：
    # 它先把 stat 丢进 anyio 线程池，而线程池要到第一次调用才建 worker。
    # 实测（同进程、同一份 dist）首次 316.7ms、第二次 5.5ms——差的是
    # mimetypes 首次读注册表 + 线程池首次建 worker。mimetypes 已在挂载期
    # 开线程预热（与路由注册重叠），这里只需把 anyio 线程池热起来，再给
    # 那个并行线程一个有界收尾。
    static_warm = getattr(app.state, "console_static_warm_thread", None)
    if static_warm is not None:
        static_warm.join(1.5)
    try:
        import anyio

        await anyio.to_thread.run_sync(lambda: None)
    except Exception:  # noqa: BLE001 - 预热失败不影响启动
        logger.debug("anyio 线程池预热失败", exc_info=True)
    _startup_mark("静态服务线程池预热完成")

    # 核心就绪：登录（密钥/JWT/RBAC/身份）、对话路由、模型配置路由此时都已
    # 真实可用。下面的"对话链预热"只是让第一次发消息不必再等导入，**不**阻塞
    # 就绪；预热失败必须响（日志 + /v1/startup.background.errors），绝不能
    # 悄悄变成"第一次发消息才 500"。
    _startup_ready()

    # health-next8（2026-12-29 真测）：就绪标记后、yield 前的启动自检
    # emit 同步导入 conversation_store/model_hub.store/console_static
    # 并跑可写探针（ready->digest 段 0.86s），fail-safe 纯诊断非门禁，
    # 却堵 health。lazy 开时等就绪事件后台跑、完成打点，
    # /v1/startup.startup_check 随后填充；默认关同步不变。
    def _emit_startup_check() -> None:
        # ── 启动自检：一条结构化日志回答"能不能写 / 能不能开 / 能不能绑" ──
        # 这是"只看日志排障"的入口行。字段与 /v1/startup.startup_check 完全一致：
        # data_dir/data_writable/log_dir/log_writable/db/db_open/port/port_bindable/
        # console_dist/console_index/provider/model/key_fp。
        try:
            from ..logging_config import resolve_data_dir, resolve_log_file
            from ..observability import boot_report
            from .console_static import resolve_ui2_dir

            _data_dir = resolve_data_dir()
            _log_dir = resolve_log_file("logs/jarvis.log").parent
            try:
                from ..ai.conversation_store import DEFAULT_DB_PATH as _conversation_db
            except Exception:  # noqa: BLE001 - 自检不能因导入失败而中断
                _conversation_db = str(_data_dir / "conversation_store.db")
            try:
                from ..model_hub.store import default_db_path as _hub_db
                _model_db = _hub_db()
            except Exception:  # noqa: BLE001 - 自检不能因导入失败而中断
                _model_db = str(_data_dir / "model_hub.db")
            boot_report.emit_startup_check(
                data_dir=_data_dir,
                log_dir=_log_dir,
                db_paths={
                    "audit": (os.environ.get("AUDIT_DB_PATH") or "").strip() or "",
                    "conversation": (os.environ.get("CONVERSATION_DB_PATH") or "").strip()
                    or _conversation_db,
                    # B23：主表默认在 Hub DB（标签保留兼容日志解析）。
                    "model_registry": (
                        os.environ.get("JARVIS_MODEL_CONFIG_DB") or ""
                    ).strip()
                    or _model_db,
                },
                host=(
                    os.environ.get("JARVIS_LISTEN_HOST")
                    or os.environ.get("HOST")
                    or "127.0.0.1"
                ),
                # 实际监听端口：网关入口在端口被占时可能已自动顺延（见
                # ``src/gateway/__main__.py``），``JARVIS_LISTEN_PORT`` 是它写下
                # 的最终端口；只读 ``PORT`` 会把 8080 记成已启动端口，排障会走偏。
                port=int(
                    (
                        os.environ.get("JARVIS_LISTEN_PORT")
                        or os.environ.get("PORT")
                        or "8080"
                    ).strip()
                    or "8080"
                ),
                console_dist=resolve_ui2_dir(),
            )
            # 有降级组件时补 evt=startup.degraded（与 /v1/startup.degraded 同源）。
            boot_report.emit_startup_degraded()
        except Exception:  # noqa: BLE001 - 自检失败不能影响服务
            logger.warning("启动自检日志写入失败（服务继续）", exc_info=True)
        _startup_mark("启动自检完成")

    if _lazy_routes_enabled():
        def _deferred_startup_check() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _emit_startup_check()

        threading.Thread(
            target=_deferred_startup_check,
            name="jarvis-lazy-startup-check", daemon=True).start()
        _startup_mark("启动自检延后后台（lazy）")
    else:
        _emit_startup_check()

    def _warm_observability() -> None:
        from ..observability.tracing import get_tracer

        get_tracer()

    def _run_background_step(name: str, action) -> None:
        started = time.perf_counter()
        try:
            action()
        except Exception as _step_exc:  # noqa: BLE001 - 必须响，不能让就绪失败
            logger.error(
                "BACKGROUND STARTUP STEP FAILED（%s）-- 该组件稍后首次使用时"
                "会同步重试；功能不会因此失真：%s",
                name,
                _step_exc,
                exc_info=True,
            )
            _bg_step(
                name,
                False,
                (time.perf_counter() - started) * 1000,
                f"{type(_step_exc).__name__}: {_step_exc}",
                run_id=_startup_run_id,
            )
        else:
            _bg_step(
                name,
                True,
                (time.perf_counter() - started) * 1000,
                run_id=_startup_run_id,
            )
            logger.info("Background startup step done: %s (%.2fs)", name,
                        time.perf_counter() - started)

    def _warm_chat() -> None:
        from .chat import warmup as _impl

        _impl()

    def _warm_roster_employees() -> None:
        from ..ai.roster_payload import prewarm_roster_payload

        if not prewarm_roster_payload():
            raise RuntimeError("roster prewarm failed")

    def _startup_self_check_and_rollback() -> None:
        """开机自检 + 坏了自动回滚（本轮 item 6 接进开机自检链）。

        跑在首屏发出去之后的后台线程里，网关已经在监听：端口自检按真实
        监听端口（``resolve_listen_port()``，JARVIS_LISTEN_PORT 优先）重算。
        只有 fail 才回滚；10 分钟内已有回滚记录就跳过（防回滚循环）。
        回滚了或回滚失败都大声记日志并进降级标记；自检本身跑不起来只记
        警告，绝不拖垮启动。
        """
        from .a3s import startup_self_check_and_rollback as _impl

        result = _impl(listen_port=resolve_listen_port())
        if result.get("rolled_back"):
            logger.error(
                "STARTUP SELF-CHECK FAILED -- 已自动回滚到上一个好的版本：%s",
                result.get("message"),
            )
            from ..observability.boot_report import add_degraded as _add_degraded

            _add_degraded(
                "startup_rollback",
                "a3s.startup_self_check_and_rollback",
                str(result.get("message") or ""),
                "degraded: 开机自检没过，已自动回到上一个好的版本；"
                "详见 GET /v1/upgrade/rollback-records",
            )
        elif result.get("failed_checks"):
            logger.error(
                "STARTUP SELF-CHECK FAILED -- 自检没过但没有回滚：%s",
                result.get("message"),
            )
            from ..observability.boot_report import add_degraded as _add_degraded

            _add_degraded(
                "startup_self_check",
                "a3s.startup_self_check_and_rollback",
                str(result.get("message") or ""),
                "degraded: 开机自检没过且没有回滚（可能 10 分钟内已回滚过，"
                "或没有可恢复的备份）；请手动看一眼",
            )
        elif not result.get("ok"):
            logger.warning("开机自检没跑成：%s", result.get("message"))

    def _warm_chat_stack() -> None:
        # 低优先级 + 步间让出：预热是纯优化，永远不能饿死首屏之后的
        # 请求（Windows CI run 50895214145：五步重导入连跑 + 排程器
        # 并行导入，L04/L06 饿 5 分钟全 HTTP 0）。让出秒数可调，
        # JARVIS_WARMUP_STEP_YIELD_S=0 恢复连跑旧行为（A/B）。
        _lower_bg_thread_priority()
        _bg_started(run_id=_startup_run_id)
        _steps = (
            ("初始化追踪（OpenTelemetry SDK）", _warm_observability),
            ("初始化指标（prometheus_client / HTTP 采样）", _ensure_http_metrics),
            # 首个 /v1/dashboard/roster 不再承担一次性导入/读盘成本。
            ("预热名册（员工存储 / 注册表 / 服务商）", _warm_roster_employees),
            ("预热对话链（LLM/provider/会话存储）", _warm_chat),
            ("开机自检与自动回滚", _startup_self_check_and_rollback),
        )

        def _before_warmup_step(_name: str) -> bool:
            # 步前活跃门：预热进行中用户开始活跃，剩余步等请求静默
            # 再跑（每步最长等 JARVIS_WARMUP_STEP_MAX_WAIT_S，默认
            # 60s，封顶放行防预热被流量无限饿死）；关停即停手。
            if not _warmup_deferral_enabled():
                return True
            outcome = _wait_for_idle_window(
                _get_request_activity(),
                min_delay_seconds=0.0,
                quiet_seconds=_warmup_quiet_seconds(),
                max_defer_seconds=env_clamped_float(
                    "JARVIS_WARMUP_STEP_MAX_WAIT_S", 60.0, 0.0,
                    logger=logger,
                ),
                stop_event=_lifespan_stop,
            )
            return outcome != "stopped"

        _completed = _run_steps_with_yield(
            _steps,
            yield_seconds=env_clamped_float(
                "JARVIS_WARMUP_STEP_YIELD_S", 0.3, 0.0, logger=logger
            ),
            stop_event=_lifespan_stop,
            run_step=_run_background_step,
            before_step=_before_warmup_step,
        )
        if _completed < len(_steps):
            # 步间关停检查在 run_steps_with_yield 内：实例已关停就停手。
            # 没有这道检查时，旧实例的预热线程会继续把尾步（开机自检/
            # 回滚）与 finished 写进新实例已重置的后台状态（代际号丢弃
            # 是第二道防线）。
            logger.info(
                "chat stack warmup aborted after %d/%d steps: "
                "gateway shut down",
                _completed,
                len(_steps),
            )
            return
        _bg_finished(run_id=_startup_run_id)

    # 首屏优先：对话链预热会同步导入 LLM / provider / 会话存储，占着 GIL 时
    # 浏览器发出的第一个 ``/`` 与 ``/v1/auth/config`` 会被饿住（安装版实测
    # 首屏白等 1.1s，更差的时候 2~3s）。所以预热不再"到点就抢 CPU"，而是等
    # **首屏那一屏真的发出去之后**再开始：console 的 404 兜底在响应结束时
    # 置位本轮 first_screen 事件，本线程等它，最多等
    # ``JARVIS_WARMUP_GRACE_S`` 秒（默认 10s，没有浏览器打开时兜底）。
    # 设为 0 恢复"就绪后立刻预热"的旧行为（用于 A/B）。
    # 参数单源在模块级 _warmup_*（与插件/指标延后共用，CA①）。
    # H片F：首屏发出去还不够——E片串行化+步间让出后 L06 仍饿约
    # 2.3 分钟（run 50901734834），单条重导入链的步内长导入本身就
    # 够冻结事件循环。预热启动整体推迟到首屏后空闲窗：至少等
    # JARVIS_WARMUP_IDLE_DELAY_S（默认 120s，冷装前两分钟请求不
    # 与重导入抢 GIL/导入锁）且最近 JARVIS_WARMUP_QUIET_S（默认
    # 10s）无真实请求；持续有请求时 JARVIS_WARMUP_MAX_DEFER_S
    # （默认 600s）封顶放行。IDLE_DELAY=0 或 GRACE=0 恢复旧行为。
    def _start_local_scheduler() -> None:
        """在网关事件循环里托管本地排程器，并把失败如实上报。

        调用方是独立线程（``_deferred_scheduler``），必须把 lifespan 里拿到的
        事件循环显式传进去：排程器协程只能在该循环里 ``create_task``，否则
        就是修复前的 ``no running event loop``。失败写进
        ``/v1/startup.background.errors``，启动器会显示成
        "核心可用，但后台组件未就绪：<中文原因>"。

        R6 Fix-S：握手耗尽（事件循环高负载下 3×15s 都没排上协程）不再
        一次失败即报 unhealthy -- 换全新实例重试（默认 300s 预算），
        循环阻塞解除即成功，不必重拉网关。重试期间 ready 保持"启动中"。
        """
        step_name = "启动本地排程器（提醒 / 定时任务）"
        started = time.perf_counter()
        if scheduler_loop.is_closed():
            logger.info("本地排程器跳过启动：网关事件循环已关闭")
            return
        retry_budget_s = _scheduler_retry_budget_seconds()
        retry_pause_s = _scheduler_retry_pause_seconds()

        def _on_retry(attempt: int, elapsed: float) -> None:
            # 重试中线程没卡住，是在等循环空出来 -- 把 ready 的启动截止
            # 时间延到剩余重试预算之后，否则重试中途会翻成"启动超时"。
            remaining = max(0.0, retry_budget_s - elapsed)
            timeout_s = _scheduler_start_timeout_seconds()
            app.state.scheduler_start_deadline = time.monotonic() + remaining + timeout_s
            app.state.scheduler_start_timeout_s = remaining + timeout_s

        try:
            hosted_scheduler, outcome = _start_scheduler_with_retry(
                loop=scheduler_loop,
                stop_event=_lifespan_stop,
                retry_budget_s=retry_budget_s,
                retry_pause_s=retry_pause_s,
                on_retry=_on_retry,
            )
            app.state.local_scheduler_host = hosted_scheduler
            _startup_mark(f"本地排程器：{hosted_scheduler.reason}")
            elapsed_ms = (time.perf_counter() - started) * 1000
            if outcome == "running":
                _bg_step(step_name, True, elapsed_ms, run_id=_startup_run_id)
            elif outcome == "yield":
                # 按配置不托管 / 另一个进程在跑：正常让位，不是故障。
                _bg_step(step_name, True, elapsed_ms, hosted_scheduler.reason,
                         run_id=_startup_run_id)
            elif outcome == "stopped":
                logger.info("本地排程器启动已停止：网关正在关停")
                app.state.local_scheduler_host = None
                _bg_step(step_name, True, elapsed_ms, "网关关停，排程器启动已停止",
                         run_id=_startup_run_id)
            else:  # failed：真失败或重试预算耗尽，提醒/定时任务不会触发，必须让用户看得见。
                _bg_step(step_name, False, elapsed_ms, hosted_scheduler.start_error,
                         run_id=_startup_run_id)
        except Exception as _sched_exc:  # noqa: BLE001 - 托管失败不能阻断启动
            app.state.local_scheduler_host = None
            detail = (
                "本地排程器启动异常（提醒与定时任务不会触发）："
                f"{type(_sched_exc).__name__}: {_sched_exc}"
            )
            logger.error(
                "LOCAL SCHEDULER HOST FAILED TO START -- 提醒与定时任务将不会触发：%s",
                _sched_exc,
                exc_info=True,
            )
            _bg_step(step_name, False, (time.perf_counter() - started) * 1000, detail,
                     run_id=_startup_run_id)

    def _scheduler_grace_seconds() -> float:
        """排程器延后多久启动。

        排程器要导入 ``tasks.scheduler_host`` → ``local_handlers`` →
        ``local_scheduler`` 一整条链；实测（安装版冷启动）这一步在高负载下要
        2.4s，而且它和对话链预热都占 GIL——首屏的 ``/`` 请求会被饿住。
        这里给它一个比对话链更长的窗口，等登录框渲染完再起；提醒是分钟级
        节奏，晚几秒无感。``JARVIS_SCHEDULER_GRACE_S`` 可覆盖，0 = 旧行为。
        """
        return env_clamped_float("JARVIS_SCHEDULER_GRACE_S", 8.0, 0.0,
                                 logger=logger)

    def _scheduler_start_timeout_seconds() -> float:
        """后台启动线程的总预算（含宽限窗口）。

        启动线程可能卡在导入/build 里而不抛异常，``/v1/ready`` 会一直显示
        "启动中"。超过本阈值即视为启动超时并报 unhealthy。
        ``JARVIS_SCHEDULER_START_TIMEOUT_S`` 可覆盖（秒，默认 60）。
        """
        return env_clamped_float("JARVIS_SCHEDULER_START_TIMEOUT_S", 60.0, 1.0,
                                 logger=logger)

    def _deferred_background() -> None:
        grace = _warmup_grace_seconds()
        if grace > 0:
            # 等首屏发出去（或超时兜底），再让首屏的静态资源落地一小会儿。
            _lifespan_first_screen.wait(grace)
            time.sleep(0.5)
            if _warmup_deferral_enabled():
                # 首屏后空闲窗（H片F）：冷装前两分钟请求优先，预热
                # 等推迟+静默都满足才启动重导入链。
                _defer_started = time.monotonic()
                outcome = _wait_for_idle_window(
                    _get_request_activity(),
                    min_delay_seconds=_warmup_idle_delay_seconds(),
                    quiet_seconds=_warmup_quiet_seconds(),
                    max_defer_seconds=_warmup_max_defer_seconds(),
                    stop_event=_lifespan_stop,
                )
                logger.info(
                    "chat stack warmup idle-window wait done: %s after %.1fs",
                    outcome,
                    time.monotonic() - _defer_started,
                )
                if outcome == "stopped":
                    logger.info(
                        "chat stack warmup skipped: gateway shut down "
                        "during idle-window wait"
                    )
                    return
        # S3-5: 应用已经关停就不要再预热 —— 预热会首触会话存储单例并
        # 按「当时的环境」建库，关停后的首触只会落进别人的数据目录。
        if _lifespan_stop.is_set():
            logger.info("chat stack warmup skipped: gateway already shut down")
            return
        _warm_chat_stack()

    def _deferred_scheduler() -> None:
        _lower_bg_thread_priority()
        grace = _scheduler_grace_seconds()
        if grace > 0:
            time.sleep(grace)
        # 串行化重导入链：排程器的导入链与对话链预热同一时刻只跑一条。
        # 两条并行抢 GIL/导入锁正是 Windows CI 首屏后请求饿死的根因
        # （run 50895214145）；提醒是分钟级节奏，等预热收尾无感。
        # 超时/关停放行，预热卡死不能拖死排程器。
        _warm_thread = getattr(app.state, "chat_warmup_thread", None)
        _warmup_wait_s = env_clamped_float(
            "JARVIS_SCHEDULER_WARMUP_WAIT_S", 180.0, 0.0, logger=logger
        )
        if _warmup_deferral_enabled():
            # 预热先推迟到空闲窗再跑，排程器的串行等待必须覆盖典型
            # 推迟窗，否则等待超时后两条重导入链又并行抢 GIL（H片F）。
            # 不覆盖最长封顶：持续流量下提醒不能被拖十几分钟，超时
            # 放行后排程器单链低优先级导入（与既有超时哲学一致）。
            _warmup_wait_s += _warmup_idle_delay_seconds()
        # 等预热期间 ready 的启动截止同步延后，否则等待本身会被误报
        # 「启动超时」（与 _start_local_scheduler 的重试延后同理）。
        app.state.scheduler_start_deadline = (
            time.monotonic() + _warmup_wait_s
            + _scheduler_start_timeout_seconds()
        )
        if not _wait_for_bg_thread(
            _warm_thread,
            stop_event=_lifespan_stop,
            timeout_seconds=_warmup_wait_s,
        ):
            logger.info(
                "local scheduler starting without waiting for warmup "
                "(timeout or shutdown)"
            )
        if _lifespan_stop.is_set():
            return
        _start_local_scheduler()

    # 关闭流程用 getattr 默认 None 读这个属性；先置 None，避免"线程还没跑完
    # 就 Shutdown"时 AttributeError。
    app.state.local_scheduler_host = None
    # 排程器协程只能在这个循环里 create_task。下面两个后台线程没有运行中的
    # 事件循环（旧代码就在这里抛出 no running event loop），所以把循环显式
    # 交给 HostedLocalScheduler.start(loop=...)。
    scheduler_loop = asyncio.get_running_loop()
    # 本轮 first_screen / background_stop 已在插件/指标 gate 前
    # 换新并挂 app.state（CA①，见 _reset_lifespan_events），此处
    # 不重建：本轮内换对象会让 gate 等的事件与 shutdown 置位的
    # 事件不是同一个。S3-5：background_stop 是后台守护线程
    # （例程 tick / 对话链预热）的关停信号，lifespan 关停段置位；
    # 置位后线程必须停手，不得再首触任何存储单例建库。
    # 启动超时基准（含延后启动的宽限窗口）。线程若卡在导入/build 而不抛异常，
    # /v1/ready 会用这个截止时间把"启动中"转成"启动超时"。
    app.state.scheduler_start_timeout_s = _scheduler_start_timeout_seconds()
    app.state.scheduler_start_deadline = (
        time.monotonic() + app.state.scheduler_start_timeout_s
    )
    _spec = startup_thread("local_scheduler_host")
    _sched_thread = threading.Thread(
        target=_deferred_scheduler, name=_spec.thread_name,
        daemon=_spec.daemon
    )
    _sched_thread.start()
    app.state.scheduler_host_thread = _sched_thread

    # 能力阶段（宪章决定 ④）：定时例程不再由网关 60 秒轮询线程触发，
    # 改由 LocalScheduler 的 jarvis.routine.fire 作业逐条到点触发（持久
    # 队列、重试/死信、单跑者锁）。轮询线程已删除；开机错过例程汇总
    # （R4 F-9061）改在启动段直调一次，去重在 routines 侧落盘认领。
    def _send_missed_digest() -> None:
        try:
            from src.tasks.routines import send_missed_routines_digest

            _missed_digest = send_missed_routines_digest()
            if _missed_digest.get("status") == "digested":
                logger.info(
                    "开机错过例程汇总已发送：%s 条（occurrence=%s）",
                    _missed_digest.get("count"),
                    _missed_digest.get("occurrence"),
                )
        except Exception:  # noqa: BLE001 - 汇总失败不能阻断网关启动
            logger.exception("missed routines digest failed")

    if _lazy_routes_enabled():
        # health-next7：汇总只是通知（去重认领落盘、发送失败撤回认领
        # 下次开机重试），fail-safe 非门禁，同步导入+扫库却堵 yield
        # 前 health。lazy 开时等就绪事件后后台跑；默认关同步不变。
        def _deferred_missed_digest() -> None:
            _event = getattr(app.state, "routes_start_event", None)
            if _event is not None:
                _event.wait(timeout=60)
            _send_missed_digest()
            _startup_mark("开机错过例程汇总完成")

        threading.Thread(
            target=_deferred_missed_digest,
            name="jarvis-lazy-missed-digest", daemon=True).start()
        _startup_mark("开机错过例程汇总延后后台（lazy）")
    else:
        _send_missed_digest()

    _spec = startup_thread("chat_stack_warmup")
    _warm_thread = threading.Thread(
        target=_deferred_background, name=_spec.thread_name,
        daemon=_spec.daemon
    )
    _warm_thread.start()
    app.state.chat_warmup_thread = _warm_thread
    _startup_mark(
        "核心就绪（登录/对话/模型配置可用），对话链延后 "
        f"{_warmup_grace_seconds()}s+空闲窗{_warmup_idle_delay_seconds()}s、"
        f"排程器延后 {_scheduler_grace_seconds()}s 后台启动"
    )

    _startup_report()

    # health52（2026-12-29 线3）：就绪标记后、yield 前的尾段（手机访问恢复/
    # pump/工作流调度器/durable 恢复/看门狗/磁盘探针）全部 fail-safe 非门禁，
    # 却同步堵住 uvicorn 服务 health（实测就绪 15.2s、health 22.6s@load5）。
    # JARVIS_LAZY_ROUTES 开时整段移后台 task，健康先活；默认关同步不变。
    # 关停先等 task 收尾再停组件，防尾段晚到 app.state 漏停。
    def _post_ready_tail_sync(_loop=None) -> None:
        # 手机访问：按上次记录恢复；网段变了就自动关闭并提示（不对陌生 Wi-Fi 开放）。
        try:
            from .lan_access import resume_on_startup

            resume_on_startup()
        except Exception:  # noqa: BLE001 - 恢复失败不能阻断网关启动
            logger.warning("lan access resume failed", exc_info=True)

        _startup_mark("手机访问恢复完成")

        # 事件循环停滞看门狗：僵死时把"谁占着事件循环"写进日志（不修复，只取证）。
        _loop_watchdog = LoopStallWatchdog()
        try:
            # start() 要 running loop 建 heartbeat task，尾段在线程时回投。
            if _loop is not None:
                _loop.call_soon_threadsafe(_loop_watchdog.start)
            app.state.loop_watchdog = _loop_watchdog
        except Exception:  # noqa: BLE001 - 看门狗失败不能阻断启动
            logger.warning("loop stall watchdog failed to start", exc_info=True)

        _startup_mark("事件循环看门狗启动完成")

        # S3-1 resident pump: lives and dies with this gateway process
        # (shutdown boundary stated in its status surface).
        # S3-2 binding (S3-1 leftover 2): the default pump now gets the
        # orchestrator executor + probation gate from src/ai/pump_binding.py
        # — DispatchQueue goal entries are executed via GoalTaskGraph /
        # TeamOrchestrator, and probation Bots are hard-gated by
        # check_dispatch on the pump path too.
        try:
            from ..ai.pump_binding import bind_gateway_pump as _bind_gateway_pump
            from ..ai.resident_pump import ResidentPump as _ResidentPump
            from ..ai.resident_pump import register_pump as _register_pump

            _pump = _register_pump(_bind_gateway_pump(_ResidentPump("gateway-resident")))
            if _loop is not None:
                _loop.call_soon_threadsafe(
                    lambda: asyncio.create_task(_pump.start()))
            app.state.resident_pump = _pump
            logger.info("Resident pump started (S3-1; gateway-process resident)")
        except Exception:  # noqa: BLE001 - pump failure must not block gateway
            logger.warning("resident pump start failed", exc_info=True)

        _startup_mark("resident pump 启动完成")

        # S3-4: wire circuit-breaker events into the alert push source
        # (channel existed since S3-2; this adds the missing source).
        try:
            from ..tasks.alert_push import wire_circuit_events as _wire_circuit_events

            _wire_circuit_events()
        except Exception:  # noqa: BLE001 - alert wiring must not block gateway
            logger.warning("circuit alert wiring failed", exc_info=True)

        _startup_mark("circuit 告警接线完成")

        # S3-5: 工作流调度器在 lifespan 里拉起（构造即打开工作流库并建表）。
        # 此前它在 ``gateway.workflow.build_router`` 装配期急切构造，而 main
        # 在导入期就 ``app = get_app()``，导致任何首次导入 ``src.gateway``
        # 的路径都会在当时的数据目录里新建 ``jarvis_workflows.db``（升级备份
        # 顺序依赖缺陷的根因）。只有应用真正启动才 materialize 存储；
        # ``JARVIS_WORKFLOW_SCHEDULER=0`` 时构造器不起线程，语义不变。
        try:
            from ..workflow.scheduler import get_workflow_scheduler as _get_wf_scheduler

            _get_wf_scheduler()
        except Exception:  # noqa: BLE001 - 调度器失败不能阻断网关
            logger.warning("workflow scheduler start failed", exc_info=True)

        _startup_mark("工作流调度器启动完成")

        # durable 分段恢复（全球扩展第三批分片 A）：JARVIS_DBOS_DURABLE
        # 开启时 launch DBOS 自动重放硬杀遗留的 PENDING 分段并对账
        # store；未开启时不触 DBOS，但仍对账卡死的非 durable run
        # （CAP-11：收敛 interrupted_restart，不永久假 running）。
        try:
            from ..workflow.engine import get_workflow_runtime as _get_wf_runtime

            _get_wf_runtime().recover_durable()
        except Exception:  # noqa: BLE001 - 恢复失败不能阻断网关启动
            logger.warning("workflow durable recovery failed", exc_info=True)

        _startup_mark("workflow durable 恢复完成")

        # FULLMARKS 泄漏修复 Phase 1：网关内内存看门狗。>1GB flush（gc +
        # malloc_trim），>1.2GB（连续两次采样确认）写检查点标记 + SIGTERM
        # 优雅重启——目标是永远不要 SIGBUS 死。默认开，
        # JARVIS_MEMORY_WATCHDOG=0 关闭；失败只记日志不阻断启动。
        try:
            from .memory_watchdog import MemoryWatchdog, watchdog_enabled

            if watchdog_enabled():
                _mem_watchdog = MemoryWatchdog()
                _mem_watchdog.start()
                app.state.memory_watchdog = _mem_watchdog
            else:
                logger.info("Memory watchdog disabled (JARVIS_MEMORY_WATCHDOG=0)")
        except Exception:  # noqa: BLE001 - 看门狗失败不能阻断网关
            logger.warning("memory watchdog start failed", exc_info=True)

        _startup_mark("内存看门狗启动完成")

        # FULLMARKS Phase 2 磁盘压力优雅降级：后台写探针监视器。探针连续两次
        # 失败（或任一真实写盘报磁盘满）即置降级：每日自动备份等非关键写盘
        # 暂停，关键写盘（审计）按 Phase 1 口径显性失败；探针连续两次成功
        # 即恢复。默认开，JARVIS_DISK_PRESSURE_ENABLED=0 关闭；失败只记日志
        # 不阻断启动；探针线程永不杀网关。
        try:
            from ..common.disk_pressure import (
                DiskPressureMonitor,
                pressure_enabled,
                set_disk_monitor,
            )

            if pressure_enabled():
                # P2-7 网关启动自检失败告警：磁盘压力降级是启动自检失败，须
                # 明确告警而非静默运行。on_degraded 写 ERROR 日志 + 登记
                # boot_report（/v1/ready 的 disk 检查据此出 startup_alert）；
                # on_recovered 恢复后清除登记，告警不滞留。
                def _on_disk_degraded(error: str) -> None:
                    logger.error(
                        "STARTUP ALERT: disk pressure degraded: %s; "
                        "non-critical writes paused, release disk quota",
                        error,
                    )
                    try:
                        from ..observability.boot_report import (
                            add_degraded as _add_degraded,
                        )

                        _add_degraded(
                            "disk_pressure",
                            str(_disk_monitor.probe_dir),
                            error,
                            "磁盘压力降级：写盘可能失败，请尽快释放磁盘配额"
                            "后重启网关。",
                        )
                    except Exception:  # noqa: BLE001 - 登记失败不影响降级态
                        logger.warning(
                            "disk pressure boot_report registration failed",
                            exc_info=True,
                        )

                def _on_disk_recovered() -> None:
                    try:
                        from ..observability.boot_report import (
                            clear_degraded as _clear_degraded,
                        )

                        _clear_degraded("disk_pressure")
                    except Exception:  # noqa: BLE001 - 清除失败不影响恢复态
                        logger.warning(
                            "disk pressure boot_report clear failed",
                            exc_info=True,
                        )
                    logger.info("Disk pressure recovered; startup alert cleared")

                _disk_monitor = DiskPressureMonitor(
                    on_degraded=_on_disk_degraded,
                    on_recovered=_on_disk_recovered,
                )
                _disk_monitor.start()
                # 登记为进程单例：/v1/ready 的 disk 检查读的就是它，否则
                # 读到的是一个从未探针过的空单例、永远报健康。
                set_disk_monitor(_disk_monitor)
                app.state.disk_pressure_monitor = _disk_monitor
                # 同步首探：启动期即确认一次，不等后台首个间隔才发现磁盘
                # 已满；按 confirm_failures 连探至确认降级或一次成功为止。
                for _ in range(_disk_monitor.confirm_failures):
                    _action = _disk_monitor.check_once()
                    if _action in ("ok", "degraded"):
                        break
            else:
                logger.info(
                    "Disk pressure monitor disabled "
                    "(JARVIS_DISK_PRESSURE_ENABLED=0)"
                )
        except Exception:  # noqa: BLE001 - 监视器失败不能阻断网关
            logger.warning("disk pressure monitor start failed", exc_info=True)
        _startup_mark("磁盘压力监视器启动完成")

    if _lazy_routes_enabled():
        # 尾段是同步导入/构造，放事件循环 task 里照样堵 health，须真线程。
        _tail_thread = threading.Thread(
            target=_post_ready_tail_sync,
            args=(asyncio.get_running_loop(),),
            name="jarvis-lazy-tail", daemon=True)
        _tail_thread.start()
        app.state.post_ready_thread = _tail_thread
    else:
        app.state.post_ready_thread = None
        _post_ready_tail_sync(asyncio.get_running_loop())

    _routes_event = getattr(app.state, "routes_start_event", None)
    if _routes_event is not None:
        _routes_event.set()

    yield  # App runs here

    # Shutdown
    logger.info("Shutting down Jarvis Gateway...")

    try:
        _tail_thread = getattr(app.state, "post_ready_thread", None)
        if _tail_thread is not None and _tail_thread.is_alive():
            await asyncio.to_thread(_tail_thread.join, 30)
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("post-ready tail wait failed", exc_info=True)

    # Paperclip drain 闸 shutdown 第一步关闸（停 scheduler/泵前）：
    # 先拒新 claim，再停排程，避免关停窗口新认领启动执行。已认领
    # 不杀——heartbeat/settle 不受闸影响，长任务靠租约+watchdog
    # 回收。失败只记日志，shutdown 永不抛。
    try:
        from ..integrations.paperclip.task_dispatch import (
            close_process_run_admission,
        )

        close_process_run_admission()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("dispatch admission close failed", exc_info=True)

    try:
        _mem_watchdog = getattr(app.state, "memory_watchdog", None)
        if _mem_watchdog is not None:
            _mem_watchdog.stop()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        pass

    try:
        _disk_monitor = getattr(app.state, "disk_pressure_monitor", None)
        if _disk_monitor is not None:
            _disk_monitor.stop()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        pass

    try:
        _pump = getattr(app.state, "resident_pump", None)
        if _pump is not None:
            await _pump.stop()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("resident pump stop failed", exc_info=True)

    try:
        _lw = getattr(app.state, "loop_watchdog", None)
        if _lw is not None:
            _lw.stop()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        pass

    # 先停排程器：让它把在途任务交还给队列（retry_wait），别留下"running"。
    try:
        _hosted_scheduler = getattr(app.state, "local_scheduler_host", None)
        if _hosted_scheduler is not None:
            await _hosted_scheduler.stop()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.exception("LOCAL SCHEDULER STOP FAILED (shutdown continues)")

    # S3-5: 停工作流调度器并置位后台线程关停信号。routines / 对话链预热
    # 都是守护线程，此前关停后仍会按「当时的环境」首触会话存储单例建库
    # （``conversation_store.db``），在多应用实例/测试进程里会落进别人的
    # 数据目录；关停后它们必须停手。
    try:
        _bg_stop = getattr(app.state, "background_stop", None)
        if _bg_stop is not None:
            _bg_stop.set()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        pass
    try:
        from ..workflow.scheduler import reset_workflow_scheduler as _reset_wf_scheduler

        _reset_wf_scheduler()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("workflow scheduler stop failed", exc_info=True)

    # 停插件后台激活线程（同 S3-5 类）：它逐个 activate_plugin，
    # 激活走 policy 裁定首触 policy/identity/audit 单例；关停后
    # 继续跑会按「当时的环境」建库落进别人的数据目录（CI shard3
    # 实测打红 kernel snapshot 干净状态断言）。代次取代 + 有界
    # join，当前插件激活完即停手，关停不被拖死。
    try:
        from ..kernels.plugin import stop_plugin_auto_start

        stop_plugin_auto_start(timeout=5.0)
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("plugin auto-start stop failed", exc_info=True)

    # 关掉手机访问中继：进程退出后不能留下一个还在监听局域网的端口。
    try:
        from .lan_access import shutdown_lan_access

        shutdown_lan_access()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("lan access shutdown failed", exc_info=True)

    # Stop the audit checkpointer (best-effort; never stalls shutdown long).
    try:
        _checkpointer = getattr(app.state, "audit_checkpointer", None)
        if _checkpointer is not None:
            _checkpointer.stop(timeout=5.0)
            logger.info(
                "Audit checkpointer stopped (stats=%s)",
                _checkpointer.stats.snapshot(),
            )
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.exception("AUDIT CHECKPOINTER STOP FAILED (shutdown continues)")

    # Stop the metrics evaluator loop (best-effort; never stalls shutdown long).
    try:
        _metrics_stop = getattr(app.state, "metrics_evaluator_stop", None)
        _metrics_thread = getattr(app.state, "metrics_evaluator_thread", None)
        if _metrics_stop is not None:
            _metrics_stop.set()
        if _metrics_thread is not None:
            _metrics_thread.join(timeout=5.0)
    except Exception:  # noqa: BLE001 - shutdown must never raise
        pass

    # api_usage 关机 flush（CA③）：已入队记录全部落盘再走，
    # 超时如实告警（pending 在 snapshot 暴露），不拖死关停。
    try:
        if _api_usage_flush is not None and not _api_usage_flush(timeout=5.0):
            logger.warning(
                "api usage flush timed out on shutdown; "
                "pending writes may be lost")
    except Exception:  # noqa: BLE001 - shutdown must never raise
        logger.warning("api usage flush failed", exc_info=True)

    # 关闭本机证明通道；已发放但未消费的令牌随进程一起失效。
    try:
        from . import local_proof

        local_proof.stop_all_brokers()
        local_proof.reset_token_store()
    except Exception:  # noqa: BLE001 - shutdown must never raise
        pass
    from ..kernels._registry import shutdown_all as _shutdown_all
    _shutdown_report = _shutdown_all()
    _shutdown_down = _shutdown_report.get("shutdown", [])
    _shutdown_errors = _shutdown_report.get("errors", [])
    if _shutdown_errors:
        logger.error(
            "KERNEL LIFECYCLE SHUTDOWN DEGRADED -- %d kernel(s) failed to "
            "shut down cleanly: %s",
            len(_shutdown_errors),
            _shutdown_errors,
        )
    logger.info(
        "Kernel lifecycle: shutdown=%s, skipped_not_present=%s, "
        "no_canonical_instance=%s, errors=%d",
        _shutdown_down,
        _shutdown_report.get("skipped_not_present", []),
        _shutdown_report.get("no_canonical_instance", []),
        len(_shutdown_errors),
    )
    logger.info("Gateway shutdown complete")


# ==================== FastAPI Application =============
def describe_exception(exc: BaseException, limit: int = 300) -> str:
    """把异常压成一句**可读且真实**的话（供 500 响应体使用）。

    诚实 > 好看：兜底处理器不能为了"文案统一"把真实成因吞掉，否则运维拿到
    的只有一句"发生了一个错误"，什么都做不了。同时做两件事防止走极端：

    * 保留异常类型 + 消息（"sqlite3.OperationalError: no such table: x" 本身
      就是最精确的修复指引）；
    * 截断到 `limit` 字符 —— 异常消息可能含整段 payload / 路径，原样回给
      客户端等于把内部实现细节整包倒出去。完整堆栈留在服务端日志里。
    """
    text = str(exc).strip()
    if not text:
        return type(exc).__name__
    if len(text) > limit:
        text = text[:limit] + "…(已截断)"
    return f"{type(exc).__name__}: {text}"


#: 422 响应里绝不回显原值的字段（口令、恢复码、口令短语、令牌、凭据包）。
_SENSITIVE_VALIDATION_FIELDS = frozenset({
    "password",
    "secret",
    "recovery_code",
    "passphrase",
    "code",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "authorization",
    "credential",
    "bundle",
})

#: 长度类校验错误：``input`` 是整段超长原文，必须改写成"上限/当前"的中文，
#: 绝不回显 input。覆盖 Pydantic v2 的 string/list 版本与旧命名。
_LENGTH_ERROR_TYPES = frozenset({
    "string_too_long",
    "string_too_short",
    "list_too_long",
    "list_too_short",
    "too_long",
    "too_short",
})


def _validation_label_for_loc(loc, field_labels) -> str:
    """按 loc 的最长前缀取用户可读字段名；找不到时返回「该字段」。"""

    parts = [str(part) for part in loc]
    if field_labels:
        for size in range(len(parts), 0, -1):
            key = tuple(parts[:size])
            label = field_labels.get(key)
            if label:
                return label
    return "该字段"


def _collect_validation_labels(request: Request) -> dict:
    """从当前路由的 body / query / path 模型收集「字段 -> 中文名」映射。

    Pydantic 的 ``title``/``description`` 才是给用户看的；内部 snake_case 字段名
    只用于定位，不进入响应文案。
    """

    labels: dict = {}
    route = request.scope.get("route")
    if route is None:
        return labels
    body_field = getattr(route, "body_field", None)
    model = body_model_from_field(body_field)
    model_fields = getattr(model, "model_fields", None)
    if model_fields:
        for name, info in model_fields.items():
            label = field_label_from_info(info, fallback="该字段")
            labels[("body", str(name))] = label
            alias = getattr(info, "alias", None)
            if alias:
                labels[("body", str(alias))] = label
    dependant = getattr(route, "dependant", None)
    for attribute, kind in (
        ("query_params", "query"),
        ("path_params", "path"),
        ("header_params", "header"),
        ("cookie_params", "cookie"),
    ):
        for field in getattr(dependant, attribute, []) or ():
            name = getattr(field, "name", None)
            if not name:
                continue
            labels[(kind, str(name))] = field_label_from_info(
                getattr(field, "field_info", None), fallback="该字段"
            )
    return labels


def public_validation_errors(errors, field_labels=None) -> list:
    """把 Pydantic 校验错误脱敏 + **中文化**后再回给客户端。

    规则（与模糊测试的红线一致）：

    * 禁止透传英文 ``msg``：一律按 ``type`` 映射成中文；
    * 字段名取 schema 的 ``title``/``description``，不暴露 snake_case 内部名；
    * 敏感字段（口令 / 恢复码 / 口令短语 / 令牌 / 凭据包）与整个请求体
      不返回 ``input``/``ctx``；
    * 其余错误的 ``input`` 一律截断（超长原文会随输入线性放大响应体）。
    """

    cleaned = []
    for err in errors or ():
        loc = list(err.get("loc") or ())
        names = [str(part).lower() for part in loc]
        err_type = str(err.get("type") or "")
        label = _validation_label_for_loc(loc, field_labels)
        item = {"loc": loc}
        if err_type in _LENGTH_ERROR_TYPES:
            # 原始输入只用来算长度，绝不回显；中文文案 + 字段名即可行动。
            ctx = err.get("ctx") or {}
            raw_input = err.get("input")
            actual = len(raw_input) if isinstance(raw_input, (str, list, dict)) else None
            field = ".".join(
                str(part) for part in loc
                if str(part).lower() not in ("body", "query", "path", "header", "cookie")
            )
            max_length = ctx.get("max_length") if isinstance(ctx, dict) else None
            min_length = ctx.get("min_length") if isinstance(ctx, dict) else None
            item["field"] = field or None
            if err_type in ("string_too_long", "list_too_long", "too_long") and max_length is not None:
                if field == "message":
                    item["msg"] = f"单条消息上限 {max_length} 字，当前 {actual} 字"
                    item["code"] = "message_too_long"
                else:
                    item["msg"] = f"{label}上限 {max_length} 字，当前 {actual} 字"
                    item["code"] = "value_too_long"
            elif err_type in ("string_too_short", "list_too_short", "too_short") and min_length is not None:
                item["msg"] = f"{label}至少需要 {min_length} 个字，当前 {actual} 个。"
                item["code"] = "value_too_short"
            else:
                item["msg"] = "内容长度不符合要求，请调整后重试。"
                item["code"] = "value_length_invalid"
            cleaned.append(item)
            continue

        item["type"] = err.get("type")
        item["msg"] = translate_validation_error(err_type, label, err.get("msg"))
        exposes_secret = (
            not names
            # ``loc == ["body"]`` 时 input 是整个请求体，可能同时含口令。
            or (names[0] in ("body", "json") and len(names) <= 1)
            or any(part in _SENSITIVE_VALIDATION_FIELDS for part in names)
        )
        if not exposes_secret:
            if "input" in err:
                item["input"] = trim_for_error(err["input"])
            if "ctx" in err:
                item["ctx"] = trim_for_error(err["ctx"])
        cleaned.append(item)
    return cleaned


class _SseAwareGZip(GZipMiddleware):
    """只对 ``/v1/chat/stream`` 跳过压缩，其余接口保持既有压缩行为。

    ``GZipMiddleware`` 会把 ``http.response.start`` 延迟到首个 body chunk。
    SSE 在首个 token 之前没有 chunk，浏览器因此迟迟拿不到响应头，前端 45 秒
    "等响应头"看门狗会把正常冷启动误判成超时。这里按**精确路径**豁免，
    不做"凡 SSE 都豁免"：静态资源的 ``max-age=31536000`` 缓存头仍由后续
    中间件照常处理。
    """

    async def __call__(self, scope, receive, send):
        from ..common.gateway_value import path_label, scope_or_none

        judged_scope = scope_or_none(scope)
        if judged_scope is None or judged_scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        if path_label(judged_scope.get("path")) == "/v1/chat/stream":
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)


def get_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI instance
    """
    _startup_mark("get_app 开始")
    runtime = load_runtime_config()
    production = bool(runtime["production"])
    docs_enabled = bool(runtime.get("http_docs"))
    _startup_mark("运行配置加载完成（config/default.yaml + APP_ENV）")

    # Policy Controlled: an enforced kernel action raises these. Map them to
    # honest HTTP statuses instead of letting the catch-all handler turn
    # "needs a human approval" into a 500 internal error.
    from ..kernels._crosscutting import PolicyDeferredError, PolicyDeniedError
    from ..dual_engine.computer import SidecarUnavailableError
    from ..dual_engine.protocol import SidecarError

    app = FastAPI(
        title=f"{BRAND_LOCKUP} Gateway",
        version=APP_VERSION,
        description=f"Unified API Gateway for {BRAND_LOCKUP}",
        lifespan=lifespan,
        # OpenAPI/docs are a broad reconnaissance surface (every route, every
        # schema, every query parameter). Only an explicit development switch
        # opens them; production and the no-APP_ENV default stay closed.
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    if not docs_enabled:
        logger.info(
            "Debug API surface DISABLED (APP_ENV=%s, http_docs=%s): "
            "/docs, /redoc, /openapi.json return 404",
            runtime["environment"],
            runtime.get("http_docs"),
        )
    else:
        logger.warning(
            "Debug API surface ENABLED (APP_ENV=%s): /docs, /redoc, "
            "/openapi.json are readable on this listener -- set "
            "JARVIS_HTTP_DOCS=0 or APP_ENV=production to turn them off",
            runtime["environment"],
        )

    # ==================== Middleware =============
    # Rate limiting —— 覆盖配置里列出的高成本/写入面（默认 chat + goals）。
    # 必须比 CORS **先注册**：后注册的中间件在外层，这样 429 也会经过 CORS
    # 拿到跨域响应头，控制台才能读懂"限流了"而不是只看到 CORS 报错。
    rate_cfg = runtime.get("rate_limit") or {}
    # proxy-check-b: a bare-string runtime value is one entry,
    # never tuple()-split per character into trusted networks.
    trusted_proxies = _judged_trusted_proxies(
        runtime.get("trusted_proxies"))
    if rate_cfg.get("enabled", True):
        from .rate_limiter import DEFAULT_PROTECTED_PATHS, RateLimitMiddleware

        # union：配置只能“加”路径，不能“减”——旧配置文件不能让网关失守。
        configured_paths = tuple(rate_cfg.get("paths") or ())
        app.add_middleware(
            RateLimitMiddleware,
            paths=tuple(dict.fromkeys(DEFAULT_PROTECTED_PATHS + configured_paths)),
            trusted_proxies=trusted_proxies,
        )

    # 请求体上限（server.limits.max_body_bytes / max_upload_bytes）。
    limits = runtime.get("limits") or {}
    from .http_limits import (
        BodyLimitMiddleware,
        BodyPreflightMiddleware,
        JsonBodyGuardMiddleware,
    )

    # 解析阶段的结构闸：深嵌套 / 超大容器 / 非法 UTF-8 在进 Pydantic 之前拒绝。
    # 注册在 BodyLimit **之前**，构建中间件栈时它会落在 BodyLimit 内层，
    # 因而读到的是已被大小上限约束的字节流。
    app.add_middleware(JsonBodyGuardMiddleware)

    app.add_middleware(
        BodyLimitMiddleware,
        max_body_bytes=limits.get("max_body_bytes"),
        max_upload_bytes=limits.get("max_upload_bytes"),
        max_backup_bytes=limits.get("max_backup_bytes"),
    )

    # 必填字段预检：注册在速率限制之后 => 位于其外层，422 才能抢在
    # RateLimitMiddleware 的 503 IDENTITY_UNAVAILABLE 之前返回。
    app.add_middleware(BodyPreflightMiddleware, fastapi_app=app)

    # ViewAs 只读视角（权限统一第 6 步，方案 A）：请求带
    # ``X-Jarvis-View-As`` 头（旧头 ``X-Liuhao-View-As`` 亦可）时，写方法在路由前一律 403，读请求由
    # ``require_account_principal`` 换成目标账号视角。没有该头的请求零影响。
    # 纯 ASGI 中间件，不依赖 BaseHTTPMiddleware 的任务/上下文语义。
    from .view_as import ViewAsReadOnlyMiddleware

    app.add_middleware(ViewAsReadOnlyMiddleware)

    # E19 授权中间件：默认关（JARVIS_LICENSE_REQUIRED 未设时逐请求零影响）；
    # 商业构建开启后许可证 expired/revoked/invalid/missing 一律 403，
    # 健康检查与 /v1/license/* 豁免（查状态/换证之路不堵）。
    from src.licensing.middleware import LicenseGateMiddleware

    app.add_middleware(LicenseGateMiddleware)

    # 全局单客户端每分钟预算（server.limits.rate_limit_per_minute）。
    global_rate = _rate_limit_per_minute(limits.get("rate_limit_per_minute"))
    if global_rate > 0:
        from .rate_limiter import GlobalRateLimitMiddleware

        app.add_middleware(
            GlobalRateLimitMiddleware,
            limit_per_minute=global_rate,
            trusted_proxies=trusted_proxies,
        )

    # CORS middleware —— 实际读取 config/default.yaml（+ APP_ENV 覆盖文件）的
    # server.cors.allow_origins。此前读的是 settings.get("api", {}).get(...)：
    # ConfigManager 只扫 configs/（本仓库里没有该键），于是永远落回 ["*"]，
    # 而 YAML 里写的白名单从未生效 -- "配置看起来能改，其实改不动"。
    cors = runtime["cors"]
    if production and "*" in cors["allow_origins"]:
        # 通配 + allow_credentials 等于把任意站点都当成可信来源。生产必须
        # 显式列名单，宁可在启动时报错，也不带病上线。
        raise RuntimeError(
            "生产环境禁止 CORS allow_origins='*'；请在 config/production.yaml "
            "的 server.cors.allow_origins 显式列出前端域名"
        )
    if cors["enabled"]:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors["allow_origins"],
            allow_credentials=cors["allow_credentials"],
            allow_methods=cors["allow_methods"],
            allow_headers=cors["allow_headers"],
            max_age=cors["max_age"],
            # 不暴露 X-Trace-ID，跨域的浏览器 JS 就读不到它（CORS 默认只放开
            # 简单响应头），于是"拿 trace_id 去查日志"这条唯一的排障路径在
            # 跨域部署下直接断掉。跨域也要把它交出去。
            # Idempotency-Replayed 同理（P1-5）：不暴露则跨域前端
            # 无法区分新建/回放（头本身各写端点已下发）。
            expose_headers=["X-Trace-ID", "Idempotency-Replayed"],
        )
    else:
        logger.warning(
            "CORS disabled by config (server.cors.enabled=false); cross-origin "
            "console deployments will not work"
        )

    # GZip compression（仅 /v1/chat/stream 豁免：见 _SseAwareGZip 文档）
    app.add_middleware(_SseAwareGZip, minimum_size=1000)

    # Host 白名单 + 写方法 Origin 校验（最外层安全闸，见类文档）。
    # 不论 CORS 是否启用都必须挂：两者保护的不是同一件事。
    # 生产：只额外放行"本机回环 + 本次实际监听端口"的写来源（安装版从
    # http://127.0.0.1:<随机端口> 打开控制台，端口无法提前写死进白名单）。
    # 开发：回环来源仍按显式端口列表注入，行为不变。
    guard_origins = list(cors["allow_origins"])
    loopback_port = None
    listen_port = resolve_listen_port()
    # 显式对外绑定时，手机/局域网访问的写来源按「本机 LAN IP + 实际端口」
    # 自动放行（精确来源，不退化成 ``*``）。见 ``lan_write_origins``。
    lan_bind = external_bind_enabled()
    if not production:
        guard_origins.extend(development_loopback_origins())
    else:
        loopback_port = listen_port
    app.add_middleware(
        HostGuardMiddleware,
        allowed_hosts=runtime["trusted_hosts"],
        allowed_origins=guard_origins,
        allow_ip_literals=runtime["host_guard_allow_ip_literals"],
        loopback_port=loopback_port,
        lan_bind=lan_bind,
        lan_port=listen_port if lan_bind else None,
    )
    logger.info(
        "Host allow-list (DNS-rebinding guard): %s",
        ", ".join(runtime["trusted_hosts"]),
    )

    # ==================== 请求来源中间件（本机 / 局域网手机） =============    # 只有「回环 + 中继共享密钥」才被标记为 lan；手机伪造不了 relay.secret。
    # 单独成函数是为了让测试能装同一个中间件，不必启动整个网关。
    from .device_sessions import install_origin_middleware

    install_origin_middleware(app)

    # ==================== Request logging middleware =============
    @app.middleware("http")
    async def logging_middleware(request: Request, call_next):
        start_time = time.time()

        # Trace ID from headers or generate new. Only a well-formed UUID is
        # accepted: the value goes into every log line, so an arbitrary string
        # (newlines, control chars) would be a log-injection vector.
        trace_id = request.headers.get("X-Trace-ID", "")
        if trace_id:
            try:
                trace_id = str(_uuid.UUID(trace_id))
            except (ValueError, AttributeError, TypeError):
                trace_id = ""
        if not trace_id:
            trace_id = str(_uuid.uuid4())

        # 必须落在 request.state：全局异常处理器（main.py 的
        # global_exception_handler）靠它把 500 响应和日志行串起来。此前它只
        # 是这里的局部变量，于是 500 响应里的 trace_id 恒为 "unknown" ——
        # 一个根本检索不到任何东西的死面包屑。
        request.state.trace_id = trace_id

        response = await call_next(request)

        # S3-1 资源让路：网关收到真实请求即机主活跃信号（近似口径，
        # 见 src/ai/resource_steward 的近似性标注）。触点只写内存时间
        # 戳（活动文件 touch 已节流），开销可忽略；顶层导入 holder
        # 直调，绝不在事件循环上内联 import 等导入锁（CA③）。
        try:
            _note_owner_activity()
        except Exception:  # noqa: BLE001 - steward must never break requests
            pass

        process_time = time.time() - start_time
        response.headers["X-Trace-ID"] = trace_id

        # Feed the HTTP request metrics so a scrape carries real per-request
        # samples. The label is the MATCHED ROUTE TEMPLATE, never the raw path:
        # a raw path embeds unbounded ids and every new id would permanently
        # add a label set to every HTTP histogram (measured in the 22-minute
        # soak). Instrumentation must never break the request itself, hence the
        # guard.
        #
        # Never import metrics inline here: this runs on the event
        # loop, and waiting on the import lock while a background
        # thread imports the same chain freezes every request
        # (Windows L06 HTTP 0). 只读 holder：metrics 模块被 exporter
        # 抓取或预热步任一先 import 即已注册 recorder，预热推迟
        # （H片F 空闲窗）不再让 prometheus 计数失明到第一次抓取后
        # （run 51058227339 L5）。
        # 延迟窗不依赖 prometheus：轻量模块已顶层导入，每请求
        # 无条件计数（/v1/metrics http 段从第一个请求起如实反映）；
        # recorder 只喂家族不重复记延迟窗。
        try:
            _record_http_latency(
                _http_endpoint_template(request.scope),
                response.status_code,
                process_time,
            )
        except Exception as exc:  # pragma: no cover - never fail a request
            logger.warning(f"http latency instrumentation failed: {exc}")
        _recorder = _http_prometheus_recorder()
        if _recorder is not None:
            try:
                _recorder(
                    request.method,
                    request.scope,
                    response.status_code,
                    process_time,
                )
            except Exception as exc:  # pragma: no cover - never fail a request
                logger.warning(f"http metrics instrumentation failed: {exc}")

        # B-19/B-01/13/14/17 运行时调用观察：只记登记面路由模板计数
        # （不记原始路径/载荷/凭证），为观察后分批删积累零调用证据。
        # CA③：holder 预载 + 有界队列单写者——事件循环上零内联
        # import（等导入锁冻结全循环，L06 实证）、零 SQLite 写；
        # holder 为 None（预载失败，启动段已告警）跳过，失败绝不
        # 影响请求，丢弃由 store dropped 计数如实暴露。
        _enqueue = _api_usage_enqueue
        if _enqueue is not None:
            try:
                _enqueue(
                    request.method, request.scope, response.status_code,
                    request.headers,
                )
            except Exception as exc:  # pragma: no cover
                logger.warning(f"api usage observation failed: {exc}")

        logger.info(
            f"{request.method} {request.url.path} "
            f"{response.status_code} {process_time:.4f}s "
            f"trace_id={trace_id}"
        )

        return response

    # ==================== Metrics recording middleware =============    # Feeds the REAL alert-engine emitters (MetricCollector) with live per-
    # request data: status class counters + a bounded latency window. This is
    # what makes error_rate_percent and latency_p99_ms real. It must NEVER
    # break the request, hence the guard + internal swallow.

    @app.middleware("http")
    async def metrics_middleware(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        _collector_getter = _metric_collector_getter()
        if _collector_getter is not None:
            try:
                _collector_getter().record_request(
                    process_time, response.status_code,
                    is_probe=request.url.path in PROBE_ONLY_PATHS,
                )
            except Exception as exc:  # pragma: no cover - never fail a request
                logger.warning(f"metric recording failed: {exc}")
        return response

    # 满载快速失败闸：加在最后 = 最外层，慢请求还没进业务线程池就先被挡下并
    # 返回 503；探针路径豁免（见类文档）。阈值可用 JARVIS_MAX_INFLIGHT 覆盖。
    # FULLMARKS Phase 2：shedder 接导出池 pending 作队列信号（懒导入，
    # 防循环引用；取不到时按 0 计，该路信号跳过）。
    try:
        _max_in_flight = int((os.environ.get("JARVIS_MAX_INFLIGHT") or "150").strip())
    except ValueError:
        _max_in_flight = 150
    from .load_shed import get_load_shedder

    def _export_pool_pending() -> int:
        try:
            from .export_pool import get_export_pool

            return get_export_pool().pending
        except Exception:  # noqa: BLE001 - 信号失败按 0 计，不杀网关
            return 0

    _shedder = get_load_shedder(queue_depth_fn=_export_pool_pending)
    app.add_middleware(
        OverloadGuardMiddleware, max_in_flight=_max_in_flight, shedder=_shedder
    )

    # 请求级计时（I片A）：最后注册 = 最外层。到达日志在限流等内层
    # 中间件之前落盘，内层卡死（Windows L04/L06 星饿）时日志能指出
    # 卡住的请求；慢请求（>2s）带 handler/body 分段耗时。
    from .request_timing import RequestTimingMiddleware

    app.add_middleware(RequestTimingMiddleware)

    # ==================== Exception handlers =============
    # 账号面／策略面用 ``HTTPException(detail={"code","message"})`` 表达稳定错误码。
    # 默认 FastAPI 只吐 ``{"detail": {...}}``，驾驶舱读的是顶层 ``code``；这里把
    # 结构化错误**同时**摊到顶层（``code`` / ``message`` / ``detail``），非结构化
    # detail（普通字符串）完全沿用默认行为，不影响既有端点。
    from .account_context import structured_error_body
    from .display import (
        UserReadableHTTPException,
        internal_error_body,
        is_public_5xx_detail_safe,
        sanitize_user_copy,
        user_facing_detail,
    )

    @app.exception_handler(StarletteHTTPException)
    async def structured_http_error_handler(request: Request, exc: StarletteHTTPException):
        # 唯一的 HTTPException 处理器。console 的"前端路由 404 回退"不再注册
        # 第二个 handler（那会以同一个 key 覆盖本函数，让所有 HTTPException
        # 绕过脱敏），而是挂在 ``app.state.console_fallback``，在这里先问一句。
        navigation = getattr(request.app.state, "console_fallback", None)
        if navigation is not None:
            rendered = await navigation(request, exc)
            if rendered is not None:
                return rendered

        raw_detail = exc.detail
        # 5xx 且 detail 是普通字符串：默认换成中文兜底 + trace_id。异常原文
        # （路径、表名、堆栈）只进服务端日志；任何端点都不再能靠一条
        # HTTPException 把内部细节带上屏。
        #
        # 例外是**显式标记**的 UserReadableHTTPException：它声明该文案是给用户
        # 看、可照做的（如"知识库未启用：请执行 ollama pull …"）。标记不等于免检，
        # 仍要过 is_public_5xx_detail_safe；命中路径/堆栈/SQL 时照旧掩码。
        if exc.status_code >= 500 and isinstance(raw_detail, str):
            trace_id = getattr(request.state, "trace_id", None) or "unknown"
            original = describe_exception(exc, limit=2000)
            if isinstance(exc, UserReadableHTTPException) and is_public_5xx_detail_safe(
                raw_detail
            ):
                logger.warning(
                    "http error public status=%s path=%s trace_id=%s original=%s",
                    exc.status_code,
                    request.url.path,
                    trace_id,
                    original,
                )
                detail = sanitize_user_copy(raw_detail).strip() or raw_detail
                return JSONResponse(
                    status_code=exc.status_code,
                    content={"detail": detail},
                    headers=getattr(exc, "headers", None),
                )
            logger.error(
                "http error masked status=%s path=%s trace_id=%s original=%s",
                exc.status_code,
                request.url.path,
                trace_id,
                original,
            )
            return JSONResponse(
                status_code=exc.status_code,
                content=internal_error_body(trace_id),
                headers=getattr(exc, "headers", None),
            )

        # 边界翻译：内部治理术语 / 政策编号 / 脚本路径 / 绝对路径不上屏。
        # 原始英文只进日志，面向用户的 detail 一律是"发生了什么 + 下一步"。
        detail = user_facing_detail(raw_detail, exc.status_code)
        if detail != raw_detail:
            logger.warning(
                "http error copy sanitized status=%s path=%s original=%s",
                exc.status_code,
                request.url.path,
                describe_exception(exc, limit=2000),
            )
        body = structured_error_body(detail)
        if body is not None:
            return JSONResponse(
                status_code=exc.status_code,
                content=body,
                headers=getattr(exc, "headers", None),
            )
        # 与 Starlette 默认处理器保持同一形状（``{"detail": ...}``），只换文案。
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail},
            headers=getattr(exc, "headers", None),
        )

    # 统一 422：FastAPI 默认处理器会把 ``input`` 原样回显（含口令/恢复码）。
    # 这里改成脱敏后的形状，敏感字段只保留 loc/msg/type。
    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        request: Request, exc: RequestValidationError
    ):
        labels = _collect_validation_labels(request)
        return JSONResponse(
            status_code=422,
            content=jsonable_encoder(
                {"detail": public_validation_errors(exc.errors(), labels)}
            ),
        )

    # 兜底 500 的文案必须是**可行动**的：说清哪里坏了 + 怎么查 + 怎么办。
    # 此前这里是 "An unexpected error occurred" —— 与 "Internal Server Error"
    # 是同一类：说了一半（"坏了"）却不说另外两半，操作者只能干瞪眼。这里
    # 给出三件东西：真实异常（诚实，不为了统一而吞细节）、一个真能检索到
    # 日志的 trace_id（由 logging_middleware 写入 request.state）、以及下一步
    # 动作。完整堆栈**只**进服务端日志，不进响应体。
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        trace_id = getattr(request.state, "trace_id", None) or "unknown"
        logger.error(
            "Unhandled exception trace_id=%s path=%s method=%s: %s",
            trace_id,
            request.url,
            request.method,
            describe_exception(exc, limit=2000),
            exc_info=True,
        )
        # Never echo the exception text to the caller: internal messages leak
        # table names, paths, connection strings and business data to whoever
        # can trigger the 500. The client gets a stable message + trace_id;
        # the full exception and stack go to the server log only.
        return JSONResponse(
            status_code=500,
            content=internal_error_body(trace_id),
            # The logging middleware only decorates responses that return
            # normally; an exception response must still carry the same
            # breadcrumb the body names, otherwise the two disagree.
            headers={"X-Trace-ID": trace_id},
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        # 原始 ValueError 往往是英文实现细节（``Invalid ...``、字段名、路径），
        # 直接回显就是让用户读栈。技术细节只进服务端日志，客户端拿到中性中文。
        logger.warning(
            "请求参数校验失败 path=%s method=%s: %s",
            request.url.path,
            request.method,
            exc,
        )
        return JSONResponse(
            status_code=400,
            content={
                "error": "validation_error",
                "detail": "提交的内容格式不正确，本次操作没有完成。请检查填写项后重试。",
            },
        )

    # Policy Controlled (C-2/C-3). A deferred action is NOT forbidden -- it is
    # awaiting a verified human approval grant (OD-010), so 409. A hard deny
    # (fail-closed: the engine could not even be consulted) is 403. Operators
    # must be able to tell those two apart without reading the audit log.
    #
    # The body must also be *honest about the remedy*. Measured 2026-09-12:
    # issuing a grant and then retrying over HTTP still yields 409
    # (no-grant=defer -> after-grant=defer -> inside-window=allow), because
    # ``_adjudicate`` reads the sovereignty *contextvar* and nothing consumes
    # the grant store at runtime. Per design decision §10.8.3-1 this gateway
    # deliberately exposes no route that executes a kernel action, so the copy
    # names the in-process mechanism instead of promising a retry that cannot
    # succeed. Pinned by tests/test_policy_approval_http.py.
    @app.exception_handler(PolicyDeferredError)
    async def policy_deferred_handler(request: Request, exc: PolicyDeferredError):
        logger.warning(
            "policy deferred action=%s rule=%s path=%s",
            exc.action, exc.rule_id, request.url.path,
        )
        return JSONResponse(
            status_code=409,
            content={
                "error": "policy_approval_required",
                "detail": (
                    "该操作需要人工审批，本次操作没有完成。请到「审批中心」记录"
                    "这次授权（谁、哪些动作、有效期到什么时候）；记录授权本身"
                    "不会直接放行，实际执行仍需在授权范围内完成。重复调用不会"
                    "改变结果。"
                ),
                "action": exc.action,
                "verdict": exc.verdict,
                "rule": exc.rule_id,
            },
        )

    @app.exception_handler(PolicyDeniedError)
    async def policy_denied_handler(request: Request, exc: PolicyDeniedError):
        logger.warning(
            "policy denied action=%s verdict=%s rule=%s path=%s",
            exc.action, exc.verdict, exc.rule_id, request.url.path,
        )
        return JSONResponse(
            status_code=403,
            content={
                "error": "policy_denied",
                # 原文案只说"被拒了"，不说"下一步能做什么"，操作者会去重试
                # 或去找一个并不存在的放行端点。这里把"没有放行入口"也说
                # 出来 —— 知道此路不通本身就是可行动的信息。
                "detail": (
                    "该操作被系统策略拒绝，本次操作没有完成。重复尝试不会改变"
                    "结果；如确需执行，请联系管理员调整授权后再试。"
                ),
                "action": exc.action,
                "verdict": exc.verdict,
                "rule": exc.rule_id,
            },
        )

    # 双引擎 sidecar 不可用是诚实降级（503），不是 500 内部错误：
    # 2026-12-23 live E2E 实测 sidecar 启动超时被锁 FAILED 后，依赖
    # TS 判定的端点（建 Bot/connect 汇总/语音/用量/项目/图谱等）
    # 一律 500，用户无从知道是判定服务没起来。已逐端点映射 503 的
    # 路径（workbench 建 Bot 等）不受影响，本 handler 只兜未映射的。
    async def sidecar_unavailable_handler(request: Request, exc: Exception):
        trace_id = getattr(request.state, "trace_id", None) or "unknown"
        logger.warning(
            "sidecar unavailable path=%s method=%s trace_id=%s: %s",
            request.url.path, request.method, trace_id, exc,
        )
        return JSONResponse(
            status_code=503,
            content={
                "error": "sidecar_unavailable",
                "detail": (
                    "双引擎判定服务暂时不可用，本次操作没有完成；"
                    "请到设置 → 系统健康重启双引擎后重试。"
                ),
                "trace_id": trace_id,
            },
            headers={"X-Trace-ID": trace_id},
        )

    app.add_exception_handler(SidecarUnavailableError,
                              sidecar_unavailable_handler)
    app.add_exception_handler(SidecarError, sidecar_unavailable_handler)

    # 冷启动修复（2026-12-29 预演实测）：get_app 同步导入/注册 138 个
    # router 才轮到 uvicorn 绑定，import CPU 57s 在 1.5 核满载下墙钟
    # 235s、预演 8 分钟未监听。JARVIS_LAZY_ROUTES=true 时 health 先注册、
    # 其余路由注册移后台线程，健康先活、路由随后补齐（routes_loading
    # 标记如实暴露未补齐状态）；默认关，同步行为与从前一致。
    def _register_all_routes() -> None:
        # ==================== Include routers =============
        _startup_mark("中间件注册完成，开始注册路由")

        # 鉴权闸门：单个依赖实例，供下面所有"登录后才能用"的路由复用。
        #
        # 为什么在 include_router 这一层挂，而不是逐个端点加参数：
        #   1) 一处声明 = 一处可审计。逐个端点加签名，漏掉一个就是一个洞，而且
        #      新增端点的人不会知道自己漏了；挂在这里，新增路由必须显式选择
        #      "公开"还是"走闸门"，漏挂会立刻在测试里暴 401。
        #   2) 与前端一致：console 的 Login.tsx/auth.ts 早已做了登录墙，
        #      后端此前没跟上 —— 这是"前端有门、后端有洞"的修复。
        #
        # 公开（**故意不挂**）：health(/v1/health /ready /metrics)、
        # 生产化就绪(/v1/metrics/prometheus /v1/ready/subsystems)、auth(/v1/auth/*)、
        # 以及同源静态驾驶舱（登录页本身必须能在未登录时加载）。
        from .policy import require_human_principal as _require_human
        from .account_context import (
            deny as _deny_account,
            require_account_principal as _require_account,
        )

        # 设置类写操作的收敛闸门：成员可读，写只归根账号。
        #
        # 为什么按方法而不是逐端点挂：``/v1/settings/logs`` 与 ``/v1/network/research``
        # 都是"读同一个资源 + 写同一个资源"的 REST 形状，读要留给成员（他们需要知道
        # 当前策略），写必须收归根账号。挂在 include_router 这一层，新增的写端点会
        # 自动继承，不会因为忘了加依赖而重新开口子。
        #
        # 拒绝走 ``account_context.deny``：稳定错误码 + 顶层 ``code``/``message``，
        # 前端能直接读出"只能查看、不能修改"，而不是一句无信息的 403。
        def _require_settings_owner(
            request: Request, context=Depends(_require_account)
        ):
            if request.method.upper() in {"GET", "HEAD", "OPTIONS"}:
                return context
            if not context.is_root:
                raise _deny_account(
                    403,
                    "SETTINGS_ROOT_ONLY",
                    "该设置由最高权限账号统一管理，当前账号只能查看；修改没有生效。",
                )
            return context

        if not getattr(app.state, "routes_loading", False):
            app.include_router(health_router)

        # 宿主健康（B15）：控制台健康条的 CPU / 内存 / 磁盘 / 网关状态出口。
        # 与 /api/v2/model-hub/catalog/local 同口径——控制台面、需登录；k8s 探针仍走上面
        # 未鉴权的 /v1/health 与 /v1/ready。
        from .system_health import router as system_health_router

        app.include_router(system_health_router, dependencies=[Depends(_require_human)])

        # 启动状态（只读、仅本机回环）：前端在网关启动期间用它显示"正在启动"。
        # 对外监听时远端请求不会拿到启动阶段/耗时/降级组件名。
        # 契约见 src/gateway/startup.py 的模块文档与 docs/startup-profile.md。
        from .startup import router as startup_router

        app.include_router(startup_router)

        app.include_router(api_router, prefix="/api")

        # 生产化就绪端点（Phase 7a）：/v1/metrics/prometheus、/v1/ready/subsystems
        # 公开；/v1/production/preflight 内部自带 require_human_principal 闸门。
        from .observability import router as observability_router
        app.include_router(observability_router)

        # Evolution Center（V5-V10提前）：自改代码提案/基准/分级审批/部署/回滚，
        # 管理员面，唯一权威 src.ai.evolution。
        from .evolution_api import router as evolution_router
        app.include_router(evolution_router)
        from .golden_api import router as golden_router
        app.include_router(golden_router)

        # 记忆睡眠整理状态（V3-V10前五项之二）：管理员只读计数，
        # 唯一权威 kernels/memory，整理只由夜间系统作业触发。
        from .memory_sleep_api import router as memory_sleep_router
        app.include_router(memory_sleep_router)

        # 机会与风险雷达（V3-V10前五项之三）：信号登记/扫描/计数状态，
        # 管理员面，唯一权威 src.ai.opportunity_radar，挂巡检链不造第二调度。
        from .radar_api import router as radar_router
        app.include_router(radar_router)
        # RSS/Atom 订阅监测（能力差距分片B）：Space 成员门，唯一权威
        # src.ai.rss_monitor（feedparser 解析），挂巡检链不造第二调度。
        from .rss_api import router as rss_router
        app.include_router(rss_router)
        # 深度研究证据链（能力建议第1项）：Space 成员门，唯一权威
        # src.ai.evidence_chain，复用 web_research/web_extract 不造第二
        # 研究系统；无证据结论守卫不标 supported。
        from .evidence_api import router as evidence_router
        app.include_router(evidence_router)
        # 代码知识图谱（Graphify 成熟开源，2026 热门审查 POC 通过）：
        # Space 隔离分目录，唯一权威 src.ai.code_graph，未装 extra 诚实不可用。
        from .code_graph_api import router as code_graph_router
        app.include_router(code_graph_router)
        # 技术组薄切片（候选入列 2026-12-21）：日志分析/API 调试/数据库
        # 只读守卫，Space 成员门，唯一权威 src.tech_ops；外发审批门不自批。
        from .tech_ops_api import router as tech_ops_router
        app.include_router(tech_ops_router)
        # 通用企业邮箱 IMAP/SMTP（企业应用真操作线）：Space 门 +
        # 发信恒审批，密码只用于本次连接不存储。
        from .enterprise_mail_api import router as enterprise_mail_router
        app.include_router(enterprise_mail_router)
        # 企业应用生产面（项目 Jira/CRM HubSpot/客服 Zendesk）：Space 门 +
        # 写恒审批，令牌只用于本次连接不存储，未连诚实标注。
        from .enterprise_apps_api import router as enterprise_apps_router
        app.include_router(enterprise_apps_router)
        # 通用外部请求处理（能力扩展第二轮分片C）：登记/目录匹配/草稿/
        # 跟进/发送审批门，Space 成员门，唯一权威
        # src.ai.external_requests；发送只建审批、批准只标待发送，不外发。
        from .external_requests_api import router as external_requests_router
        app.include_router(external_requests_router)
        # 情景推演+决策孪生（V3-V10下一档D）：蒙特卡洛多方案对比 +
        # 决策风格/关系图（同意门、可查可删），管理员面，唯一权威
        # src.common.scenario_sim / src.ai.decision_twin。
        from .simulation_api import router as simulation_router
        app.include_router(simulation_router)
        # 真活闭环 API（46 件日常活供前端入口，闭环第一批 12 件真跑、
        # 其余 catalog 标未接 501 不造假）：主人面，require_human 闸门；
        # 前端入口归工作台单例线，未接前 Hughes 还点不到，不算还账。
        from .real_jobs_api import router as real_jobs_router
        app.include_router(real_jobs_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：health / observability 完成")

        # 系统自生成运行状态（Phase 4 status 线）：GET /v1/status，只读。
        # 鉴权口径与上面 observability 的只读端点一致（路由自带
        # require_human_principal 闸门）；console/ 不动。
        from .status import status_router

        app.include_router(status_router)
        from .be_suggest_c import router as be_suggest_c_router
        app.include_router(be_suggest_c_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：status 完成")

        # 一键诊断包：版本/提交号/系统架构/安装方式/脱敏数据目录/健康与自检/日志尾部。
        # 内容按白名单生成，不含任何密钥（见 src/gateway/diagnostic_bundle.py）。
        from .diagnostic_bundle import router as diagnostics_router
        app.include_router(diagnostics_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：diagnostics 完成")

        # 日志占用与保留设置：成员只读，保存/清理仅根账号（持久化到数据目录）。
        from .log_settings import router as log_settings_router
        app.include_router(log_settings_router, dependencies=[Depends(_require_settings_owner)])
        _startup_mark("路由：log settings 完成")

        # P1-9：系统设置聚合端点（第三层系统管理，只供管理页调用，不放首页）。
        from .system_settings import router as system_settings_router
        app.include_router(system_settings_router, dependencies=[Depends(_require_settings_owner)])
        _startup_mark("路由：system settings 完成")

        # 工作台名字：GET 公开（登录页未登录时也要显示名字），PUT 仅根账号
        # （写闸门在端点内用 require_account_principal 收敛，见 gateway/workspace.py）。
        from .workspace import router as workspace_router
        app.include_router(workspace_router)
        _startup_mark("路由：workspace name 完成")

        # Knowledge base: canonical /v1/knowledge (unified with the rest of the
        # gateway). The deprecated /knowledge alias was removed 2026-12-21
        # (legacy cleanup batch 1, Hughes ruling).
        from src.api.routes.knowledge import router as knowledge_router

        app.include_router(knowledge_router, dependencies=[Depends(_require_human)])

        # 企业知识库：路由自带走令牌鉴权（require_viewer），这里不再套 _require_human。
        from .knowledge_enterprise import router as knowledge_enterprise_router
        app.include_router(knowledge_enterprise_router)
        _startup_mark("路由：knowledge 完成")

        # 贾维斯对话端点（真实 LLM 对话闭环）。
        from .chat import router as chat_router
        app.include_router(chat_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：chat 完成")

        # 驾驶舱遥测端点（console CEO Command Center 的真实数据源）。
        from .dashboard import router as dashboard_router
        app.include_router(dashboard_router, dependencies=[Depends(_require_human)])

        # AI 员工名册端点（真实注册表：14 内核 + 14 能力层 + provider 面）。
        from .roster import router as roster_router
        app.include_router(roster_router, dependencies=[Depends(_require_human)])

        # 个人画像端点（KAREN Personal Intelligence 的真实读写面）。
        from .profile import router as profile_router
        app.include_router(profile_router, dependencies=[Depends(_require_human)])

        # 内核生命周期可观测端点（14 内核 lifecycle 实时快照，受人类主权闸门保护）。
        from .kernels import kernels_router
        app.include_router(kernels_router, dependencies=[Depends(_require_human)])

        # AI Employee / Goal / Workflow 管理端点（真实 AgentRuntime + Employee 状态面）。
        from .ai_management import router as ai_mgmt_router
        app.include_router(ai_mgmt_router, dependencies=[Depends(_require_human)])

        # Model Hub（D 线第 2 步）：Provider/账号/模型实体、订阅 OAuth、发现/测试/绑定。
        from .model_hub_api import router as model_hub_router

        app.include_router(model_hub_router, dependencies=[Depends(_require_human)])

        # 权限中心（D 线第 3 步）：Permission Profile/Approval Policy 实体、双轴
        # evaluate、聊天审批卡。保留边界始终须 Hughes 审批。
        from .permission_center_api import router as permission_center_router

        app.include_router(permission_center_router, dependencies=[Depends(_require_human)])

        # 工作流编排与人工审批：复用 ai_management 的 _goal_viewer 作为可见范围口径。
        # 工作流走 /v1/workflow（单数），避免与上面 ai_management 的
        # /v1/workflows/{goal_id} 抢占同一路径段。
        from .workflow import build_router as _build_workflow_router
        from .approvals import build_router as _build_approval_router
        from .plans import build_router as _build_plan_router
        from .mcp import build_router as _build_mcp_router
        from .ai_management import _goal_viewer as _workflow_viewer
        from .ai_management import _goal_write_viewer as _workflow_write_viewer
        app.include_router(
            _build_workflow_router(_workflow_viewer, write_dependency=_workflow_write_viewer),
            dependencies=[Depends(_require_human)],
        )
        app.include_router(
            _build_approval_router(_workflow_viewer, write_dependency=_workflow_write_viewer),
            dependencies=[Depends(_require_human)],
        )
        # 操作台阶段：审批中心聚合 + 三档语义（/v1/approvals-center），
        # 闸门/PC 待批只读聚合进中心（决定仍走各自唯一决定面）。
        from ..ai.probation import get_default_gate as _approvals_center_gate
        from .approvals_center import build_router as _build_approvals_center_router
        from .permission_center_api import get_service as _approvals_center_pc
        from .inbox import build_router as _build_inbox_router
        from .usage_summary import build_router as _build_usage_summary_router
        from .verification import build_router as _build_verification_router

        app.include_router(
            _build_approvals_center_router(
                _workflow_viewer, write_dependency=_workflow_write_viewer,
                gate_factory=_approvals_center_gate,
                pc_factory=_approvals_center_pc,
            ),
            dependencies=[Depends(_require_human)],
        )
        # 操作台阶段：用量汇总（/v1/usage）、验证交付清单（/v1/verification）、
        # 统一收件箱（/v1/inbox）。
        app.include_router(
            _build_usage_summary_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # E19 商业化脚手架：授权状态/校验 + 收款/分发预留口（未接收款、未定价）。
        from .licensing_api import router as _licensing_router

        app.include_router(_licensing_router, dependencies=[Depends(_require_human)])
        # E20 支持通道：反馈提交 + 工单创建/查询/关闭（不建公开社区）。
        from .support_api import router as _support_router

        app.include_router(_support_router, dependencies=[Depends(_require_human)])
        # E22 成本计量：mock 计量（默认关、标 mock）/ 节省对比（未知价 null）/ 熔断判定。
        from .cost_metering_api import router as _cost_metering_router

        app.include_router(_cost_metering_router, dependencies=[Depends(_require_human)])
        app.include_router(
            _build_verification_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        app.include_router(
            _build_inbox_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # 主人汇总条五数只读聚合（/v1/owner-summary）：待审批/失败/
        # 在跑/昨夜完成/未读，复用审批/台账/通知唯一权威，不新建数据。
        from .owner_summary import build_router as _build_owner_summary_router

        app.include_router(
            _build_owner_summary_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # CAP-02 外部请求分诊（/v1/inbox/triage*）：分类/草稿/审批发送闭环。
        from .inbox_triage import build_router as _build_triage_router

        app.include_router(
            _build_triage_router(_workflow_viewer, write_dependency=_workflow_write_viewer),
            dependencies=[Depends(_require_human)],
        )
        # G5 (A10)：共享话题（/v1/threads/shared*）——多 Bot 参与者 + 交接。
        from .shared_threads import build_router as _build_shared_threads_router

        app.include_router(
            _build_shared_threads_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # S3-2 PUSH2：试用期闸门审批（apr_*）的 HTTP 处置面——手机批文深链
        # 落点与桌面端共用同一闸门账（ProbationGate.decide 唯一计数入口）。
        from .gate_approvals import build_router as _build_gate_approval_router

        app.include_router(
            _build_gate_approval_router(_workflow_viewer, write_dependency=_workflow_write_viewer),
            dependencies=[Depends(_require_human)],
        )
        app.include_router(
            _build_plan_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # MCP 内部只读工具（7-3 Step 1）：唯一允许引用适配层 mcp 子包的
        # 网关入口（见 tests/test_adapters_wiring_status.py 的白名单），
        # Owner 专属、开关默认关闭。
        app.include_router(
            _build_mcp_router(_workflow_viewer, write_dependency=_workflow_write_viewer),
            dependencies=[Depends(_require_human)],
        )
        # 多渠道接入（七家合并 P4）：webhook 端点不走人类登录（只认平台
        # 签名），所以整组路由不挂全局 _require_human，鉴权在各端点内做
        # ——管理面走 viewer + _require_root（见 src/gateway/channels.py），
        # webhook 走 Twilio/Telegram 平台签名；与 routines 路由同一做法。
        from .channels import build_router as _build_channels_router

        app.include_router(_build_channels_router(_workflow_viewer))
        # 例程：webhook 端点不走人类登录（只认密钥），所以整组路由不挂全局
        # _require_human，鉴权在各端点内做（见 src/gateway/routines.py）。
        from .routines import build_router as _build_routine_router

        app.include_router(_build_routine_router(_workflow_viewer, write_dependency=_workflow_write_viewer))
        # 调度器查询面（能力阶段，宪章决定 ④）：执行记录可查，鉴权在端点内做。
        from .scheduler_status import build_router as _build_scheduler_status_router

        app.include_router(_build_scheduler_status_router(_workflow_viewer, write_dependency=_workflow_write_viewer))
        # 凭据库（控制台 v1.0 A7）：登录/卡片/联系人条目，加密存本地
        # SecretStore；鉴权在端点内做（Owner 专属），与 routines 同一做法。
        from .vault import build_router as _build_vault_router

        app.include_router(_build_vault_router(_workflow_viewer))
        # 安全簇候选（2026-12-23）：安全5+安全20 只读/判定面，Owner 专属，
        # 鉴权在端点内做，与 vault 同一做法；状态型台账不暴露（见模块头）。
        from .security_cluster import build_router as _build_security_router

        app.include_router(_build_security_router(_workflow_viewer))
        # 示教模式（S3-2 TEACH）：录制 → 草案 → 确认成例程，鉴权在端点内做。
        from .teach import build_router as _build_teach_router

        app.include_router(_build_teach_router(_workflow_viewer))
        # 电脑操控产品面（S3-4 EXEC）：会话/动作/暂停恢复/审计，与聊天工具共用
        # DesktopSessionService 单例；审批走既有 /v1/approvals 待批面，不新造 UI。
        from .desktop_control import build_router as _build_desktop_control_router

        app.include_router(
            _build_desktop_control_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # 治理管控（S3-4 GOV）：正式暂停 / 总急停 / 每 Bot 工具白名单，鉴权在端点内做（Owner-only）。
        from .governance_control import build_router as _build_governance_router

        app.include_router(_build_governance_router(_workflow_viewer))
        # S3-4 OPS: ops console backend/data plane (UI waits for A3).
        from .ops_console import build_router as _build_ops_router

        app.include_router(
            _build_ops_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        # S3-A3 UI: chat-driven navigation (open a face by saying so in chat).
        from .chat_nav import build_router as _build_chat_nav_router

        app.include_router(
            _build_chat_nav_router(_workflow_viewer),
            dependencies=[Depends(_require_human)],
        )
        _startup_mark("路由：ai_management / dashboard / roster / profile / kernels 完成")

        # 审计可解释性查询面（P8）：真实哈希链的**只读**查询/校验入口。
        # 只读是硬约束：任何"修复链"的能力都会摧毁 tamper-evidence（见 audit.py
        # 模块 docstring）。与其余业务面一样挂人类主权闸门 —— 审计轨迹不匿名可读。
        from .audit import router as audit_router
        app.include_router(audit_router, dependencies=[Depends(_require_human)])

        # 身份 / 权限可解释性面（P9 Permissions / Identity UX）：把**已经存在**的身份
        # 内核摊开给人看 —— 谁存在、每个主体持有哪些权限。真实来源只有
        # src/kernels.identity，没有任何在本层重建的主体表。
        # 只读是硬约束：加一层 HTTP 赋权/撤权端点就是新增赋权面，而这条路径此刻没有
        # 人类复核兜底（见 identity.py 模块 docstring）。与其余业务面一样挂人类主权
        # 闸门 —— 权限账本不匿名可读。
        from .identity import router as identity_router
        app.include_router(identity_router, dependencies=[Depends(_require_human)])

        # 工作区文件可观测面（P1 产品缺口 #1）：把 AI 员工**真实写出的产物**摊开给
        # 人看 —— 浏览/读取工作区内的文件。0.4.6 起补了一个写入口
        # ``POST /v1/files/upload``（只写进自己的账号空间，见 files.py），
        # 除此之外没有其它写入口；改/删仍由执行内核的 file_write 工具经执行围栏
        # 负责，避免开一条绕过审计的落盘侧门。
        # 路径统一经 src.ai.workspace.resolve_in_workspace 收敛到工作区根之内，
        # 越界即 400。与其余业务面一样挂人类主权闸门 —— 工作区内容不匿名可读。
        from .files import router as files_router
        app.include_router(files_router, dependencies=[Depends(_require_human)])

        # tus 1.0 断点续传（arch/tus）：同一文件面权威之上的协议层，
        # Space/账号门与 upload 逐字同口径（见 tus_uploads.py）。
        from .tus_uploads import router as tus_router
        app.include_router(tus_router, dependencies=[Depends(_require_human)])

        # Projects 面（Top-3 #1 缺口之一）：把目标归类成人类可管理的项目容器。
        # 人类主权创建/读取/删除，挂 require_human_principal 闸门。
        from .projects import router as projects_router
        app.include_router(projects_router, dependencies=[Depends(_require_human)])

        # 组织架构数据面（企业工作台 P3A）：任意层级组织/岗位/任职 + 版本与影响检查。
        # 与 Projects 面一致挂人类主权闸门；组织数据按账号归属隔离，写入只作用于自己。
        from .org import router as org_router
        app.include_router(org_router, dependencies=[Depends(_require_human)])

        # 组织架构模板：模板只作参考，预览/套用必须由人触发；同样挂人类主权闸门。
        from .org_templates import router as org_templates_router
        app.include_router(org_templates_router, dependencies=[Depends(_require_human)])

        # Apps 面（Top-3 #2 缺口）：把"插件"真实呈现给人类，并允许激活（真实加载）。
        # 与 Projects 面一致，挂 require_human_principal 人类主权闸门。
        from .plugins import router as plugins_router
        app.include_router(plugins_router, dependencies=[Depends(_require_human)])

        # E15 离线能力地基：断网检测 + 降级模式 + 本地小模型 harness 面。
        # 与 Apps 面一致，挂人类主权闸门。
        from .offline import router as offline_router
        app.include_router(offline_router, dependencies=[Depends(_require_human)])

        # E16 生态/SDK：外部插件生命周期（安装/注册/执行/卸载），沙箱执行。
        from .external_plugins import router as external_plugins_router
        app.include_router(
            external_plugins_router, dependencies=[Depends(_require_human)]
        )

        from .skills import router as skills_router
        app.include_router(skills_router, dependencies=[Depends(_require_human)])

        # 事件流面（LHX-C-008 缺口）：把事件内核总线里**真实发生**的近期事件摊开给人看，
        # 只读、人类主权闸门。后端直接复用 event kernel 的内存近期事件缓冲
        # get_event_history，绝不另建一份可能分叉/造假的环形缓冲。与 Projects/Apps 面
        # 一致挂 require_human_principal 闸门。
        from .events import router as events_router
        app.include_router(events_router, dependencies=[Depends(_require_human)])

        # 信任只读面（LHX-C-010 缺口）：把信任内核的**真实**状态摊开给人看 ——
        # 撤销标记、各作用域信任分、自信任链探针、管理器统计。只读、人类主权闸门。
        # 与其余业务面一致挂 require_human_principal 闸门。
        from .trust import router as trust_router
        app.include_router(trust_router, dependencies=[Depends(_require_human)])

        # 网络只读面（LHX-C-009 缺口）：把网络总线里**真实发生**的消息与统计摊开给人看，
        # 只读、人类主权闸门。后端直接复用网络内核进程单例的 stats() 与 get_message_history()，
        # 绝不另建一份可能分叉/造假的副本。与其余业务面一致挂 require_human_principal 闸门。
        # 消息面严格只读；联网检索开关是本地偏好：成员可读，写入仅根账号。
        from .networks import router as networks_router
        app.include_router(networks_router, dependencies=[Depends(_require_settings_owner)])

        # 模型管理面（模型配置中心）：界面新增/编辑/删除/设为默认 + 连通性测试。
        # 读端点对所有已登录人类开放；写端点由 router 内的 require_model_manager
        # 单独校验收敛（admin 声称活树 root 或 model:manage）。密钥只以脱敏形式返回。
        from .models import router as models_router
        app.include_router(models_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：models（模型配置中心）完成")

        # 升级管理面（状态/检查/升级/回滚）：界面不再需要命令行。
        # 闸门沿用 require_human_principal；router 内部再收敛到 L0/L7 主权或
        # admin 角色，并对 apply/rollback 强制二次确认。api 模块只做轻量导入，
        # 重模块在请求内延迟加载（见 src/upgrade/api.py），冷启动增量约 20ms。
        from ..upgrade.api import router as upgrade_router
        app.include_router(upgrade_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：upgrade（升级管理）完成")

        # 多端同步面（U5，默认关）：管理面挂人类闸门；对端面只认配对令牌
        # （令牌在本机只存哈希，总开关关着时一律拒绝），端点内自校验。
        from .sync import peer_router as sync_peer_router
        from .sync import router as sync_router
        app.include_router(sync_router, dependencies=[Depends(_require_human)])
        app.include_router(sync_peer_router)
        _startup_mark("路由：sync（多端同步）完成")

        # 云备份快照（大升级第二季 V10，/v1/owner/cloud-backup）：与
        # account_backup 同一挂载口径——端点内逐个依赖 require_account_principal；
        # 快照本体复用凭据包的收集与加密，恢复分发回既有两条恢复路径。
        # R5-14：必须挂在 accounts 路由之前——accounts 的 GET /{principal}
        # 会先匹配，把 /cloud-backup 当成 principal 而报 404
        # ACCOUNT_SUBTREE_DENIED。
        from .cloud_backup import owner_router as cloud_backup_owner_router

        app.include_router(cloud_backup_owner_router)
        _startup_mark("路由：cloud_backup（云备份快照）完成")

        # 账号树面（注册 / 成员 / 权限 / Key 不共用 / 状态 / 恢复 / 备份）。
        # 不挂全局人类闸门：``/register``、``/activate``、``/recovery/reset``、
        # ``/backup/import``、``/roles`` 必须在登录前可用（首个注册者就是主账号）；
        # 其余端点在 router 内逐个依赖 ``require_account_principal``（令牌 → 主体），
        # 未鉴权即 401，越权一律中性 404/403。挂载顺序必须早于静态驾驶舱的 404 兜底。
        from .owner_data import owner_router as owner_data_router

        app.include_router(owner_data_router)
        _startup_mark("路由：accounts（账号树）完成")

        # 已有账号合并导入外部备份（/v1/owner/backup/import-existing）：
        # 与 accounts 同一挂载口径——不挂全局人类闸门，端点内逐个依赖
        # require_account_principal；全新实例认领仍走 accounts 里的 /backup/import。
        from .account_backup import owner_router as account_backup_owner_router

        app.include_router(account_backup_owner_router)
        _startup_mark("路由：account_backup（已有账号合并导入）完成")

        # TOTP 双重验证 + 备用码（查看/重新生成）：端点内部逐个依赖
        # ``require_account_principal``，ViewAs 只读视角一律拒绝；不挂全局
        # 人类闸门之外的额外闸门，与 accounts 同一挂载口径。
        _startup_mark("路由：totp（双重验证）完成")

        # Owner（超级管理员）面：全局总览 / 全部成员 / 全部任务 / 审计。
        # 无公开端点，全部走 require_owner（非 Owner 一律 403）；再套一层人类
        # 闸门做纵深防御。Owner 身份只来自账号树根位置，不来自请求体或令牌 claim。
        from .owner import router as owner_router
        app.include_router(owner_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：owner（超级管理员）完成")

        # 出站白名单管理（Owner 专属）：增删改只 Owner 能动，同样套人类闸门。
        from .net_guard_admin import router as net_guard_admin_router
        app.include_router(net_guard_admin_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：net-guard allowlist（出站白名单）完成")

        # 主机命令白名单管理（Owner 专属）：增删改只 Owner 能动，同样套人类闸门。
        # 出厂为空；改动需二次确认，写后下一次命令即生效，可回滚上一版。
        from .host_command_allowlist import router as host_command_allowlist_router
        app.include_router(host_command_allowlist_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：host-command allowlist（主机命令白名单）完成")

        # 记忆面（列表 / 检索 / 导出 / 代管开关）。每个端点都按令牌主体 + 账号树
        # 收敛 owner：别人的条目一律 404；主账号只读聚合整棵子树，不提供改写入口。
        from .account_memory import router as memory_router
        app.include_router(memory_router)
        _startup_mark("路由：memory（账号记忆）完成")

        # A2a 第二批后端能力（/v1/a2a）：记忆导入、备份可见性、推送合同、
        # 语言时区、邀请链接、用量上限、通知、自检、人话报错、恢复入口、
        # 多设备同步、每天 8 点待办。端点内部都要人类登录（_require_human）。
        from .a2a import router as a2a_router
        from .a2a import settings_router as a2a_settings_router

        app.include_router(a2a_router, dependencies=[Depends(_require_human)])
        app.include_router(a2a_settings_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：a2a（第二批后端能力）完成")

        # S3-1 resident pump read-only status surface (consumed by S3-4).
        from ..ai.resident_pump import build_pump_router as _build_pump_router

        app.include_router(_build_pump_router(), dependencies=[Depends(_require_human)])
        _startup_mark("路由：resident-pump（S3-1 状态面）完成")

        # S3-4 unified fleet ledger: read-only aggregate over the existing
        # stores (employees/probation, queue, task ledger, routines, pumps,
        # circuits). Owner-only, same dependency as the pump surface.
        from ..ai.fleet_status import build_fleet_router as _build_fleet_router

        app.include_router(_build_fleet_router(), dependencies=[Depends(_require_human)])
        _startup_mark("路由：fleet-status（S3-4 统一台账）完成")

        # A2b 第二批后端能力（/v1/a2b）：多人对话、搁置承接、Bot 协调、拉人进流程、
        # 操作可靠、审批核查、只报结果、问一句、一句话找东西、搬家、归类、休息提醒、
        # 只响一边、晚间小结、推送发送点。端点内部都要人类登录（_require_human）。
        from .a2b import router as a2b_router

        app.include_router(a2b_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：a2b（第二批后端能力）完成")

        # A3s 补齐七件后端能力（/v1/a3s）：自定义第三方模型地址、群聊不漏秘密、
        # 说错能纠正、升级坏了自动回滚、主账号总上限、语音危险命令须屏幕确认、
        # 数据通用格式导出。端点内部都要人类登录（_require_human）。
        from .a3s import router as a3s_router
        from .a3s import upgrade_records_router as a3s_upgrade_records_router

        app.include_router(a3s_router, dependencies=[Depends(_require_human)])
        # api196 R1b：GET /v1/upgrade/rollback-records 唯一正式面
        # （旧面 2026-12-26 Hughes 批准已删），同 _require_human 闸门。
        app.include_router(
            a3s_upgrade_records_router, dependencies=[Depends(_require_human)]
        )
        _startup_mark("路由：a3s（补齐七件后端能力）完成")

        # A3m 主/子账号规矩后端能力（/v1/a3m）：注册＋批准、Key 各用各的、记忆
        # 与技能单向吸取、主账号操控子账号 Bot、等你确认收件箱归属、助手改名、
        # 回收站 30 天。端点内部都要人类登录（_require_human）；Owner 专属接口
        # 再由模块内的 _require_owner 收口，子账号调一律 403。
        from .a3m import me_router as a3m_me_router
        from .a3m import router as a3m_router

        app.include_router(a3m_router, dependencies=[Depends(_require_human)])
        app.include_router(a3m_me_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：a3m（主/子账号规矩后端能力）完成")

        # 数据可携带性：一键导出「我的全部数据」（人可读 ZIP）、会话 Markdown 导出，
        # 以及记忆 / 知识库的回导。所有端点都按令牌主体过滤，根账号也不在这里
        # 聚合成员数据；凭据、Key 与内部路径一律不出现（见 data_portability.py）。
        from .data_portability import (
            accounts_router as data_accounts_router,
            owner_router as data_owner_router,
            chat_router as data_chat_router,
            knowledge_router as data_knowledge_router,
            memory_router as data_memory_router,
        )
        app.include_router(data_owner_router)
        app.include_router(data_accounts_router)
        app.include_router(data_chat_router, dependencies=[Depends(_require_human)])
        app.include_router(data_knowledge_router, dependencies=[Depends(_require_human)])
        app.include_router(data_memory_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：data portability（导出/回导）完成")

        # E11 被遗忘权：按账号隔离的整账号数据删除（POST /v1/owner/delete-my-data）。
        # 只删令牌主体自己的数据；用量账本、审计事件与工作区产物文件保留并如实说明
        # （见 account_erasure.py 与合规草案）。
        from .account_erasure import owner_router as erasure_owner_router
        from .account_erasure import router as erasure_router

        app.include_router(erasure_owner_router, dependencies=[Depends(_require_human)])
        app.include_router(erasure_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：account erasure（E11 删除）完成")

        # E11 §5 授权（Wave 5 D 线）：共享知识库导出授权、组织级管理员导出
        # （独立端点/专门权限/审计，与个人导出分开）、待归属区认领。
        from .org_export import export_router as export_claim_router
        from .org_export import knowledge_router as org_knowledge_router

        app.include_router(org_knowledge_router, dependencies=[Depends(_require_human)])
        # global_legacy 认领面（二十五批分片 D）：/v1/export 查无主+
        # 认领给账号；旧 /v1/accounts/unassigned 两接口 2026-12-20 批删。
        app.include_router(export_claim_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：org export（E11 §5 授权）完成")

        # E11 五项（Wave 5 D 线）：账号注销、按条目/时间点恢复、传输预告、
        # 第三方告知/服务商吊销/Key 吊销发现、自定义端点登记视图。
        from .e11_capabilities import accounts_router as e11_accounts_router
        from .e11_capabilities import privacy_router as e11_privacy_router

        app.include_router(e11_accounts_router, dependencies=[Depends(_require_human)])
        app.include_router(e11_privacy_router, dependencies=[Depends(_require_human)])
        _startup_mark("路由：e11 capabilities（五项）完成")

        # S3-4 数据可携带补齐：Owner 一键导出四类（记忆/文件/Bot 配置/台账）
        # 开放格式 ZIP，端点内 require_owner 收口 + 凭据哨兵 fail-closed。
        from .portable_export import router as portable_export_router

        app.include_router(
            portable_export_router, dependencies=[Depends(_require_human)]
        )
        _startup_mark("路由：portable export（Owner 一键导出）完成")

        # Policy Controlled 审批端点（内核层真拦截的人工授权入口，C-4）。
        # 该 router 内部已对每个端点声明 require_human_principal，这里不重复挂。
        from .policy import router as policy_router
        app.include_router(policy_router)

        # 登录端点（凭据 -> JWT）。三端（桌面/网页/手机）共用同一会话。
        from .auth import router as auth_router
        app.include_router(auth_router)

        # 离席自动锁（R7-W1 附录 B 第 383 项）：闲置超时 + 锁屏 + 再认证。
        from .idle_lock import router as idle_lock_router
        app.include_router(idle_lock_router)

        # 0.4.6 D 组：电脑操控（5-3）、小队分工、自己改代码（6-2）。
        # 三个路由都只对登录的人类开放；Owner 专属的端点在各自模块内再验根账号。
        from .automation import router as automation_router

        app.include_router(automation_router, dependencies=[Depends(_require_human)])
        from .team import router as team_router

        app.include_router(team_router, dependencies=[Depends(_require_human)])
        from .selfmod import router as selfmod_router

        app.include_router(selfmod_router, dependencies=[Depends(_require_human)])

        # 0.4.6-big A1 组：协作空间（创建/列表/任务墙/成员，SQLite 持久化）。
        from .spaces import router as spaces_router

        app.include_router(spaces_router, dependencies=[Depends(_require_human)])

        # 补修轮：工作台 Bot / 分组 / 群聊 / 置顶后端（原先只活在浏览器 localStorage）。
        from .workbench import router as workbench_router

        app.include_router(workbench_router, dependencies=[Depends(_require_human)])

        # realfix-B：公司/Space 后端持久化（一公司一 Space，Bot 真归属）。
        from .company_space_api import router as company_space_router

        app.include_router(company_space_router, dependencies=[Depends(_require_human)])

        # 跨设备同数据快照/版本 + 设备配对注册表。端点自带门禁（已登录主体
        # 或本机回环/relay 身份）；配对认领时手机尚无令牌，故不整组挂
        # _require_human，边界判定在 cross_device 模块内。
        from .cross_device import router as cross_device_router

        app.include_router(cross_device_router)

        # E 线 Living Mascots：11 状态快照/SSE 推送/avatar_id 绑定。
        # 路由自带账号鉴权（require_account_principal；SSE 另允许 ?token=
        # 兜底，与 a2a /ws/status 同口径），故不整组挂 _require_human
        # （其只读请求头，会挡住 EventSource 的 query 令牌）。
        # 适配层订阅内核 EventBus + a2a PushHub（幂等，失败不阻断启动）。
        from ..api.avatar_state_api import router as avatar_state_router

        app.include_router(avatar_state_router)
        try:
            from ..avatar_state_adapters import ensure_adapters_attached

            # 冷启动：attach 会同步 ensure sidecar，移后台线程，
            # 不堵监听（失败不阻断是既有语义）。
            threading.Thread(
                target=ensure_adapters_attached,
                name="jarvis-avatar-attach", daemon=True).start()
        except Exception:  # noqa: BLE001 - 状态适配接线失败不阻断网关启动
            logger.warning("avatar_state adapter attach failed", exc_info=True)

        # 手机设备的会话换发：只对「回环 + 中继共享密钥」签发，手机永远不输密码。
        from .device_sessions import router as device_auth_router
        app.include_router(device_auth_router)

        # 同一 Wi-Fi 手机访问开关（默认关闭；只绑一个局域网地址，不是 0.0.0.0）。
        from .lan_access import router as lan_access_router
        app.include_router(lan_access_router)

        # 7-2 远程访问开关（默认关闭；Tailscale 组网，出门也能连家里电脑）。
        # 只做“开关与状态”，登录/鉴权/审批/审计全部复用已有机制。
        from .remote_access import router as remote_access_router
        app.include_router(remote_access_router)

        # 0.4.6 F 组：语音 / OCR / 日历记账（全部走人类主权闸门；引擎没装时
        # 各端点自己返回 503 + 安装提示，不编结果）。
        from .calendar_ledger import calendar_router as f_calendar_router
        from .calendar_ledger import ledger_router as f_ledger_router
        from .ocr import router as f_ocr_router
        from .voice import router as f_voice_router

        app.include_router(f_voice_router, dependencies=[Depends(_require_human)])

        # 文档生成（2026-12-19 后端建议 D 分片 A）：reportlab/openpyxl/
        # python-pptx 成熟核心单出口，同走人类主权闸门。
        from .documents import router as documents_router

        app.include_router(documents_router, dependencies=[Depends(_require_human)])
        app.include_router(f_ocr_router, dependencies=[Depends(_require_human)])
        # be-add2 分片 B：条码解码（zxing-cpp）/ PDF 页图渲染（pypdfium2）；
        # 路由内另做 owner+Space 门（space_id 服务端验成员）。
        from .media_tools import router as media_tools_router

        app.include_router(media_tools_router, dependencies=[Depends(_require_human)])
        # 多模态理解（2026-12-20）：图/屏幕/语音/视频统一感知面，
        # 同走人类主权闸门；引擎缺失如实标不可用不编造。
        from .multimodal import router as multimodal_router

        app.include_router(multimodal_router, dependencies=[Depends(_require_human)])
        app.include_router(f_calendar_router, dependencies=[Depends(_require_human)])
        app.include_router(f_ledger_router, dependencies=[Depends(_require_human)])

        # 办公簇（2026-12-23）：排期/纪要对齐/批注/签台账/发票字段/名片，
        # 路由内 Space 成员门 fail-closed，不发送不自批不自动入账。
        from .office_api import router as office_router

        app.include_router(office_router, dependencies=[Depends(_require_human)])

        # 数据簇（2026-12-23）：报表/异常告警/竞品监视/市场情报/问卷分析，
        # 路由内 Space 成员门 fail-closed，竞品不抓取、告警不外发。
        from .data_api import router as data_router

        app.include_router(data_router, dependencies=[Depends(_require_human)])
        # 生活簇（2026-12-23）：旅行/购物手动比价/家庭预算/健康提醒/
        # 学习卡/关怀提醒，路由内 Space 成员门 fail-closed，健康面
        # Owner 专属 Bot 不可读，不预订不下单不爬电商不外发。
        from .life_api import router as life_router

        app.include_router(life_router, dependencies=[Depends(_require_human)])
        # 技术簇（2026-12-23）：功能开关/时区货币/续传账本/协作冲突/
        # 边缘/容量/灰度，路由内 Space 成员门 fail-closed，开关变更
        # Owner 专属，灰度不绕正式包门，续传落盘仍归 tus 权威。
        from .tech_cluster_api import router as tech_cluster_router

        app.include_router(tech_cluster_router,
                           dependencies=[Depends(_require_human)])

        # 智能簇（2026-12-23）：决策/评分/风险/机会/复盘/澄清/冲突/
        # 推荐/意图/摘要/记忆整理 dry-run，路由内 Space 成员门
        # fail-closed，auto_applied 恒 False 只建议不自动执行。
        from .intelligence_api import router as intelligence_router

        app.include_router(intelligence_router,
                           dependencies=[Depends(_require_human)])

        # 经营/创作/音乐簇（2026-12-24）：合同到期/供应商比价/社媒排期/
        # 批量修图/SEO/歌单/版权素材/编曲，路由内 Space 成员门
        # fail-closed，不下单不发布不冒充排名/版权/作曲；未建四项无路由。
        from .biz_api import router as biz_router

        app.include_router(biz_router, dependencies=[Depends(_require_human)])

        # 大升级第二季 V2(b)：简报语音播报（生成→合成→控制台逐段播放）。
        from .briefing import router as v2_briefing_router

        app.include_router(v2_briefing_router, dependencies=[Depends(_require_human)])

        # 大升级第二季 V2(c)：PWA Web Push（默认关；VAPID 本地生成；
        # 推送正文最小化，不带提醒标题/简报正文）。
        from .push import router as v2_push_router
        from .push import sw_router as v2_push_sw_router

        app.include_router(v2_push_router, dependencies=[Depends(_require_human)])
        app.include_router(v2_push_sw_router)

        # A3 集成与会议组：视频会议（会前入口 + 会后整理，Bot 不进会）与
        # 连接总览（Gmail / 日历 / GitHub / WhatsApp / 杰夫AI 状态与接线）。
        from .meetings import router as a3_meetings_router
        from .connections import router as a3_connections_router

        app.include_router(a3_meetings_router, dependencies=[Depends(_require_human)])
        app.include_router(a3_connections_router, dependencies=[Depends(_require_human)])
        # 连接应用中心后端（2026-12-17）：多账号/八状态/三级权限/健康异常，
        # 复用连接引擎 DB/vault/审计；回调靠 state+code 一次性交换。
        # 旧 /v1/connection-center 16 路由已于 2026-12-23 经 Hughes
        # 批准删除（观察窗零调用），账号面为唯一连接面。
        from .connect_apps import callback_router as connect_apps_callback_router
        from .connect_apps import router as connect_apps_router

        app.include_router(connect_apps_router, dependencies=[Depends(_require_human)])
        app.include_router(connect_apps_callback_router)

        # 0.4.6 E 组：提醒 HTTP API（5-10）。提醒本身是现成的 SQLite 存储 +
        # 网关进程内托管的 LocalScheduler，这里只补操作台要用的 HTTP 入口。
        from .reminders import router as reminders_router

        app.include_router(reminders_router, dependencies=[Depends(_require_human)])

        # 第三季 F2：机主视图条目注册表（内部条目 internal 标记、机主视图
        # 默认过滤；同功能双门 merged_into 收口）。面板条目唯一数据源。
        from .owner_entries import router as owner_entries_router

        app.include_router(owner_entries_router, dependencies=[Depends(_require_human)])

        # 单端口化：把驾驶舱构建产物挂到同源根路径，供桌面/网页/手机三端复用。
        # 机制是 **404 异常处理器**（见 console_static.py）：只在没有任何路由匹配时
        # 被调用，因此不可能遮蔽任何 API 路由，也与注册时机无关。没有构建产物时
        # 自动跳过，API-only 部署行为不变。
        from .console_static import mount_console, mount_ui2_workbench

        # W3：UI/UX 2.0 工作台同源挂 /ui2（零账号本地会话要求同源端口一致）。
        mount_ui2_workbench(app)
        mount_console(app)

        _startup_mark("全部路由 + 静态驾驶舱挂载完成")

        # OpenTelemetry HTTP 真接线（2026-12-21 架构补强片 B）：env 门开
        # （OTEL_EXPORTER_OTLP_ENDPOINT 已设且未 OTEL_SDK_DISABLED）才
        # setup_tracing + FastAPIInstrumentor.instrument_app，请求产生带
        # route/status 的 server span；门关不建 provider、不埋点，零出网
        # 零每请求开销。敏感头永不入 span（见 observability/tracing.py）。
        # 可观测性不得打断启动：失败只告警，服务照常。
        try:
            from ..observability.tracing import instrument_fastapi_app_from_env

            if instrument_fastapi_app_from_env(app):
                logger.info(
                    "OpenTelemetry HTTP tracing enabled "
                    "(OTEL_EXPORTER_OTLP_ENDPOINT configured)"
                )
        except Exception:  # noqa: BLE001 - 自检/可观测性不能影响服务
            logger.warning("OpenTelemetry HTTP 接线失败（服务继续）", exc_info=True)

    # 不用 env_flag：其 bool 判定走 dual-engine sidecar，sidecar 未起/
    # 缺席时 fail-closed 读默认，lazy 永不生效（本线实测 =true 仍 False）。
    # 冷启动开关必须在 sidecar 之前可判，故直读环境变量显式词表。
    _lazy_routes = _lazy_routes_enabled()
    if _lazy_routes:
        app.include_router(health_router)
        app.state.routes_loading = True
        app.state.routes_failed = False
        # health-next：延后路由等 lifespan 就绪事件再注册，不与
        # lifespan 同步阶段抢 GIL 拖 health；60s 超时兜底非硬门。
        app.state.routes_start_event = threading.Event()

        def _deferred_routes() -> None:
            app.state.routes_start_event.wait(timeout=60)
            try:
                _register_all_routes()
            except Exception:  # noqa: BLE001 - 路由补齐失败必须响亮
                logger.exception("deferred route registration failed")
                app.state.routes_failed = True
            finally:
                app.state.routes_loading = False
                _startup_mark("延后路由注册完成（JARVIS_LAZY_ROUTES）")

        threading.Thread(
            target=_deferred_routes, name="jarvis-lazy-routes",
            daemon=True).start()
    else:
        app.state.routes_loading = False
        _register_all_routes()

    return app


# Module-level app for convenience
settings = None
try:
    from ..config_manager import get_config as _get_config
    settings = _get_config()
except Exception:
    pass

app: Optional[FastAPI] = None

if settings:
    app = get_app()
