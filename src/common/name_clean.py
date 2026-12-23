"""必填名称清理唯一权威（backend-five17 分片 B）。

此前 ai.budget / gateway.employees_ext / gateway.skill_bindings
各写一份 strip+非空+上限判定。异常类型/上限/控制字符口径由
调用方绑定；brand（空白折叠）与 org_templates（normalize+
reject_unsafe）语义不同，刻意分离。

Judgement sole authority (dual-engine 190A): the verdicts
(empty-after-strip, length limit, control-character gate,
error-text selection and precedence) live ONLY in the TS
core ``sidecar/src/name-clean-judgement.ts`` (IPC
``name.clean``, global_legacy envelope); the former Python
judgement in this module was deleted. This module is now a
thin adapter probing in the old order and extracting typed
facts (empty boolean, stripped length, limit numeric
encoding, minimum codepoint, probe error sources); name
text and label never cross IPC and the error text is
refilled locally. Core unavailable fails closed -- no name
verdict is fabricated locally.
"""
from __future__ import annotations

from typing import Any


def _judge(phase: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.name_clean_judgement import judge

    verdict = judge("name_clean_judgement", {"phase": phase, **params})
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"name clean probe {source} failed "
            "without a captured error")
    return verdict


def clean_required_name(value: Any, *, label: str, limit: int,
                        error: type[Exception],
                        reject_control: bool = False) -> str:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    text: Any = None
    try:
        text = str(value or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["text_probe"] = exc
        params["error_source"] = "text_probe"
    else:
        try:
            is_empty = not text
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["empty_probe"] = exc
            params["error_source"] = "empty_probe"
        else:
            params["is_empty"] = is_empty
            if not is_empty:
                try:
                    length = len(text)
                    if type(limit) is int or type(limit) is bool:
                        params["length"] = length
                        params["limit_kind"] = "int"
                        params["limit_value"] = str(int(limit))
                    elif type(limit) is float:
                        params["length"] = length
                        params["limit_kind"] = "float"
                        params["limit_value"] = (
                            "nan" if limit != limit
                            else "inf" if limit == float("inf")
                            else "-inf" if limit == float("-inf")
                            else repr(limit))
                    else:
                        # Only Python can evaluate a
                        # non-numeric limit comparison; the
                        # probed boolean crosses as a fact.
                        params["over_limit_fact"] = bool(
                            length > limit)
                except BaseException as exc:  # noqa: BLE001
                    errors["limit_probe"] = exc
                    params["error_source"] = "limit_probe"
    verdict = _judge("gate", params, errors)
    action = verdict.get("action")
    if action == "empty":
        raise error(f"{label}不能为空。")
    if action == "too_long":
        raise error(f"{label}最多 {limit} 个字符。")

    control: dict[str, Any] = {}
    try:
        reject = bool(reject_control)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["reject_probe"] = exc
        control["error_source"] = "reject_probe"
    else:
        control["reject_control"] = reject
        if reject:
            min_ord: int | None = None
            try:
                for ch in text:
                    code = ord(ch)
                    if min_ord is None or code < min_ord:
                        min_ord = code
            except BaseException as exc:  # noqa: BLE001
                errors["control_probe"] = exc
                control["error_source"] = "control_probe"
            control["min_ord"] = min_ord
    verdict = _judge("control", control, errors)
    if verdict.get("action") == "control":
        raise error(f"{label}不能包含控制字符。")
    return text


__all__ = ["clean_required_name"]
