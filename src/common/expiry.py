"""过期判定唯一权威（epoch 与 ISO 两形，fail-closed）。

旧面各写浮点/字符串过期比较：
NaN 比较恒 False 使过期单永不过期、inf 同理、``exp=0`` 被 falsy
跳过、ISO 串比较对 +08:00 偏移与畸形串误判未过期、naive 与
aware 相减直接崩。存量行/外部载荷的过期字段不可信，畸形一律
按已过期处理，绝不让脏数据把临时授权/令牌/配对码变永久。

口径：
- ``None``/空串 = 未设过期，回 False（是否必填归调用方）；
- epoch 形须有限数（bool 不算数）：NaN/inf/畸形/其他类型已过期；
- ISO 形须带时区可解析：畸形/naive 已过期，偏移按 UTC 换算。

判定唯一权威是 TS 核心 ``security.expiry``
（sidecar/src/expiry-judgement.ts，双引擎 323 批 A）：
未设/畸形/边界比较全归 TS；本模块只提取 typed facts
（value 类别 + float() 探针十进制串 / ISO 解析探针精确
epoch 微秒），原文不进 IPC。核心不可用 fail-closed：
过期面回 True、有限面回 None，绝不本地编造未过期。
此前 Python 判定已删。

生产调用方：审批/令牌/配对码/租约/缓存/JWT exp+nbf 等
35 处（grep common.expiry）。
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from typing import Any, Optional

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _probe_epoch(value: Any) -> tuple[str, Optional[str]]:
    """float() 探针：(state, epoch 十进制串)。

    bool/畸形/NaN/inf 为 invalid；OverflowError（天文整数）
    与旧口径一致照旧抛，不吞。
    """
    # exact type: evil int/float/str subclass float/eq hooks
    # never run; Decimal/Fraction keep legacy float() acceptance
    from decimal import Decimal
    from fractions import Fraction

    if type(value) not in (int, float, str, Decimal, Fraction):
        return "invalid", None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return "invalid", None
    if not math.isfinite(parsed):
        return "invalid", None
    return "finite", repr(parsed)


# Deterministic-verdict memo for time-free facts only
# (database-a05b79bc5eea): finite_epoch is a pure function of
# (state, epoch string), and epoch_expired/not_yet_valid/
# iso_expired with unset/invalid/naive state carry no now
# fact at all (e.g. a token with no nbf re-ran the unset
# judgement over IPC twice per request). Any facts carrying
# now/leeway/now_micros are never memoised. Same pattern as
# pagination: resolve the client first so core-unavailable
# still fails closed, never cache failures, hold the client
# ref, copy verdicts in/out, bounded clear-on-full.
_FINITE_CACHE: dict = {}
_FINITE_CACHE_MAX = 512


def _judge(method: str, facts: dict) -> dict:
    from src.dual_engine.expiry_judgement import (
        default_client, judge)

    cache_key = None
    client = None
    if not ({"now", "leeway", "now_micros"} & set(facts)):
        client = default_client()
        frozen = tuple(sorted(
            (key, item) for key, item in facts.items()
            if type(key) is str
            and (item is None or type(item) is str)))
        if len(frozen) == len(facts):
            cache_key = (id(client), method, frozen)
            entry = _FINITE_CACHE.get(cache_key)
            if entry is not None:
                return dict(entry[1])

    # 纯判定幂等：sidecar 瞬时不可用（冷启动/请求超时，CI 负载
    # 下实测把未过期单误判 expired、vault/回调误杀）退避重试；
    # 领域拒绝不重试，持续不可用照旧上抛，调用方 fail-closed 不变。
    verdict = None
    for delay in (0.2, 0.5, 1.0):
        try:
            verdict = judge(method, "global_legacy", facts)
            break
        except Exception as exc:
            if type(exc).__name__ != "SidecarUnavailableError":
                raise
            time.sleep(delay)
    if verdict is None:
        verdict = judge(method, "global_legacy", facts)
    if cache_key is not None and type(verdict) is dict and all(
            item is None or type(item) in (str, int, bool)
            for item in verdict.values()):
        if len(_FINITE_CACHE) >= _FINITE_CACHE_MAX:
            _FINITE_CACHE.clear()
        _FINITE_CACHE[cache_key] = (client, dict(verdict))
    return verdict


def finite_epoch(value: Any) -> Optional[float]:
    """有限 epoch 秒或 None（畸形/NaN/inf/bool 一律 None）。"""
    state, epoch = _probe_epoch(value)
    try:
        verdict = _judge("finite", {"state": state, "epoch": epoch})
        result = verdict.get("epoch")
        if isinstance(result, str):
            return float(result)
        if result is None:
            return None
    except Exception:
        pass
    # 核心不可用/判定畸形：None fail-closed。
    return None


def finite_ttl(value: Any) -> Optional[float]:
    """有限 TTL 秒或 None；调用方对 None 决定拒绝还是按过期。"""
    return finite_epoch(value)


def epoch_expired(value: Any, *, now: Optional[float] = None) -> bool:
    """epoch 秒过期判定；None 未设，畸形/NaN/inf 已过期。"""
    if value is None:
        state, epoch = "unset", None
    else:
        state, epoch = _probe_epoch(value)
    facts: dict[str, Any] = {"state": state, "epoch": epoch}
    if state == "finite":
        # now 探针只在有限值时触碰（旧口径短路一致）；垃圾 now
        # 先判定再 float()，已过期 fail-closed 不崩。
        if now is not None and _probe_epoch(now)[0] != "finite":
            return True
        facts["now"] = repr(float(time.time() if now is None else now))
    try:
        verdict = _judge("epoch_expired", facts)
        result = verdict.get("expired")
        if isinstance(result, bool):
            return result
    except Exception:
        pass
    # 核心不可用/判定畸形：已过期 fail-closed。
    return True


def epoch_not_yet_valid(value: Any, *, now: Optional[float] = None,
                        leeway: float = 0.0) -> bool:
    """nbf 形判定；None/0 未设，畸形/NaN/inf 按尚未生效拒绝。"""
    if value is None or value is False or (type(value) in (int, float) and value == 0):
        state, epoch = "unset", None
    else:
        state, epoch = _probe_epoch(value)
    facts: dict[str, Any] = {"state": state, "epoch": epoch}
    if state == "finite":
        if (now is not None and _probe_epoch(now)[0] != "finite") \
                or _probe_epoch(leeway)[0] != "finite":
            return True
        facts["now"] = repr(float(time.time() if now is None else now))
        facts["leeway"] = repr(float(leeway))
    try:
        verdict = _judge("not_yet_valid", facts)
        result = verdict.get("not_yet")
        if isinstance(result, bool):
            return result
    except Exception:
        pass
    # 核心不可用/判定畸形：尚未生效 fail-closed。
    return True


def _micros(moment: datetime) -> str:
    # Delegate the epoch_us sole authority: astimezone
    # overflowed on extreme aware stamps (9999-12-31-23:59)
    # and crashed iso_expired instead of reading expired
    # (ci-check-cluster-a26).
    from src.common.policy_value import epoch_us

    return str(epoch_us(moment))


def iso_expired(value: Any, *, now: Optional[datetime] = None) -> bool:
    """ISO8601 过期判定；None/空未设，畸形/naive 已过期。"""
    if value is None or (type(value) is str and not value.strip()):
        facts: dict[str, Any] = {"state": "unset"}
    elif type(value) is not str:
        facts = {"state": "invalid"}
    else:
        from src.common.iso_time import parse_iso_or_none

        parsed = parse_iso_or_none(value)
        if parsed is None:
            facts = {"state": "invalid"}
        elif parsed.tzinfo is None:
            facts = {"state": "naive"}
        else:
            current = now or datetime.now(timezone.utc)
            if current.tzinfo is None:
                current = current.replace(tzinfo=timezone.utc)
            facts = {
                "state": "aware",
                "epoch_micros": _micros(parsed),
                "now_micros": _micros(current),
            }
    try:
        verdict = _judge("iso_expired", facts)
        result = verdict.get("expired")
        if isinstance(result, bool):
            return result
    except Exception:
        pass
    # 核心不可用/判定畸形：已过期 fail-closed。
    return True
