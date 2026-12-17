"""本机资源管家（S3-1 本机资源让路，规格第五节）。

职责：监测机主活跃与本机 CPU/内存压力，给常驻泵与重活调用方一个
简单口径——现在能不能跑重活、要不要降速、要不要推迟。

接口契约（与常驻泵线约定，不许改名）：
  * ``pressure()`` -> dict，至少含 level / cpu_pct / mem_pct /
    owner_active / reason。
  * ``note_owner_activity()``：机主活跃触点，网关/前端有真实交互时调用。
  * ``throttle_decision(task_weight)`` -> "run" | "slow" | "defer"。

设计纪律：
  * import 零副作用：不采样、不起线程、不读文件。
  * ``pressure()`` 永不抛异常：采样失败保守返回 normal 并在 reason
    注明采样不可用——资源管家坏了不能把调用方一起带走，但也不能
    编造数字（cpu/mem 返回 None 表示未知）。
  * 采样优先 psutil（与 src/observability/metrics.py 同口径，跨平台
    以 psutil 为准），无 psutil 时标准库回退（Linux /proc + loadavg）。
    本机只验到 Linux 路径；Windows 口径以 psutil 为准，未在真机验。
  * 单次调用开销小：采样结果缓存 CACHE_TTL_SEC 秒。

机主活跃判定（近似，不是精确感知，如实标注）：
  仓库内没有现成的网关请求活动时间戳面，所以活跃信号只有两个近似源：
  1. ``note_owner_activity()`` 触点被调用的时刻（内存记录）；
  2. 可选活动文件（环境变量 JARVIS_OWNER_ACTIVITY_FILE 或
     ``set_activity_file()`` 指定）的 mtime——由外部/前端心跳触碰该
     文件来表示「机主刚操作过」。
  任一信号在 OWNER_ACTIVE_WINDOW_SEC 秒内出现过，即判 owner_active。
  这会漏判（机主在别的软件里忙、没碰 Jarvis）和误判（心跳还在跳但
  人已离开），只能当让路的近似依据，不能当在场证明。
"""

from __future__ import annotations

import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Optional, Tuple

logger = logging.getLogger(__name__)

# --- 可调阈值（集中常量） -------------------------------------------------
CPU_BUSY_PCT = 70.0
CPU_STRAINED_PCT = 90.0
MEM_BUSY_PCT = 80.0
MEM_STRAINED_PCT = 92.0
#: 机主活跃时，CPU/内存达到该较低门槛即把压力等级上调一级。
OWNER_CPU_FLOOR_PCT = 40.0
OWNER_MEM_FLOOR_PCT = 55.0
#: 机主活跃信号的有效窗口（秒）。
OWNER_ACTIVE_WINDOW_SEC = 120.0
#: 采样缓存时长（秒）。
CACHE_TTL_SEC = 3.0
#: 迟滞：等级变化需连续 N 次新采样一致才生效，防阈值附近抖动。
HYSTERESIS_SAMPLES = 2
#: 活动文件环境变量名。
ACTIVITY_FILE_ENV = "JARVIS_OWNER_ACTIVITY_FILE"

_LEVELS = ("normal", "busy", "strained")

_lock = threading.Lock()
_last_owner_activity: Optional[float] = None
_activity_file: Optional[Path] = None
_cache: Optional[dict] = None
_cache_at: float = 0.0
_level: str = "normal"
_pending_level: Optional[str] = None
_pending_count: int = 0


def note_owner_activity() -> None:
    """记录一次机主活跃（触点）。永不抛异常。"""
    global _last_owner_activity
    try:
        now = time.time()
        with _lock:
            _last_owner_activity = now
            path = _activity_file
        if path is not None:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch(exist_ok=True)
            except OSError:
                logger.debug("resource_steward: activity file touch failed", exc_info=True)
    except Exception:  # pragma: no cover
        logger.debug("resource_steward: note_owner_activity failed", exc_info=True)


def set_activity_file(path) -> None:
    """指定机主活动文件（None 为取消）。也可用环境变量预先指定。"""
    global _activity_file
    with _lock:
        _activity_file = Path(path) if path else None


def _activity_file_path() -> Optional[Path]:
    with _lock:
        configured = _activity_file
    if configured is not None:
        return configured
    env = os.environ.get(ACTIVITY_FILE_ENV, "").strip()
    return Path(env) if env else None


def _owner_active(now: Optional[float] = None) -> bool:
    """近似判定机主是否活跃（见模块 docstring 的近似性说明）。"""
    now = time.time() if now is None else now
    with _lock:
        last = _last_owner_activity
    if last is not None and 0.0 <= now - last <= OWNER_ACTIVE_WINDOW_SEC:
        return True
    path = _activity_file_path()
    if path is not None:
        try:
            mtime = path.stat().st_mtime
            if 0.0 <= now - mtime <= OWNER_ACTIVE_WINDOW_SEC:
                return True
        except OSError:
            pass
    return False


def _sample_psutil() -> Tuple[float, float]:
    """psutil 采样：(cpu_pct, mem_pct)。失败抛异常由上层回退。"""
    import psutil  # type: ignore

    cpu = float(psutil.cpu_percent(interval=0.1))
    mem = float(psutil.virtual_memory().percent)
    return cpu, mem


def _sample_stdlib() -> Tuple[float, float]:
    """标准库回退采样（Linux）：loadavg 近似 CPU，/proc/meminfo 算内存。

    CPU 口径：1 分钟 loadavg / 逻辑核数 * 100，封顶 100——这是队列
    压力的近似，不是瞬时占用率，与 psutil 口径不完全等价。
    内存：(MemTotal - MemAvailable) / MemTotal。
    """
    cpu_pct: Optional[float] = None
    try:
        load1, _l5, _l15 = os.getloadavg()
        cores = os.cpu_count() or 1
        cpu_pct = min(100.0, float(load1) / float(cores) * 100.0)
    except (OSError, AttributeError):
        pass
    mem_pct: Optional[float] = None
    try:
        total = available = None
        with open("/proc/meminfo", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    total = float(line.split()[1])
                elif line.startswith("MemAvailable:"):
                    available = float(line.split()[1])
                if total is not None and available is not None:
                    break
        if total and available is not None:
            mem_pct = (total - available) / total * 100.0
    except (OSError, ValueError, IndexError):
        pass
    if cpu_pct is None and mem_pct is None:
        raise RuntimeError("stdlib sampling unavailable")
    return (cpu_pct or 0.0), (mem_pct or 0.0)


def _sample_system() -> Tuple[float, float, str]:
    """采样入口（测试可 monkeypatch 本函数）。返回 (cpu, mem, source)。"""
    try:
        cpu, mem = _sample_psutil()
        return cpu, mem, "psutil"
    except Exception:
        cpu, mem = _sample_stdlib()
        return cpu, mem, "stdlib"


def _raw_level(cpu_pct: float, mem_pct: float, owner_active: bool) -> str:
    if cpu_pct >= CPU_STRAINED_PCT or mem_pct >= MEM_STRAINED_PCT:
        level = "strained"
    elif cpu_pct >= CPU_BUSY_PCT or mem_pct >= MEM_BUSY_PCT:
        level = "busy"
    else:
        level = "normal"
    if owner_active and level != "strained":
        if cpu_pct >= OWNER_CPU_FLOOR_PCT or mem_pct >= OWNER_MEM_FLOOR_PCT:
            level = _LEVELS[_LEVELS.index(level) + 1]
    return level


def _apply_hysteresis(raw_level: str) -> str:
    """迟滞状态机：连续 HYSTERESIS_SAMPLES 次新采样同向才切换等级。"""
    global _level, _pending_level, _pending_count
    if raw_level == _level:
        _pending_level = None
        _pending_count = 0
        return _level
    if raw_level == _pending_level:
        _pending_count += 1
    else:
        _pending_level = raw_level
        _pending_count = 1
    if _pending_count >= HYSTERESIS_SAMPLES:
        _level = raw_level
        _pending_level = None
        _pending_count = 0
    return _level


def pressure() -> dict:
    """当前资源压力。永不抛异常；采样失败保守返回 normal 并注明。

    返回 dict：level / cpu_pct / mem_pct / owner_active / reason。
    cpu_pct、mem_pct 在采样失败时为 None（未知，不编造数字）。
    """
    global _cache, _cache_at
    now_mono = time.monotonic()
    with _lock:
        if _cache is not None and now_mono - _cache_at < CACHE_TTL_SEC:
            return dict(_cache)
    owner = _owner_active()
    try:
        cpu_pct, mem_pct, source = _sample_system()
    except Exception:
        result = {
            "level": "normal",
            "cpu_pct": None,
            "mem_pct": None,
            "owner_active": owner,
            "reason": "sampling unavailable (psutil and stdlib fallback both failed); conservatively normal",
        }
        with _lock:
            _cache = result
            _cache_at = now_mono
        return dict(result)
    raw = _raw_level(cpu_pct, mem_pct, owner)
    with _lock:
        level = _apply_hysteresis(raw)
    bits = [f"CPU {cpu_pct:.0f}%, memory {mem_pct:.0f}% ({source} sampling)"]
    if owner:
        bits.append("owner recently active (approximate)")
    if level != raw:
        bits.append(f"hysteresis: raw level {raw}, awaiting {HYSTERESIS_SAMPLES} consecutive samples")
    result = {
        "level": level,
        "cpu_pct": round(float(cpu_pct), 1),
        "mem_pct": round(float(mem_pct), 1),
        "owner_active": owner,
        "reason": "; ".join(bits),
    }
    with _lock:
        _cache = result
        _cache_at = now_mono
    return dict(result)


_WEIGHT_ALIASES = {
    "light": "light",
    "low": "light",
    "normal": "normal",
    "medium": "normal",
    "heavy": "heavy",
    "high": "heavy",
}


def _normalize_weight(task_weight: Any) -> str:
    if isinstance(task_weight, (int, float)) and not isinstance(task_weight, bool):
        if task_weight <= 1:
            return "light"
        if task_weight >= 3:
            return "heavy"
        return "normal"
    return _WEIGHT_ALIASES.get(str(task_weight).strip().lower(), "normal")


def throttle_decision(task_weight: Any = "normal") -> str:
    """按当前压力给任务放行口径: "run" | "slow" | "defer"。

    映射（level x weight）：
      * light: always run.
      * normal: normal->run, busy->slow, strained->defer.
      * heavy: normal->run (owner active -> slow), busy->slow
        (owner active -> defer), strained->defer.
    """
    weight = _normalize_weight(task_weight)
    if weight == "light":
        return "run"
    info = pressure()
    level = info.get("level", "normal")
    owner = bool(info.get("owner_active"))
    if level == "strained":
        return "defer"
    if level == "busy":
        if weight == "heavy" and owner:
            return "defer"
        return "slow"
    if weight == "heavy" and owner:
        return "slow"
    return "run"


def _reset_for_tests() -> None:
    """测试专用：清缓存、迟滞状态与机主活跃记录。"""
    global _cache, _cache_at, _level, _pending_level, _pending_count
    global _last_owner_activity, _activity_file
    with _lock:
        _cache = None
        _cache_at = 0.0
        _level = "normal"
        _pending_level = None
        _pending_count = 0
        _last_owner_activity = None
        _activity_file = None
