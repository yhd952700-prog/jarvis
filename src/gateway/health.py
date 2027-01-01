"""
Health Check Endpoints for Jarvis AI OS Gateway

Provides:
- /health - 存活探针 (Kubernetes livenessProbe)
- /ready - 就绪探针 (Kubernetes readinessProbe)
- 依赖组件状态检查
- 详细的系统状态报告
"""

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

from .policy import require_human_principal
import asyncio
import logging
import threading
import time
import os
import uuid
from concurrent.futures import ThreadPoolExecutor

from ..security import get_api_key_manager, get_jwt_handler, get_encryption_manager
from ..common.interval_value import finite_or_none
from ..common.redaction import redact_log_text
from ..common.refresh_value import (
    backoff_active,
    clean_dependency_check,
    in_flight,
    refresh_timeout,
    snapshot_age,
    snapshot_dict,
)
from ..observability.boot_report import display_path
from ..gateway.rate_limiter import get_rate_limiter
from ..gateway.contract import API_CONTRACT_VERSION
from ..version import APP_VERSION
from ..build_info import build_info as _build_info
from .display import decorate_health_check, provider_label, status_label

logger = logging.getLogger(__name__)

# ============================================================================
# 探针隔离（D-1 / D-2）
# ============================================================================
# 这三个探针（/v1/health、/v1/ready、/v1/metrics）曾经把各自的同步 I/O
# （模型配置库读取、密钥库统计、审计统计、身份/围栏自检……）直接跑在**事件
# 循环线程**上。宿主 CPU 吃满时一次这样的读就能占住事件循环数秒，所有请求
# （包括 /v1/health）一起排队——表现就是"整站僵死、只有重启能恢复"。
#
# 现在：探针只做内存读或线程池里的有界工作。探针线程池与业务线程池
# （anyio 的 40 个 token，被慢模型调用占满）**完全分离**，业务再忙也堵不住
# 探针；真取不到数据就快速返回 503 + 中文原因，绝不把事件循环拖住。
_PROBE_TIMEOUT_SECONDS = 2.0
_PROBE_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="jarvis-probe")

# CB3 池隔离：探针池只跑短采集（ready/metrics/status/observability）。
# 此前三类长占也挤在 4 个探针 worker 里，shield 超时不释放线程：
#   * 快照刷新（provider/依赖/构建信息，含判定 IPC，挂时可达数十秒）
#   * sidecar 手动 restart（spawn+握手，实际可达约 90s）
#   * self-heal check_once（20s 预算，可拉起组件）
# 四个并发长占即可饿死 ready/health。现分池：刷新走专用刷新池
# （3 worker 对应三类快照，各自单飞），restart/self-heal 走专用
# 控制池且按类单飞（并发调用共享同一次执行，不重复 restart）。
_REFRESH_POOL = ThreadPoolExecutor(
    max_workers=3, thread_name_prefix="jarvis-snapshot")
_CONTROL_POOL = ThreadPoolExecutor(
    max_workers=2, thread_name_prefix="jarvis-control")
_control_inflight: Dict[str, Any] = {}
_control_inflight_lock = threading.Lock()


class ProbeTimeout(RuntimeError):
    """探针在预算内拿不到结果：如实报忙，而不是无限等待。"""


async def _run_in_pool(pool, fn, timeout: float):
    """在指定线程池里跑同步工作，带硬超时。

    ``shield`` 保证超时不会取消正在跑的工作（线程无法被取消），
    超时的那次结果被丢弃，调用方快速失败；池隔离保证长占只堵
    自己那一类，不饿死探针。
    """
    timeout = refresh_timeout(timeout, _PROBE_TIMEOUT_SECONDS)
    loop = asyncio.get_running_loop()
    future = loop.run_in_executor(pool, fn)
    try:
        return await asyncio.wait_for(asyncio.shield(future), timeout)
    except asyncio.TimeoutError as exc:
        raise ProbeTimeout(f"probe exceeded {timeout}s") from exc


async def _run_probe(fn, timeout: float = _PROBE_TIMEOUT_SECONDS):
    """短采集走探针池（ready/metrics/status/observability）。"""
    return await _run_in_pool(_PROBE_POOL, fn, timeout)


async def _run_refresh(fn, timeout: float = _PROBE_TIMEOUT_SECONDS):
    """快照刷新走专用刷新池：长占不饿死 ready/health 探针。"""
    return await _run_in_pool(_REFRESH_POOL, fn, timeout)


async def _run_control(key: str, fn, timeout: float):
    """restart/self-heal 走专用控制池 + 按类单飞（CB3）。

    同类并发调用共享同一次在途执行（重复点击 restart 不重复
    respawn、self-heal 轮询不叠轮次）；调用方各自带超时，超时
    快速失败但在途执行继续，后来者仍加入同一次而不是再起一次。
    异类（restart 与 self-heal）各占控制池一 worker，互不堵，
    更不占探针池。
    """
    with _control_inflight_lock:
        future = _control_inflight.get(key)
        if future is None or future.done():
            future = _CONTROL_POOL.submit(fn)
            _control_inflight[key] = future

            def _clear(done, _key=key):
                with _control_inflight_lock:
                    if _control_inflight.get(_key) is done:
                        del _control_inflight[_key]

            future.add_done_callback(_clear)
    timeout = refresh_timeout(timeout, _PROBE_TIMEOUT_SECONDS)
    loop = asyncio.get_running_loop()
    wrapped = asyncio.wrap_future(future, loop=loop)
    try:
        return await asyncio.wait_for(asyncio.shield(wrapped), timeout)
    except asyncio.TimeoutError as exc:
        raise ProbeTimeout(f"probe exceeded {timeout}s") from exc


def warm_probe_pool(count: int = 4) -> int:
    """启动时把探针线程池的线程**全部先建好**。

    为什么：``ThreadPoolExecutor`` 的线程是"第一次 submit 时才创建"，而创建
    走的是 ``threading.Thread.start()`` —— 实测满载时这一行会在事件循环线程上
    无超时阻塞（D-1 的第二入口，见 soak 报告 §12.8）。``_run_probe`` 正是用
    ``loop.run_in_executor(_PROBE_POOL, ...)``，所以**第一个**探针请求就会在
    事件循环里建线程。预热之后，探针路径上不再有任何运行期线程创建：
    ``/v1/health`` 是最后一道可用性保障，不能把它的第一条请求赌在 Thread.start 上。

    返回**实际**预建的线程数；失败只记日志，不阻断启动。

    注意（2026-11-08 19:08 实测）：不能只连续 submit 一组空任务。空闲的 worker
    会被 ``_adjust_thread_count`` 的 ``_idle_semaphore`` 复用，线程数根本涨不到 N
    —— `rss8h4` 启动时这里只建出了 **2** 条（py-spy 里只剩 `jarvis-probe_0/1`），
    随后第三个并发探针又在事件循环里现场建线程，19:08 整站再次僵死 4 分多钟。
    这里改成"N 个任务同时卡在栅栏上"，逼迫执行器真的建出 N 条线程，再一起放行。
    """
    try:
        workers = max(1, int(count))
        workers = min(workers, int(getattr(_PROBE_POOL, "_max_workers", workers)))
        _warm_pool(_PROBE_POOL, workers)
        # CB3 新池同口径预建：刷新/控制首请求也不在事件循环上建线程。
        _warm_pool(_REFRESH_POOL, _REFRESH_POOL._max_workers)
        _warm_pool(_CONTROL_POOL, _CONTROL_POOL._max_workers)
        # 快照预填：liveness 是纯内存 peek（见 liveness_probe），
        # 启动即在刷新池单飞采样三类快照，首个 health 请求不必
        # 等刷新、也不必报 unknown；刷新失败各自退避如实降级。
        _prefill = []
        for _refresh in (_provider_snapshot_for_probe,
                         _dependency_snapshot_for_probe,
                         _build_info_snapshot_for_probe):
            try:
                _prefill.append(_REFRESH_POOL.submit(_refresh))
            except RuntimeError:  # 池已关（进程收尾）
                logger.debug("探针快照预填提交失败（刷新池已关闭）")
        # 有界等待预填落地（并行、总预算探针超时）：非 lazy 启动
        # 在 lifespan 内同步预热，首个 health 即有真实快照；
        # lazy 启动本函数在后台线程跑，等待不堵事件循环。超时
        # 不阻断启动，快照如实 unknown/stale，刷新继续后台跑。
        _deadline = time.time() + _PROBE_TIMEOUT_SECONDS
        for _future in _prefill:
            try:
                _future.result(
                    timeout=max(0.0, _deadline - time.time()))
            except Exception:  # noqa: BLE001 - 预填失败不阻断启动
                logger.debug("探针快照预填未在预算内落地", exc_info=True)
        return len(getattr(_PROBE_POOL, "_threads", ())) or workers
    except Exception:  # pragma: no cover - 预热失败不影响服务
        logger.warning("探针线程池预热失败（不影响启动）", exc_info=True)
        return 0


def _warm_pool(pool, workers: int) -> None:
    """栅栏逼迫执行器真建出 workers 条线程（见 warm_probe_pool）。"""
    gate = threading.Barrier(workers)
    futures = [pool.submit(_warm_barrier, gate) for _ in range(workers)]
    for future in futures:
        future.result(timeout=5.0)


def _warm_barrier(gate: threading.Barrier) -> None:
    """预热载体：等 N 条线程都到齐再一起放行。"""
    try:
        gate.wait(5.0)
    except threading.BrokenBarrierError:  # pragma: no cover - 线程被系统拒绝
        pass


def _redact_ready_details(value):
    """递归脱敏就绪检查：``technical_detail`` 在任何层级都不再出现。

    ``/v1/ready`` 是未鉴权可访问的探针，绝对路径、环境变量名、Traceback
    片段都不能下发（实测曾把 ``docker-compose sets /app/data/audit_store.db``
    这类部署指引直接暴露）。保留人话字段与状态字段，其余字符串统一过
    :func:`redact_log_text`。
    """
    if isinstance(value, str):
        return redact_log_text(value)
    if isinstance(value, dict):
        return {
            key: _redact_ready_details(item)
            for key, item in value.items()
            if key != "technical_detail"
        }
    if isinstance(value, list):
        return [_redact_ready_details(item) for item in value]
    return value


def _busy_response(kind: str, trace_id: str, detail: str = "") -> JSONResponse:
    """探针取数超时的快速失败响应：与业务 503 同一套**四字段**。

    ``code`` / ``message`` / ``correlation_id`` / ``retry_after`` + ``Retry-After``
    头。``status=busy`` 的语义保留在 ``code=PROBE_BUSY`` 与中文 ``message`` 里。
    ``detail``（``str(exc)``，可能带 "TypeName: msg" 与绝对路径）**不再下发**：
    探针未鉴权可访问，只留人话；技术原因脱敏后进日志，配合 ``correlation_id``
    排查。
    """
    correlation_id = trace_id if trace_id and trace_id != "unknown" else uuid.uuid4().hex[:16]
    if detail:
        logger.warning(
            "evt=probe.busy kind=%s correlation_id=%s cause=%s",
            kind, correlation_id, redact_log_text(str(detail))[:200],
        )
    payload = {
        "code": "PROBE_BUSY",
        "message": (
            f"{kind}暂时取不到数据：系统正在处理较慢的请求（探针繁忙），"
            "服务本身仍在运行，请 1 秒后重试。"
        ),
        "correlation_id": correlation_id,
        "retry_after": 1,
    }
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        headers={"Retry-After": "1", "X-Correlation-ID": correlation_id},
        content=payload,
    )


# ---------------------------------------------------------------------------
# 存活探针的 provider 快照：绝不在请求路径上读模型配置库
# ---------------------------------------------------------------------------
# ``ai_provider_status()`` 会读模型配置库（SQLite）。放在事件循环上就是
# D-1 的僵死入口。这里用一个"最多 5 秒旧"的内存快照：命中最快（零 I/O），
# 过期时在探针线程池里刷新，超时就用旧值并标注 ``stale`` —— 存活探针的
# 语义是"进程还能响应"，不是"配置库还能读"。
_PROVIDER_SNAPSHOT_TTL = 5.0
_provider_snapshot: Dict[str, Any] = {}
_provider_snapshot_at: float = 0.0
_provider_refresh_in_flight: bool = False
_provider_snapshot_lock = threading.Lock()


def _provider_snapshot_for_probe() -> Dict[str, Any]:
    """返回 provider 状态快照；过期则在**当前线程**刷新（刷新池线程）。

    单飞（CB3）：已有刷新在途时立即回旧值/未知，不重复读配置库
    堆积刷新池队列。
    """
    global _provider_snapshot, _provider_snapshot_at
    global _provider_refresh_in_flight
    with _provider_snapshot_lock:
        current = snapshot_dict(_provider_snapshot)
        age = snapshot_age(_provider_snapshot_at, time.time())
        if current and age is not None and age <= _PROVIDER_SNAPSHOT_TTL:
            return current
        if in_flight(_provider_refresh_in_flight):
            return current or {
                "type": "unknown", "mode": "unknown", "simulated": False}
        _provider_refresh_in_flight = True
    try:
        from ..ai.providers import ai_provider_status

        snapshot = snapshot_dict(ai_provider_status())
        if not snapshot:
            snapshot = {"type": "unknown", "mode": "unknown",
                        "simulated": False}
    except Exception:  # pragma: no cover - 配置读失败不该让探针失败
        snapshot = {"type": "unknown", "mode": "unknown", "simulated": False}
    with _provider_snapshot_lock:
        _provider_snapshot = snapshot
        _provider_snapshot_at = time.time()
        _provider_refresh_in_flight = False
        return dict(_provider_snapshot)


def _provider_snapshot_peek() -> tuple:
    """liveness 用：纯内存读 provider 快照 + 过期触发刷新池刷新。

    k6-load #5 实证（20 VU、p95 900ms>500ms）：liveness 此前每
    请求顺序 await 三次刷新池任务（provider/依赖/构建），哪怕
    快照新鲜也要在 3 worker 的刷新池后排队，20 并发即自排队
    饱和。peek 与 ready 的依赖 peek 同口径：只读内存、过期时
    单飞触发后台刷新、下一轮可见新值；未知如实回 unknown，
    绝不在请求路径上等刷新池。
    """
    with _provider_snapshot_lock:
        current = snapshot_dict(_provider_snapshot)
        judged_age = snapshot_age(_provider_snapshot_at, time.time())
        age = round(judged_age, 1) if judged_age is not None else None
        needs_refresh = (
            not current or age is None or age > _PROVIDER_SNAPSHOT_TTL
        ) and not in_flight(_provider_refresh_in_flight)
    if needs_refresh:
        try:
            _REFRESH_POOL.submit(_provider_snapshot_for_probe)
        except RuntimeError:  # 池已关（进程收尾）：如实回旧值
            logger.debug("provider 快照刷新触发失败（刷新池已关闭）")
    if not current:
        current = {"type": "unknown", "mode": "unknown",
                   "simulated": False}
    return current, age


# ---------------------------------------------------------------------------
# 依赖 / 构建信息快照：绝不在事件循环上跑双引擎判定 IPC
# ---------------------------------------------------------------------------
# dual246/247 把 dependency_probe 与 build_info 的判定搬到 TS 唯一权威后，
# ``missing_dependencies()`` 是每依赖一次同步 sidecar IPC（共 5 次），
# ``build_info()`` 连缓存命中判定也是一次 IPC。liveness 此前在事件循环
# 线程上同步调用两者（注释还自称纯内存——那是 find_spec 时代的旧事实）：
# IPC 一慢/一挂（sidecar 冷启动、重启、管道等待），事件循环被占住，
# health/ui2 全部 HTTP 0、进程活 CPU 低（Windows L04/L06 实证）。
#
# 现在与 provider 同口径：内存快照 + 专用刷新池有界刷新（CB3，
# 不再占探针池）。刷新单飞
# （single-flight）+ TTL 缓存 + 失败退避：health 高频轮询不重复打 IPC，
# 挂死的一次刷新不重复堆积、更不饿死 ready。快照未知/过期时诚实标
# degraded/unknown 或 stale，绝不伪造 healthy，也绝不让 liveness 非 200。
_DEPENDENCY_SNAPSHOT_TTL = 5.0
_dependency_snapshot: Optional[Dict[str, Any]] = None
_dependency_snapshot_at: float = 0.0
_dependency_refresh_in_flight: bool = False
_dependency_refresh_failed_at: float = 0.0
_dependency_snapshot_lock = threading.Lock()


def _copy_dependency_check(
    check: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    return clean_dependency_check(check)


def _dependency_snapshot_for_probe() -> tuple:
    """返回 ``(check|None, stale, age_seconds|None)``。

    只许在刷新池线程调用：刷新要跑 ``dependency_health_check()``
    （5+ 次同步 sidecar IPC）。新鲜快照零 I/O 返回；已有刷新在途或
    刚失败（退避窗内）时立即返回旧值/未知，不堆积、不重试风暴。
    """
    global _dependency_snapshot, _dependency_snapshot_at
    global _dependency_refresh_in_flight, _dependency_refresh_failed_at
    with _dependency_snapshot_lock:
        now = time.time()
        judged_age = snapshot_age(_dependency_snapshot_at, now)
        age = round(judged_age, 1) if judged_age is not None else None
        if _copy_dependency_check(_dependency_snapshot) is not None \
                and age is not None and age <= _DEPENDENCY_SNAPSHOT_TTL:
            return _copy_dependency_check(_dependency_snapshot), False, age
        if in_flight(_dependency_refresh_in_flight) or backoff_active(
                _dependency_refresh_failed_at, now,
                _DEPENDENCY_SNAPSHOT_TTL):
            return _copy_dependency_check(_dependency_snapshot), True, age
        _dependency_refresh_in_flight = True
    try:
        from ..common.dependency_probe import dependency_health_check

        check = dependency_health_check()
    except Exception as exc:  # noqa: BLE001 - 判定不可用如实标未知
        logger.warning(
            "evt=probe.dependency_refresh_failed cause=%s",
            redact_log_text(f"{type(exc).__name__}: {exc}")[:200],
        )
        with _dependency_snapshot_lock:
            _dependency_refresh_in_flight = False
            _dependency_refresh_failed_at = time.time()
            judged_age = snapshot_age(
                _dependency_snapshot_at, time.time())
            age = (round(judged_age, 1)
                   if judged_age is not None else None)
            return _copy_dependency_check(_dependency_snapshot), True, age
    cleaned = _copy_dependency_check(check)
    with _dependency_snapshot_lock:
        _dependency_refresh_in_flight = False
        if cleaned is None:
            # Non-dict check: unknown, back off; never fake healthy
            # and never leave single-flight stuck.
            _dependency_refresh_failed_at = time.time()
            judged_age = snapshot_age(
                _dependency_snapshot_at, time.time())
            age = (round(judged_age, 1)
                   if judged_age is not None else None)
            return _copy_dependency_check(_dependency_snapshot), True, age
        _dependency_snapshot = cleaned
        _dependency_snapshot_at = time.time()
        _dependency_refresh_failed_at = 0.0
        return _copy_dependency_check(_dependency_snapshot), False, 0.0


def _dependency_snapshot_memory() -> tuple:
    """纯内存读依赖快照（刷新超时兜底）：不触发任何 I/O/IPC。"""
    with _dependency_snapshot_lock:
        judged_age = snapshot_age(_dependency_snapshot_at, time.time())
        age = round(judged_age, 1) if judged_age is not None else None
        return _copy_dependency_check(_dependency_snapshot), True, age


# 构建信息运行期不变：成功采样一次后进程内常驻；失败 5 秒退避重试。
# 未知时 commit/build_time 如实为 None，绝不编造。
_BUILD_INFO_RETRY_SECONDS = 5.0
_build_info_snapshot: Optional[Dict[str, Any]] = None
_build_info_refresh_in_flight: bool = False
_build_info_refresh_failed_at: float = 0.0
_build_info_snapshot_lock = threading.Lock()


def _build_info_snapshot_for_probe() -> Dict[str, Any]:
    """返回构建信息快照；只许在刷新池线程调用（刷新含判定 IPC）。"""
    global _build_info_snapshot, _build_info_refresh_in_flight
    global _build_info_refresh_failed_at
    with _build_info_snapshot_lock:
        current = snapshot_dict(_build_info_snapshot)
        if current:
            return current
        if in_flight(_build_info_refresh_in_flight) or backoff_active(
                _build_info_refresh_failed_at, time.time(),
                _BUILD_INFO_RETRY_SECONDS):
            return {}
        _build_info_refresh_in_flight = True
    try:
        info = _build_info()
    except Exception as exc:  # noqa: BLE001 - 未知如实报空，不阻断探针
        logger.warning(
            "evt=probe.build_info_refresh_failed cause=%s",
            redact_log_text(f"{type(exc).__name__}: {exc}")[:200],
        )
        with _build_info_snapshot_lock:
            _build_info_refresh_in_flight = False
            _build_info_refresh_failed_at = time.time()
        return {}
    cleaned = snapshot_dict(info)
    with _build_info_snapshot_lock:
        _build_info_refresh_in_flight = False
        if not cleaned:
            _build_info_refresh_failed_at = time.time()
            return {}
        _build_info_snapshot = cleaned
        _build_info_refresh_failed_at = 0.0
        return dict(_build_info_snapshot)


def _build_info_snapshot_memory() -> Dict[str, Any]:
    """纯内存读构建信息快照（刷新超时兜底）。"""
    with _build_info_snapshot_lock:
        return snapshot_dict(_build_info_snapshot)


def _dependency_snapshot_peek() -> tuple:
    """ready 采集用：纯内存读快照 + 过期时触发刷新池刷新（CB3）。

    ready 此前在探针池线程内联刷新（5+ 次判定 IPC），刷新一挂
    就占住探针 worker 饿死后续 ready 轮询。现在只读内存：新鲜
    回 current、过期回 stale 明示、未知回 unknown 明示（BY 语义
    不变），刷新在专用刷新池单飞进行，下一轮轮询即见新值。
    """
    with _dependency_snapshot_lock:
        now = time.time()
        judged_age = snapshot_age(_dependency_snapshot_at, now)
        age = round(judged_age, 1) if judged_age is not None else None
        check = _copy_dependency_check(_dependency_snapshot)
        stale = check is None or age is None \
            or age > _DEPENDENCY_SNAPSHOT_TTL
        needs_refresh = stale and not in_flight(
            _dependency_refresh_in_flight) and not backoff_active(
                _dependency_refresh_failed_at, now,
                _DEPENDENCY_SNAPSHOT_TTL)
    if needs_refresh:
        try:
            _REFRESH_POOL.submit(_dependency_snapshot_for_probe)
        except RuntimeError:  # 池已关（进程收尾）：如实回旧值
            logger.debug("依赖快照刷新触发失败（刷新池已关闭）")
    return check, stale, age


def _build_info_snapshot_peek() -> Dict[str, Any]:
    """metrics 采集用：纯内存读构建信息 + 未知时触发刷新（CB3）。

    与依赖快照同口径：metrics 不再在探针池内联判定 IPC，未知
    如实回空（commit/build_time 为 None），刷新落地后下一轮可见。
    """
    with _build_info_snapshot_lock:
        current = snapshot_dict(_build_info_snapshot)
        if current:
            return current
        needs_refresh = not in_flight(
            _build_info_refresh_in_flight) and not backoff_active(
                _build_info_refresh_failed_at, time.time(),
                _BUILD_INFO_RETRY_SECONDS)
    if needs_refresh:
        try:
            _REFRESH_POOL.submit(_build_info_snapshot_for_probe)
        except RuntimeError:
            logger.debug("构建信息刷新触发失败（刷新池已关闭）")
    return {}


def _decorate_ai_provider(ai: Dict[str, Any]) -> Dict[str, Any]:
    """给 ``ai_provider`` 补人话字段；旧字段（type/mode/source）保持不变。"""
    if not isinstance(ai, dict):
        return ai
    ai = dict(ai)
    provider = provider_label(ai.get("type"))
    mode = str(ai.get("mode") or "").strip().lower()
    if mode == "invalid":
        state = "配置有误"
    elif mode == "mock":
        state = "模拟模式（不会产生真实模型调用）"
    else:
        state = "真实模型"
    ai["display_name"] = provider
    ai["display_status"] = f"{provider} · {state}"
    ai["status_label"] = state
    return ai


health_router = APIRouter(prefix="/v1", tags=["health"])

#: 本模块被导入的时刻，用作"/metrics 的运行时长"基准。
#: 这是一个真实可得的量（进程从加载网关到现在的秒数），
#: 而不是曾经常用的 ``time.time()`` —— 那是时间戳，冒充不了运行时长。
_PROCESS_START = time.time()


@health_router.get("/health", include_in_schema=False)
async def liveness_probe(request: Request) -> JSONResponse:
    """
    Liveness probe - Kubernetes 检查容器是否存活。

    返回 200 表示容器运行正常，可以被调度器调用。

    这是**纯内存路径**：不读配置库、不碰审计库、不开连接、不跑判定 IPC。
    provider / 依赖 / 构建信息都来自专用刷新池维护的内存快照（单飞有界
    刷新）；事件循环线程上只有内存读。取不到快照时如实标注
    ``stale``/``unknown`` 并降级，但依然返回 200 —— "进程能响应"是它
    唯一的语义，不能因为下游慢就判死，更不能被下游挂住。
    """
    trace_id = request.headers.get("X-Trace-ID", "unknown")

    # 纯内存 peek（k6-load #5 根因修复）：此前每请求顺序 await
    # 三次刷新池任务，新鲜快照也要排队，20 并发自饱和 p95
    # 900ms。peek 只读内存、过期单飞触发后台刷新（启动时
    # warm_probe_pool 已预填），请求路径零池等待。
    try:
        ai_provider, snapshot_age = _provider_snapshot_peek()
    except Exception:  # pragma: no cover - 探针失败不改变存活判定
        ai_provider = {"type": "unknown", "mode": "unknown", "simulated": False}
        snapshot_age = None
    ai_provider = _decorate_ai_provider(ai_provider)
    ai_provider["snapshot_age_seconds"] = snapshot_age

    # 依赖诚实（2026-12-21 审计 P0-2）：核心依赖缺失时进程仍存活
    # （HTTP 200，存活语义不变），但 status 降级为 degraded 并列明
    # 缺失组件，绝不报 ok 掩盖带病运行。dual246 后判定是同步 sidecar
    # IPC，绝不在事件循环上跑：读内存快照，刷新在专用刷新池单飞
    # 有界执行（CB3，不占探针池）；快照未知/刷新超时如实标
    # degraded+unknown，不伪造 healthy。
    try:
        dependency_check, dependency_stale, dependency_age = \
            _dependency_snapshot_peek()
    except Exception:  # noqa: BLE001 - 探针失败不改变存活判定
        dependency_check, dependency_stale, dependency_age = \
            _dependency_snapshot_memory()
    dependency_unknown = dependency_check is None
    missing_deps = (
        dependency_check.get("missing") or [] if dependency_check else [])

    # 构建信息同理（dual247 判定 IPC，连缓存命中也要打 IPC）：读快照，
    # 未知时 commit/build_time 为 None 如实报，不在事件循环上等 IPC。
    try:
        build_snapshot = _build_info_snapshot_peek()
    except Exception:  # noqa: BLE001 - 探针失败不改变存活判定
        build_snapshot = _build_info_snapshot_memory()

    # sidecar 故障明示降级（2026-12-21 审计 P1-2）：双引擎判定核
    # 硬故障（failed/stopped/急停）时建 Bot/成员判定成片 fail-closed，
    # health 此前仍报 ok，用户无从自查。只读内存态分类（不拉起
    # sidecar）；懒启动 not_started/启动中不是故障，不降级。未鉴权
    # 探针只投影状态字段，不泄漏 last_error 路径/pid 等部署细节。
    try:
        from ..dual_engine.computer import sidecar_health_check

        _sidecar = sidecar_health_check()
    except Exception:  # noqa: BLE001 - 健康面不能因读取 sidecar 态中断
        _sidecar = {
            "status": "degraded",
            "state": "unknown",
            "display_status": "双引擎状态未知",
            "user_message": "无法读取双引擎状态，相关判定可能已暂停。",
            "needs_manual_restart": False,
        }
    if not isinstance(_sidecar, dict):
        _sidecar = {"state": "unknown", "needs_manual_restart": False}
    sidecar_hard_down = (
        _sidecar.get("state") in ("failed", "stopped", "unknown")
        or _sidecar.get("emergency_stopped") is True
        or _sidecar.get("global_emergency_stop") is True
    )
    sidecar_view = {
        "status": "degraded" if sidecar_hard_down else _sidecar.get("status"),
        "state": _sidecar.get("state"),
        "display_status": _sidecar.get("display_status"),
        "user_message": _sidecar.get("user_message"),
        "needs_manual_restart": _sidecar.get("needs_manual_restart") is True,
    }
    routes_loading = bool(
        getattr(request.app.state, "routes_loading", False))
    routes_failed = bool(
        getattr(request.app.state, "routes_failed", False))
    health_status = (
        "degraded"
        if (missing_deps or dependency_unknown or sidecar_hard_down
            or routes_loading or routes_failed)
        else "ok"
    )

    return JSONResponse(
        content={
            "status": health_status,
            "service": "jarvis-gateway",
            "timestamp": time.time(),
            "trace_id": trace_id,
            "version": APP_VERSION,
            "commit": build_snapshot.get("commit"),
            "build_time": build_snapshot.get("build_time"),
            # 根入口实际形态（ui2 工作台 / console 旧驾驶舱）：桌面壳据此
            # 拒绝复用驻留的旧版网关，避免把用户送进旧登录页。
            "default_entry": getattr(request.app.state, "default_entry", None),
            "routes_loading": routes_loading,
            "routes_failed": routes_failed,
            "api_contract": API_CONTRACT_VERSION,
            "ai_provider": ai_provider,
            "dependencies": {
                "status": (
                    "degraded"
                    if (missing_deps or dependency_unknown) else "healthy"
                ),
                "state": (
                    "unknown" if dependency_unknown
                    else "stale" if dependency_stale else "current"
                ),
                "stale": dependency_stale,
                "snapshot_age_seconds": dependency_age,
                "missing": missing_deps,
            },
            "dual_engine_sidecar": sidecar_view,
            "status_label": status_label(health_status),
            "user_message": (
                "服务正在运行，但缺少核心运行依赖（"
                + "、".join(item["package"] for item in missing_deps)
                + "），对应能力已降级"
                if missing_deps
                else "服务正在运行，但运行依赖状态暂时未知"
                "（判定服务未响应），对应能力可能已降级"
                if dependency_unknown
                else "服务正在运行，但双引擎判定服务不可用，"
                "建员工/成员判定等能力已暂停；到设置 → 系统健康重启双引擎"
                if sidecar_hard_down
                else "路由补齐失败，部分功能不可用，请查看启动日志后重启"
                if routes_failed
                else "服务正在启动，路由还在补齐"
                if routes_loading
                else "服务正在运行，可以接收请求"
            ),
        },
        status_code=status.HTTP_200_OK,
    )


#: 关键内核：任何一项在启动时未到 READY 都会让对应能力缺失且难以察觉。
#: 只影响对应能力，不逐个列出成多项检查——/v1/ready 用一个聚合项 ``kernels``。
#: 非关键内核失败只在同一项里作告警，不阻断就绪。
_CRITICAL_KERNELS: Dict[str, str] = {
    "audit": "审计留痕与证据核验",
    "identity": "账号身份与登录校验",
    "security": "敏感操作的安全裁决",
    "policy": "高风险动作的策略门禁",
    "execution": "工具/任务执行与记录",
}


def _kernels_readiness(report: Any, wired: bool = True) -> tuple:
    """把启动时的内核生命周期报告翻成一个聚合检查项（不逐个撑长列表）。

    数据来源只有 ``main.py`` 在 ``initialize_all()`` 之后写入
    ``app.state.kernel_lifecycle_report`` 的同一份报告（含启动快照）。这里不
    重新驱动内核、不创建实例，只读。

    为什么用「启动快照」而不是当前的 ``snapshot()``：多数内核是惰性单例，
    在 ``initialize_all()`` 之后才由请求路径首次创建（例如审计存储由断点器
    创建），它们的 ``lifecycle`` 天然停在 ``UNINITIALIZED``。若把「现在存在但
    未 READY」一律判失败，**每次开机都会 503**。所以只对「启动时就存在、被
    驱动过」的关键内核判 READY；启动后新建的惰性实例不算故障。
    """
    if not wired:
        # 直接调用（非网关请求对象）：不臆造内核状态。
        return (
            {
                "status": "healthy",
                "display_status": "内核状态未接入",
                "user_message": "内核生命周期报告未接入就绪检查。",
                "critical_not_ready": [],
                "optional_not_ready": [],
            },
            "",
        )
    if not isinstance(report, dict):
        # 网关注入了这条检查却没拿到报告：这是接线断了，不能静默放行。
        return (
            {
                "status": "unhealthy",
                "display_status": "内核状态未接入",
                "display_name": "内核生命周期",
                "user_message": (
                    "内核生命周期报告缺失：无法确认关键内核是否就绪，"
                    "请检查网关启动装配。"
                ),
                "critical_not_ready": [],
                "optional_not_ready": [],
            },
            "Kernels: lifecycle report is missing",
        )

    boot_snapshot = report.get("snapshot") or {}
    errors = report.get("errors") or []
    error_by_name = {
        str(item.get("name") or ""): str(item.get("error") or "")
        for item in errors
        if isinstance(item, dict)
    }

    critical_not_ready: list = []
    optional_not_ready: list = []
    checked: set = set()

    for name, item in boot_snapshot.items():
        if not isinstance(item, dict) or not item.get("has_instance"):
            continue
        checked.add(name)
        lifecycle = str(item.get("lifecycle") or "").strip().lower()
        if lifecycle == "ready" and name not in error_by_name:
            continue
        entry = {
            "name": name,
            "lifecycle": lifecycle or "unknown",
            "error": error_by_name.get(name, ""),
        }
        if name in _CRITICAL_KERNELS:
            entry["impact"] = _CRITICAL_KERNELS[name]
            critical_not_ready.append(entry)
        else:
            optional_not_ready.append(entry)

    # 启动报告里有错误、但快照没收录（实例在快照之后才出现）的关键内核也要报。
    for name, detail in error_by_name.items():
        if name in _CRITICAL_KERNELS and name not in checked:
            critical_not_ready.append(
                {
                    "name": name,
                    "lifecycle": "unknown",
                    "error": detail,
                    "impact": _CRITICAL_KERNELS[name],
                }
            )

    check: Dict[str, Any] = {
        "critical_not_ready": critical_not_ready,
        "optional_not_ready": optional_not_ready,
    }
    if critical_not_ready:
        names = "、".join(item["name"] for item in critical_not_ready)
        impacts = "；".join(
            f"{item['name']}（影响{item['impact']}）" for item in critical_not_ready
        )
        check.update(
            {
                "status": "unhealthy",
                "display_status": "关键内核未就绪",
                "display_name": "内核生命周期",
                "user_message": (
                    f"关键内核未就绪：{impacts}。"
                    f"相关能力可能缺失，其余服务仍可用；请在诊断页查看 {names}。"
                ),
            }
        )
        return check, f"Kernels: {names} did not reach READY"

    if optional_not_ready:
        names = "、".join(item["name"] for item in optional_not_ready)
        check.update(
            {
                "status": "degraded",
                "advisory": True,
                "blocks_readiness": False,
                "display_status": "非关键内核未就绪",
                "display_name": "内核生命周期",
                "user_message": (
                    f"关键内核均已就绪；非关键内核未就绪（{names}），"
                    "不影响核心功能，仅在相关能力上可能缺失。"
                ),
            }
        )
        return check, ""

    check.update(
        {
            "status": "healthy",
            "display_status": "内核运行正常",
            "display_name": "内核生命周期",
            "user_message": "启动时存在的关键内核均已到达 READY。",
        }
    )
    return check, ""


def _metrics_readiness() -> tuple:
    """指标链路的可观测性检查（告警级，不阻断就绪）。

    recorder/collector 接线唯一权威在 ``http_latency`` holder：metrics
    模块被 exporter 抓取或预热步任一先 import 即注册。预热步导入失败后
    ``_metrics_import_attempted`` 为 True 而 holder 仍空——此时 Prometheus
    没有请求样本、错误率告警全盲，这是"监控失明"，不是"业务断服"，
    所以按告警处理（``blocks_readiness=False``）：总览显示、但不让
    /v1/ready 503。

    holder 已接线（哪怕预热步还没跑）即正常；两者皆无且预热未尝试
    是正常的启动窗口，不报问题。
    """
    try:
        from . import main as _gateway_main
        from ..observability.http_latency import (
            http_prometheus_recorder,
            metric_collector_getter,
        )

        attempted = bool(getattr(_gateway_main, "_metrics_import_attempted", False))
        collector = metric_collector_getter()
        recorder = http_prometheus_recorder()
    except Exception:  # pragma: no cover - 装配异常不能反过来打断探针
        attempted, collector, recorder = False, None, None

    if collector is not None and recorder is not None:
        return (
            {
                "status": "healthy",
                "advisory": True,
                "blocks_readiness": False,
                "display_status": "指标链路正常",
                "display_name": "监控链路",
                "user_message": "请求指标已接入，错误率告警可正常评估。",
            },
            "",
        )

    if not attempted:
        return (
            {
                "status": "healthy",
                "advisory": True,
                "blocks_readiness": False,
                "display_status": "指标链路预热中",
                "display_name": "监控链路",
                "user_message": "指标链路尚未完成预热，启动后会自动接入。",
            },
            "",
        )

    missing = [
        label
        for label, value in (("指标采集", collector), ("Prometheus 导出", recorder))
        if value is None
    ]
    return (
        {
            "status": "degraded",
            "advisory": True,
            "blocks_readiness": False,
            "display_status": "监控链路不可用",
            "display_name": "监控链路",
            "user_message": (
                "指标链路不可用"
                f"（{'、'.join(missing)} 未加载）：Prometheus 没有请求样本，"
                "错误率告警会失明；业务请求不受影响。"
            ),
        },
        "Metrics: instrumentation unavailable -- error-rate alerting is blind",
    )


def _execution_dedupe_advisories() -> list:
    """读取执行内核的幂等去重告警（单独成函数，便于测试替换）。

    取不到时返回空列表：探针本身不能因为导入失败而误报。
    """
    try:
        from ..kernels.execution import dedupe_advisories

        return list(dedupe_advisories() or [])
    except Exception:  # pragma: no cover - 装配异常不能反过来打断探针
        return []


def _idempotency_readiness(advisories: Any) -> tuple:
    """幂等账本的可用性检查（告警级，不阻断就绪）。

    journal 未接入 / 账本写不进去时，硬副作用动作的重复投递无法被去重，
    同一动作（发消息、调外部接口、启动外部可见服务）可能产生第二次不可撤销
    后果。这件事不允许静默，但也不该让业务断服，所以按 advisory 展示
    （``blocks_readiness=False``）。
    """
    items = [item for item in (advisories or []) if isinstance(item, dict)]
    if not items:
        return (
            {
                "status": "healthy",
                "advisory": True,
                "blocks_readiness": False,
                "display_status": "幂等去重正常",
                "display_name": "幂等去重",
                "user_message": "幂等账本已接入：不可重入动作的重复投递会复用首次结果。",
            },
            "",
        )

    codes = sorted({str(item.get("code") or "") for item in items})
    # 严重度排序：硬副作用被拒绝 > 账本写失败 > 安全能力放行告警。
    priority_codes = (
        "hard_side_effect_without_ledger",
        "journal_write_failed",
        "ledger_missing_safe_replay",
    )
    lead = items[0]
    for code in priority_codes:
        matched = [item for item in items if item.get("code") == code]
        if matched:
            lead = matched[0]
            break

    user_message = " ".join(
        str(item.get("user_message") or "").strip()
        for item in items
        if str(item.get("user_message") or "").strip()
    )

    capabilities: set = set()
    blocked: set = set()
    for item in items:
        caps = item.get("capabilities")
        if isinstance(caps, list):
            capabilities.update(str(cap) for cap in caps if cap)
        if item.get("capability"):
            capabilities.add(str(item.get("capability")))
        if item.get("code") == "hard_side_effect_without_ledger" and isinstance(caps, list):
            blocked.update(str(cap) for cap in caps if cap)
    if blocked:
        user_message += (
            f"（本次被挡下的硬副作用能力：{'、'.join(sorted(blocked))}）"
        )
    if not user_message:
        user_message = "幂等去重存在告警，请检查 journal 装配与写入权限。"

    check = {
        "status": "degraded",
        "advisory": True,
        "blocks_readiness": False,
        "display_status": lead.get("display_status") or "幂等去重告警",
        "display_name": "幂等去重",
        "user_message": user_message,
        "codes": codes,
        "capabilities": sorted(capabilities),
        "occurrences": sum(int(item.get("occurrences") or 0) for item in items),
        "first_seen_at": lead.get("first_seen_at"),
        "last_seen_at": lead.get("last_seen_at"),
    }
    if "hard_side_effect_without_ledger" in codes:
        detail = (
            "Idempotency: hard side-effect capabilities were refused because no "
            "journal is wired -- attach an ExecutionJournal to run them"
        )
    elif "journal_write_failed" in codes:
        detail = (
            "Idempotency: ledger write failed -- non-reentrant actions were refused"
        )
    else:
        detail = (
            "Idempotency: ledger not wired -- read-only/reentrant actions allowed, "
            "hard side-effect actions refused"
        )
    return check, detail


def _scheduler_readiness(
    host: Any,
    boot_thread: Any,
    wired: bool,
    start_deadline: Any = None,
    start_timeout_s: Any = None,
) -> tuple:
    """把排程器托管状态翻成就绪检查项（不另建状态）。

    唯一事实来源是 ``main.py`` 启动时写入 ``app.state.local_scheduler_host`` 的
    ``HostedLocalScheduler``：``running`` 与 ``start_error`` 由
    ``src/tasks/scheduler_host.py`` 维护，这里只读。

    真实故障（``start_error`` 非空，例如旧库缺列 ``no such column``）必须
    ``unhealthy``：这是"提醒与定时任务不会触发"的静默空档，不能装饰成
    ``degraded`` 或直接放过。非故障状态（按配置不托管、另一进程持有锁）保持
    ``healthy`` 并用 ``display_status`` 说明，避免把配置选择报成故障。
    """
    # schedule-check-d: wired/running="false" read true, container
    # start_error repr (secret included) rode, reason unbounded.
    from src.common.scheduler_value import enabled_flag, presentation_text

    if wired is not True:
        return None, ""

    start_error = presentation_text(getattr(host, "start_error", ""))
    running = enabled_flag(getattr(host, "running", False))
    reason = presentation_text(getattr(host, "reason", ""))
    check: Dict[str, Any] = {
        "running": running,
        "reason": reason,
        "display_name": "任务调度",
    }

    if start_error:
        message = (
            start_error
            if "提醒与定时任务不会触发" in start_error
            else f"提醒与定时任务不会触发：{start_error}"
        )
        check.update(
            {
                "status": "unhealthy",
                "start_error": start_error,
                "display_status": "排程器未启动",
                "user_message": message,
            }
        )
        return check, f"Scheduler: {start_error}"

    if running:
        check.update(
            {
                "status": "healthy",
                "display_status": "排程器运行中",
                "user_message": "排程器运行正常，提醒与定时任务会按时触发。",
            }
        )
        # 定时触发实况（APScheduler 单出口，只唤醒不存任务真相）：
        # 读托管排程器的 timing_status，取不到不编数据、不降级。
        scheduler = getattr(host, "scheduler", None)
        timing = getattr(scheduler, "timing_status", None)
        if callable(timing):
            try:
                from src.common.log_value import judged_jsonable

                judged_timing = judged_jsonable(timing())
                if isinstance(judged_timing, dict):
                    check["timing_trigger"] = judged_timing
            except Exception:  # noqa: BLE001 - 健康面只读，失败不掩盖存活
                pass
        return check, ""

    if host is not None:
        # 按配置关闭 / 另一进程已持有实例锁：提醒仍由别处负责，不是故障。
        note = reason or "未在本进程运行"
        check.update(
            {
                "status": "healthy",
                "display_status": "排程器未在本进程运行",
                "user_message": f"排程器未在本进程运行（{note}）；这是配置/归属状态，不是故障。",
            }
        )
        return check, ""

    _is_alive = getattr(boot_thread, "is_alive", None)
    if callable(_is_alive) and _is_alive() is True:
        # 启动线程还活着：先给"启动中"的宽限。但线程卡在 build/导入而不抛异常时，
        # 它会永远活着——超过配置阈值必须转成故障，不能永远显示"启动中"。
        deadline = start_deadline
        overdue = False
        if type(deadline) in (int, float) and deadline > 0:
            overdue = time.monotonic() > deadline
        if overdue:
            seconds = (
                f"{float(start_timeout_s):.0f}"
                if type(start_timeout_s) in (int, float)
                else "配置的"
            )
            detail = f"排程器启动超时（超过 {seconds} 秒），可能卡在初始化"
            check.update(
                {
                    "status": "unhealthy",
                    "start_error": detail,
                    "display_status": "排程器启动超时",
                    "user_message": (
                        f"提醒与定时任务不会触发：{detail}，"
                        "请到诊断页查看技术细节。"
                    ),
                }
            )
            return check, f"Scheduler: {detail} -- reminders will not fire"
        # 后台启动的宽限窗口内（main.py 有意延后启动）：明确说"启动中"，
        # 既不冒充运行正常，也不把每次开机的正常等待报成故障。
        check.update(
            {
                "status": "healthy",
                "starting": True,
                "display_status": "排程器启动中",
                "user_message": "排程器正在后台启动，提醒与定时任务稍后可用。",
            }
        )
        return check, ""

    detail = (
        "排程器启动线程已退出但未完成启动"
        if boot_thread is not None
        else "排程器启动状态未接入"
    )
    check.update(
        {
            "status": "unhealthy",
            "start_error": detail,
            "display_status": "排程器未启动",
            "user_message": f"提醒与定时任务不会触发：{detail}，请到诊断页查看技术细节。",
        }
    )
    return check, f"Scheduler: {detail} -- reminders will not fire"


# 例程定时触发检查（能力阶段）：轮询线程已删除，触发改为 LocalScheduler
# 的 jarvis.routine.fire 作业；事实来源是 routines.ROUTINE_FIRE_HEARTBEAT
# （触发作业每次落点更新）。排程器本身的存活仍由 scheduler 检查项
# 阻断级覆盖（R5-5 F-5 的教训仍在那——本项只做触发可见性，不重复阻断）。
def _routine_fire_readiness(scheduler_host: Any, wired: bool) -> tuple:
    """把例程触发心跳翻成就绪检查项（非阻断，只做可见性）。

    - 本进程未托管排程器（生产部署由独立 jarvis-scheduler 进程运行）：
      返回 None，跳过该项，不臆造状态。
    - 从未触发过：healthy“尚未触发”（例程可能还没到点，不是故障）。
    - 触发过：healthy，带最近触发时间/状态/累计次数。
    """
    if wired is not True:
        return None, ""
    host_scheduler = (
        getattr(scheduler_host, "scheduler", None)
        if scheduler_host is not None
        else None
    )
    if host_scheduler is None:
        # 本进程没托管排程器：触发心跳不在本进程，不臆造。
        return None, ""

    from src.tasks.routines import ROUTINE_FIRE_HEARTBEAT

    check: Dict[str, Any] = {"display_name": "例程定时触发"}
    # 读面判定归 heartbeat_value：篡改 NaN/inf/bool/容器不骑行
    # 就绪探针、不冒充已触发。
    from src.common.heartbeat_value import (
        heartbeat_count,
        heartbeat_text,
        last_seen_or_none,
    )

    last_fire_at = last_seen_or_none(
        ROUTINE_FIRE_HEARTBEAT.get("last_fire_at"))
    check["fired_count"] = heartbeat_count(
        ROUTINE_FIRE_HEARTBEAT.get("fired_count"))
    if last_fire_at is not None:
        check["last_fire_at"] = last_fire_at
        last_status = heartbeat_text(
            ROUTINE_FIRE_HEARTBEAT.get("last_status"), limit=64)
        if last_status:
            check["last_status"] = last_status
        last_routine = heartbeat_text(
            ROUTINE_FIRE_HEARTBEAT.get("last_routine_id"))
        if last_routine:
            check["last_routine_id"] = last_routine
        check.update(
            {
                "status": "healthy",
                "display_status": "例程触发运行中",
                "user_message": "例程定时触发由调度器作业执行，最近一次触发已记录。",
            }
        )
        return check, ""
    check.update(
        {
            "status": "healthy",
            "display_status": "例程触发尚未发生",
            "user_message": "调度器已托管，例程还没到过触发时间。",
        }
    )
    return check, ""


def _audit_backup_view(raw: Any) -> Dict[str, Any]:
    """Sanitized audit-backup status for the unauthenticated ready probe.

    Source: ``AuditStore.get_stats()["backup"]`` (periodic verified-backup
    producer).  Read tolerantly: the producer may not be merged/deployed
    yet, so an absent key is the honest ``not_available`` (visible,
    non-blocking) -- never dressed up as ``ok``.  A present but malformed
    value fails closed as ``unknown``.  ``backup_path`` / tail hash / raw
    error text never leave this function (paths must not leak).

    States: ``ok`` | ``pending`` (enabled, first tick not yet run) |
    ``failing`` (last attempt failed, backoff retry pending) | ``stale``
    (claimed ok but older than two producer intervals) | ``disabled``
    (operator turned the producer off) | ``not_available`` | ``unknown``.
    """
    if raw is None:
        return {"state": "not_available"}
    if not isinstance(raw, dict):
        return {"state": "unknown"}

    def _num(key: str):
        # interval-check-b: NaN/inf passed as numbers; an inf
        # interval_sec made stale_after inf, so an ancient backup
        # read "ok" forever. Non-finite reads unknown (None).
        return finite_or_none(raw.get(key))

    view: Dict[str, Any] = {
        "enabled": raw.get("enabled") if isinstance(raw.get("enabled"), bool) else None,
        "ok": raw.get("ok") if isinstance(raw.get("ok"), bool) else None,
        "last_backup_at": _num("last_backup_at"),
        "last_backup_seq": _num("last_backup_seq"),
        "last_attempt_at": _num("last_attempt_at"),
        "consecutive_failures": _num("consecutive_failures"),
        "next_attempt_at": _num("next_attempt_at"),
        "interval_sec": _num("interval_sec"),
        "generations": _num("generations"),
    }
    if view["enabled"] is False:
        view["state"] = "disabled"
        return view
    if view["enabled"] is not True or view["ok"] is None:
        view["state"] = "unknown"
        return view
    if view["ok"]:
        if view["last_backup_at"] is None \
                or view["last_backup_seq"] is None \
                or view["generations"] == 0 \
                or view["last_backup_at"] > time.time() + 300:
            # Claims success with no install time / no tail / no
            # retained file / a future install time: cannot prove a
            # verified backup exists, so do not report ok.
            view["state"] = "unknown"
            return view
        interval = view["interval_sec"]
        if "interval_sec" in raw and interval is None:
            # Present-but-garbage interval: cannot prove freshness.
            view["state"] = "unknown"
            return view
        if interval and interval > 0:
            stale_after = max(2 * interval, interval + 300)
            if time.time() - view["last_backup_at"] > stale_after:
                view["state"] = "stale"
                return view
        view["state"] = "ok"
        return view
    # ok is False: either a failed attempt (failing) or no attempt yet.
    if raw.get("last_error") or (view["consecutive_failures"] or 0) > 0:
        view["state"] = "failing"
    elif view["last_attempt_at"] is None and view["last_backup_at"] is None:
        view["state"] = "pending"
    else:
        view["state"] = "unknown"
    return view


def _audit_segment_view(raw: Any) -> Optional[Dict[str, Any]]:
    """Sanitized segment/gap info (no quarantine or backup paths)."""
    if not isinstance(raw, dict):
        return None
    view: Dict[str, Any] = {
        "gap_unknown": bool(raw.get("gap_unknown")),
        "restored_from_backup": bool(raw.get("restored_from")),
    }
    if isinstance(raw.get("kind"), str):
        view["kind"] = raw["kind"]
    for key in ("tail_seq", "anchor_seq", "backup_tail_seq"):
        value = raw.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            view[key] = value
    return view


def _readiness_payload_sync(
    trace_id: str,
    *,
    scheduler_host: Any = None,
    scheduler_boot_thread: Any = None,
    scheduler_wired: bool = False,
    scheduler_start_deadline: Any = None,
    scheduler_start_timeout_s: Any = None,
    kernel_report: Any = None,
    kernel_wired: bool = False,
) -> tuple:
    """
    Readiness probe - Kubernetes 检查服务是否就绪接受流量。

    检查所有核心依赖组件是否就绪：
    - API Key Manager
    - JWT Handler
    - 账号树（授权主线；同时以旧名 rbac_manager 上报，见下）
    - Encryption Manager
    - Rate Limiter

    注意：本函数是**同步**的，只在探针线程池里执行，绝不在事件循环上跑。
    它要读密钥库、审计库、身份/围栏状态，任何一次读都可能被下游锁拖住；
    放在事件循环上就是 D-1 的"整站僵死"入口（见模块顶部说明）。
    """
    errors: list = []
    checks: Dict[str, Any] = {}

    # Check API Key Manager
    try:
        key_mgr = get_api_key_manager()
        key_stats = key_mgr.get_key_stats()
        checks["api_key_manager"] = {
            "status": "healthy",
            "total_keys": key_stats["total"],
            "active_keys": key_stats["by_status"].get("active", 0),
        }
    except Exception as e:
        errors.append(f"API Key Manager: {str(e)}")
        checks["api_key_manager"] = {"status": "unhealthy", "error": str(e)}

    # Check JWT Handler
    try:
        get_jwt_handler()
        # Quick validation test
        checks["jwt_handler"] = {"status": "healthy"}
    except Exception as e:
        errors.append(f"JWT Handler: {str(e)}")
        checks["jwt_handler"] = {"status": "unhealthy", "error": str(e)}

    # Check account tree (the only authorization mainline since 2026-11-12;
    # legacy RBACManager was deleted as un-wired dead code).
    # 同一份真实检查报两个 key：`account_tree` 是现在的名，`rbac_manager`
    # 是就绪契约沿用的旧名（tests/test_gateway_health_wiring.py 的
    # REQUIRED_CHECKS 要求它在探针里）。两者是同一授权主线、同一结果，
    # 不是两份检查，更不是编一个假的 RBACManager 出来凑数：账号树坏了，
    # 两个 key 同时变 unhealthy，探针照样 503。
    try:
        from ..kernels.identity import get_identity_manager

        _id_mgr = get_identity_manager()
        _root = _id_mgr.account_root()
        _auth_check = {
            "status": "healthy",
            "has_root": bool(_root),
            "total_accounts": len(_id_mgr.list_accounts()),
        }
        checks["account_tree"] = dict(_auth_check)
        checks["rbac_manager"] = dict(_auth_check)
    except Exception as e:
        errors.append(f"Account tree: {str(e)}")
        _auth_check = {"status": "unhealthy", "error": str(e)}
        checks["account_tree"] = dict(_auth_check)
        checks["rbac_manager"] = dict(_auth_check)

    # Check Encryption Manager
    try:
        get_encryption_manager()
        checks["encryption_manager"] = {"status": "healthy"}
    except Exception as e:
        errors.append(f"Encryption Manager: {str(e)}")
        checks["encryption_manager"] = {"status": "unhealthy", "error": str(e)}

    # 主密钥 ACL：启动期自检失败会登记到 boot_report。这里把它转成健康检查项，
    # 让"收紧后仍可被其他主体读取"在 /v1/ready 上看得见，而不是只留一行日志。
    # 权限问题需要人工修复，不该让整个产品断服，因此是告警级（不参与 503 判定）。
    try:
        from ..observability.boot_report import degraded_components

        acl_issues = [
            item
            for item in degraded_components()
            if item.get("subsystem") == "master_key_acl"
        ]
        if acl_issues:
            issue = acl_issues[0]
            checks["master_key_acl"] = {
                "status": "degraded",
                "blocks_readiness": False,
                "display_status": "主密钥文件权限过宽",
                "path": issue.get("path", ""),
                "user_message": issue.get("action")
                or "主密钥文件仍可被其他主体读取；按启动日志提示修复后重启。",
            }
        else:
            checks["master_key_acl"] = {
                "status": "healthy",
                "blocks_readiness": False,
            }
    except Exception as e:  # noqa: BLE001 - 健康面不能因读取自检结果而中断
        checks["master_key_acl"] = {
            "status": "degraded",
            "blocks_readiness": False,
            "display_status": "主密钥权限状态未知",
            "user_message": f"无法读取启动期 ACL 自检结果：{e}",
        }

    # Check Rate Limiter (limits 计数权威) + Circuit Breakers (pybreaker)
    try:
        checks["rate_limiter"] = {
            "status": "healthy", **get_rate_limiter().snapshot()}
    except Exception as e:
        errors.append(f"Rate Limiter: {str(e)}")
        checks["rate_limiter"] = {"status": "unhealthy", "error": str(e)}
    try:
        from ..common.circuit_breaking import breaker_snapshot

        snap = breaker_snapshot()
        checks["circuit_breakers"] = {
            "status": "degraded" if snap["open"] else "healthy", **snap}
    except Exception as e:  # noqa: BLE001 健康面不因快照失败中断
        checks["circuit_breakers"] = {"status": "unhealthy", "error": str(e)}

    # FULLMARKS Phase 2 磁盘压力优雅降级：只读监视器的内存态，不在这里
    # 再做写探针（探针线程已在后台定期跑；就绪检查本身写盘等于在压力
    # 下火上浇油）。降级时 status="degraded"，参与 503 判定：写盘已不
    # 可靠，继续接需要落盘的流量是不诚实的；只读流量仍可由调用方自行
    # 决定。liveness 探针不受影响（降级 ≠ 死亡，主管不应重启循环）。
    try:
        from ..common.disk_pressure import disk_status as _disk_status

        _disk = _disk_status()
        checks["disk"] = {
            "status": _disk.get("status", "healthy"),
            "degraded": bool(_disk.get("degraded", False)),
            "display_status": _disk.get("display_status") or "",
            "last_probe_ok": _disk.get("last_probe_ok"),
            "last_probe_error": _disk.get("last_probe_error"),
            "fail_streak": _disk.get("fail_streak", 0),
            "degraded_transitions": _disk.get("degraded_transitions", 0),
            "recovered_transitions": _disk.get("recovered_transitions", 0),
        }
        if _disk.get("degraded"):
            checks["disk"]["user_message"] = (
                "磁盘压力降级：写盘可能失败，非关键写盘（自动备份等）已暂停；"
                "需要落盘的操作会显性失败，请尽快释放磁盘配额。"
            )
            errors.append(
                "Disk pressure: degraded "
                f"(probe failures: {_disk.get('fail_streak', 0)}; "
                f"last error: {_disk.get('last_probe_error') or 'unknown'}) "
                "-- non-critical writes paused."
            )
        # P2-7 启动自检告警：启动期（或运行中）磁盘压力降级已登记进
        # boot_report 时，在 /v1/ready 的 disk 检查里显性露出
        # startup_alert——启动自检失败不再静默运行。master_key_acl 同款
        # 读法（boot_report.degraded_components， subsystem 过滤）。
        try:
            from ..observability.boot_report import degraded_components

            _disk_alerts = [
                item
                for item in degraded_components()
                if item.get("subsystem") == "disk_pressure"
            ]
            if _disk_alerts:
                _alert = _disk_alerts[0]
                checks["disk"]["startup_alert"] = {
                    "subsystem": "disk_pressure",
                    "path": _alert.get("path", ""),
                    "message": _alert.get("sqlite_msg", ""),
                    "action": _alert.get("action", ""),
                }
                checks["disk"]["status"] = "degraded"
                checks["disk"]["degraded"] = True
                errors.append(
                    "Disk pressure startup alert: "
                    f"{_alert.get('sqlite_msg') or 'probe failed'}"
                )
        except Exception:  # noqa: BLE001 - 告警读取失败不掩盖 disk 本身状态
            pass
    except Exception as e:  # noqa: BLE001 - 健康面不能因磁盘态读取而中断
        errors.append(f"Disk pressure: {str(e)}")
        checks["disk"] = {
            "status": "degraded",
            "blocks_readiness": False,
            "display_status": "磁盘压力状态未知",
            "error": str(e),
        }

    # CRIT-1C / D17 (Layer 1) + C2 observability: surface audit write failures
    # AND verification coverage as observable signals.
    #
    # TWO DISTINCT QUESTIONS, TWO DISTINCT FIELDS. Conflating them is what
    # produced a self-contradictory payload: this block used to append "Audit
    # chain verification incomplete" to `errors` while leaving `status` at
    # "healthy", so the same object said the chain was broken AND fine, and the
    # console -- which counts `checks[*].status` -- reported 100% health behind
    # HTTP 200. `errors` is prose for humans; `checks` is what machines and KPIs
    # read. They must never disagree.
    #
    #   availability     -- can the store be reached and read at all?
    #   evidence_status  -- has the chain actually been re-derived?
    #
    # `evidence_status` has four honest values:
    #   "verified"    -- checkpoints cover the tail, rooted at genesis.
    #   "unverified"  -- there are events but NO checkpoint has ever been
    #                    written. This is the steady state of every deployment
    #                    today, because nothing in production calls
    #                    verify_incremental/verify_rolling (the /v1/audit/verify
    #                    endpoint runs verify_integrity(), which is read-only and
    #                    writes no checkpoint). It is an honest gap in evidence,
    #                    NOT a broken chain, and it must NOT gate readiness:
    #                    flipping /v1/ready to 503 here would make every
    #                    instance permanently un-ready and K8s would pull the
    #                    whole deployment out of rotation, with no mechanism in
    #                    place to ever advance the coverage back.
    #   "pending"     -- the only uncovered region is a CONTIGUOUS TAIL that
    #                    begins exactly at covered_through + 1. Checkpoints land
    #                    every few minutes (src/reliability/checkpointer.py,
    #                    interval=300s), so events appended since the last tick
    #                    are always uncovered. That is the normal "awaiting the
    #                    next checkpoint" lag, NOT an integrity regression --
    #                    and it must not 503 every freshly-logged-in instance
    #                    for ten minutes.
    #   "broken"      -- checkpoints EXIST but a HOLE is left in the middle of
    #                    the history (several uncovered ranges, or one that
    #                    starts before the frontier): a gap, a non-genesis start,
    #                    or a regression. That is a real integrity failure, so
    #                    it DOES degrade the gate.
    try:
        from ..kernels.audit import (
            audit_stats,
            audit_verification_coverage,
            get_audit_write_health,
        )

        astats = audit_stats()
        cov = audit_verification_coverage()
        # The store can OPEN and still fail EVERY write: policy decisions then
        # run fail-open and are "NOT RECORDED", while this block used to report
        # "available / healthy". That is the lie this field removes.
        write_health = get_audit_write_health()
        write_failing = bool(write_health.get("failing"))
        uncovered = cov.get("uncovered_events", 0) or 0
        rooted = cov.get("rooted_at_genesis", True)
        floor = cov.get("retention_floor_seq", 0) or 0
        # A retention policy deletes the oldest prefix ON PURPOSE. In that
        # case rooted_at_genesis is False by definition, but the retained
        # suffix being fully covered is the only claim the store can honestly
        # make. Treating that as "broken" would 503 every store the moment
        # retention first runs.
        rooted_suffix = cov.get("rooted_at_retention_floor", rooted)
        # `checkpoint_count` is what separates "never verified" from "coverage
        # regressed". Both look identical in uncovered_events alone.
        checkpoints = cov.get("checkpoint_count")
        # A checkpoint registration that does not bind to the events it
        # claims (forged/future/wrong-count) is broken derived state,
        # not tail lag: without this it classified as "pending" (the
        # single uncovered range starts at the frontier) and ready
        # stayed green over tampered content (residual-C probe).
        invalid_checkpoints = cov.get("invalid_checkpoint_count") or 0
        incomplete = (
            uncovered > 0 or invalid_checkpoints > 0
            or (not rooted and not rooted_suffix))

        # Distinguish "waiting for the next checkpoint" from "the chain broke".
        # `uncovered_ranges` is the shape of the gap, and the shape is what
        # tells the two apart: a single range starting at covered_through + 1 is
        # just the un-checkpointed tail. Anything else (multiple ranges, or a
        # range that starts before the frontier) means history in the middle was
        # never covered -- that is a real break.
        ranges = cov.get("uncovered_ranges") or []
        frontier = cov.get("covered_through")
        tail_seq = cov.get("tail_seq")
        tail_only = False
        if len(ranges) == 1 and frontier is not None:
            try:
                tail_only = int(ranges[0][0]) == int(frontier) + 1
                if tail_only and tail_seq is not None:
                    # A checkpoint that RESUMES after a hole (e.g. an imported
                    # segment) also leaves one range starting at frontier + 1,
                    # but that range ends BEFORE the tail -- history in the
                    # middle was never covered, so it is not tail lag.
                    tail_only = int(ranges[0][1]) >= int(tail_seq)
            except (TypeError, ValueError, IndexError):
                tail_only = False

        if invalid_checkpoints > 0:
            evidence_status = "broken"
        elif not incomplete:
            evidence_status = "verified"
        elif checkpoints is None:
            # Coverage reporter that does not publish checkpoint_count: we
            # cannot prove a regression, so do not invent one.
            evidence_status = "unverified"
        elif checkpoints > 0:
            evidence_status = "pending" if tail_only else "broken"
        else:
            # Never verified. Honest gap, not a proven break.
            evidence_status = "unverified"

        # Four-state audit readiness (shard B), mapped onto the EXISTING
        # ready semantics -- no second state system: overall ready|degraded
        # (200|503) still derives from per-check healthy|degraded|unhealthy
        # + blocks_readiness below.  ``state`` names WHY the audit check is
        # not healthy:
        #   ready         -- store available, no evidence gap, backup
        #                    ok/disabled/pending/not_available, writes fine.
        #                    Coverage unverified/pending stay non-gating
        #                    (prior ruling above); evidence_status carries
        #                    that truth separately.
        #   degraded      -- transient write failure still retrying, or
        #                    backup failing/stale/unknown, or an unrecognised
        #                    store evidence value (fail-closed).  Blocking,
        #                    but not reported as dead.
        #   unavailable   -- store evidence unavailable, or the write path
        #                    persistently failing.  unhealthy, blocking.
        #   evidence_gap  -- segmented chain (post-quarantine segment
        #                    continuation / restored backup with an anchored
        #                    gap) or broken coverage.  Blocking even when
        #                    the retained suffix verifies: a known hole in
        #                    history must never read as fake-green.
        # Priority: unavailable > evidence_gap > degraded > ready; every
        # contributing signal stays visible in its own field regardless.
        store_evidence = astats.get("evidence_status")
        segment_view = _audit_segment_view(astats.get("segment"))
        backup_view = _audit_backup_view(astats.get("backup"))
        failure_kind = write_health.get("last_failure_kind")
        failure_streak = write_health.get("failure_streak", 0) or 0
        # Transient I/O faults (IOERR/busy) retry inside the append and on
        # the next append after sentinel backoff.  While a retry is in
        # flight -- or only a single transient failure has been seen -- the
        # write path is degraded/retrying, not dead.  Repeated exhausted
        # appends, or a non-transient kind, are unavailable.
        write_retrying = bool(
            write_failing
            and failure_kind in ("io_error", "db_locked")
            and ((write_health.get("inflight", 0) or 0) > 0 or failure_streak <= 1)
        )
        if store_evidence == "unavailable" or (write_failing and not write_retrying):
            audit_state = "unavailable"
        elif store_evidence in ("segmented", "evidence_gap") \
                or evidence_status == "broken":
            # store "evidence_gap": DB contradicts / lacks its out-of-DB
            # retention anchor witness (retention_anchor.py).
            audit_state = "evidence_gap"
        elif (
            write_retrying
            or backup_view["state"] in ("failing", "stale", "unknown")
            or (
                store_evidence is not None
                and store_evidence not in ("available", "segmented", "unavailable")
            )
        ):
            audit_state = "degraded"
        else:
            audit_state = "ready"

        checks["audit_store"] = {
            # Availability: the store opened and answered. Reported separately
            # so a reachable-but-unverified store is never read as a verdict on
            # the evidence.
            "availability": (
                "unavailable" if store_evidence == "unavailable" else "available"
            ),
            # Four-state verdict above; ``status`` is its projection onto
            # the existing per-check vocabulary that drives the 503 gate.
            "state": audit_state,
            "blocks_readiness": True,
            # Evidence integrity: the three honest values above.
            "evidence_status": evidence_status,
            # Store-level evidence (AuditStore.get_stats): available |
            # segmented | unavailable.  Absent only from a reporter that
            # predates the field; coverage evidence_status still gates.
            "store_evidence_status": store_evidence or "unknown",
            "segment": segment_view,
            "backup": backup_view,
            "write_retrying": write_retrying,
            # A failing write path outranks "coverage pending": the chain is
            # actively losing records, so the gate MUST say so.
            "status": (
                "healthy"
                if audit_state == "ready"
                else "unhealthy"
                if audit_state == "unavailable"
                else "degraded"
            ),
            "total_events": astats.get("total_events", 0),
            "failures": astats.get("failures", 0),
            "write_failing": write_failing,
            "write_attempts": write_health.get("attempted", 0),
            "write_failures": write_health.get("failed", 0),
            "failure_streak": write_health.get("failure_streak", 0),
            "last_failure_kind": write_health.get("last_failure_kind"),
            "coverage_ratio": cov.get("coverage_ratio"),
            "uncovered_events": uncovered,
            "covered_through": cov.get("covered_through"),
            "newest_verified_at": cov.get("newest_verified_at"),
            "rooted_at_genesis": rooted,
            "rooted_at_retention_floor": rooted_suffix,
            "retention_floor_seq": floor,
            "invalid_checkpoint_count": invalid_checkpoints,
        }
        if write_failing and write_retrying:
            # Transient fault, retry in progress: degraded, not dead -- but
            # still loud and still blocking; a record may already be lost.
            checks["audit_store"]["user_message"] = (
                "审计写入暂时失败，正在自动重试；重试期间相关操作可能"
                "没有被记录。系统仍可继续使用。"
            )
            checks["audit_store"]["display_status"] = "审计写入重试中"
            checks["audit_store"]["fail_open"] = True
            errors.append(
                "Audit Write: transient "
                f"{failure_kind} failure, retry in progress "
                f"({failure_streak} consecutive failure(s)) "
                "-- policy decisions may NOT be RECORDED until it recovers."
            )
        elif write_failing:
            # Fail-open is a deliberate availability trade-off, but it must be
            # LOUD: the user is told the audit trail stopped, in Chinese, at
            # the readiness edge -- not left reading a green "审计链正常".
            checks["audit_store"]["user_message"] = (
                "审计记录已中断，相关操作没有被记录。系统仍可继续使用，"
                "请尽快恢复审计库（AUDIT_DB_PATH 指向的数据库）。"
            )
            checks["audit_store"]["display_status"] = "审计记录已中断"
            checks["audit_store"]["fail_open"] = True
            errors.append(
                "Audit Write: "
                f"{write_health.get('failure_streak', 0)} consecutive write "
                f"failure(s) (last kind: {write_health.get('last_failure_kind') or 'unknown'}) "
                "-- policy decisions are NOT RECORDED (fail-open)."
            )
        if store_evidence == "segmented":
            gap_unknown = bool(segment_view and segment_view.get("gap_unknown"))
            errors.append(
                "Audit evidence gap: chain continues as a segment after "
                "quarantine"
                + (
                    " with an UNKNOWN gap (quarantined tail unreadable)"
                    if gap_unknown
                    else " anchored past the quarantined tail"
                )
                + " -- history before the segment anchor is not in this "
                "chain (evidence_gap)."
            )
            if not write_failing:
                checks["audit_store"]["display_status"] = "审计证据有缺口"
                checks["audit_store"]["user_message"] = (
                    "审计链曾损坏隔离，现以新段续写，隔离前的历史不在"
                    "当前链中。系统仍可继续使用，请保留隔离证据并尽快核查。"
                )
        elif store_evidence == "unavailable":
            errors.append(
                "Audit Store: unavailable (reopen retry after backoff; "
                "evidence cannot be read or written)."
            )
        if backup_view["state"] in ("failing", "stale", "unknown"):
            errors.append(
                f"Audit backup: {backup_view['state']}"
                + (
                    f" ({backup_view.get('consecutive_failures')} consecutive "
                    "failure(s), retry with backoff)"
                    if backup_view["state"] == "failing"
                    else " (no fresh verified backup to restore from)"
                )
                + " -- restore source is not proven fresh."
            )
            if not write_failing and store_evidence != "segmented":
                checks["audit_store"]["display_status"] = "审计备份异常"
                checks["audit_store"]["user_message"] = (
                    "审计备份未成功或已过期，损坏时可能无法恢复到最新"
                    "记录。系统仍可继续使用，请尽快检查数据目录。"
                )
        if evidence_status == "pending":
            # Non-gating: this is the normal tail lag between checkpoints, so it
            # is phrased as a pending item -- NOT as "verification incomplete"
            # (that wording is reserved for a real regression below).
            errors.append(
                f"Audit chain: {uncovered} events awaiting the next checkpoint "
                "(normal tail lag)"
            )
        elif incomplete:
            # Kept verbatim in spirit: this line is for humans and is NOT
            # weakened. It now names which of the two cases it is.
            errors.append(
                "Audit chain verification incomplete: "
                f"{uncovered} events uncovered, "
                f"rooted_at_genesis={rooted} "
                f"(evidence_status={evidence_status}"
                + (
                    f", {checkpoints} checkpoint(s) exist so coverage regressed"
                    if checkpoints
                    else ", no checkpoint has ever been written"
                )
                + ")"
            )
    except Exception as e:
        errors.append(f"Audit Store: {str(e)}")
        checks["audit_store"] = {
            "availability": "unavailable",
            "state": "unavailable",
            "blocks_readiness": True,
            "evidence_status": "unknown",
            "store_evidence_status": "unavailable",
            "segment": None,
            "backup": {"state": "unknown"},
            "write_retrying": False,
            "status": "unhealthy",
            "error": str(e),
        }

    # G8/G9: the audit checkpointer computes an outcome for every tick
    # (ok / degraded / failed -- see CheckpointStats.record_status) but NOTHING
    # consumed it. A checkpointer failing on every tick and one succeeding on
    # every tick produced byte-identical readiness, alerts and dashboards.
    #
    # Which outcome gates readiness, and why it is `failed` and not `degraded`:
    #   * "failed"  = the tick raised, or a segment did not verify. That is a
    #     real integrity failure, so it DEGRADEDs the gate (HTTP 503).
    #   * "degraded" = coverage is incomplete. The audit_store block above
    #     deliberately does NOT take the service out of rotation for that, and
    #     a cold-start store with events but no checkpoint yet reports
    #     "degraded" on its very first tick -- gating on it would make
    #     /v1/ready permanently 503 on every fresh deployment. It is therefore
    #     surfaced here and in `errors`, but does not gate.
    #
    # A deployment with no verifier (or one that never ticked) is a
    # configuration state, not a fault, and stays healthy -- that is the
    # control case exercised by the tests.
    try:
        from ..reliability.checkpointer import get_checkpointer_status

        cp = get_checkpointer_status()
        cp_status = cp.get("last_status")
        checks["audit_checkpointer"] = {
            "status": "healthy",
            "available": bool(cp.get("available")),
            "last_status": cp_status,
            "status_counts": cp.get("status_counts") or {},
            "ticks": cp.get("ticks", 0),
        }
        if cp_status == "failed":
            detail = cp.get("last_error") or "no error text recorded"
            checks["audit_checkpointer"]["status"] = "degraded"
            checks["audit_checkpointer"]["error"] = (
                f"last checkpoint tick FAILED: {detail}"
            )
            errors.append(
                "Audit checkpointer: last tick FAILED "
                f"({detail}) -- audit verification is not running"
            )
        elif cp_status == "degraded":
            # Visible, non-gating: see the rationale above.
            checks["audit_checkpointer"]["coverage_incomplete"] = True
            errors.append(
                "Audit checkpointer: last tick degraded (verification coverage "
                "incomplete). Reported, not gating: a cold-start store reports "
                "this until its first checkpoint."
            )
        elif not cp.get("available"):
            # The verifier is not running in this process. This is NOT one
            # state -- it mirrors the boot decision in src/gateway/main.py,
            # where start_background_verifier() is called ONLY when AUDIT_DB_PATH
            # is set:
            #   * AUDIT_DB_PATH unset -> the verifier is intentionally not
            #     started. Configuration state, not a fault: keep healthy +
            #     informational note; never pull a deployment out of rotation
            #     for a deliberate choice.
            #   * AUDIT_DB_PATH set    -> the verifier WAS expected to start but
            #     did not (its start raised and was caught at main.py:339, e.g.
            #     the audit engine was unavailable at boot). This must NOT read
            #     as healthy -- it is precisely the "engine unavailable ->
            #     fake-green" trap. Degrade honestly so the instance is taken
            #     out of rotation instead of serving with an un-verified audit
            #     chain.
            if os.environ.get("AUDIT_DB_PATH"):
                checks["audit_checkpointer"]["status"] = "degraded"
                checks["audit_checkpointer"]["error"] = (
                    "AUDIT_DB_PATH is set (the audit verifier was expected to "
                    "start in this process) but no checkpointer is running -- "
                    "it failed to start (audit engine unavailable at boot?). "
                    "The audit chain is NOT being checkpointed."
                )
                errors.append(
                    "Audit checkpointer: AUDIT_DB_PATH is set but the verifier "
                    "is not running -- the audit chain is not being "
                    "checkpointed (audit engine unavailable at boot?)."
                )
            else:
                checks["audit_checkpointer"]["note"] = (
                    "AUDIT_DB_PATH is not set: this process does not start the "
                    "audit verifier (configuration state). Set AUDIT_DB_PATH to "
                    "a volume path to enable audit-chain checkpointing."
                )
    except Exception as e:  # pragma: no cover - defensive
        errors.append(f"Audit Checkpointer: {str(e)}")
        checks["audit_checkpointer"] = {"status": "unhealthy", "error": str(e)}

    # P0-3 (boss decision 2026-09-22): the human-identity registry integrity
    # posture must be OBSERVABLE at the readiness edge. When a registry is in
    # use (humans can hold sovereignty) but no integrity key is configured, the
    # posture is "degraded_unverified" -- the system must NOT present as fully
    # sovereign. Mark it "degraded" so the overall readiness degrades and a
    # deployment gate can see it, instead of a warning that disappears.
    try:
        from ..kernels.identity import get_identity_manager

        mgr = get_identity_manager()
        reg = mgr.describe_identity_namespaces().get("registry_integrity", {})
        state = reg.get("integrity_state", "unknown")
        if state == "degraded_unverified":
            checks["human_identity_registry"] = {
                "status": "degraded",
                "integrity_state": state,
                "detail": (
                    "a human registry is in use but JARVIS_HUMAN_IDENTITIES_"
                    "INTEGRITY_KEY is unset -- rows are attacker-writable"
                ),
            }
            errors.append(
                "Human Identity Registry: degraded_unverified (no integrity key)"
            )
        else:
            checks["human_identity_registry"] = {
                "status": "healthy",
                "integrity_state": state,
            }
    except Exception as e:  # pragma: no cover - defensive
        errors.append(f"Human Identity Registry: {str(e)}")
        checks["human_identity_registry"] = {"status": "unhealthy", "error": str(e)}

    # UBX-005 observability: surface the human-sovereignty-critical executor
    # fence at the readiness edge. This is a VISIBILITY signal, not a gating
    # one -- a deployment that deliberately leaves the gate unarmed must not be
    # marked unhealthy, but operators must be able to SEE that the gate is off.
    # A genuine failure (exception) is reported as unhealthy so it is visible.
    #
    # G8/G9: "armed but the production fence failed to attach" used to be
    # INVISIBLE here -- /v1/ready stayed green while autonomous actions ran
    # UN-FENCED (the gateway lifespan logged one ERROR and kept booting). It is
    # now a real dependency check: when autonomous-action enforcement is ON
    # (``armed``) and the default fence did NOT attach, readiness is DEGRADED.
    # When the fence is legitimately not required (gate not armed), behaviour is
    # byte-for-byte what it was before: healthy + informational note.
    try:
        from ..kernels.execution.fence import (
            current_executor_fence,
            executor_fence_armed,
            get_default_fence_status,
            get_executor_fence,
            get_executor_fence_total,
        )

        from ..common.fence_value import count_or_zero, counter_or_none

        fence = get_executor_fence()
        armed = executor_fence_armed() is True
        install = get_default_fence_status()
        # Only a real True is installed: a tampered "false"/1 status
        # must never read attached and bypass the degraded signal.
        installed = install.get("attached") is True
        proc_ctx = current_executor_fence()
        active_leases = count_or_zero(
            fence.lease.count_active()) if fence is not None else 0
        backend = type(fence.lease).__name__ if fence is not None else "none"
        heartbeat_failures = count_or_zero(
            getattr(fence.lease, "heartbeat_failures", 0)
        ) if fence is not None else 0
        checks["executor_fence"] = {
            "status": "healthy",
            "armed": armed,
            "installed": installed,
            "backend": backend,
            "active_leases": active_leases,
            "epoch": counter_or_none(proc_ctx.epoch) if proc_ctx is not None else None,
            "denials_total": get_executor_fence_total(),
            "heartbeat_failures": heartbeat_failures,
        }
        if armed and not installed:
            # The one state that must NOT be green: autonomous-action
            # enforcement is on, but the fence that enforces it never attached.
            reason = install.get("error") or (
                "the default executor fence was never attached in this process"
            )
            checks["executor_fence"]["status"] = "degraded"
            checks["executor_fence"]["error"] = reason
            checks["executor_fence"]["failed_at"] = install.get("failed_at")
            checks["executor_fence"]["display_status"] = "执行隔离未生效"
            checks["executor_fence"]["user_message"] = (
                "执行隔离未生效：防护开关已打开，但拦截未挂载，自主操作可能未被拦截。"
                "请到诊断页查看技术细节。"
            )
            errors.append(
                "Executor Fence: armed (JARVIS_EXECUTOR_FENCE=on) but the "
                f"default executor fence is NOT attached -- {reason}. "
                "Autonomous actions may be running UN-FENCED."
            )
        elif not armed:
            # Informational only -- the default policy is that the gate is
            # opt-in, so an unarmed deployment is a config state, not a fault.
            # But it must NOT read as "执行隔离正常": on every Windows install
            # the gate is never armed, so claiming normal here is a lie about
            # whether autonomous actions are fenced at all.
            checks["executor_fence"]["note"] = (
                "executor fence gate not armed (JARVIS_EXECUTOR_FENCE != on): "
                "the default-deny autonomous-action gate is inactive"
            )
            checks["executor_fence"]["enforcement"] = "off"
            checks["executor_fence"]["display_status"] = "执行隔离未启用"
            checks["executor_fence"]["user_message"] = (
                "执行隔离未启用：当前部署不拦截自主执行"
                "（JARVIS_EXECUTOR_FENCE 未开启）。这是配置状态，不是故障。"
            )
    except Exception as e:  # pragma: no cover - defensive
        errors.append(f"Executor Fence: {str(e)}")
        checks["executor_fence"] = {"status": "unhealthy", "error": str(e)}

    # Honest provider-mode surfacing (MOCK vs REAL). This is a *config* state,
    # not a fault, so it is reported as healthy; the mode itself ("mock"/"real")
    # tells operators whether executions are real or a dev default. Never
    # silently fakes a simulation as real.
    try:
        from ..ai.providers import ai_provider_status

        checks["ai_provider"] = {"status": "healthy", **ai_provider_status()}
    except Exception as e:  # pragma: no cover - defensive
        checks["ai_provider"] = {"status": "unhealthy", "error": str(e)}

    # 用量账本写入健康度：账本写失败此前只留一条 warning，调用方不检查，
    # 计费数据会悄悄缺行。当前仍在失败时必须让 readiness/诊断看得见。
    try:
        from .account_usage import usage_health

        usage = usage_health()
        ledger_ok = not usage.get("consecutive_failures")
        # /v1/health 与 /v1/ready 免鉴权：只给脱敏后的位置，不下发绝对路径。
        ledger = dict(usage)
        ledger["path"] = display_path(usage.get("path"))
        if ledger.get("last_error"):
            ledger["last_error"] = redact_log_text(str(ledger["last_error"]))
        checks["usage_ledger"] = {
            "status": "healthy" if ledger_ok else "degraded",
            **ledger,
        }
        if not ledger_ok:
            errors.append(
                "Usage Ledger: "
                f"{ledger.get('consecutive_failures')} consecutive write failure(s); "
                f"last error: {ledger.get('last_error')}"
            )
    except Exception as e:  # pragma: no cover - defensive
        checks["usage_ledger"] = {"status": "unhealthy", "error": str(e)}
        errors.append(f"Usage Ledger: {str(e)}")

    # C-2 arming self-check (security domain owns the DECISION, this is wiring).
    #
    # C-2 -- the blocking gate for HIGH/CRITICAL kernel actions -- is armed by a
    # single control point (JARVIS_KERNEL_POLICY_ENFORCE; docker-compose.prod.yml
    # sets CRITICAL per D24), while production decoration points pass
    # enforce=False (C-4 single-control-point design, correct). The cost is that
    # nothing in-process asserted the gate is REALLY armed: blank the variable and
    # the defence silently degrades to record-only while every other signal stays
    # green (silent fail-open).
    #
    # We deliberately CONSUME src.security.c2_arming (the single source of truth)
    # rather than re-deriving the verdict here: two truths drift, and the stale one
    # silently yields a wrong security call. TestWiringContract in
    # tests/gateway/test_c2_arming_visibility.py enforces that.
    #
    # to_check() already carries a "status" field, so an arming mismatch
    # (UNARMED_PRODUCTION / INVALID_SPEC -> "degraded") flows into the existing
    # checks -> overall_status -> HTTP 503 path below with no extra state logic.
    # Unarmed NON-production stays healthy + a note (a deliberate config choice,
    # not a fault) so operators are not trained to ignore this check.
    try:
        from ..security.c2_arming import c2_arming_verdict_from_env

        verdict = c2_arming_verdict_from_env()
        checks["kernel_policy_enforcement"] = verdict.to_check()
        line = verdict.to_error_line()
        if line:
            errors.append(line)
    except Exception:  # pragma: no cover - defensive
        # Fail LOUD, not open: if the arming self-check cannot run we cannot
        # claim the sovereignty gate is armed.
        checks["kernel_policy_enforcement"] = {
            "status": "unhealthy",
            "error": "安全策略自检暂时无法运行（内部自检异常）。",
            "user_message": (
                "可以正常使用：登录、对话和模型调用都不受影响。"
                "这项自检本轮没有跑起来，无法确认内部防篡改是否已启用。"
                "需要动手：先重启一次程序；仍未恢复就到「设置 → 遇到问题 → "
                "导出诊断包」，把诊断包发给支持人员。"
            ),
        }
        errors.append("安全策略自检暂时无法运行（内部自检异常）。")

    # 运行模式（standard / full）：**配置状态**，两种模式都算健康。
    #
    # 全权模式不是"闸失效"：它只让「用户手动派出 + 带 correlation_id 的任务」
    # 不再等审批，系统主体/员工/定时任务仍然受闸管辖。所以它绝不能把
    # /v1/ready 拉成 503 —— 否则用户一开授权，托盘就一直报错，等于把软件
    # 弄坏。提示里同时写清"当前是什么模式"和"怎么切回标准模式"。
    try:
        from ..security.authority_mode import describe as describe_authority_mode

        mode_info = describe_authority_mode()
        full = mode_info.get("mode") == "full"
        checks["authority_mode"] = {
            "status": "healthy",
            "mode": mode_info.get("mode"),
            "mode_label": mode_info.get("mode_label"),
            "next_mode": mode_info.get("next_mode"),
            "restart_required": mode_info.get("restart_required") is True,
            "user_message": (
                "当前是完全授权模式：你手动派出的任务、AI 员工、定时任务和自主接活"
                "都不再逐次等审批，但仍会留下完整审计。"
                "切回标准模式：设置页「授权模式」选「标准」，立即生效，无需重启。"
                if full
                else "当前是标准模式：高风险动作仍按审批流程执行。"
            ),
        }
        if mode_info.get("restart_required") is True:
            checks["authority_mode"]["note"] = (
                "运行模式已修改，重启后生效（不做热切，避免任务中途出现半套权限）。"
            )
    except Exception as e:  # pragma: no cover - 模式读取失败按标准模式兜底，不阻断就绪
        checks["authority_mode"] = {"status": "healthy", "error": str(e)}

    # 排程器（提醒/定时任务）托管状态。历史上它起不来时这里完全看不见：
    # 旧库缺列导致整条排程器不启动，用户只会发现"提醒莫名不响了"而系统全程
    # 报健康。数据只读 main.py 已写入 app.state 的 HostedLocalScheduler。
    scheduler_check, scheduler_error = _scheduler_readiness(
        scheduler_host,
        scheduler_boot_thread,
        scheduler_wired,
        scheduler_start_deadline,
        scheduler_start_timeout_s,
    )
    if scheduler_check is not None:
        checks["scheduler"] = scheduler_check
        if scheduler_error:
            errors.append(scheduler_error)

    # 例程定时触发（能力阶段）：轮询线程已删除，触发改为调度器作业；
    # 读 routines.ROUTINE_FIRE_HEARTBEAT。本项只做可见性、不阻断就绪，
    # 排程器停滞的阻断信号在 scheduler 检查项。
    routine_fire_check, _routine_fire_error = _routine_fire_readiness(
        scheduler_host,
        scheduler_wired,
    )
    if routine_fire_check is not None:
        checks["routine_fires"] = routine_fire_check

    # 内核生命周期聚合项：关键内核启动时未到 READY 会阻断就绪；非关键内核
    # 未就绪只作告警。数据来自 main.py 写入 app.state 的同一份启动报告。
    kernels_check, kernels_error = _kernels_readiness(kernel_report, kernel_wired)
    checks["kernels"] = kernels_check
    if kernels_error:
        errors.append(kernels_error)

    # 指标链路：监控失明是告警，不是业务断服。blocks_readiness=False 使它
    # 不进阻断判定；总览仍单独展示（见 Overview.tsx）。
    metrics_check, metrics_error = _metrics_readiness()
    checks["metrics"] = metrics_check
    if metrics_error:
        errors.append(metrics_error)

    # 幂等去重（ACTION-01 后续）：账本未接入 / 不可写时，不可重入动作的重复
    # 投递无法去重。同样是告警级（不阻断就绪），但必须能在总览里看到。
    idempotency_check, idempotency_error = _idempotency_readiness(
        _execution_dedupe_advisories()
    )
    checks["idempotency_dedupe"] = idempotency_check
    if idempotency_error:
        errors.append(idempotency_error)

    # 双引擎 sidecar（预算/租约/例行判定的唯一权威）：此前不在就绪面，
    # sidecar 崩溃/急停/预算耗尽时判定 fail-closed 抛错而健康面仍报
    # ok。分类唯一权威在 dual_engine.sidecar_health_check（告警级，
    # 不阻断就绪、不拉网关出轮换）；只读内存态，绝不在探针里拉起
    # sidecar。
    try:
        from ..dual_engine.computer import sidecar_health_check

        checks["dual_engine_sidecar"] = sidecar_health_check()
    except Exception as e:  # noqa: BLE001 - 健康面不能因读取 sidecar 态中断
        checks["dual_engine_sidecar"] = {
            "status": "degraded",
            "blocks_readiness": False,
            "display_status": "双引擎状态未知",
            "user_message": f"无法读取双引擎状态：{e}",
        }

    # Rust 引擎（pydantic-core 单引擎序列化+解析，
    # 2026-12-31 orjson 无修复版 CVE 移除）：只读内存态报
    # 底座与版本，告警级不阻断就绪。
    try:
        from ..common.json_codec import engine_info

        checks["rust_json_engine"] = engine_info()
    except Exception as e:  # noqa: BLE001 - 健康面不能因读取引擎态中断
        checks["rust_json_engine"] = {
            "status": "degraded",
            "blocks_readiness": False,
            "display_status": "Rust 引擎状态未知",
            "user_message": f"无法读取 Rust 引擎状态：{e}",
        }

    # 核心运行依赖完整性（2026-12-21 审计 P0-2）：缺包带病运行必须
    # 在就绪面降级列明。安全判定面（casbin/wcmatch）缺失阻断就绪；
    # 评估/检索面缺失只告警（advisories），不拉网关出轮换。与 liveness
    # 共用同一内存快照（单飞+TTL）：CB3 起 ready 只读内存并触发
    # 刷新池刷新，不再在探针池内联 5+ 次判定 IPC 饿死后续轮询；
    # 快照未知如实标 unknown、过期标 stale（BY 语义不变）。
    dependency_check, dependency_stale, dependency_age = \
        _dependency_snapshot_peek()
    if dependency_check is None:
        checks["dependencies"] = {
            "status": "degraded",
            "state": "unknown",
            "stale": True,
            "snapshot_age_seconds": dependency_age,
            "blocks_readiness": False,
            "display_status": "运行依赖状态未知",
            "user_message": "无法检查运行依赖：判定服务未响应，稍候重试。",
            "missing": [],
        }
    else:
        dependency_check["state"] = (
            "stale" if dependency_stale else "current")
        dependency_check["stale"] = dependency_stale
        dependency_check["snapshot_age_seconds"] = dependency_age
        checks["dependencies"] = dependency_check
        if dependency_check.get("status") != "healthy":
            errors.append(
                dependency_check.get("display_status") or "运行依赖降级")

    # 逐项补"人话"字段；status 等机器字段原样保留（诊断页/旧调用方不受影响）。
    for name, check in checks.items():
        decorate_health_check(name, check)
    checks["ai_provider"] = _decorate_ai_provider(checks.get("ai_provider") or {})
    decorate_health_check("ai_provider", checks["ai_provider"])
    checks["ai_provider"]["user_message"] = (
        checks["ai_provider"].get("display_status")
        or checks["ai_provider"]["user_message"]
    )

    # Determine overall status.
    # ``blocks_readiness=False`` 的检查项（指标链路、非关键内核）是告警级：
    # 它们让总览看到问题，但不能让业务断服，所以不参与 503 判定。
    blocking_unhealthy = [
        k
        for k, v in checks.items()
        if v.get("status") != "healthy" and v.get("blocks_readiness", True)
    ]
    advisory_checks = [
        k
        for k, v in checks.items()
        if v.get("status") != "healthy" and not v.get("blocks_readiness", True)
    ]

    overall_status = "ready" if not blocking_unhealthy else "degraded"

    if overall_status == "ready" and advisory_checks:
        user_message = (
            f"系统就绪，阻断项全部通过；另有 {len(advisory_checks)} 项告警需要关注"
        )
    elif overall_status == "ready":
        user_message = "系统就绪，全部检查通过"
    else:
        user_message = f"系统未完全就绪：{len(blocking_unhealthy)} 项检查需要关注"

    response_data = {
        "status": overall_status,
        "status_label": status_label(overall_status),
        "user_message": user_message,
        "service": "jarvis-gateway",
        "timestamp": time.time(),
        "trace_id": trace_id,
        "checks": checks,
        "ai_provider": checks.get("ai_provider"),
    }
    if advisory_checks:
        response_data["advisories"] = advisory_checks

    # 探针未鉴权可访问：整包脱敏，并**在任何层级删掉 technical_detail**。
    # 部署细节（绝对路径 / 环境变量名 / Traceback）只留在诊断页。
    response_data["checks"] = _redact_ready_details(checks)
    response_data["ai_provider"] = response_data["checks"].get("ai_provider")

    # Add error details if degraded/unhealthy
    if errors:
        response_data["errors"] = [redact_log_text(str(err)) for err in errors]

    status_code = (
        status.HTTP_200_OK
        if overall_status == "ready"
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )

    return response_data, status_code


#: ready 采集单飞合并（k6-load #5）：20 并发 ready 此前各跑一遍
#: 全量采集（密钥/审计/身份/磁盘……）挤 4 worker 探针池排队，
#: p95 900ms。并发调用方共享同一次在途采集（同 app 状态键），
#: 采集完成即失效、下一轮重新真采集——不是 TTL 缓存，不报旧
#: 就绪态；trace_id 逐请求回填，不串话。
_readiness_inflight: Dict[Any, Any] = {}
_readiness_inflight_lock = threading.Lock()


@health_router.get("/ready", include_in_schema=False)
async def readiness_probe(request: Request) -> JSONResponse:
    """就绪探针：采集在探针线程池里跑，超时快速返回 503（中文原因）。"""
    trace_id = request.headers.get("X-Trace-ID", "unknown")

    # 排程器状态只从 main.py 启动时写入的 app.state 读取（同一份 start_error /
    # running），不在探针里另建一套状态。拿不到 app（直接调用/单测）时不臆造。
    # 例程触发心跳读 routines 模块级心跳（触发作业每次落点更新）。
    scheduler_host = None
    scheduler_boot_thread = None
    scheduler_wired = False
    scheduler_start_deadline = None
    scheduler_start_timeout_s = None
    kernel_report = None
    kernel_wired = False
    try:
        state = request.app.state
        scheduler_wired = True
        kernel_wired = True
        scheduler_host = getattr(state, "local_scheduler_host", None)
        scheduler_boot_thread = getattr(state, "scheduler_host_thread", None)
        scheduler_start_deadline = getattr(state, "scheduler_start_deadline", None)
        scheduler_start_timeout_s = getattr(state, "scheduler_start_timeout_s", None)
        kernel_report = getattr(state, "kernel_lifecycle_report", None)
    except Exception:  # pragma: no cover - 非网关请求对象（直接调用）
        scheduler_wired = False

    # 单飞键：同一 app 状态的并发 ready 共享一次采集；状态对象
    # 不同（多 app/单测直调）不合并，避免串话。
    _key = (
        id(scheduler_host), id(scheduler_boot_thread), scheduler_wired,
        scheduler_start_deadline, scheduler_start_timeout_s,
        id(kernel_report), kernel_wired,
    )
    with _readiness_inflight_lock:
        _task = _readiness_inflight.get(_key)
        if _task is None or _task.done():
            _task = asyncio.ensure_future(_run_probe(
                lambda: _readiness_payload_sync(
                    trace_id,
                    scheduler_host=scheduler_host,
                    scheduler_boot_thread=scheduler_boot_thread,
                    scheduler_wired=scheduler_wired,
                    scheduler_start_deadline=scheduler_start_deadline,
                    scheduler_start_timeout_s=scheduler_start_timeout_s,
                    kernel_report=kernel_report,
                    kernel_wired=kernel_wired,
                )
            ))
            _readiness_inflight[_key] = _task

            def _clear(done, _k=_key):
                with _readiness_inflight_lock:
                    if _readiness_inflight.get(_k) is done:
                        del _readiness_inflight[_k]

            _task.add_done_callback(_clear)
    try:
        response_data, status_code = await asyncio.shield(_task)
    except ProbeTimeout as exc:
        return _busy_response("就绪检查", trace_id, str(exc))
    except Exception as exc:  # pragma: no cover - 采集自身出错也必须如实报
        return _busy_response("就绪检查", trace_id, f"{type(exc).__name__}: {exc}")
    # 共享采集的 trace_id 是首个调用方的：逐请求回填自己的。
    if isinstance(response_data, dict) \
            and response_data.get("trace_id") != trace_id:
        response_data = {**response_data, "trace_id": trace_id}
    return JSONResponse(content=response_data, status_code=status_code)


# ─── /v1/metrics 响应模型（FULLMARKS Phase 4）─────────────────────
# 字段名在此冻结并写进 OpenAPI：控制台健康栏与任何机器调用方只准按这些
# 字段名读取；新增字段只能追加，绝不改名、改义。``components`` 段是旧有
# 自由形字段（密钥/账户树/身份校验），保持原样以兼容既有调用方。
# 测不到的值一律为 null（未知态），绝不编一个看似合理的数字。


class _EndpointLatencySummary(BaseModel):
    """单端点延迟摘要（毫秒；窗口内样本的排序分位）。"""

    count: int
    avg_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    max_ms: float


class _HttpMetrics(BaseModel):
    total_requests: int
    by_status: Dict[str, int]
    endpoints: Dict[str, _EndpointLatencySummary]


class _ProcessMetrics(BaseModel):
    rss_bytes: int
    rss_mb: float
    uptime_seconds: float


class _HostMetrics(BaseModel):
    cpu_percent: Optional[float] = None
    memory_percent: Optional[float] = None


class _ApprovalMetrics(BaseModel):
    approved: int
    rejected: int
    total_decided: int


class _ExportPoolMetrics(BaseModel):
    pending: int
    live_workers: int
    max_workers: int
    max_queue: Optional[int] = None


class _RateLimitMetrics(BaseModel):
    triggered_total: int
    active_buckets: int


class _DiskMetrics(BaseModel):
    path: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    used_percent: Optional[float] = None
    free_gb: Optional[float] = None
    status: str = Field(description="healthy | degraded | unknown")
    degraded: bool
    last_probe_ok: Optional[bool] = None
    last_probe_error: Optional[str] = None
    fail_streak: int = 0


class _WatchdogMetrics(BaseModel):
    loop_last_heartbeat_at: Optional[str] = None
    loop_last_heartbeat_age_seconds: Optional[float] = None
    loop_stall_threshold_seconds: float
    status: str = Field(description="ok | stalled | unknown")


class _GatewayMetrics(BaseModel):
    status: str = Field(description="ok | degraded")


class MetricsResponse(BaseModel):
    """GET /v1/metrics 的冻结响应结构。"""

    service: str
    version: str
    timestamp: float
    trace_id: str
    uptime_seconds: float
    process: _ProcessMetrics
    host: _HostMetrics
    http: _HttpMetrics
    approvals: _ApprovalMetrics
    export_pool: _ExportPoolMetrics
    rate_limit: _RateLimitMetrics
    disk: _DiskMetrics
    watchdog: _WatchdogMetrics
    gateway: _GatewayMetrics
    components: Dict[str, Any]


def _rss_bytes() -> int:
    """当前进程 RSS（字节）；读不到返回 0（不猜数字）。"""
    try:
        from .memory_watchdog import read_rss_bytes

        return int(read_rss_bytes())
    except Exception:  # noqa: BLE001 - 指标缺失不能让端点失败
        return 0


def _host_cpu_memory() -> Dict[str, Any]:
    """宿主 CPU / 内存使用率（与 /v1/system/health 同一测量口径）。

    测不到的项为 None（未知态）。``system_health`` 的 -1.0 哨兵值在这里
    转成 None，不向外暴露哨兵语义。
    """
    try:
        from .system_health import _cpu_memory

        cpu_percent, memory_percent = _cpu_memory()
    except Exception:  # noqa: BLE001 - 指标缺失不能让端点失败
        return {"cpu_percent": None, "memory_percent": None}
    return {
        "cpu_percent": None if cpu_percent is None or cpu_percent < 0 else float(cpu_percent),
        "memory_percent": None if memory_percent is None or memory_percent < 0 else float(memory_percent),
    }


def _disk_snapshot() -> Dict[str, Any]:
    """数据目录所在盘用量 + 磁盘压力监视器状态（写探针口径）。

    用量数来自 ``shutil.disk_usage``（文件系统层）；降级态来自
    ``disk_pressure`` 写探针（配额在 disk_usage 里不可见，写探针才权威）。
    任一路失败时 status 为 unknown，数值项为 None（未知态），绝不编数。
    """
    import shutil

    try:
        from ..common.engines import data_dir

        path = str(data_dir())
    except Exception:  # noqa: BLE001 - 指标缺失不能让端点失败
        path = ""
    total = used = free = 0
    used_percent: Optional[float] = None
    free_gb: Optional[float] = None
    if path:
        try:
            usage = shutil.disk_usage(path)
            from ..common.health_value import judged_disk_usage

            percent, gb = judged_disk_usage(usage)
            if percent >= 0:
                total, used, free = usage.total, usage.used, usage.free
                used_percent, free_gb = percent, gb
        except OSError:  # noqa: BLE001 - 测不到即 unknown，不编数
            pass
    try:
        from ..common.disk_pressure import disk_status as _disk_status

        monitor = _disk_status()
    except Exception:  # noqa: BLE001 - 监视器坏了也返回可解释的字典
        monitor = {}
    degraded = bool(monitor.get("degraded", False))
    status = str(monitor.get("status") or "unknown")
    if status not in ("healthy", "degraded"):
        status = "unknown" if used_percent is None else ("degraded" if degraded else "healthy")
    return {
        "path": path,
        "total_bytes": total,
        "used_bytes": used,
        "free_bytes": free,
        "used_percent": used_percent,
        "free_gb": free_gb,
        "status": status,
        "degraded": degraded,
        "last_probe_ok": monitor.get("last_probe_ok"),
        "last_probe_error": monitor.get("last_probe_error"),
        "fail_streak": int(monitor.get("fail_streak") or 0),
    }


def _account_tree_metrics() -> Dict[str, Any]:
    """Account-tree snapshot for /v1/metrics (never raises)."""
    try:
        from ..kernels.identity import get_identity_manager

        _mgr = get_identity_manager()
        return {
            "has_root": bool(_mgr.account_root()),
            "total_accounts": len(_mgr.list_accounts()),
        }
    except Exception as exc:  # pragma: no cover - metrics must not fail
        return {"error": str(exc)}


def _metrics_payload_sync(trace_id: str, loop_watchdog: Any = None) -> Dict[str, Any]:
    """
    Metrics endpoint - 返回详细的系统指标。

    包含：
    - 密钥统计
    - 角色统计
    - 速率限制计数
    - 服务运行时长
    - FULLMARKS Phase 4 新增：进程 RSS、宿主 CPU/内存、请求计数与分端点
      延迟摘要、审批决定计数、导出池状态、限流触发计数、磁盘状态、
      看护心跳时间、网关总体状态（字段名见 ``MetricsResponse``，已冻结进
      OpenAPI）。

    ⚠️ 诚实性说明
    -------------
    本端点长期不可达（main.py 曾经自建同名 health_router 并覆盖了这里的实现），
    因此它的两处字段错误一直没被发现：``expired_count`` / ``total_usage`` 在
    ``APIKeyManager.get_key_stats()`` 里**并不存在**（该函数只返回
    ``total`` / ``by_status`` / ``by_scope``），一调用就 KeyError 500；
    ``uptime_seconds`` 也曾直接填 ``time.time()``，是时间戳而不是运行时长。
    现在按真实可得的数据计算：过期的密钥数从 ``by_status`` 里数出来，
    运行时长用本模块加载时刻起算。

    与就绪探针同理：本函数只在探针线程池执行。``get_key_stats()`` 要读密钥库，
    放在事件循环上等于把指标端点变成第二个僵死入口（D-2）。

    鉴权：端点本身挂 ``require_human_principal``（与 /v1/system/health、
    /v1/observability/metrics 同口径）；/v1/health 与 /v1/ready 仍公开。
    """
    # Gather metrics from all components
    key_mgr = get_api_key_manager()
    key_stats = key_mgr.get_key_stats()

    limiter = get_rate_limiter()

    by_status = key_stats.get("by_status") or {}
    # 构建信息读快照（判定 IPC 不进 metrics 采集，CB3 触发刷新池
    # 刷新；未知如实 None）。
    build_snapshot = _build_info_snapshot_peek()
    metrics_data = {
        "service": "jarvis-gateway",
        "version": APP_VERSION,
        "commit": build_snapshot.get("commit"),
        "build_time": build_snapshot.get("build_time"),
        "timestamp": time.time(),
        "trace_id": trace_id,
        "uptime_seconds": round(time.time() - _PROCESS_START, 1),
        "components": {
            "api_key_manager": {
                "total_keys": key_stats.get("total", 0),
                "by_status": by_status,
                "by_scope": key_stats.get("by_scope") or {},
                # 从真实的状态分布里数出来，而不是假设存在一个预先算好的字段。
                "expired_count": int(by_status.get("expired", 0)),
            },
            "account_tree": _account_tree_metrics(),
            "rate_limiter": limiter.snapshot(),
        },
    }
    # 身份校验降级的可观测口径（④）：两个进程内计数，重启归零。
    # 这里只读内存、不进请求路径，不会把 /v1/metrics 变成新的僵死入口。
    try:
        from .rate_limiter import identity_check_metrics

        metrics_data["components"]["identity_check"] = identity_check_metrics()
    except Exception:  # pragma: no cover - 指标缺失不能让端点失败
        pass

    # ── FULLMARKS Phase 4 新增段（全部只读内存/轻量测量，永不抛错）──
    uptime = round(time.time() - _PROCESS_START, 1)
    rss = _rss_bytes()
    metrics_data["process"] = {
        "rss_bytes": rss,
        "rss_mb": round(rss / (1024 * 1024), 1),
        "uptime_seconds": uptime,
    }
    metrics_data["host"] = _host_cpu_memory()
    try:
        from ..observability.http_latency import http_latency_snapshot

        metrics_data["http"] = http_latency_snapshot()
    except Exception:  # pragma: no cover - 指标缺失不能让端点失败
        metrics_data["http"] = {"total_requests": 0, "by_status": {}, "endpoints": {}}
    try:
        from .metrics_counters import (
            approval_decision_counts,
            rate_limit_triggered_total,
        )

        metrics_data["approvals"] = approval_decision_counts()
        rate_triggered = rate_limit_triggered_total()
    except Exception:  # pragma: no cover - 指标缺失不能让端点失败
        metrics_data["approvals"] = {"approved": 0, "rejected": 0, "total_decided": 0}
        rate_triggered = 0
    try:
        from .export_pool import get_export_pool

        pool = get_export_pool()
        metrics_data["export_pool"] = {
            "pending": int(pool.pending),
            "live_workers": int(pool.live_workers),
            "max_workers": int(pool.max_workers),
            "max_queue": pool.max_queue,
        }
    except Exception:  # pragma: no cover - 指标缺失不能让端点失败
        metrics_data["export_pool"] = {
            "pending": 0,
            "live_workers": 0,
            "max_workers": 0,
            "max_queue": None,
        }
    metrics_data["rate_limit"] = {
        "triggered_total": int(rate_triggered),
        "active_buckets": len(limiter._buckets) if hasattr(limiter, "_buckets") else 0,
    }
    disk = _disk_snapshot()
    metrics_data["disk"] = disk
    if loop_watchdog is not None:
        try:
            beat = loop_watchdog.last_heartbeat()
        except Exception:  # noqa: BLE001 - 指标缺失不能让端点失败
            beat = {
                "last_heartbeat_at": None,
                "last_heartbeat_age_seconds": None,
                "status": "unknown",
            }
    else:
        beat = {
            "last_heartbeat_at": None,
            "last_heartbeat_age_seconds": None,
            "status": "unknown",
        }
    if not isinstance(beat, dict):
        beat = {}
    from src.common.dispatch_value import judged_view_text
    from src.common.heartbeat_value import (
        heartbeat_age_seconds, heartbeat_text, stall_threshold_seconds)
    _wd_status = heartbeat_text(beat.get("status"), limit=32)
    metrics_data["watchdog"] = {
        "loop_last_heartbeat_at": judged_view_text(
            beat.get("last_heartbeat_at"), 64),
        "loop_last_heartbeat_age_seconds": heartbeat_age_seconds(
            beat.get("last_heartbeat_age_seconds")),
        "loop_stall_threshold_seconds": stall_threshold_seconds(
            getattr(loop_watchdog, "threshold", 15.0)),
        "status": _wd_status if _wd_status in (
            "ok", "stalled", "unknown") else "unknown",
    }
    # 网关总体：看护停滞或磁盘降级任一成立即降级，否则 ok；看护未知且磁盘
    # 未降级时仍报 ok（未知≠降级，未知态只体现在 watchdog.status 里）。
    metrics_data["gateway"] = {
        "status": (
            "degraded"
            if metrics_data["watchdog"]["status"] == "stalled" or disk.get("degraded")
            else "ok"
        )
    }

    return metrics_data


@health_router.get(
    "/metrics",
    response_model=MetricsResponse,
    dependencies=[Depends(require_human_principal)],
)
async def metrics_endpoint(request: Request) -> JSONResponse:
    """指标端点：采集在探针线程池里跑，超时快速返回 503（中文原因）。

    只读，需鉴权（与 /v1/system/health 同口径）；字段结构见
    ``MetricsResponse``，已冻结进 OpenAPI。
    """
    trace_id = request.headers.get("X-Trace-ID", "unknown")
    try:
        loop_watchdog = getattr(request.app.state, "loop_watchdog", None)
    except Exception:  # noqa: BLE001 - 拿不到 app.state 时按未知态算
        loop_watchdog = None
    try:
        metrics_data = await _run_probe(
            lambda: _metrics_payload_sync(trace_id, loop_watchdog=loop_watchdog)
        )
    except ProbeTimeout as exc:
        return _busy_response("指标采集", trace_id, str(exc))
    except Exception as exc:  # pragma: no cover - 采集自身出错也必须如实报
        return _busy_response("指标采集", trace_id, f"{type(exc).__name__}: {exc}")
    return JSONResponse(content=metrics_data, status_code=status.HTTP_200_OK)
