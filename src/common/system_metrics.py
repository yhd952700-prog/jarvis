"""主机/进程指标采样唯一权威单出口（判定 TS、采样 psutil）。

此前五处手写回退与 psutil 并存且口径各异（全球扩展第二十批
分片B收敛为本出口，psutil 跨平台底座，手写采样已删）。双引擎
243A 把判定束搬 TS 唯一权威
``sidecar/src/system-metrics-judgement.ts``（IPC
``system.metrics``，global_legacy 信封，Paperclip MIT
validator 判定形，上游不复制，enterprise/ee 不碰）：
interval 门（None 放行、bool/非数值拒、有限 0..60）、pid 门
（None 放行、bool 拒、__index__ 类型门、正数）、百分比门
（bool/非数值拒、有限非负、钳制 100）、RSS 门（bool 拒、
__index__ 类型门、非负）、RSS/总内存百分比（bool 门、分阶
__index__ 门、符号门、精确商后钳制）、采样失败统一不可用，
旧序短路——被拒的 interval/pid 绝不采样，cpu 百分比在 cpu/
内存双采样后、内存百分比前判定，rss __index__ 先于 total
__index__ 探针。此前 Python 判定已删，本模块只做旧序分阶段
探针薄适配：typed facts 进 IPC（种类布尔/探针错误源/数值
编码——float repr 文本、整数十进制文本），异常原文/repr
不进 IPC 本地回填；psutil 采样留 Python 探针。核心不可用
fail-closed 上抛，绝不本地编造判定、绝不编造看似合理的数。

fail-closed 口径不变：psutil 缺失 ImportError 原样上抛；
采样失败/非法读数一律 SystemMetricsUnavailable，调用方按
既有契约报不可用（-1.0 / None / 0）。百分比钳制 [0, 100]
（-0.0 保号）。延迟导入保冷启动。

生产调用方：ai/resource_steward、cli/health_commands、
gateway/memory_watchdog、gateway/system_health、
observability/metrics。
"""
from __future__ import annotations

import operator
from typing import Any

__all__ = [
    "SystemMetricsUnavailable",
    "cpu_memory_percent",
    "cpu_percent",
    "process_memory_percent",
    "process_rss_bytes",
]


class SystemMetricsUnavailable(RuntimeError):
    """指标测不到/读数非法；调用方报不可用，不编数。"""


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.system_metrics_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    raw = judge("system_metrics", GLOBAL_SPACE, params)
    # metrics-check-d: verdict backfill judged per phase;
    # clamped="false" never clamps, container source never
    # echoes, non-dict verdict never crashes raw.
    from src.common.metrics_value import system_verdict_or_none
    verdict = system_verdict_or_none(raw, params.get("phase"))
    if verdict is None:
        raise TypeError("system_metrics verdict invalid")
    if verdict["action"] == "raise":
        source = verdict["source"]
        if source in errors:
            raise errors[source]
        raise TypeError(
            "system_metrics probe failed without a captured error")
    return verdict


def _unexpected(phase: str, verdict: dict[str, Any]) -> TypeError:
    # metrics-check-b: container verdict action never repr()-rides
    # (secrets included) into the error; judged label only.
    from src.common.metrics_value import verdict_action_label

    return TypeError(
        f"system_metrics {phase} verdict unexpected: "
        f"{verdict_action_label(verdict.get('action'))}")


def _int_text(value: int) -> str:
    # Exact decimal text of an __index__ result without
    # invoking a subclass __str__/__repr__ override.
    return int.__repr__(value)


def _check_interval(interval: float | None) -> float | None:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "interval",
        "is_none": interval is None,
        "is_bool": False,
        "is_number": False,
        "value_text": None,
        "error_source": None,
    }
    value: Any = None
    if interval is not None:
        try:
            is_bool = isinstance(interval, bool)
            is_number = False if is_bool else isinstance(
                interval, (int, float))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["probe"] = exc
            params["error_source"] = "probe"
        else:
            params["is_bool"] = is_bool
            params["is_number"] = is_number
            if not is_bool and is_number:
                try:
                    value = float(interval)
                except BaseException as exc:  # noqa: BLE001
                    errors["float_probe"] = exc
                    params["error_source"] = "float_probe"
                else:
                    params["value_text"] = repr(value)
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action == "raise_interval_type":
        raise ValueError("interval must be a number or None")
    if action == "raise_interval_range":
        raise ValueError("interval out of range")
    if action == "ok":
        return value
    raise _unexpected("interval", verdict)


def _check_pid(pid: int | None) -> int | None:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "pid",
        "is_none": pid is None,
        "is_bool": False,
        "index_failed": False,
        "value_text": None,
        "error_source": None,
    }
    value: Any = None
    if pid is not None:
        try:
            is_bool = isinstance(pid, bool)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["probe"] = exc
            params["error_source"] = "probe"
        else:
            params["is_bool"] = is_bool
            if not is_bool:
                try:
                    value = operator.index(pid)
                except TypeError:
                    params["index_failed"] = True
                except BaseException as exc:  # noqa: BLE001
                    errors["index_probe"] = exc
                    params["error_source"] = "index_probe"
                else:
                    params["value_text"] = _int_text(value)
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "none":
        return None
    if action == "raise_pid_type":
        raise ValueError("pid must be a positive int or None")
    if action == "raise_pid_positive":
        raise ValueError("pid must be positive")
    if action == "ok":
        return value
    raise _unexpected("pid", verdict)


def _percent(value: object, what: str) -> float:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "percent",
        "is_bool": False,
        "is_number": False,
        "value_text": None,
        "error_source": None,
    }
    number: Any = None
    try:
        is_bool = isinstance(value, bool)
        is_number = False if is_bool else isinstance(
            value, (int, float))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["error_source"] = "probe"
    else:
        params["is_bool"] = is_bool
        params["is_number"] = is_number
        if not is_bool and is_number:
            try:
                number = float(value)
            except BaseException as exc:  # noqa: BLE001
                errors["float_probe"] = exc
                params["error_source"] = "float_probe"
            else:
                params["value_text"] = repr(number)
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "raise_not_numeric":
        raise SystemMetricsUnavailable(f"{what} not numeric")
    if action == "raise_invalid":
        raise SystemMetricsUnavailable(f"{what} invalid")
    if action == "ok":
        if verdict["clamped"] != (number > 100.0):
            raise _unexpected("percent", verdict)
        return 100.0 if verdict["clamped"] else number
    raise _unexpected("percent", verdict)


# metrics-check-b: sampling exception raw text never echoed
# (secrets included); type name only, chained as __cause__.
_SAMPLE_MESSAGES = {
    "cpu_percent": "cpu_percent failed: {exc}",
    "cpu_memory": "cpu/memory sampling failed: {exc}",
    "rss": "rss sampling failed: {exc}",
    "process_memory": "process memory sampling failed: {exc}",
}


def _sample_verdict(label: str,
                    error: Exception | None) -> None:
    errors: dict[str, BaseException] = {}
    if error is not None:
        errors["sample_probe"] = error
    verdict = _judge(
        {"phase": "sample", "label": label,
         "error_source": "sample_probe" if error is not None
         else None},
        errors)
    action = verdict.get("action")
    if action == "raise_sample":
        raise SystemMetricsUnavailable(
            _SAMPLE_MESSAGES[label].format(
                exc=type(error).__name__)) from error
    if action != "continue":
        raise _unexpected("sample", verdict)


def cpu_percent(interval: float | None = None) -> float:
    """全机 CPU 使用率 %（0–100）。interval=None 为距上次调用的均值。"""
    checked = _check_interval(interval)
    import psutil

    raw: Any = None
    error: Exception | None = None
    try:
        raw = psutil.cpu_percent(interval=checked)
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        error = exc
    _sample_verdict("cpu_percent", error)
    return _percent(raw, "cpu_percent")


def cpu_memory_percent(interval: float | None = 0.1) -> tuple[float, float]:
    """(全机 CPU %, 全机内存 %)，各 0–100。"""
    checked = _check_interval(interval)
    import psutil

    cpu_raw: Any = None
    mem_raw: Any = None
    error: Exception | None = None
    try:
        cpu_raw = psutil.cpu_percent(interval=checked)
        mem_raw = psutil.virtual_memory().percent
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        error = exc
    _sample_verdict("cpu_memory", error)
    return _percent(cpu_raw, "cpu_percent"), _percent(
        mem_raw, "memory_percent")


def process_rss_bytes(pid: int | None = None) -> int:
    """进程当前 RSS 字节（pid=None 为本进程）。"""
    checked = _check_pid(pid)
    import psutil

    rss: Any = None
    error: Exception | None = None
    try:
        rss = psutil.Process(checked).memory_info().rss
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        error = exc
    _sample_verdict("rss", error)

    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "rss",
        "is_bool": False,
        "index_failed": False,
        "value_text": None,
        "error_source": None,
    }
    value: Any = None
    try:
        is_bool = isinstance(rss, bool)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["error_source"] = "probe"
    else:
        params["is_bool"] = is_bool
        if not is_bool:
            try:
                value = operator.index(rss)
            except TypeError:
                params["index_failed"] = True
            except BaseException as exc:  # noqa: BLE001
                errors["index_probe"] = exc
                params["error_source"] = "index_probe"
            else:
                params["value_text"] = _int_text(value)
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "raise_rss_invalid":
        raise SystemMetricsUnavailable("rss invalid")
    if action == "raise_rss_not_integer":
        raise SystemMetricsUnavailable("rss not an integer")
    if action == "raise_rss_negative":
        raise SystemMetricsUnavailable("rss negative")
    if action == "ok":
        return value
    raise _unexpected("rss", verdict)


def process_memory_percent(pid: int | None = None) -> float:
    """进程 RSS 占全机内存 %（0–100）。"""
    checked = _check_pid(pid)
    import psutil

    rss: Any = None
    total: Any = None
    error: Exception | None = None
    try:
        rss = psutil.Process(checked).memory_info().rss
        total = psutil.virtual_memory().total
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        error = exc
    _sample_verdict("process_memory", error)

    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "rss_total",
        "rss_is_bool": False,
        "total_is_bool": False,
        "index_failed": False,
        "rss_text": None,
        "total_text": None,
        "error_source": None,
    }
    try:
        rss_is_bool = isinstance(rss, bool)
        total_is_bool = False if rss_is_bool else isinstance(
            total, bool)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["probe"] = exc
        params["error_source"] = "probe"
    else:
        params["rss_is_bool"] = rss_is_bool
        params["total_is_bool"] = total_is_bool
        if not rss_is_bool and not total_is_bool:
            try:
                rss_value = operator.index(rss)
            except TypeError:
                params["index_failed"] = True
            except BaseException as exc:  # noqa: BLE001
                errors["index_probe"] = exc
                params["error_source"] = "index_probe"
            else:
                params["rss_text"] = _int_text(rss_value)
                try:
                    total_value = operator.index(total)
                except TypeError:
                    params["index_failed"] = True
                except BaseException as exc:  # noqa: BLE001
                    errors["index_probe"] = exc
                    params["error_source"] = "index_probe"
                else:
                    params["total_text"] = _int_text(total_value)
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "raise_pair_invalid":
        raise SystemMetricsUnavailable("rss/total invalid")
    if action == "raise_pair_not_integer":
        raise SystemMetricsUnavailable("rss/total not integers")
    if action == "raise_pair_sign":
        raise SystemMetricsUnavailable("rss/total invalid")
    if action == "raise_pair_overflow":
        raise OverflowError(
            "integer division result too large for a float")
    if action == "ok":
        if (rss_value >= total_value) != (verdict["value"] == 100.0):
            raise _unexpected("rss_total", verdict)
        return verdict["value"]
    raise _unexpected("rss_total", verdict)


def system_metrics_status() -> dict[str, Any]:
    """Sampler status only; never samples CPU/memory/processes.

    Honest availability: library absent reads available=False with
    version None, never a fabricated success (wiring77 entry).
    find_spec/metadata only -- psutil itself is not imported, so no
    host or process data is read.
    """
    import importlib.metadata
    import importlib.util

    if importlib.util.find_spec("psutil") is None:
        return {"engine": "psutil", "available": False,
                "version": None}
    try:
        version = importlib.metadata.version("psutil")
    except importlib.metadata.PackageNotFoundError:
        version = None
    return {"engine": "psutil", "available": True,
            "version": version}
