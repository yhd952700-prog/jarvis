"""自动化动作审计：每条动作一条事件，只记哈希不记明文。

禁止写入明文输入、剪贴板、OCR 全文。审计写入失败即视为动作失败（fail-closed）：
本模块把底层异常包装成 :class:`AutomationAuditError` 向上抛出，调用方不得吞掉。
"""

from __future__ import annotations
from src.common.hash_chain import sha256_text as _sha256_text

from typing import Any, Dict, Mapping, Optional

from ..common.audit_value import flag_true, token_or_none
from ..common.redaction import _is_secret_key, contains_secret
from ..kernels.audit import AuditEventType, AuditScope
from .contracts import ElementInfo, Observation, WindowInfo

_STAGES = frozenset({
    "intent", "result", "rollback_intent", "rollback_result", "executed"})
_MAX_PARAM_DEPTH = 6
_MAX_PARAM_ITEMS = 256


class AutomationAuditError(Exception):
    """审计写失败。动作必须失败，不允许"继续执行但没留下证据"。"""


#: 单条观察审计里最多记录多少个窗口/元素明细；超出部分只保留总数，
#: 避免一次观察写出上千条哈希把审计库拖慢。
AUDIT_MAX_WINDOW_DETAILS = 20
AUDIT_MAX_ELEMENT_DETAILS = 50


def _text_digest(value: str) -> Dict[str, Any]:
    return {"len": len(value), "sha256": _sha256_text(value)}


def _strict_int(value: Any, *, optional: bool = False,
                minimum: Optional[int] = None) -> Optional[int]:
    if value is None and optional:
        return None
    if type(value) is not int:
        raise ValueError("garbage integer in automation audit")
    if abs(value) > 10 ** 18 or (minimum is not None and value < minimum):
        raise ValueError("garbage integer in automation audit")
    return value


def _opt_digest(value: Any) -> Optional[Dict[str, Any]]:
    if value is None or value == "":
        return None
    if type(value) is not str:
        raise ValueError("garbage text in automation audit")
    return _text_digest(value)


def _window_digest(window: WindowInfo) -> Dict[str, Any]:
    """窗口信息转审计摘要：文本只记长度与哈希，坐标只记是否存在。

    句柄与 PID 是进程内标识，不含用户内容；窗口标题、进程名、可执行路径、
    错误文本全部走 ``_text_digest``，审计库中不出现明文。
    """

    return {
        "handle": _strict_int(window.handle),
        "pid": _strict_int(window.pid, optional=True),
        "title": _opt_digest(window.title),
        "process_name": _opt_digest(window.process_name),
        "executable_path": _opt_digest(window.executable_path),
        "process_error": _opt_digest(window.process_error),
        "foreground": flag_true(window.foreground),
        "fullscreen": flag_true(window.fullscreen),
        "fullscreen_error": _opt_digest(window.fullscreen_error),
        "visible": flag_true(window.visible),
        "minimized": flag_true(window.minimized),
        "bounds_present": window.bounds is not None,
        "elements_supported": flag_true(window.elements_supported),
        "element_count": _strict_int(window.element_count, minimum=0),
    }


def _element_digest(element: ElementInfo) -> Dict[str, Any]:
    return {
        "handle": _strict_int(element.handle),
        "class_name": _opt_digest(element.class_name),
        "control_id": _strict_int(element.control_id, optional=True),
        "enabled": flag_true(element.enabled),
        "visible": flag_true(element.visible),
        "bounds_present": element.bounds is not None,
    }


def _sanitize_param(key: str, value: Any, _depth: int = 0,
                    _seen: Optional[set] = None) -> Any:
    """把参数转成可审计的摘要形式。

    Trail-check: cycles/deep nesting refuse instead of recursing
    forever; credential-named values mask whole (a numeric otp is
    still a credential); non-finite/huge numbers and non-string
    mapping keys never ride or repr into the chain.
    """
    if _depth > _MAX_PARAM_DEPTH:
        raise ValueError("automation params nested too deep")
    if type(key) is str and _is_secret_key(key):
        return "[redacted]"
    if type(value) is str:
        return _text_digest(value)
    if type(value) is bool or value is None:
        return value
    if type(value) in (int, float):
        if isinstance(value, int) and abs(value) > 10 ** 18:
            return "[truncated]"
        if isinstance(value, float) and (
                value != value or abs(value) == float("inf")):
            return "[truncated]"
        if key in ("x", "y", "x_norm", "y_norm"):
            number = float(value)
            if 0.0 <= number <= 1.0:
                # 坐标一律记录归一化值，不记录像素绝对值。
                return {"normalized": round(number, 4)}
            return {"invalid_coordinate": True}
        return value
    if type(value) is dict:
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            raise ValueError("automation params contain a cycle")
        if len(value) > _MAX_PARAM_ITEMS:
            raise ValueError("automation params too large")
        seen.add(id(value))
        try:
            out: Dict[str, Any] = {}
            for item_key, item_value in value.items():
                if type(item_key) is not str or len(item_key) > 256:
                    raise ValueError("garbage automation param key")
                # A secret used as a param *name* must not ride
                # plaintext either; hash-shaped keys keep only a
                # correlation digest.
                safe_key = item_key
                if contains_secret(item_key) or any(
                        char.isspace() or ord(char) < 32
                        for char in item_key):
                    safe_key = "sha256:" + _sha256_text(item_key)[:16]
                out[safe_key] = _sanitize_param(
                    item_key, item_value, _depth + 1, seen)
            return {name: out[name] for name in sorted(out)}
        finally:
            seen.discard(id(value))
    if type(value) in (list, tuple, set, frozenset):
        if len(value) > 10000:
            raise ValueError("automation params too large")
        parts = []
        for item in list(value)[:1000]:
            cleaned = _sanitize_param(key, item, _depth + 1, _seen)
            parts.append(repr(cleaned)[:512])
        if type(value) in (set, frozenset):
            parts.sort()
        return {"items": len(value),
                "sha256": _sha256_text("\n".join(parts))}
    raise ValueError("unsupported automation param shape")


class AutomationAudit:
    """把自动化动作写进审计链。

    ``store`` 可注入（测试用独立 SQLite）；None 时使用全局审计单例。
    """

    def __init__(self, store: Optional[Any] = None) -> None:
        self._store = store

    def _target(self) -> Any:
        if self._store is not None:
            return self._store
        from ..kernels.audit import get_audit_store

        return get_audit_store()

    def record_action(
        self,
        *,
        principal: str,
        session_id: str,
        step_no: int,
        action: str,
        outcome: str,
        target: str = "",
        target_ref: str = "",
        expected_focus: Optional[str] = None,
        params: Optional[Mapping[str, Any]] = None,
        fingerprint: str = "",
        stage: str = "intent",
        error: Optional[str] = None,
        reversibility: Optional[str] = None,
    ) -> str:
        """写入一条 AUTOMATION_ACTION 事件，返回 event_id。失败即抛异常。"""
        try:
            clean_principal = token_or_none(principal) \
                if type(principal) is str else None
            clean_action = token_or_none(action) \
                if type(action) is str else None
            clean_outcome = token_or_none(outcome) \
                if type(outcome) is str else None
            clean_target = token_or_none(target) \
                if type(target) is str and target else \
                ("" if target == "" else None)
            clean_stage = stage if type(stage) is str \
                and stage in _STAGES else None
            clean_step = _strict_int(step_no, minimum=0)
            if (clean_principal is None or clean_action is None
                    or clean_outcome is None or clean_target is None
                    or clean_stage is None
                    or type(session_id) is not str
                    or type(target_ref) is not str
                    or type(fingerprint) is not str
                    or len(fingerprint) > 256
                    or (expected_focus is not None
                        and type(expected_focus) is not str)
                    or (error is not None and type(error) is not str)
                    or (reversibility is not None
                        and (type(reversibility) is not str
                             or token_or_none(reversibility) is None))
                    or (params is not None
                        and type(params) is not dict)):
                raise ValueError("garbage automation audit shape")
            # Only a real sha256 fingerprint rides plaintext; any
            # other caller string is digested, never stored raw.
            clean_fingerprint = fingerprint if (
                len(fingerprint) == 64 and all(
                    char in "0123456789abcdef"
                    for char in fingerprint)) else (
                _sha256_text(fingerprint) if fingerprint else "")
            details: Dict[str, Any] = {
                "stage": clean_stage,
                "session": _text_digest(session_id),
                "step_no": clean_step,
                "action": clean_action,
                "target": clean_target,
                "target_ref": _text_digest(target_ref) if target_ref else None,
                "expected_focus": (
                    _text_digest(expected_focus)
                    if expected_focus is not None else None
                ),
                "action_fingerprint": clean_fingerprint,
                "params": _sanitize_param("params", params or {}),
            }
            if reversibility is not None:
                details["reversibility"] = token_or_none(reversibility)
            if error is not None:
                details["error"] = _text_digest(error)
            event = self._target().log_event(
                event_type=AuditEventType.AUTOMATION_ACTION,
                principal_id=clean_principal,
                scope=AuditScope.L2,
                outcome=clean_outcome,
                details=details,
            )
        except AutomationAuditError:
            raise
        except Exception as exc:  # noqa: BLE001 - fail-closed，必须向上抛
            raise AutomationAuditError(
                f"审计写入失败: {type(exc).__name__}") from None

        event_id = getattr(event, "event_id", "")
        return event_id if type(event_id) is str else ""

    def record_observation(
        self,
        *,
        principal: str,
        observation: Observation,
        outcome: str = "observed",
    ) -> str:
        """写入一条 AUTOMATION_OBSERVATION 事件，返回 event_id。

        隐私规则与动作审计一致：窗口标题、进程名、可执行路径只记
        ``{"len", "sha256"}``，不落明文；坐标只记 ``bounds_present``。
        明细条数有上限，超出只保留计数，避免观察高频时把审计库写爆。
        写入失败即抛 :class:`AutomationAuditError`，调用方不得把没有证据的
        观察结果交给用户。
        """

        try:
            clean_principal = token_or_none(principal) \
                if type(principal) is str else None
            clean_outcome = token_or_none(outcome) \
                if type(outcome) is str else None
            if clean_principal is None or clean_outcome is None:
                raise ValueError("garbage automation audit shape")
            if type(observation.windows) not in (tuple, list) \
                    or type(observation.elements) not in (tuple, list) \
                    or not all(isinstance(item, WindowInfo)
                               for item in observation.windows) \
                    or not all(isinstance(item, ElementInfo)
                               for item in observation.elements) \
                    or (observation.foreground is not None
                        and not isinstance(
                            observation.foreground, WindowInfo)):
                raise ValueError("garbage observation shape")
            windows = tuple(observation.windows)
            elements = tuple(observation.elements)
            if len(windows) > 10000 or len(elements) > 100000:
                raise ValueError("observation too large")
            captured = observation.captured_at
            if type(captured) not in (int, float) \
                    or captured != captured \
                    or abs(float(captured)) == float("inf") \
                    or not 0 <= float(captured) <= 4102444800:
                raise ValueError("garbage captured_at")
            backend = token_or_none(observation.backend) \
                if type(observation.backend) is str \
                and observation.backend else \
                ("" if observation.backend == "" else None)
            scope_value = getattr(observation.scope, "value", None)
            digest = observation.digest()
            if backend is None or type(scope_value) is not str \
                    or token_or_none(scope_value) is None \
                    or type(digest) is not str or len(digest) > 256:
                raise ValueError("garbage observation shape")
            if not (len(digest) == 64 and all(
                    char in "0123456789abcdef" for char in digest)):
                digest = _sha256_text(digest)
            details: Dict[str, Any] = {
                "stage": "observation",
                "backend": backend,
                "scope": scope_value,
                "observation_digest": digest,
                "captured_at": float(captured),
                "focus": _opt_digest(observation.focus),
                "foreground": (
                    _window_digest(observation.foreground)
                    if observation.foreground is not None
                    else None
                ),
                "window_count": len(windows),
                "windows": [
                    _window_digest(item)
                    for item in windows[:AUDIT_MAX_WINDOW_DETAILS]
                ],
                "windows_truncated_for_audit": max(
                    0, len(windows) - AUDIT_MAX_WINDOW_DETAILS
                ),
                "element_count": len(elements),
                "elements": [
                    _element_digest(item)
                    for item in elements[:AUDIT_MAX_ELEMENT_DETAILS]
                ],
                "elements_truncated_for_audit": max(
                    0, len(elements) - AUDIT_MAX_ELEMENT_DETAILS
                ),
                "elements_supported": flag_true(
                    observation.elements_supported),
                "elements_reason": _opt_digest(observation.elements_reason),
                "truncated": flag_true(observation.truncated),
            }
            event = self._target().log_event(
                event_type=AuditEventType.AUTOMATION_OBSERVATION,
                principal_id=clean_principal,
                scope=AuditScope.L2,
                outcome=clean_outcome,
                details=details,
            )
        except AutomationAuditError:
            raise
        except Exception as exc:  # noqa: BLE001 - fail-closed，必须向上抛
            raise AutomationAuditError(
                f"审计写入失败: {type(exc).__name__}") from None

        event_id = getattr(event, "event_id", "")
        return event_id if type(event_id) is str else ""
