"""门禁形状判定唯一权威（gate-check 20261226，续批 b 20261227）。

残留面：takeover 派工闸（容器身份 str() repr 进日志/查询、
paused="false" 真值误阻断、DispatchBlockedError 垃圾崩/回吐）
与 selfupgrade 门禁编排（include_frontend="false" 照跑前端门、
only 裸串子串匹配返回空表冒充无门、GateSpec 直构垃圾、
golden decision allowed="false" 假 pass、判定异常崩）。
续批 b：双引擎 sidecar 安全门（垃圾 enforce_space 关掉 Space 层、
容器身份/操作 str() 读成合法、垃圾登记表崩、密钥扫描循环/深嵌
崩且容器键 repr 骑行、审计事件原样带容器、源码扫描垃圾崩）。
通用判定委托 automation_value / dispatch_value，不另立副本。
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, Optional, Set, Tuple

from src.common.automation_value import identity_or_none, verdict_flag
from src.common.dispatch_value import judged_dispatch_text
from src.common.timeout_value import timeout_seconds_or_none

__all__ = [
    "automation_verdict_or_none", "canary_verdict_or_none",
    "clean_block", "clean_only", "clean_tail", "gate_enforce",
    "gate_error_parts", "gate_flag", "gate_identity_or_none",
    "gate_path", "gate_path_segment", "gate_registry_owner",
    "gate_text", "gate_timeout", "judged_gate_method",
    "judged_gate_params", "judged_gate_space",
    "observation_verdict_or_none", "ops_verdict_or_none",
]


def gate_identity_or_none(value: Any) -> Optional[str]:
    return identity_or_none(value)


def gate_flag(value: Any) -> bool:
    """门禁开关/判决：只有真 True 打开/阻断。"""
    return verdict_flag(value)


def gate_enforce(value: Any) -> bool:
    """强制层开关：只有显式真 False 才降级，垃圾一律保持强制。

    与 gate_flag 相反的安全方向：enforce_space=0/""/None/[] 曾被
    真值读成关闭 Space 层（fail-open）；降级必须是调用方明写的
    False，任何垃圾形状都按最终形态强制。
    """
    return value is not False


def gate_registry_owner(
        registry: Any, key: Any) -> Tuple[bool, Optional[str]]:
    """登记表查询判定：(登记表可用, 判定后的归属身份或 None)。

    非 Mapping 登记表读不可用（调用方拒绝，不崩）；归属值只认
    有界单行身份，容器/数字/空读 None（未知），绝不 repr 回吐。
    """
    if not isinstance(registry, Mapping):
        return False, None
    judged_key = gate_identity_or_none(key)
    if judged_key is None:
        return True, None
    try:
        owner = registry.get(judged_key)
    except Exception:
        return False, None
    return True, gate_identity_or_none(owner)


def gate_path_segment(key: Any) -> str:
    """载荷路径段：只认有界单行文本键，垃圾键读占位不 repr。"""
    return gate_identity_or_none(key) or "<invalid-key>"


def gate_text(value: Any, cap: int = 500) -> str:
    return judged_dispatch_text(value, cap)


def clean_block(block: Any) -> Dict[str, Any]:
    """派工阻断载荷清洗：垃圾读默认阻断，绝不回吐容器。"""
    data = block if isinstance(block, dict) else {}
    message = gate_text(data.get("message")) or "派工已阻断"
    return {
        "bot_id": gate_identity_or_none(data.get("bot_id")) or "",
        "taken_over": gate_flag(data.get("taken_over")),
        "paused": gate_flag(data.get("paused")),
        "code": gate_identity_or_none(data.get("code"))
        or "bot_dispatch_blocked",
        "dispatch_blocked": True,
        "message": message,
    }


def clean_only(value: Any) -> Optional[Set[str]]:
    """only 门名集合：None=全跑；裸串=一个门名；垃圾显性拒绝。"""
    if value is None:
        return None
    if isinstance(value, str):
        name = gate_text(value, 200)
        return {name} if name else set()
    if isinstance(value, (list, tuple, set, frozenset)):
        return {name for item in value
                if (name := gate_text(item, 200))}
    raise ValueError("only must be a gate name or a list of gate names")


def clean_tail(text: Any, lines: Any = 12) -> str:
    if not isinstance(text, str):
        return ""
    count = lines if type(lines) is int else 12
    count = min(200, max(1, count))
    parts = [line for line in text.strip().splitlines() if line.strip()]
    return "\n".join(parts[-count:])


def gate_path(value: Any) -> Path:
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and value.strip() and "\x00" not in value:
        return Path(value)
    raise ValueError("repo path must be text or Path")


def gate_timeout(value: Any) -> float:
    # timeout-check-c: exact numeric only, day ceiling; evil
    # subclass hooks forged and huge ints crashed float().
    if type(value) not in (int, float):
        raise ValueError("gate timeout must be a finite positive number")
    timeout = timeout_seconds_or_none(value)
    if timeout is None:
        raise ValueError("gate timeout must be a finite positive number")
    return timeout


# ---------------------------------------------------------------------------
# 续批 c 20261227: ops/automation/canary 三双引擎门禁适配残留面。
# 信封容器 space repr 进 IPC、十万字 space 照收、unhashable method
# 崩、裸串 params 崩、secret params 骑行、非映射 response/error
# 崩且容器 error repr 回吐、transport/sidecar 异常原文回吐、垃圾
# 信封触达 sidecar。调用方 verdict 回填未判定: forbidden_entry=-1
# 回绕无辜键、flush/empty/ok="false" 真值、篡改 automation
# allowed=True 四闸全关照开、observe bool("false") 放行、canary
# bypasses_release_gate=True/容器 decision 骑行。信封判定委托
# failure_value 不另立副本; verdict 只认 TS 核真发精确形状且与
# staged facts 一致, 垃圾读 None 调用方 fail-closed, 绝不成为
# 第二判定路径。TS 核不动。
# ---------------------------------------------------------------------------

def judged_gate_space(value: Any) -> Optional[str]:
    """有界单 token 信封 Space; 垃圾读 None。"""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_gate_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_gate_params(value: Any) -> Optional[Dict[str, Any]]:
    """真映射 params, secret 键丢弃; 否则 None。

    owner-clean 事实树随 payload 嵌套加深, 界比日志默认宽;
    清洗会截断/成环/过深时 fail-closed, 绝不判半份事实
    (深层 forbidden 键漏检即 fail-open)。
    """
    from src.common.failure_value import failure_params_or_none
    if value is None:
        return {}
    if type(value) is not dict:
        return failure_params_or_none(
            value, max_depth=128, max_items=100000)
    stack = [(value, 0)]
    seen = set()
    nodes = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > 2000000 or depth > 128:
            return None
        if type(item) is dict:
            if id(item) in seen or len(item) > 100000:
                return None
            seen.add(id(item))
            stack.extend((v, depth + 1) for v in dict.values(item))
        elif type(item) in (list, tuple):
            if id(item) in seen or len(item) > 100000:
                return None
            seen.add(id(item))
            stack.extend((v, depth + 1) for v in item)
        elif type(item) is str and len(item) > 20000:
            return None
    return failure_params_or_none(
        value, max_depth=128, max_items=100000)


def gate_error_parts(error: Any, label: str) -> Dict[str, Any]:
    """判定后的 error 信封部件; 中性文案带 label。"""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def _exact_shape(value: Any, expected: Any) -> bool:
    """精确类型+值匹配 (True 永不等于 1)。"""
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return set(value) == set(expected) and all(
            _exact_shape(value[key], expected[key])
            for key in expected)
    if type(expected) is list:
        return len(value) == len(expected) and all(
            _exact_shape(item, want)
            for item, want in zip(value, expected))
    return value == expected


def _verdict_or_none(verdict: Any,
                     expected: Optional[Dict[str, Any]]
                     ) -> Optional[Dict[str, Any]]:
    if expected is None or type(verdict) is not dict:
        return None
    return verdict if _exact_shape(verdict, expected) else None


_OPS_ERRORS = frozenset(
    {"ValueError", "TypeError", "OverflowError", "AttributeError"})


def ops_verdict_or_none(method: Any, verdict: Any,
                        facts: Any) -> Optional[Dict[str, Any]]:
    """ops guard verdict: 只认 TS 真形状且与 staged facts 一致。"""
    if type(facts) is not dict:
        return None
    expected: Optional[Dict[str, Any]] = None
    if method == "owner_clean":
        first = facts.get("forbidden_first")
        if first is not None and type(first) is not int:
            return None
        expected = {"forbidden_entry": first, "error": None}
    elif method == "export_format":
        fmt = facts.get("fmt_text")
        if type(fmt) is not str:
            return None
        if fmt.lower() == "csv":
            expected = {"format": "csv",
                        "content_type": "text/csv", "error": None}
        else:
            expected = {"format": "json",
                        "content_type": "application/json",
                        "error": None}
    elif method == "batch_init":
        error = facts.get("error")
        if error is not None:
            if error not in _OPS_ERRORS:
                return None
            expected = {"max_batch": None, "error": error}
        else:
            value = facts.get("value")
            if type(value) is not str:
                return None
            try:
                number = int(value)
            except ValueError:
                expected = {"max_batch": None,
                            "error": "ValueError"}
            else:
                expected = {"max_batch": str(max(1, number)),
                            "error": None}
    elif method == "batch_add":
        queue_len, max_batch = (facts.get("queue_len"),
                                facts.get("max_batch"))
        if type(queue_len) is not int or type(max_batch) is not int:
            return None
        expected = {"flush": queue_len >= max_batch, "error": None}
    elif method == "batch_flush":
        queue_len = facts.get("queue_len")
        if type(queue_len) is not int:
            return None
        expected = {"empty": queue_len == 0,
                    "batch_size": queue_len, "error": None}
    elif method == "batch_validate":
        batch_size, result_count = (facts.get("batch_size"),
                                    facts.get("result_count"))
        if type(batch_size) is not int \
                or type(result_count) is not int:
            return None
        expected = {"ok": batch_size == result_count,
                    "error": None}
    return _verdict_or_none(verdict, expected)


_TRUTHY = frozenset({"1", "true", "yes", "on"})
_BACKEND_KINDS = frozenset({"fake", "native", "browser", "android"})


def _fact_text(facts: Dict[str, Any], key: str) -> Optional[str]:
    value = facts.get(key)
    if value is None:
        return ""
    return value if type(value) is str else None


def _fact_bool(facts: Dict[str, Any], key: str) -> Optional[bool]:
    value = facts.get(key)
    return value if type(value) is bool else None


def _fact_opt_bool(facts: Dict[str, Any], key: str) -> Any:
    value = facts.get(key)
    if value is None or type(value) is bool:
        return value
    return "bad"


def automation_verdict_or_none(
        verdict: Any, facts: Any) -> Optional[Dict[str, Any]]:
    """automation 四闸 verdict 与 staged facts 精确对账。"""
    if type(facts) is not dict:
        return None
    assembly = _fact_text(facts, "assembly_value")
    backend = _fact_text(facts, "backend_value")
    kind_raw = _fact_text(facts, "principal_kind")
    kinds = facts.get("backend_kinds")
    present = _fact_bool(facts, "principal_present")
    space_present = _fact_bool(facts, "space_present")
    member_ok = _fact_opt_bool(facts, "member_ok")
    desktop_open = _fact_opt_bool(facts, "desktop_open")
    if assembly is None or backend is None or kind_raw is None \
            or type(kinds) is not list \
            or any(type(k) is not str for k in kinds) \
            or present is None or space_present is None \
            or member_ok == "bad" or desktop_open == "bad":
        return None
    if space_present != (member_ok is not None) \
            or (member_ok is True) != (desktop_open is not None):
        return None
    assembly_open = assembly.strip().lower() in _TRUTHY
    raw_backend = backend.strip().lower()
    backend_open = raw_backend in {
        k.strip().lower() for k in kinds} \
        and raw_backend in _BACKEND_KINDS
    kind = kind_raw.strip().lower() or "unknown"
    principal_open = present and kind == "human"
    space_open = space_present and member_ok is True \
        and desktop_open is True
    reasons = []
    if not assembly_open:
        reasons.append("assembly_closed")
    if not backend_open:
        reasons.append("backend_closed")
    if not principal_open:
        reasons.append("principal_closed")
    if not space_open:
        reasons.append(
            "space_closed" if space_present else "space_missing")
    expected = {
        "allowed": assembly_open and backend_open
        and principal_open and space_open,
        "reason": ";".join(reasons) or "open",
        "assembly_open": assembly_open,
        "backend_open": backend_open,
        "principal_open": principal_open,
        "space_open": space_open,
        "backend_kind": raw_backend if backend_open else None,
        "principal_kind": kind,
    }
    return _verdict_or_none(verdict, expected)


def observation_verdict_or_none(
        verdict: Any, facts: Any) -> Optional[Dict[str, Any]]:
    """observation verdict 与 staged facts 精确对账。"""
    if type(facts) is not dict:
        return None
    enabled = _fact_bool(facts, "enabled")
    present = _fact_bool(facts, "principal_present")
    kind_raw = _fact_text(facts, "principal_kind")
    if enabled is None or present is None or kind_raw is None:
        return None
    kind = kind_raw.strip().lower() or "unknown"
    principal_open = present and kind == "human"
    reasons = []
    if not enabled:
        reasons.append("observation_disabled_by_config")
    if not principal_open:
        reasons.append("principal_closed")
    expected = {
        "allowed": enabled and principal_open,
        "reason": ";".join(reasons) or "open",
        "enabled": enabled,
        "principal_open": principal_open,
        "principal_kind": kind,
    }
    return _verdict_or_none(verdict, expected)


_CANARY_FIELDS = ("error_rate", "max_error_rate",
                  "samples", "min_samples")


def _canary_fact(params: Dict[str, Any], key: str) -> Any:
    """staged 数值事实 -> (kind, Fraction|inf标记|None); 垃圾 'bad'。"""
    from fractions import Fraction
    fact = params.get(key)
    if fact is None:
        return None
    if type(fact) is not dict:
        return "bad"
    kind = fact.get("kind")
    if kind in ("bool", "other"):
        return (kind, None)
    if kind not in ("int", "float"):
        return "bad"
    cls = fact.get("cls")
    if cls in ("nan", "inf", "-inf"):
        return (kind, cls)
    if cls != "finite":
        return "bad"
    num, den = fact.get("num"), fact.get("den")
    if type(num) is not str or type(den) is not str:
        return "bad"
    try:
        return (kind, Fraction(int(num), int(den)))
    except (ValueError, ZeroDivisionError):
        return "bad"


def _canary_cmp(left: Any, right: Any) -> Optional[int]:
    """精确比较; 任一 NaN 读 None (Python 比较恒假)。"""
    from fractions import Fraction

    def rank(value: Any) -> Any:
        if value == "inf":
            return (2, Fraction(0))
        if value == "-inf":
            return (0, Fraction(0))
        return (1, value)
    if left[1] == "nan" or right[1] == "nan":
        return None
    a, b = rank(left[1]), rank(right[1])
    return (a > b) - (a < b)


def _canary_expected(params: Dict[str, Any]
                     ) -> Optional[Dict[str, Any]]:
    from fractions import Fraction
    phase = params.get("phase")
    zero = ("int", Fraction(0))
    if phase == "rollout_gate":
        source = params.get("error_source")
        if source is not None:
            if source not in ("rollout_get", "rollout_probe"):
                return None
            return {"action": "raise", "source": source}
        rollout = _canary_fact(params, "rollout")
        if rollout is None or rollout == "bad":
            return None
        if rollout[0] not in ("int", "float"):
            return {"action": "refuse", "check": "rollout_pct"}
        lo = _canary_cmp(rollout, zero)
        hi = _canary_cmp(rollout, ("int", Fraction(100)))
        if not (lo is not None and lo >= 0
                and hi is not None and hi <= 0):
            return {"action": "refuse", "check": "rollout_pct"}
        return {"action": "ok"}
    if phase != "decide":
        return None
    get_source = params.get("get_error_source")
    if get_source is not None:
        if get_source not in tuple(
                f"{f}_get" for f in _CANARY_FIELDS):
            return None
        return {"action": "raise", "source": get_source}
    probe_field = params.get("probe_error_field")
    if probe_field is not None and probe_field not in _CANARY_FIELDS:
        return None
    facts = {}
    for field in _CANARY_FIELDS:
        fact = _canary_fact(params, field)
        if fact is None:
            if probe_field == field:
                return {"action": "raise",
                        "source": f"{field}_probe"}
            return None
        if fact == "bad":
            return None
        if fact[0] not in ("int", "float"):
            return {"action": "refuse", "check": field}
        cmp_zero = _canary_cmp(fact, zero)
        if cmp_zero is not None and cmp_zero < 0:
            return {"action": "refuse", "check": field}
        facts[field] = fact
    if probe_field is not None:
        return None
    samples = _canary_cmp(facts["samples"], facts["min_samples"])
    if samples is not None and samples < 0:
        return {"action": "decision", "decision": "hold",
                "reason": "insufficient samples",
                "bypasses_release_gate": False}
    error = _canary_cmp(facts["error_rate"],
                        facts["max_error_rate"])
    if error is not None and error > 0:
        return {"action": "decision", "decision": "rollback",
                "reason": "error rate above gate",
                "bypasses_release_gate": False}
    return {"action": "decision", "decision": "promote",
            "reason": "gates passed",
            "bypasses_release_gate": False}


def canary_verdict_or_none(
        verdict: Any, params: Any) -> Optional[Dict[str, Any]]:
    """canary verdict 与 staged facts 精确对账。

    bypasses_release_gate 恒 False; 篡改 promote/hold、
    容器 decision/reason、垃圾 action 一律读 None。
    """
    if type(params) is not dict:
        return None
    return _verdict_or_none(verdict, _canary_expected(params))
