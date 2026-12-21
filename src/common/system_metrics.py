"""主机/进程指标采样唯一权威（psutil，全球扩展第二十批分片B）。

此前五处手写回退与 psutil 并存且口径各异：loadavg 近似 CPU（缺一维
编造 0.0）、/proc/stat+meminfo 手写解析、/proc/self/status+getrusage
（Windows 无 /proc 且无 resource 模块时 ImportError 逃逸；macOS
ru_maxrss 单位为字节却按 KB 乘 1024）、sysconf/meminfo、os.times
进程 CPU 冒充主机 CPU、getrusage 峰值冒充现值 RSS。psutil 已直接
声明（pyproject psutil>=5.9.0、锁 7.2.2）且跨平台，本模块为唯一
出口：五面全委托此处，手写采样已删。

fail-closed：psutil 缺失 ImportError 原样上抛（绝不回落手写）；
psutil 读失败/非法读数（非有限、负数、非数值、bool、RSS 非整数、
总内存非正）一律 SystemMetricsUnavailable，调用方按既有契约报
不可用（-1.0 / None / 0），绝不编造看似合理的数。百分比钳制
[0, 100] 保调用方契约。延迟导入保冷启动。
"""
from __future__ import annotations

import math
import operator
from typing import Optional, Tuple

__all__ = [
    "SystemMetricsUnavailable",
    "cpu_memory_percent",
    "cpu_percent",
    "process_memory_percent",
    "process_rss_bytes",
]


class SystemMetricsUnavailable(RuntimeError):
    """指标测不到/读数非法；调用方报不可用，不编数。"""


def _check_interval(interval: Optional[float]) -> Optional[float]:
    if interval is None:
        return None
    if isinstance(interval, bool) or not isinstance(interval, (int, float)):
        raise ValueError(f"interval must be a number or None, got {interval!r}")
    value = float(interval)
    if not math.isfinite(value) or not 0.0 <= value <= 60.0:
        raise ValueError(f"interval out of range: {interval!r}")
    return value


def _check_pid(pid: Optional[int]) -> Optional[int]:
    if pid is None:
        return None
    if isinstance(pid, bool):
        raise ValueError(f"pid must be a positive int or None, got {pid!r}")
    try:
        value = operator.index(pid)
    except TypeError:
        raise ValueError(
            f"pid must be a positive int or None, got {pid!r}") from None
    if value <= 0:
        raise ValueError(f"pid must be positive, got {pid!r}")
    return value


def _percent(value: object, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SystemMetricsUnavailable(f"{what} not numeric: {value!r}")
    number = float(value)
    if not math.isfinite(number) or number < 0.0:
        raise SystemMetricsUnavailable(f"{what} invalid: {value!r}")
    return min(100.0, number)


def cpu_percent(interval: Optional[float] = None) -> float:
    """全机 CPU 使用率 %（0–100）。interval=None 为距上次调用的均值。"""
    checked = _check_interval(interval)
    import psutil

    try:
        raw = psutil.cpu_percent(interval=checked)
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        raise SystemMetricsUnavailable(f"cpu_percent failed: {exc}") from exc
    return _percent(raw, "cpu_percent")


def cpu_memory_percent(interval: Optional[float] = 0.1) -> Tuple[float, float]:
    """(全机 CPU %, 全机内存 %)，各 0–100。"""
    checked = _check_interval(interval)
    import psutil

    try:
        cpu_raw = psutil.cpu_percent(interval=checked)
        mem_raw = psutil.virtual_memory().percent
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        raise SystemMetricsUnavailable(
            f"cpu/memory sampling failed: {exc}") from exc
    return _percent(cpu_raw, "cpu_percent"), _percent(mem_raw, "memory_percent")


def process_rss_bytes(pid: Optional[int] = None) -> int:
    """进程当前 RSS 字节（pid=None 为本进程）。"""
    checked = _check_pid(pid)
    import psutil

    try:
        rss = psutil.Process(checked).memory_info().rss
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        raise SystemMetricsUnavailable(f"rss sampling failed: {exc}") from exc
    if isinstance(rss, bool):
        raise SystemMetricsUnavailable(f"rss invalid: {rss!r}")
    try:
        value = operator.index(rss)
    except TypeError:
        raise SystemMetricsUnavailable(f"rss not an integer: {rss!r}") from None
    if value < 0:
        raise SystemMetricsUnavailable(f"rss negative: {rss!r}")
    return value


def process_memory_percent(pid: Optional[int] = None) -> float:
    """进程 RSS 占全机内存 %（0–100）。"""
    checked = _check_pid(pid)
    import psutil

    try:
        rss = psutil.Process(checked).memory_info().rss
        total = psutil.virtual_memory().total
    except Exception as exc:  # noqa: BLE001 - 统一不可用口径
        raise SystemMetricsUnavailable(
            f"process memory sampling failed: {exc}") from exc
    if isinstance(rss, bool) or isinstance(total, bool):
        raise SystemMetricsUnavailable("rss/total invalid")
    try:
        rss_value = operator.index(rss)
        total_value = operator.index(total)
    except TypeError:
        raise SystemMetricsUnavailable(
            f"rss/total not integers: {rss!r}/{total!r}") from None
    if rss_value < 0 or total_value <= 0:
        raise SystemMetricsUnavailable(
            f"rss/total invalid: {rss!r}/{total!r}")
    return min(100.0, rss_value / total_value * 100.0)
