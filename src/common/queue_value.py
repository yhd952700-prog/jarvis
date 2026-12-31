"""队列形状判定唯一权威（queue-check 20261226）。

文件写队列与知识入库队列的声明字段来自调用方输入：
容器 path/owner/space 绝不 str() repr 成身份，NaN/inf
超时绝不挂死或崩，``"false"`` 绝不真值读成旗标，
垃圾上限绝不崩/无界，敏感键绝不随 snapshot/metadata
骑行。通用判定委托 dispatch_value / duration_value /
memory_value，不另立副本。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.dispatch_value import (
    judged_cap, judged_dispatch_flag, judged_dispatch_id,
    judged_dispatch_text)
from src.common.duration_value import clamped_duration
from src.common.memory_value import clean_context
from src.common.policy_value import int_in_range_or_default

__all__ = [
    "clean_queue_audience", "clean_queue_mapping", "drop_oldest_put",
    "fifo_is_head", "fifo_issue", "fifo_len", "fifo_queue_or_new",
    "fifo_remove", "judged_queue_active",
    "judged_queue_cap",
    "judged_queue_count", "judged_queue_identity",
    "judged_queue_job_id", "judged_queue_maxsize",
    "judged_queue_occurrence", "judged_queue_space_ids",
    "judged_queue_version",
    "judged_queue_flag", "judged_queue_id", "judged_queue_path",
    "judged_queue_text", "judged_queue_timeout",
]


def judged_queue_id(value: Any) -> str:
    return judged_dispatch_id(value)


def judged_queue_text(value: Any, cap: int = 512) -> str:
    return judged_dispatch_text(value, cap)


def judged_queue_path(value: Any) -> str:
    """路径须为有界文本；容器/空读空（绝不 repr 成锁身份）。"""
    if not isinstance(value, str):
        return ""
    return value.strip()[:4096]


def judged_queue_flag(value: Any) -> bool:
    return judged_dispatch_flag(value)


def judged_queue_cap(value: Any, default: int = 32,
                     high: int = 10000) -> int:
    """队列上限：只认真整数，钳 [1, high]，垃圾读默认。"""
    cap = judged_cap(value, default, high)
    return max(1, cap)


def judged_queue_count(value: Any) -> int:
    """计数读面：只认非负真整数，垃圾/负/NaN 读 0。"""
    if type(value) is not int:
        return 0
    return max(0, value)


def judged_queue_timeout(value: Any, default: float,
                         high: float = 3600.0) -> float:
    """超时判定委托 duration 唯一权威；垃圾读安全默认。"""
    result = clamped_duration(value, default=default, low=0.0, high=high)
    return result if result > 0 else float(default)


def clean_queue_mapping(value: Any) -> Optional[Dict[str, Any]]:
    """映射清洗：非 dict 读 None，敏感键递归剥离。"""
    if not isinstance(value, dict):
        return None
    return clean_context(value)


def judged_queue_maxsize(value: Any, default: int = 100) -> int:
    """订阅队列上限：只认真整数钳 [1, 10000]，垃圾读默认。

    NaN/容器/字符串绝不崩构造，10^9 绝不无界积压，
    bool/float 绝不冒充上限。
    """
    # exact int only: bool/float/str/evil-int-subclass never coerce
    # (queue-check d: int() coercion cast True->1, "5"->5, evil
    # __int__ crashed the producer with its secret).
    if type(default) is not int or not 1 <= default <= 10000:
        default = 100
    if type(value) is not int:
        return default
    return min(10000, max(1, value))


def drop_oldest_put(put_nowait, get_nowait, item, *,
                    queue_obj=None, expected_maxsize=None) -> bool:
    """Drop-oldest enqueue that can never hang or crash the producer.

    queue-check d: a tampered ``maxsize<=0`` reads unbounded in
    stdlib queue (accumulates forever), a string maxsize crashes
    put, and a broken queue (Full + Empty forever) spun the
    producer in an infinite loop. Repair maxsize to the judged
    bound, bound the retries, swallow producer-side failures
    (drop the item; latest-state semantics tolerate the loss).
    """
    import queue as _queue

    if not callable(put_nowait) or not callable(get_nowait):
        return False
    if queue_obj is not None:
        try:
            current = queue_obj.maxsize
        except Exception:
            current = None
        if type(current) is not int or not 1 <= current <= 10000:
            try:
                queue_obj.maxsize = judged_queue_maxsize(
                    expected_maxsize, default=256)
            except Exception:
                return False
    for _ in range(1024):
        try:
            put_nowait(item)
            return True
        except _queue.Full:
            try:
                get_nowait()
            except _queue.Empty:
                continue
            except Exception:
                return False
        except Exception:
            return False
    return False


def judged_queue_space_ids(value: Any) -> list:
    """Space 名单判定：裸串读单个 Space，绝不逐字拆。

    只认真文本条目，去空白/去重/封顶 64，容器条目绝不
    repr 成 Space 身份。
    """
    if isinstance(value, str):
        items = [value]
    elif type(value) in (list, tuple):
        items = list(value)
    else:
        return []
    out: list = []
    for item in items:
        space_id = judged_queue_id(item)
        if space_id and space_id not in out:
            out.append(space_id)
        if len(out) >= 64:
            break
    return out


def clean_queue_audience(value: Any) -> Dict[str, Any]:
    """推送受众清洗：非 dict 读空受众，身份绝不 repr 骑行。

    owner/bot_id 只认真文本，space_ids 走名单判定；全空
    即无标记受众（调用方据此 fail-closed 或不打标记）。
    """
    if not type(value) is dict:
        return {"owner": "", "space_ids": [], "bot_id": ""}
    return {
        "owner": judged_queue_id(value.get("owner")),
        "space_ids": judged_queue_space_ids(value.get("space_ids")),
        "bot_id": judged_queue_id(value.get("bot_id")),
    }


def judged_queue_job_id(value: Any) -> Optional[int]:
    """队列作业 id 读面：只认真整数且在 sqlite rowid 带内。

    bool/float/裸串/容器/天文数绝不 int() 强转冒充真作业，
    篡改的 scheduler 返回读 None（排不上），不假成功。
    """
    return int_in_range_or_default(value, 1, 2 ** 63 - 1, None)


def judged_queue_version(value: Any) -> int:
    """幂等键版本段：只认非负真整数封顶，垃圾读 0。

    bool 绝不冒充 v1，容器绝不崩 int()，天文版本绝不
    撑爆 job_key；合法版本逐字不变。
    """
    return judged_cap(value, 0, 1_000_000_000)


def judged_queue_occurrence(value: Any) -> str:
    """幂等键触发时刻段：只认有界真文本，垃圾读空段。

    容器绝不 repr（含 secret）进 job_key，十万字时刻绝不
    撑爆键；合法 ISO 时刻逐字不变。
    """
    return judged_queue_text(value, 128)


def fifo_queue_or_new(value: Any):
    """等待队列判定：只认真 deque，垃圾读新空队列。

    queue-check e: 篡改 ``_queue=None`` 让舱壁 acquire/
    queue_count 崩 TypeError；list 冒充队列让 popleft 语义
    漂移。垃圾队列里的条目是篡改物，绝不执行/计数。
    """
    from collections import deque

    return value if type(value) is deque else deque()


def fifo_issue(queue_obj) -> object:
    """发一张 FIFO 票据并入队尾；票据身份即等待者身份。"""
    ticket = object()
    queue_obj.append(ticket)
    return ticket


def fifo_is_head(queue_obj, ticket: object) -> bool:
    """只有队头票据可入场：notify_all 醒来的非队头绝不偷槽。"""
    from collections import deque

    return type(queue_obj) is deque and bool(queue_obj) \
        and queue_obj[0] is ticket


def fifo_remove(queue_obj, ticket: object) -> bool:
    """只摘自己的票据：超时/入场绝不 popleft 摘队头别人的票。"""
    from collections import deque

    if type(queue_obj) is not deque:
        return False
    for index, queued in enumerate(queue_obj):
        if queued is ticket:
            del queue_obj[index]
            return True
    return False


def fifo_len(queue_obj) -> int:
    """等待深度读面：垃圾队列读 0，绝不崩。"""
    from collections import deque

    return len(queue_obj) if type(queue_obj) is deque else 0


def judged_queue_active(value: Any, maximum: int) -> int:
    """在场计数判定：真整数钳 [0, maximum]，垃圾读满。

    篡改 ``_active="x"`` 曾崩比较；垃圾读 0 会假装空闲
    超额放行，读满 fail-closed 等真 release 修正。
    """
    if type(maximum) is not int or maximum < 1:
        maximum = 1
    if type(value) is not int:
        return maximum
    return min(maximum, max(0, value))


def judged_queue_identity(value: Any) -> str:
    """队列身份严格判定：有界真文本逐字保留，超长读空。

    与 judged_queue_id 的截断不同：幂等键/Space 归属里
    截断会让两个不同身份撞成一个，超长绝不截断冒充，
    容器绝不 repr 成身份。
    """
    if not isinstance(value, str):
        return ""
    text = value.strip()
    return text if 0 < len(text) <= 200 else ""
