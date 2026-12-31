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
  * 采样唯一权威 psutil（src/common/system_metrics 单出口，全球扩展
    第二十批分片B 删 loadavg//proc 手写回退）；测不到报未知不编数。
  * 单次调用开销小：采样结果缓存 CACHE_TTL_SEC 秒。

判定唯一权威（双引擎第四十一批 A）：压力等级/机主活跃窗/迟滞
状态机/权重归一与节流映射在 TS 核 sidecar/src/resource-steward.ts
（IPC resource.steward），本模块只采样（psutil）、采集活跃信号
年龄与迟滞状态等 typed facts 并适配回旧 dict/str 形态。Python
旧公式已删；核心不可用 level=strained、throttle=defer
fail-closed，绝不编造宽松判定。采样失败仍是 Python 侧真相：
保守 normal、cpu/mem 为 None 不编数（与核心不可用分开）。

机主活跃判定（近似，不是精确感知，如实标注）：
  仓库内没有现成的网关请求活动时间戳面，所以活跃信号只有两个近似源：
  1. ``note_owner_activity()`` 触点被调用的时刻（内存记录）；
  2. 可选活动文件（环境变量 JARVIS_OWNER_ACTIVITY_FILE 或
     ``set_activity_file()`` 指定）的 mtime——由外部/前端心跳触碰该
     文件来表示「机主刚操作过」。
  任一信号在 120 秒窗内出现过（窗判定在 TS 核），即判 owner_active。
  这会漏判（机主在别的软件里忙、没碰 Jarvis）和误判（心跳还在跳但
  人已离开），只能当让路的近似依据，不能当在场证明。
"""

from __future__ import annotations

import logging
import math
import os
import threading
import time
from pathlib import Path
from typing import Any, Optional, Tuple

from src.common.pressure_value import (
    judged_activity_path, judged_cache_fresh, judged_pressure_decision,
    judged_pressure_level, judged_pressure_result, judged_sample_pct,
    judged_stamp_or_none)

logger = logging.getLogger(__name__)

# --- 本机采集常量（判定阈值已随判定移入 TS 核） ---------------------------
#: 采样缓存时长（秒）。
CACHE_TTL_SEC = 3.0
#: 活动文件环境变量名。
ACTIVITY_FILE_ENV = "JARVIS_OWNER_ACTIVITY_FILE"

_lock = threading.Lock()
_last_owner_activity: Optional[float] = None
_activity_file: Optional[Path] = None
# 活动文件 touch 节流：note_owner_activity 被网关中间件每请求调用，
# 文件系统操作不进请求热路径（CA③ 同类）；活跃窗 120s，30s 一触
# 足够保鲜。内存时间戳仍每请求更新，不节流。
_ACTIVITY_TOUCH_INTERVAL_SEC = 30.0
_last_activity_touch: float = 0.0
_cache: Optional[dict] = None
_cache_at: float = 0.0
_level: str = "normal"
_pending_level: Optional[str] = None
_pending_count: int = 0

_LOCK_TYPE = type(threading.Lock())


def _judged_lock():
    """Exact lock only; a tampered evil lock crashed pressure()
    outside its never-throw contract (steward-check)."""
    global _lock
    if type(_lock) is not _LOCK_TYPE:
        _lock = threading.Lock()
    return _lock


def note_owner_activity() -> None:
    """记录一次机主活跃（触点）。永不抛异常。"""
    global _last_owner_activity, _last_activity_touch
    try:
        now = time.time()
        with _judged_lock():
            _last_owner_activity = now
            # pressure-check-c: tampered path/touch stamp crashed
            # or rode; judged shapes only.
            path = judged_activity_path(_activity_file)
            last_touch = judged_stamp_or_none(_last_activity_touch) or 0.0
            if path is not None and (
                now - last_touch
                < _ACTIVITY_TOUCH_INTERVAL_SEC
            ):
                path = None  # 节流窗内：内存戳已更新，不重复 touch
            elif path is not None:
                _last_activity_touch = now
        if path is not None:
            try:
                # steward-check: touch followed a symlink and
                # rewrote the target file's mtime.
                if not path.is_symlink():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if not path.is_symlink():
                        path.touch(exist_ok=True)
            except OSError:
                logger.debug("resource_steward: activity file touch failed", exc_info=True)
    except Exception:  # pragma: no cover
        logger.debug("resource_steward: note_owner_activity failed", exc_info=True)


def set_activity_file(path) -> None:
    """指定机主活动文件（None 为取消）。也可用环境变量预先指定。"""
    global _activity_file, _last_activity_touch
    with _judged_lock():
        # pressure-check-c: garbage crashed Path(), a secret path
        # rode; judged path or None, never raise.
        _activity_file = judged_activity_path(path)
        _last_activity_touch = 0.0  # 新路径首触不被旧节流挡住


def _activity_file_path() -> Optional[Path]:
    with _judged_lock():
        configured = _activity_file
    judged = judged_activity_path(configured)
    if judged is not None:
        return judged
    return judged_activity_path(os.environ.get(ACTIVITY_FILE_ENV, ""))


def _owner_signal_ages(now: Optional[float] = None):
    """采集机主活跃信号年龄（秒）typed facts，判定在 TS 核。

    返回 (触点年龄, 活动文件年龄)，无信号为 None；年龄可为负
    （时钟回拨），窗判定 [0, 120] 在 TS 核逐字保旧。
    """
    # pressure-check-c: a garbage activity stamp crashed
    # pressure() outside its try (never-throw broken).
    moment = judged_stamp_or_none(now)
    if moment is None:
        moment = time.time()
    with _judged_lock():
        last = judged_stamp_or_none(_last_owner_activity)
    last_age = (moment - last) if last is not None else None
    file_age = None
    path = _activity_file_path()
    if path is not None:
        try:
            mtime = judged_stamp_or_none(path.stat().st_mtime)
            file_age = (moment - mtime) if mtime is not None else None
        except OSError:
            file_age = None
    return last_age, file_age


def _sample_system() -> Tuple[float, float, str]:
    """采样入口（测试可 monkeypatch 本函数）。返回 (cpu, mem, source)。

    psutil 唯一权威（common.system_metrics 单出口）；失败上抛由
    pressure() 报未知，绝不回落手写近似编数。
    """
    from ..common.system_metrics import cpu_memory_percent

    cpu, mem = cpu_memory_percent(interval=0.1)
    return cpu, mem, "psutil"


def _core_call(method: str, params: dict):
    from src.dual_engine.resource_steward import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, params)


def pressure() -> dict:
    """当前资源压力。永不抛异常；采样失败保守返回 normal 并注明。

    返回 dict：level / cpu_pct / mem_pct / owner_active / reason。
    cpu_pct、mem_pct 在采样失败时为 None（未知，不编造数字）。
    判定在 TS 核；核心不可用 fail-closed 返回 strained 并在
    reason 注明 core_unavailable，绝不编造宽松判定。
    """
    global _cache, _cache_at, _level, _pending_level, _pending_count
    now_mono = time.monotonic()
    with _judged_lock():
        # pressure-check-c: a future/garbage cache stamp pinned a
        # fabricated normal forever (or crashed); judged fresh
        # window + canonical result only.
        if _cache is not None and judged_cache_fresh(
                _cache_at, now_mono, CACHE_TTL_SEC):
            return judged_pressure_result(_cache)
        level = judged_pressure_level(_level, default="normal")
        pending_level = (
            judged_pressure_level(_pending_level, default="")
            or None)
        pending_count = (
            _pending_count if type(_pending_count) is int
            and 0 <= _pending_count <= 1000000 else 0)
        if pending_level is None:
            pending_count = 0
    last_age, file_age = _owner_signal_ages()
    try:
        cpu_pct, mem_pct, source = _sample_system()
        # resource-check: a giant/evil sample crashed round()
        # despite the never-throw contract; unusable sample
        # facts are sampling-unavailable truth (None, no numbers).
        # pressure-check-c: out-of-range percents (9999/-50) rode
        # into the status and a secret/bidi source echoed in the
        # reason; judged percent range + judged source text.
        cpu_pct = judged_sample_pct(cpu_pct)
        mem_pct = judged_sample_pct(mem_pct)
        if cpu_pct is None or mem_pct is None:
            raise ValueError("sample is not a percent")
        from src.common.watch_value import judged_error_text
        source = judged_error_text(source) or "sampling"
    except Exception:
        cpu_pct = mem_pct = source = None
    try:
        verdict = _core_call("evaluate_pressure", {
            "cpu_pct": cpu_pct,
            "mem_pct": mem_pct,
            "last_activity_age_sec": last_age,
            "activity_file_age_sec": file_age,
            "level": level,
            "pending_level": pending_level,
            "pending_count": pending_count,
        })
    except Exception:
        logger.warning(
            "resource_steward: TS core unavailable; failing closed",
            exc_info=True)
        result = {
            "level": "strained",
            "cpu_pct": (round(float(cpu_pct), 1)
                        if cpu_pct is not None else None),
            "mem_pct": (round(float(mem_pct), 1)
                        if mem_pct is not None else None),
            "owner_active": False,
            "reason": "core_unavailable; failing closed as strained",
        }
        with _judged_lock():
            _cache = result
            _cache_at = now_mono
        return dict(result)
    # resource-check: a malformed verdict raised KeyError out
    # of pressure(); shape-check and fail closed strained.
    # resource-check-b: keys alone were not enough -- a string
    # "false" sampling flag read truthy and returned normal on
    # a 99% machine, garbage level/pending values were returned
    # and stored (downstream reads an unknown level as normal),
    # and a verdict claiming sampling available after a failed
    # sample crashed the reason formatting.  Exact value types
    # and sampling consistency, else fail closed strained.
    _levels = ("normal", "busy", "strained")
    if type(verdict) is not dict or not all(
            key in verdict for key in (
                "owner_active", "sampling_unavailable", "raw_level",
                "level", "pending_level", "pending_count")) or not (
            type(verdict["owner_active"]) is bool
            and type(verdict["sampling_unavailable"]) is bool
            and verdict["sampling_unavailable"] is (cpu_pct is None)
            and type(verdict["level"]) is str
            and verdict["level"] in _levels
            and (verdict["raw_level"] is None
                 or (type(verdict["raw_level"]) is str
                     and verdict["raw_level"] in _levels))
            and (verdict["pending_level"] is None
                 or (type(verdict["pending_level"]) is str
                     and verdict["pending_level"] in _levels))
            and type(verdict["pending_count"]) is int
            and 0 <= verdict["pending_count"] <= 1000000
            and (verdict["pending_level"] is None)
            is (verdict["pending_count"] == 0)
            and (not verdict["sampling_unavailable"]
                 or (verdict["raw_level"] is None
                     and verdict["level"] == "normal"))):
        result = {
            "level": "strained",
            "cpu_pct": (round(cpu_pct, 1) if cpu_pct is not None else None),
            "mem_pct": (round(mem_pct, 1) if mem_pct is not None else None),
            "owner_active": False,
            "reason": "core_unavailable; failing closed as strained",
        }
        with _judged_lock():
            _cache = result
            _cache_at = now_mono
        return dict(result)
    owner = bool(verdict["owner_active"])
    if verdict["sampling_unavailable"]:
        result = {
            "level": "normal",
            "cpu_pct": None,
            "mem_pct": None,
            "owner_active": owner,
            "reason": "sampling unavailable (psutil); conservatively normal",
        }
        with _judged_lock():
            _cache = result
            _cache_at = now_mono
        return dict(result)
    raw = verdict["raw_level"]
    level = verdict["level"]
    with _judged_lock():
        _level = level
        _pending_level = verdict["pending_level"]
        _pending_count = verdict["pending_count"]
    bits = [f"CPU {cpu_pct:.0f}%, memory {mem_pct:.0f}% ({source} sampling)"]
    if owner:
        bits.append("owner recently active (approximate)")
    if level != raw:
        bits.append(
            f"hysteresis: raw level {raw}, awaiting 2 consecutive samples")
    result = {
        "level": level,
        "cpu_pct": round(float(cpu_pct), 1),
        "mem_pct": round(float(mem_pct), 1),
        "owner_active": owner,
        "reason": "; ".join(bits),
    }
    with _judged_lock():
        _cache = result
        _cache_at = now_mono
    return dict(result)


def _weight_facts(task_weight: Any) -> dict:
    """权重 typed facts：数字/字符串原样进 IPC，其它类型只报 kind
    （旧公式对非数字非字符串走别名表未命中 -> normal，TS 核同口径；
    任意对象的 repr 绝不进 IPC）。

    resource-check: exact types only -- an evil int/float
    subclass ran its __float__ hook and fabricated the weight,
    a giant int crashed float() outside throttle's try, and an
    evil/overlong string crossed IPC unbounded.  A giant exact
    int saturates to a finite fact of the same sign (the TS
    core still judges the thresholds); overlong text cannot
    match an alias and reads other/normal, same verdict.
    """
    if type(task_weight) is int:
        try:
            return {"weight_kind": "number",
                    "weight_number": float(task_weight)}
        except OverflowError:
            return {"weight_kind": "number",
                    "weight_number": 1e308 if task_weight > 0 else -1e308}
    if type(task_weight) is float and math.isfinite(task_weight):
        return {"weight_kind": "number", "weight_number": task_weight}
    # steward-check: nan/inf weight facts crossed IPC as invalid
    # JSON numbers; non-finite reads other/normal.
    if type(task_weight) is str and len(task_weight) <= 64:
        return {"weight_kind": "string", "weight_text": task_weight}
    return {"weight_kind": "other"}


def throttle_decision(task_weight: Any = "normal") -> str:
    """按当前压力给任务放行口径: "run" | "slow" | "defer"。

    映射（level x weight，判定在 TS 核）：
      * light: always run（不采样，保旧短路）。
      * normal: normal->run, busy->slow, strained->defer。
      * heavy: normal->run (owner active -> slow), busy->slow
        (owner active -> defer), strained->defer。
    核心不可用 fail-closed 返回 defer，绝不编造放行。
    """
    facts = _weight_facts(task_weight)
    try:
        first = _core_call(
            "throttle_decision", {**facts, "level": None})
        # resource-check-b: a garbage decision ("RUN!!", a
        # fullwidth shadow "defer") was returned verbatim and
        # downstream only honours exact defer/slow, so heavy
        # work ran full-speed.  Exact decisions only; the
        # first leg may only short-circuit light work to run.
        if type(first) is not dict or (
                first.get("decision") is not None
                and judged_pressure_decision(
                    first.get("decision"), default="") != "run"):
            return "defer"
        if first["decision"] is not None:
            return "run"
        info = pressure()
        verdict = _core_call("throttle_decision", {
            **facts,
            "level": judged_pressure_level(
                info.get("level") if type(info) is dict else None),
            "owner_active": type(info) is dict
            and info.get("owner_active") is True,
        })
        if type(verdict) is not dict:
            return "defer"
        # pressure-check-c: an evil-str decision rode verbatim
        # and downstream exact checks read it as run.
        return judged_pressure_decision(verdict.get("decision"))
    except Exception:
        logger.warning(
            "resource_steward: TS core unavailable; deferring",
            exc_info=True)
        return "defer"


def _reset_for_tests() -> None:
    """测试专用：清缓存、迟滞状态与机主活跃记录。"""
    global _cache, _cache_at, _level, _pending_level, _pending_count
    global _last_owner_activity, _activity_file
    with _judged_lock():
        _cache = None
        _cache_at = 0.0
        _level = "normal"
        _pending_level = None
        _pending_count = 0
        _last_owner_activity = None
        _activity_file = None
