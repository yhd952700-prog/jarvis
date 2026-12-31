"""心跳形状判定唯一权威（heartbeat-check 2026-12-27）。

探针实证的残留缺陷：设备心跳超时 env ``inf``/``1e308`` 让
超时检测永不触发；``last_seen_at`` inf/NaN/bool/天文 int 让
设备永假在线或崩评估；relay 表一条坏行拖垮整表 last_seen；
容器 agent_id/space_id 以 repr 骑行绑定；例程触发心跳
moment NaN/容器 id/status 毒化就绪探针、篡改 fired_count
崩记录；SSE stream heartbeat bool 读 1ms、天文 int 崩。

本模块只判形状：垃圾读无信号/默认，绝不证明在线、绝不
关掉超时检测、绝不把容器 repr 写进状态。epoch 判定委托
timestamp_value 唯一权威。
"""
from __future__ import annotations

import math
import time
from typing import Any, Optional

from src.common.timestamp_value import judged_epoch, judged_finite_number

#: 设备心跳超时默认/下限/上限（秒）：超一天等于关检测。
DEFAULT_DEVICE_TIMEOUT = 300.0
MIN_DEVICE_TIMEOUT = 60.0
MAX_DEVICE_TIMEOUT = 86400.0

#: SSE 心跳默认与 Node 定时器范围（毫秒）。
DEFAULT_STREAM_HEARTBEAT_MS = 15000
MAX_STREAM_HEARTBEAT_MS = 2147483647

#: 心跳计数封顶（防篡改天文值骑行状态面）。
MAX_HEARTBEAT_COUNT = 10 ** 12

__all__ = [
    "DEFAULT_DEVICE_TIMEOUT",
    "DEFAULT_STREAM_HEARTBEAT_MS",
    "MAX_DEVICE_TIMEOUT",
    "MAX_HEARTBEAT_COUNT",
    "MAX_STREAM_HEARTBEAT_MS",
    "MIN_DEVICE_TIMEOUT",
    "device_timeout_seconds",
    "heartbeat_count",
    "heartbeat_text",
    "last_seen_or_none",
    "now_or_default",
    "stream_heartbeat_ms_value",
    "stall_threshold_seconds",
    "stall_max_dumps",
    "heartbeat_wall_or_none",
    "heartbeat_age_seconds",
    "heartbeat_interval_seconds",
]


def device_timeout_seconds(raw: Any) -> float:
    """env 原始串 -> 超时秒：垃圾/非有限读默认，钳 [60, 86400]。"""
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return DEFAULT_DEVICE_TIMEOUT
        try:
            raw = float(text)
        except (OverflowError, ValueError):
            return DEFAULT_DEVICE_TIMEOUT
    value = judged_finite_number(raw)
    if value is None:
        return DEFAULT_DEVICE_TIMEOUT
    return min(MAX_DEVICE_TIMEOUT, max(MIN_DEVICE_TIMEOUT, value))


def last_seen_or_none(value: Any) -> Optional[float]:
    """last_seen epoch：bool/串/容器/非有限/负数/天文读无信号。"""
    return judged_epoch(value, minimum=0.0)


def now_or_default(value: Any) -> float:
    """调用方 now：垃圾读墙钟，绝不把 NaN/inf 写进状态。"""
    judged = judged_epoch(value, minimum=0.0)
    return judged if judged is not None else time.time()


def heartbeat_text(value: Any, *, limit: int = 200) -> str:
    """身份/状态文本：只认真单行文本，容器/换行读空串。"""
    if type(limit) is not int:
        return ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > limit:
        return ""
    if any(ord(char) < 32 or ord(char) == 127 for char in text):
        return ""
    return text


def heartbeat_count(value: Any) -> int:
    """计数：只认真 int 非负封顶，bool/串/负数读 0。"""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, MAX_HEARTBEAT_COUNT)


def stream_heartbeat_ms_value(configured: Any) -> int:
    """SSE 心跳毫秒：bool/容器/非有限/天文/越界读默认 15000。

    数值串保留旧契约（配置面本就 float() 收串）。
    """
    if isinstance(configured, bool):
        return DEFAULT_STREAM_HEARTBEAT_MS
    if isinstance(configured, str):
        text = configured.strip()
        if not text:
            return DEFAULT_STREAM_HEARTBEAT_MS
        try:
            configured = float(text)
        except (OverflowError, ValueError):
            return DEFAULT_STREAM_HEARTBEAT_MS
    value = judged_finite_number(configured)
    if value is None or not 1 <= value <= MAX_STREAM_HEARTBEAT_MS:
        return DEFAULT_STREAM_HEARTBEAT_MS
    return math.floor(value)


#: 事件循环停滞看门狗阈值默认/界（秒）：inf 等于关停滞检测。
DEFAULT_STALL_THRESHOLD = 15.0
MIN_STALL_THRESHOLD = 1.0
MAX_STALL_THRESHOLD = 3600.0
#: 看门狗栈转储次数封顶。
MAX_STALL_DUMPS = 100
#: 心跳年龄封顶（秒，约一年）：天文值读无信号。
MAX_HEARTBEAT_AGE = 366.0 * 86400.0


def stall_threshold_seconds(value: Any) -> float:
    """停滞阈值：垃圾/非有限/bool/非正读默认，钳 [1, 3600]。"""
    judged = judged_finite_number(value)
    if judged is None or judged <= 0:
        return DEFAULT_STALL_THRESHOLD
    return min(MAX_STALL_THRESHOLD, max(MIN_STALL_THRESHOLD, judged))


def stall_max_dumps(value: Any) -> int:
    """栈转储上限：只认真 int，垃圾读默认 3，钳 [0, 100]。"""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 3, 0, MAX_STALL_DUMPS)


def heartbeat_wall_or_none(value: Any) -> Optional[float]:
    """心跳墙钟 epoch：垃圾读 None（未知态，绝不假 ok）。"""
    return judged_epoch(value, minimum=0.0)


def heartbeat_age_seconds(value: Any) -> Optional[float]:
    """心跳年龄秒：垃圾/非有限/bool/负/天文读 None 无证据。"""
    judged = judged_finite_number(value)
    if judged is None or judged < 0 or judged > MAX_HEARTBEAT_AGE:
        return None
    return judged


def heartbeat_interval_seconds(last: Any, now: Any) -> float:
    """距上次心跳间隔：任一端垃圾读 0 并由调用方重置基准。

    篡改 last=inf/nan/容器曾使告警间隔 -inf/nan/崩；现只认
    判定 epoch，间隔钳 [0, MAX_HEARTBEAT_AGE]。
    """
    last_judged = judged_epoch(last, minimum=0.0)
    now_judged = judged_epoch(now, minimum=0.0)
    if last_judged is None or now_judged is None:
        return 0.0
    return min(MAX_HEARTBEAT_AGE, max(0.0, now_judged - last_judged))
