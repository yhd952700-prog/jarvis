"""因果可识别守卫 / 确定性状态沙盘（智能20 之 3/4）。

因果：成熟开源 DoWhy MIT / CausalML Apache-2.0 / causal-learn MIT 为
隔离分析工具触发位（E POC，未引入）；本切片只做可识别性守卫，
绝不估效应、绝不让 LLM 编因果结论。EconML 许可两说待原文核，H。
世界模型：无成熟开源通用实现，H 观察不自研冒充；scenario_sim
（numpy 蒙特卡洛）为情景推演权威保留。本切片是调用方显式转移的
确定性状态沙盘，明确标注 is_world_model=False。

判定唯一权威是 TS 核心
``sidecar/src/causal-world-judgement.ts``（双引擎 211A
真移植，判定形态 Paperclip MIT validators，IPC
``causal.world``）：边形状、treatment/outcome 在图、环、
样本下限、混杂/反驳理由旧序；initial 形状、有限数、
transition deltas、未知键、非负守卫、trace。此前 Python
判定已删，本模块只做分阶段探针适配保旧序短路：space 门、
逐边形状后提交、treatment 后 outcome、样本门、混杂/反驳
真值；initial 门、逐条键/格式化/有限数探针、transitions
门、guard 集合、逐 step 门、逐 delta 键/有限数/守卫探针。
typed facts 进 IPC（节点/键索引、探针结果、float 精确位
模式），边名/状态键/载荷原文不进 IPC，错误文案本地回填。
信封为调用方真 Space；无效 Space 主张走 global_legacy
信封由 TS 核心裁定旧错误。核心不可用上抛 fail-closed，
绝不本地编造判定。冷路径（gateway/intelligence_api
因果/沙盘端点）。

怪癖保：理由按旧序累积、identifiable 恰为无理由；样本
下限严格（<30 不足、30 过），bool/非 int/负样本在混杂/
反驳探针前拒绝；沙盘数须有限 int/float（bool 拒绝），
状态值为 Python double 按 delta 序相加，非负守卫逐个
delta 后即查（同 step 后一 delta 不能救中间负值），
initial 重复键原位覆盖；探针错误只在旧判定抛出处按旧序
抛。收窄登记：节点/键身份为适配器索引的精确存储字符串
值，字符串子类重写的 hash/eq 不复现；环判定 TS 迭代，
深到耗尽 Python 递归上限的图现给判定而非 RecursionError
（环布尔本身与序无关、不变）。
"""
from __future__ import annotations

import math
import struct
from typing import Any

from src.common import causal_value as _cv
from src.common import worldmodel_value as _wm

from ._common import IntelError

MIN_CAUSAL_SAMPLES = 30


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.causal_world_judgement import judge

    verdict = _cv.verdict_or_none(judge(method, envelope, params))
    if verdict is None:
        raise IntelError("causal judgement unavailable")
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"causal world probe {source} failed "
            "without a captured error")
    return verdict


def _float_fact(value: float) -> dict[str, Any]:
    """Converted float as typed fact: class + exact
    IEEE-754 bit pattern (decimal string)."""
    if math.isnan(value):
        cls = "nan"
    elif math.isinf(value):
        cls = "inf" if value > 0 else "-inf"
    else:
        cls = "finite"
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    return {"cls": cls, "bits": str(bits)}


def _from_bits(bits: str) -> float:
    return struct.unpack(
        ">d", struct.pack(">Q", int(bits)))[0]


def _space_probe(
        space_id: Any) -> tuple[str, str, dict[str, BaseException]]:
    """Probe require_space in legacy order; return
    (envelope, space_kind, captured errors). The TS
    core decides the refusal; an invalid claim
    travels under global_legacy."""
    from src.dual_engine.causal_world_judgement import GLOBAL_SPACE

    if not isinstance(space_id, str):
        return GLOBAL_SPACE, "not_str", {}
    if len(space_id) > 128 or any(
            not ch.isprintable() for ch in space_id):
        # Overlong/control space claims previously reached the
        # sidecar envelope and surfaced as unavailable, not as
        # the space refusal every other bad claim gets.
        return GLOBAL_SPACE, "blank", {}
    try:
        truthy = bool(space_id.strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        return GLOBAL_SPACE, "ok", {"space_probe": exc}
    if not truthy:
        return GLOBAL_SPACE, "blank", {}
    # Plain-str envelope copy: the contract layer
    # re-validates the envelope per phase, and a
    # str subclass strip override must not be
    # re-probed where legacy probed it once.
    return str.__str__(space_id).strip(), "ok", {}


def _space_gate(method: str, space_id: Any) -> str:
    envelope, kind, errors = _space_probe(space_id)
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise IntelError("space_id required")
    return envelope


def _number_probe(
        value: Any) -> tuple[dict[str, Any], dict[str, BaseException]]:
    """Probe finite_number's data plane in legacy
    order: bool/type gate first (no conversion),
    then float() only where legacy reached it."""
    if isinstance(value, bool):
        return {"value_kind": "bool", "value": None}, {}
    if isinstance(value, int):
        kind = "int"
    elif isinstance(value, float):
        kind = "float"
    else:
        return {"value_kind": "other", "value": None}, {}
    try:
        converted = float(value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        return ({"value_kind": kind, "value": None},
                {"number_probe": exc})
    return {"value_kind": kind,
            "value": _float_fact(converted)}, {}


def causal_check(space_id: str, *, edges: Any, treatment: str,
                 outcome: str, confounders_declared: Any,
                 sample_count: Any,
                 refutation_done: Any) -> dict:
    envelope = _space_gate("causal_check", space_id)
    space = envelope
    verdict = _judge(
        "causal_check", envelope,
        {"phase": "edges_gate", "error_source": None,
         "edges_is_list": isinstance(edges, list)}, {})
    if verdict.get("action") == "refuse_edges_list":
        raise IntelError("edges must be a list")
    if len(edges) > _wm.MAX_EDGES:
        raise IntelError("too many edges")

    # Per-edge shape probe then commit, in legacy
    # order: a bad edge raises before later edges
    # are probed, and graph names are indexed
    # locally (names never cross IPC).
    nodes: dict[Any, int] = {}
    pairs: list[list[int]] = []
    iterator = iter(edges)
    while True:
        try:
            edge = next(iterator)
        except StopIteration:
            break
        errors: dict[str, BaseException] = {}
        params: dict[str, Any] = {
            "phase": "edge_shape", "error_source": None,
            "is_pair_type": isinstance(edge, (list, tuple)),
            "pair_len": -1, "elems": [],
        }
        if params["is_pair_type"]:
            try:
                params["pair_len"] = len(edge)
            except BaseException as exc:  # noqa: BLE001
                errors["edge_probe"] = exc
                params["error_source"] = "edge_probe"
            if not errors and params["pair_len"] == 2:
                for item in edge:
                    if not isinstance(item, str):
                        params["elems"].append(
                            {"is_str": False,
                             "strip_truthy": False})
                        break
                    try:
                        truthy = bool(item.strip())
                    except BaseException as exc:  # noqa: BLE001
                        errors["edge_probe"] = exc
                        params["error_source"] = "edge_probe"
                        break
                    params["elems"].append(
                        {"is_str": True,
                         "strip_truthy": truthy})
                    if not truthy:
                        break
        verdict = _judge("causal_check", envelope, params, errors)
        if verdict.get("action") == "refuse_edge_pair":
            raise IntelError(
                "edges must be [from, to] string pairs")
        errors = {}
        indices = [-1, -1]
        try:
            for slot in (0, 1):
                name = _wm.name_or_none(edge[slot])
                if name is None:
                    raise IntelError(
                        "edges must be [from, to] string pairs")
                if name not in nodes:
                    nodes[name] = len(nodes)
                indices[slot] = nodes[name]
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["edge_probe"] = exc
        verdict = _judge(
            "causal_check", envelope,
            {"phase": "edge_commit",
             "error_source": "edge_probe" if errors else None,
             "from_index": indices[0],
             "to_index": indices[1]}, errors)
        pairs.append(indices)

    treatment = _wm.name_or_none(treatment)
    outcome = _wm.name_or_none(outcome)
    if treatment is None or outcome is None \
            or treatment == outcome:
        raise IntelError(
            "treatment/outcome must be distinct graph nodes")
    for name in (treatment, outcome):
        errors = {}
        params = {"phase": "name", "error_source": None,
                  "is_str": isinstance(name, str),
                  "node_index": -1}
        if params["is_str"]:
            try:
                params["node_index"] = nodes.get(name, -1)
            except BaseException as exc:  # noqa: BLE001
                errors["name_probe"] = exc
                params["error_source"] = "name_probe"
        verdict = _judge("causal_check", envelope, params, errors)
        if verdict.get("action") == "refuse_name":
            raise IntelError(
                "treatment/outcome must appear in graph")

    errors = {}
    params = {"phase": "sample_gate", "error_source": None,
              "is_bool": isinstance(sample_count, bool),
              "is_int": isinstance(sample_count, int),
              "lt_zero": False}
    if params["is_int"] and not params["is_bool"]:
        try:
            params["lt_zero"] = bool(sample_count < 0)
        except BaseException as exc:  # noqa: BLE001
            errors["sample_probe"] = exc
            params["error_source"] = "sample_probe"
    verdict = _judge("causal_check", envelope, params, errors)
    if verdict.get("action") == "refuse_sample":
        raise IntelError(
            "sample_count must be a non-negative integer")

    # Legacy order after the sample gate: the floor
    # comparison, then confounder truthiness, then
    # refutation truthiness; stop probing at the
    # first captured error exactly where legacy
    # raised it.
    errors = {}
    final: dict[str, Any] = {
        "phase": "causal_final", "error_source": None,
        "pairs": pairs, "sample_lt_floor": False,
        "confounders_truthy": False,
        "refutation_truthy": False,
    }
    try:
        final["sample_lt_floor"] = bool(
            sample_count < MIN_CAUSAL_SAMPLES)
        # Only real True is a declaration: "false" previously
        # read truthy and made the graph identifiable.
        final["confounders_truthy"] = _wm.flag_is_true(
            confounders_declared)
        final["refutation_truthy"] = _wm.flag_is_true(
            refutation_done)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["final_probe"] = exc
        final["error_source"] = "final_probe"
    verdict = _judge("causal_check", envelope, final, errors)
    judged = _cv.causal_final_or_none(verdict)
    if judged is None:
        raise IntelError("causal judgement unavailable")
    return {"space_id": space,
            "identifiable": judged["identifiable"],
            "reasons": judged["reasons"],
            "effect_estimate": None,
            "needs_symbolic_library": True,
            "library_trigger": judged["library_trigger"]}


def state_sandbox(space_id: str, *, initial: Any, transitions: Any,
                  nonnegative_keys: Any = ()) -> dict:
    """Deterministic what-if over caller-declared transitions. Not a
    world model: no learned dynamics, no prediction claim."""
    envelope = _space_gate("state_sandbox", space_id)
    space = envelope
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "initial_gate", "error_source": None,
        "is_dict": isinstance(initial, dict), "truthy": False,
    }
    if params["is_dict"]:
        try:
            params["truthy"] = bool(initial)
        except BaseException as exc:  # noqa: BLE001
            errors["initial_probe"] = exc
            params["error_source"] = "initial_probe"
    verdict = _judge("state_sandbox", envelope, params, errors)
    if verdict.get("action") == "refuse_initial":
        raise IntelError("initial state required")
    if len(initial) > _wm.MAX_STATE_KEYS:
        raise IntelError("too many state keys")

    # Per-entry probes in dict-comp order: str(k),
    # then the f-string name, then finite_number.
    keys: list[Any] = []
    key_index: dict[Any, int] = {}
    state_bits: list[str] = []
    iterator = iter(initial.items())
    while True:
        try:
            key, value = next(iterator)
        except StopIteration:
            break
        errors = {}
        name = ""
        index = -1
        number: dict[str, Any] = {
            "value_kind": "other", "value": None}
        text_key = _wm.name_or_none(key)
        if text_key is None:
            raise IntelError(
                "initial state keys must be bounded names")
        try:
            name = f"initial[{text_key}]"
            if text_key not in key_index:
                key_index[text_key] = len(keys)
                keys.append(text_key)
            index = key_index[text_key]
            number, number_errors = _number_probe(value)
            errors.update(number_errors)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors.setdefault("entry_probe", exc)
        verdict = _judge(
            "state_sandbox", envelope,
            {"phase": "initial_entry",
             "error_source": (
                 "entry_probe" if "entry_probe" in errors
                 else "number_probe" if errors else None),
             "key_index": index, "state_bits": state_bits,
             **number}, errors)
        if verdict.get("action") == "refuse_number":
            raise IntelError(f"{name} must be a number")
        if verdict.get("action") == "refuse_finite":
            raise IntelError(f"{name} must be finite")
        bits = _cv.state_bits_or_none(
            verdict.get("state_bits"), len(keys))
        if bits is None:
            raise IntelError("causal judgement unavailable")
        state_bits = bits

    verdict = _judge(
        "state_sandbox", envelope,
        {"phase": "transitions_gate", "error_source": None,
         "is_list": isinstance(transitions, list)}, {})
    if verdict.get("action") == "refuse_transitions":
        raise IntelError("transitions must be a list")
    if len(transitions) > _wm.MAX_TRANSITIONS:
        raise IntelError("too many transitions")

    errors = {}
    guard_indices: list[int] = []
    guard = _wm.guard_keys_or_none(nonnegative_keys)
    if guard is None:
        raise IntelError("nonnegative_keys must be state key names")
    for item in guard:
        index = key_index.get(item, -1)
        if index < 0:
            # A typo'd guard key previously left the state
            # silently unprotected.
            raise IntelError(f"unknown nonnegative key {item}")
        if index not in guard_indices:
            guard_indices.append(index)
    verdict = _judge(
        "state_sandbox", envelope,
        {"phase": "guard",
         "error_source": "guard_probe" if errors else None,
         "guard_indices": guard_indices}, errors)

    trace_bits: list[list[str]] = [list(state_bits)]
    step_count = 0
    iterator = iter(transitions)
    while True:
        try:
            step = next(iterator)
        except StopIteration:
            break
        step_count += 1
        errors = {}
        params = {"phase": "step_gate", "error_source": None,
                  "is_dict": isinstance(step, dict),
                  "deltas_is_dict": False}
        deltas: Any = None
        if params["is_dict"]:
            try:
                deltas = step.get("deltas")
                params["deltas_is_dict"] = isinstance(
                    deltas, dict)
            except BaseException as exc:  # noqa: BLE001
                errors["step_probe"] = exc
                params["error_source"] = "step_probe"
        verdict = _judge(
            "state_sandbox", envelope, params, errors)
        if verdict.get("action") == "refuse_step":
            raise IntelError("each transition needs deltas object")
        delta_iterator = iter(deltas.items())
        while True:
            try:
                key, delta = next(delta_iterator)
            except StopIteration:
                break
            errors = {}
            name = ""
            index = -1
            number = {"value_kind": "other", "value": None}
            delta_key = _wm.name_or_none(key)
            index = (key_index.get(delta_key, -1)
                     if delta_key is not None else -1)
            if not errors and index >= 0:
                try:
                    name = f"delta[{delta_key}]"
                    number, number_errors = _number_probe(delta)
                    errors.update(number_errors)
                except BaseException as exc:  # noqa: BLE001
                    errors.setdefault("delta_probe", exc)
            verdict = _judge(
                "state_sandbox", envelope,
                {"phase": "delta",
                 "error_source": (
                     "delta_probe" if "delta_probe" in errors
                     else "number_probe" if errors else None),
                 "key_index": index, "state_bits": state_bits,
                 "guard_indices": guard_indices,
                 **number}, errors)
            if verdict.get("action") == "refuse_unknown_key":
                raise IntelError(
                    "unknown state key "
                    f"{delta_key or '<invalid>'}")
            if verdict.get("action") == "refuse_number":
                raise IntelError(f"{name} must be a number")
            if verdict.get("action") == "refuse_finite":
                raise IntelError(f"{name} must be finite")
            if verdict.get("action") == "refuse_negative":
                raise IntelError(f"{delta_key} would go negative")
            bits = _cv.state_bits_or_none(
                verdict.get("state_bits"), len(keys))
            if bits is None:
                raise IntelError("state value must stay finite")
            state_bits = bits
        trace_bits.append(list(state_bits))

    verdict = _judge(
        "state_sandbox", envelope,
        {"phase": "sandbox_final", "error_source": None,
         "key_count": len(keys), "step_count": step_count}, {})
    judged = _cv.sandbox_final_or_none(verdict)
    if judged is None:
        raise IntelError("causal judgement unavailable")

    def render(bits: list[str]) -> dict:
        return {keys[i]: _from_bits(bits[i])
                for i in range(len(keys))}

    return {"space_id": space,
            "kind": judged["kind"],
            "is_world_model": judged["is_world_model"],
            "final": render(state_bits),
            "trace": [render(bits) for bits in trace_bits]}
