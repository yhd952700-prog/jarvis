"""自动纠错闸 / 反思复盘校验 / 经验候选台账（智能20 之 2/7/8）。

存量权威保留：机主纠正规矩库 src.ai.correction_rules、反思循环
src.ai.reasoning.reflection、技能提取管线。无成熟开源纠错/复盘整包
（整包 Runtime 即第二系统，G）；本模块只补确定性闸门与结构校验：
同类失败两次换路线、敏感动作永不自动重试、经验只进候选不自动生效。

判定唯一权威是 TS 核心
``sidecar/src/correction-judgement.ts``（双引擎 248A
真移植，判定形态 Paperclip MIT validators，IPC
``intel.correction``）：retry_gate 敏感动作/尝试上限/
同类失败两次旧序裁决、postmortem_check 完整性与
单变量门、ExperienceLedger 冲突候选与 Space 过滤。
此前 Python 判定已删，本模块只做分阶段探针适配保
旧序短路：space 门、cap/action 门、attempt 条目
Space 过滤后 failure_class 门、敏感等值探针；
record/字段/changed_variable 探针；台账字段门与
逐行等值探针。typed facts 进 IPC（真值/等值布尔、
计数/失败类索引、探针错误源），Space/动作/失败类/
经验文本/异常原文不进 IPC，错误文案本地回填，
台账存储与 id 计数器留 Python。信封为调用方真
Space；无效 Space 主张走 global_legacy 信封由 TS
核心裁定旧错误。核心不可用上抛 fail-closed，绝不
本地编造判定。冷路径（gateway/intelligence_api
纠错端点）。

怪癖保：敏感裁决压过上限与重复、上限 len>=cap
即止、changed_variable 列表长 >1 即不完整、
冲突经验并列保留不覆盖。收窄登记：失败类身份与
敏感动作集合成员为适配器精确存储字符串等值探针
索引，str 子类重写的 hash/eq 不复现；重复失败类
的字典序由本地按 TS 裁定的重复集回填。
"""
from __future__ import annotations

import itertools
from typing import Any

from ._common import IntelError

SENSITIVE_ACTIONS = {"send", "payment", "delete", "contract", "publish"}
_SENSITIVE_ORDER = ("send", "payment", "delete", "contract", "publish")
_POSTMORTEM_FIELDS = ("root_cause", "evidence_ref", "preventive_action")


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.correction_judgement import judge

    verdict = judge(method, envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"correction probe {source} failed "
            "without a captured error")
    return verdict


def _unexpected(phase: str, verdict: dict[str, Any]) -> TypeError:
    return TypeError(
        f"correction {phase} verdict unexpected: "
        f"{verdict.get('action')!r}")


def _space_probe(
        space_id: Any) -> tuple[str, str, dict[str, BaseException]]:
    """Probe require_space in legacy order; return
    (envelope, space_kind, captured errors). The TS
    core decides the refusal; an invalid claim
    travels under global_legacy."""
    from src.dual_engine.correction_judgement import GLOBAL_SPACE

    if not isinstance(space_id, str):
        return GLOBAL_SPACE, "not_str", {}
    try:
        truthy = bool(space_id.strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        return GLOBAL_SPACE, "ok", {"space_probe": exc}
    if not truthy:
        return GLOBAL_SPACE, "blank", {}
    return str.__str__(space_id), "ok", {}


def _space_gate(method: str, space_id: Any) -> str:
    envelope, kind, errors = _space_probe(space_id)
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise IntelError("space_id required")
    if verdict.get("action") != "continue":
        raise _unexpected("space", verdict)
    return envelope


def _text_probe(
        value: Any) -> tuple[bool, bool, dict[str, BaseException]]:
    """Probe ``isinstance(value, str) and value.strip()``
    in legacy short-circuit order."""
    if not isinstance(value, str):
        return False, False, {}
    try:
        return True, bool(value.strip()), {}
    except BaseException as exc:  # noqa: BLE001 - TS selects
        return True, False, {"text_probe": exc}


def retry_gate(space_id: str, *, attempts: Any, action_kind: str,
               max_attempts: Any = 3) -> dict:
    envelope = _space_gate("retry_gate", space_id)
    space = space_id

    # Legacy nonneg_int(max_attempts) then cap == 0.
    errors: dict[str, BaseException] = {}
    if isinstance(max_attempts, bool):
        cap_kind, cap_negative = "bool", False
    elif isinstance(max_attempts, int):
        cap_kind = "int"
        try:
            cap_negative = bool(max_attempts < 0)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            cap_negative = False
            errors["cap_probe"] = exc
    else:
        cap_kind, cap_negative = "other", False
    verdict = _judge(
        "retry_gate", envelope,
        {"phase": "cap", "cap_kind": cap_kind,
         "cap_negative": cap_negative,
         "error_source": "cap_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_cap_kind":
        raise IntelError("max_attempts must be a non-negative integer")
    if verdict.get("action") != "continue":
        raise _unexpected("cap", verdict)
    errors = {}
    try:
        cap_zero = bool(max_attempts == 0)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        cap_zero = False
        errors["cap_probe"] = exc
    verdict = _judge(
        "retry_gate", envelope,
        {"phase": "cap_zero", "cap_zero": cap_zero,
         "error_source": "cap_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_cap_positive":
        raise IntelError("max_attempts must be positive")
    if verdict.get("action") != "continue":
        raise _unexpected("cap_zero", verdict)

    is_str, strip_truthy, errors = _text_probe(action_kind)
    verdict = _judge(
        "retry_gate", envelope,
        {"phase": "action", "is_str": is_str,
         "strip_truthy": strip_truthy,
         "error_source": "text_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_action":
        raise IntelError("action_kind required")
    if verdict.get("action") != "continue":
        raise _unexpected("action", verdict)

    verdict = _judge(
        "retry_gate", envelope,
        {"phase": "attempts_gate",
         "is_list": isinstance(attempts, list),
         "error_source": None},
        {})
    if verdict.get("action") == "refuse_attempts_list":
        raise IntelError("attempts must be a list")
    if verdict.get("action") != "continue":
        raise _unexpected("attempts_gate", verdict)

    # Legacy same_space_items pass over every item
    # before any failure_class is touched.
    kept: list[Any] = []
    dropped = 0
    iterator_errors: dict[str, BaseException] = {}
    try:
        iterator = iter(attempts)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        iterator = iter(())
        iterator_errors["item_probe"] = exc
    while True:
        errors = dict(iterator_errors)
        iterator_errors = {}
        item: Any = None
        if not errors:
            try:
                item = next(iterator)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["item_probe"] = exc
        is_dict = isinstance(item, dict) if not errors else True
        tag_is_none, tag_neq = True, False
        if not errors and is_dict:
            try:
                tag = item.get("space_id")
                tag_is_none = tag is None
                if not tag_is_none:
                    tag_neq = bool(tag != space)
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["item_probe"] = exc
        verdict = _judge(
            "retry_gate", envelope,
            {"phase": "attempt_item", "is_dict": is_dict,
             "tag_is_none": tag_is_none,
             "tag_neq_truthy": tag_neq,
             "error_source": "item_probe" if errors else None},
            errors)
        action = verdict.get("action")
        if action == "refuse_attempt_entry":
            raise IntelError("attempts entries must be objects")
        if action == "keep":
            kept.append(item)
        elif action == "drop":
            dropped += 1
        else:
            raise _unexpected("attempt_item", verdict)

    classes: list[Any] = []
    class_indices: list[int] = []
    index_by_value: dict[str, int] = {}
    value_by_index: list[Any] = []
    for att in kept:
        errors = {}
        cls: Any = None
        is_str, strip_truthy = False, False
        try:
            cls = att.get("failure_class")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["text_probe"] = exc
        if not errors:
            is_str, strip_truthy, errors = _text_probe(cls)
        verdict = _judge(
            "retry_gate", envelope,
            {"phase": "class_item", "is_str": is_str,
             "strip_truthy": strip_truthy,
             "error_source": "text_probe" if errors else None},
            errors)
        if verdict.get("action") == "refuse_class":
            raise IntelError("failure_class required per attempt")
        if verdict.get("action") != "continue":
            raise _unexpected("class_item", verdict)
        classes.append(cls)
        exact = str.__str__(cls)
        if exact not in index_by_value:
            index_by_value[exact] = len(value_by_index)
            value_by_index.append(cls)
        class_indices.append(index_by_value[exact])

    errors = {}
    sensitive_eq: list[bool] = []
    for name in _SENSITIVE_ORDER:
        if errors:
            sensitive_eq.append(False)
            continue
        try:
            sensitive_eq.append(bool(action_kind == name))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            sensitive_eq.append(False)
            errors["sensitive_probe"] = exc
    verdict = _judge(
        "retry_gate", envelope,
        {"phase": "verdict", "sensitive_eq": sensitive_eq,
         "cap": str(int(max_attempts)),
         "class_indices": class_indices,
         "dropped": dropped,
         "error_source": "sensitive_probe" if errors else None},
        errors)
    if verdict.get("action") != "verdict":
        raise _unexpected("verdict", verdict)
    repeated = sorted(
        value_by_index[index]
        for index in verdict["repeated_indices"])
    return {"space_id": space, "verdict": verdict["verdict"],
            "attempts": verdict["attempts"],
            "repeated_failure_classes": repeated,
            "auto_retry": verdict["auto_retry"],
            "approval_required": verdict["approval_required"],
            "dropped_cross_space": verdict["dropped_cross_space"]}


def postmortem_check(space_id: str, *, record: Any) -> dict:
    """Structured postmortem completeness; one changed variable only."""
    envelope = _space_gate("postmortem_check", space_id)
    space = space_id
    verdict = _judge(
        "postmortem_check", envelope,
        {"phase": "record_gate",
         "is_dict": isinstance(record, dict),
         "error_source": None},
        {})
    if verdict.get("action") == "refuse_record":
        raise IntelError("record required")
    if verdict.get("action") != "continue":
        raise _unexpected("record_gate", verdict)

    errors: dict[str, BaseException] = {}
    tag_is_none, eq_none, eq_space = True, None, None
    try:
        tag = record.get("space_id")
        tag_is_none = tag is None
        if not tag_is_none:
            eq_none = bool(tag == None)  # noqa: E711 - legacy tuple probe
            if not eq_none:
                eq_space = bool(tag == space)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["record_probe"] = exc
    verdict = _judge(
        "postmortem_check", envelope,
        {"phase": "record_space", "tag_is_none": tag_is_none,
         "eq_none_truthy": eq_none, "eq_space_truthy": eq_space,
         "error_source": "record_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_record_space":
        raise IntelError("record belongs to another space")
    if verdict.get("action") != "continue":
        raise _unexpected("record_space", verdict)

    field_missing: list[bool] = []
    for field in _POSTMORTEM_FIELDS:
        errors = {}
        is_str, strip_truthy = False, False
        try:
            value = record.get(field)
            is_str = isinstance(value, str)
            if is_str:
                strip_truthy = bool(record[field].strip())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["field_probe"] = exc
        verdict = _judge(
            "postmortem_check", envelope,
            {"phase": "field", "is_str": is_str,
             "strip_truthy": strip_truthy,
             "error_source": "field_probe" if errors else None},
            errors)
        if verdict.get("action") == "missing":
            field_missing.append(True)
        elif verdict.get("action") == "present":
            field_missing.append(False)
        else:
            raise _unexpected("field", verdict)

    errors = {}
    is_list, list_len = False, None
    truthy_first, truthy_second = False, None
    try:
        changed = record.get("changed_variable")
        is_list = isinstance(changed, list)
        if is_list:
            list_len = len(changed)
        truthy_first = bool(changed)
        if truthy_first and is_list:
            truthy_second = bool(changed)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["changed_probe"] = exc
    verdict = _judge(
        "postmortem_check", envelope,
        {"phase": "changed", "is_list": is_list,
         "list_len": list_len, "truthy_first": truthy_first,
         "truthy_second": truthy_second,
         "error_source": "changed_probe" if errors else None},
        errors)
    if verdict.get("action") != "changed":
        raise _unexpected("changed", verdict)
    multi = verdict["multiple_variables_changed"]
    missing_changed = verdict["missing_changed"]

    verdict = _judge(
        "postmortem_check", envelope,
        {"phase": "verdict", "field_missing": field_missing,
         "multiple_variables_changed": multi,
         "missing_changed": missing_changed,
         "error_source": None},
        {})
    if verdict.get("action") != "verdict":
        raise _unexpected("verdict", verdict)
    names = (*_POSTMORTEM_FIELDS, "changed_variable")
    missing = [names[index] for index in verdict["missing_indices"]]
    return {"space_id": space, "complete": verdict["complete"],
            "missing": missing,
            "multiple_variables_changed":
                verdict["multiple_variables_changed"],
            "entered_memory": False}


class ExperienceLedger:
    """Candidate experiences: evidence+scope required, never auto-applied.

    Conflicting candidates (same scope+key, different text) are kept
    side by side for ruling; nothing overwrites a standing rule.
    """

    def __init__(self) -> None:
        self._rows: list[dict] = []
        self._ids = itertools.count(1)

    def add(self, space_id: str, *, key: str, text: str, evidence_ref: str,
            scope: str, expires_at: str | None = None) -> dict:
        from src.common.experience_value import (
            judged_expires, judged_field, judged_rows, judged_space,
            next_id)

        space = judged_space(space_id)
        if space is None:
            raise IntelError("space_id required")
        envelope = _space_gate("experience_add", space)
        for name, val in (("key", key), ("text", text),
                          ("evidence_ref", evidence_ref), ("scope", scope)):
            is_str, strip_truthy, errors = _text_probe(val)
            verdict = _judge(
                "experience_add", envelope,
                {"phase": "field", "is_str": is_str,
                 "strip_truthy": strip_truthy,
                 "error_source": "text_probe" if errors else None},
                errors)
            if verdict.get("action") == "refuse_field":
                raise IntelError(f"{name} required")
            if verdict.get("action") != "continue":
                raise _unexpected("field", verdict)
        cleaned = {}
        for name, val in (("key", key), ("text", text),
                          ("evidence_ref", evidence_ref),
                          ("scope", scope)):
            judged = judged_field(name, val)
            if judged is None:
                raise IntelError(f"{name} required")
            cleaned[name] = judged
        key, text = cleaned["key"], cleaned["text"]
        evidence_ref, scope = cleaned["evidence_ref"], cleaned["scope"]
        expires_ok, expires_at = judged_expires(expires_at)
        if not expires_ok:
            raise IntelError("expires_at invalid")
        existing = judged_rows(self._rows)
        conflict = False
        iterator_errors: dict[str, BaseException] = {}
        try:
            iterator = iter(
                row for row in existing
                if row["status"] == "candidate")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            iterator = iter(())
            iterator_errors["row_probe"] = exc
        while True:
            errors = dict(iterator_errors)
            iterator_errors = {}
            row: Any = None
            if not errors:
                try:
                    row = next(iterator)
                except StopIteration:
                    break
                except BaseException as exc:  # noqa: BLE001 - TS selects
                    errors["row_probe"] = exc
            facts: dict[str, Any] = {
                "space_eq": None, "scope_eq": None,
                "key_eq": None, "text_neq": None}
            if not errors:
                try:
                    facts["space_eq"] = bool(row["space_id"] == space)
                    if facts["space_eq"]:
                        facts["scope_eq"] = bool(row["scope"] == scope)
                    if facts["scope_eq"]:
                        facts["key_eq"] = bool(row["key"] == key)
                    if facts["key_eq"]:
                        facts["text_neq"] = bool(row["text"] != text)
                except BaseException as exc:  # noqa: BLE001 - TS selects
                    errors["row_probe"] = exc
            verdict = _judge(
                "experience_add", envelope,
                {"phase": "conflict_row", **facts,
                 "error_source": "row_probe" if errors else None},
                errors)
            if verdict.get("action") == "conflict":
                conflict = True
                break
            if verdict.get("action") != "continue":
                raise _unexpected("conflict_row", verdict)
        from src.common.experience_value import judged_row

        row = judged_row({
            "id": next_id(self._ids, existing), "space_id": space,
            "key": key, "text": text, "evidence_ref": evidence_ref,
            "scope": scope, "expires_at": expires_at,
            "status": "candidate", "conflict": conflict,
            "auto_applied": False})
        if row is None:  # judged above; fail closed, never fake
            raise IntelError("experience candidate invalid")
        if not isinstance(self._rows, list):
            self._rows = list(existing)
        self._rows.append(row)
        return dict(row)

    def list(self, space_id: str) -> list[dict]:
        from src.common.experience_value import judged_rows, judged_space

        space = judged_space(space_id)
        if space is None:
            raise IntelError("space_id required")
        envelope = _space_gate("experience_list", space)
        out: list[dict] = []
        iterator_errors: dict[str, BaseException] = {}
        try:
            iterator = iter(judged_rows(self._rows))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            iterator = iter(())
            iterator_errors["row_probe"] = exc
        while True:
            errors = dict(iterator_errors)
            iterator_errors = {}
            row: Any = None
            space_eq = False
            if not errors:
                try:
                    row = next(iterator)
                except StopIteration:
                    break
                except BaseException as exc:  # noqa: BLE001 - TS selects
                    errors["row_probe"] = exc
            if not errors:
                try:
                    space_eq = bool(row["space_id"] == space)
                except BaseException as exc:  # noqa: BLE001 - TS selects
                    errors["row_probe"] = exc
            verdict = _judge(
                "experience_list", envelope,
                {"phase": "row", "space_eq": space_eq,
                 "error_source": "row_probe" if errors else None},
                errors)
            if verdict.get("action") == "include":
                out.append(dict(row))
            elif verdict.get("action") != "exclude":
                raise _unexpected("row", verdict)
        return out
