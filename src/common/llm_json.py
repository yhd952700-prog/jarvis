"""LLM 畸形 JSON 修复单出口（判定归 TS 唯一权威，169A）。

判定束（输入类型/空门、1MB 上限门、围栏剥离序、json-repair
导入序、数组优先 opener 序、修复结果 list/dict 接受门、三类
ValueError 文案选择）真移植
``sidecar/src/llm-json-judgement.ts``（IPC ``llm.json``，
global_legacy 信封），Python 旧判定已删。本模块只做薄适配：
按旧求值序提取 typed facts（探针结果布尔、长度、opener 索引、
结果接受布尔）送 TS 裁定，模型原文与修复结果不进 IPC、本地回填，
探针异常按 TS 选定的来源本地重抛；核心不可用 fail-closed，
绝不本地编造判定。json-repair 修复算法留 Python 数据面
（成熟库权威不变，MIT，见 oss-registry）。

产品契约不变：数组优先旧语义；只接受 list/dict 结果；无 JSON、
空输入、超限一律 :class:`ValueError` fail-closed。下游类型/
字段校验不变，修复只救语法、不放宽语义校验。
"""

from __future__ import annotations

from typing import Any

from .parse_value import parse_result_ok, parse_verdict_or_none

__all__ = ["parse_llm_json"]


def parse_llm_json(text: str) -> Any:
    """从模型回复提取并修复第一个 JSON 数组/对象（数组优先）。

    无可修复的 JSON 结构时抛 :class:`ValueError`；判定核心
    不可用时抛 SidecarUnavailableError（fail-closed）。
    """
    from src.dual_engine.llm_json_judgement import (
        LlmJsonContractError,
        judge,
    )

    # Exact copy first: subclass hooks never run / throw secret.
    # Cap just past the length gate; empty-before-length order and
    # the too-long verdict are unchanged.
    if isinstance(text, str):
        text = str.__getitem__(text, slice(1_000_002))

    errors: dict[str, BaseException] = {}

    def act(method: str, params: dict[str, Any],
            result: Any) -> dict[str, Any]:
        judged = parse_verdict_or_none(method, params, result)
        if judged is None:
            raise LlmJsonContractError(
                "llm-json verdict is invalid")
        action = judged.get("action")
        if action == "raise":
            source = str(judged.get("source"))
            if source not in errors:
                raise LlmJsonContractError(
                    "llm-json verdict is invalid")
            raise errors[source]
        if action in ("raise_no_content", "raise_too_long",
                      "raise_not_json"):
            raise ValueError(str(judged.get("message")))
        return judged

    def judged_judge(method: str,
                     params: dict[str, Any]) -> dict[str, Any]:
        return act(method, params, judge(method, params))

    # 输入类型/空门：isinstance -> strip -> 真值，旧短路序。
    isinstance_error = False
    is_str = False
    try:
        is_str = isinstance(text, str)
    except BaseException as exc:  # noqa: BLE001 - 探针异常送 TS 选源重抛
        isinstance_error = True
        errors["isinstance"] = exc
    strip_error = False
    strip_empty = None
    if is_str and not isinstance_error:
        try:
            strip_empty = not text.strip()
        except BaseException as exc:  # noqa: BLE001
            strip_error = True
            errors["input_strip"] = exc
    judged_judge("input_gate", {
        "isinstance_error": isinstance_error,
        "is_str": is_str,
        "strip_error": strip_error,
        "strip_empty": strip_empty,
    })

    # 长度上限门（空门之后，旧序）。
    length_error = False
    length_str = None
    try:
        length_str = str(len(text))
    except BaseException as exc:  # noqa: BLE001
        length_error = True
        errors["length"] = exc
    judged_judge("length_gate", {
        "length_error": length_error,
        "length_str": length_str,
    })

    # 第二次 strip（围栏面，旧序重复探针不合并）。
    strip_error = False
    stripped: Any = None
    try:
        stripped = text.strip()
    except BaseException as exc:  # noqa: BLE001
        strip_error = True
        errors["strip"] = exc
    judged_judge("strip_gate", {"strip_error": strip_error})

    # 围栏头：startswith -> find -> != -1 -> 切片。
    startswith_error = False
    starts_fence = False
    try:
        starts_fence = stripped.startswith("```")
    except BaseException as exc:  # noqa: BLE001
        startswith_error = True
        errors["startswith"] = exc
    find_error = False
    eq_error = False
    newline_is_minus_one = None
    newline_index: Any = None
    if starts_fence and not startswith_error:
        try:
            newline_index = stripped.find("\n")
        except BaseException as exc:  # noqa: BLE001
            find_error = True
            errors["fence_find"] = exc
        if not find_error:
            try:
                newline_is_minus_one = newline_index == -1
            except BaseException as exc:  # noqa: BLE001
                eq_error = True
                errors["fence_eq"] = exc
    result = judged_judge("fence_gate", {
        "startswith_error": startswith_error,
        "starts_fence": starts_fence,
        "find_error": find_error,
        "eq_error": eq_error,
        "newline_is_minus_one": newline_is_minus_one,
    })
    if result.get("action") == "slice_head":
        slice_error = False
        try:
            stripped = stripped[newline_index + 1:]
        except BaseException as exc:  # noqa: BLE001
            slice_error = True
            errors["head_slice"] = exc
        result = judged_judge("head_slice", {"slice_error": slice_error})

    # 围栏尾：rstrip -> endswith -> (rstrip 再探) 切片。
    if result.get("action") == "probe_tail":
        rstrip_error = False
        endswith_error = False
        ends_fence = False
        try:
            rstripped = stripped.rstrip()
        except BaseException as exc:  # noqa: BLE001
            rstrip_error = True
            errors["rstrip"] = exc
            rstripped = None
        if not rstrip_error:
            try:
                ends_fence = rstripped.endswith("```")
            except BaseException as exc:  # noqa: BLE001
                endswith_error = True
                errors["endswith"] = exc
        result = judged_judge("tail_gate", {
            "rstrip_error": rstrip_error,
            "endswith_error": endswith_error,
            "ends_fence": ends_fence,
        })
        if result.get("action") == "slice_tail":
            rstrip_error = False
            slice_error = False
            try:
                rstripped = stripped.rstrip()
            except BaseException as exc:  # noqa: BLE001
                rstrip_error = True
                errors["tail_rstrip"] = exc
            if not rstrip_error:
                try:
                    stripped = rstripped[:-3]
                except BaseException as exc:  # noqa: BLE001
                    slice_error = True
                    errors["tail_slice"] = exc
            result = judged_judge("tail_slice", {
                "rstrip_error": rstrip_error,
                "slice_error": slice_error,
            })

    # json-repair 导入（opener 扫描之前，旧序）。
    import_error = False
    repair_loads: Any = None
    try:
        from json_repair import loads as repair_loads
    except BaseException as exc:  # noqa: BLE001
        import_error = True
        errors["import"] = exc
    result = judged_judge("import_gate", {"import_error": import_error})

    # opener 扫描：TS 定序（数组优先），探针与结果本地回填。
    while result.get("action") == "opener":
        opener = str(result.get("opener"))
        opener_index = result.get("opener_index")
        find_error = False
        eq_error = False
        index_is_minus_one = None
        index: Any = None
        try:
            index = stripped.find(opener)
        except BaseException as exc:  # noqa: BLE001
            find_error = True
            errors["opener_find"] = exc
        if not find_error:
            try:
                index_is_minus_one = index == -1
            except BaseException as exc:  # noqa: BLE001
                eq_error = True
                errors["opener_eq"] = exc
        result = judged_judge("opener_find", {
            "opener_index": opener_index,
            "find_error": find_error,
            "eq_error": eq_error,
            "index_is_minus_one": index_is_minus_one,
        })
        if result.get("action") != "repair":
            continue
        slice_error = False
        loads_error = False
        result_isinstance_error = False
        result_accepted = False
        value: Any = None
        try:
            segment = stripped[index:]
        except BaseException as exc:  # noqa: BLE001
            slice_error = True
            errors["repair_slice"] = exc
            segment = None
        if not slice_error:
            try:
                value = repair_loads(segment)
            except BaseException as exc:  # noqa: BLE001
                loads_error = True
                errors["repair_loads"] = exc
        if not slice_error and not loads_error:
            try:
                result_accepted = parse_result_ok(value)
            except BaseException as exc:  # noqa: BLE001
                result_isinstance_error = True
                errors["result_isinstance"] = exc
        result = judged_judge("repair_outcome", {
            "opener_index": opener_index,
            "slice_error": slice_error,
            "loads_error": loads_error,
            "isinstance_error": result_isinstance_error,
            "result_accepted": result_accepted,
        })
        if result.get("action") == "accept":
            return value
    raise AssertionError("llm-json judgement loop exited without verdict")
