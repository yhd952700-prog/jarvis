"""自动选模型（v1.0 302）：按任务难度挑模型，并算出省了多少钱。

流程：``grade_turn`` 分级（light / hard）→ 路由器问「够用的最便宜
一档」→ 返回 ``{model_id, difficulty, reason, estimated_savings_usd}``。

价格诚实口径（与 ``src/ai/budget.py``、``src/gateway/models.py`` 同款）：
* 节省 = 最强/默认模型成本 − 选中模型成本，按估算 token 数算；
* 任一价格未知 → ``estimated_savings_usd`` 为 ``None``，note 写「未知价」，
  绝不报 0（0 元不是「省了 0 元」，是「算不出来」）；
* 候选价源：live 模型配置中心里的模型用模型注册表价；无已配模型时
  退回静态 ``DEFAULT_CATALOG``，其 ``cost_per_1k_tokens`` 是预算代理价
  （见 ``model_router.py`` 的 ModelProfile 说明），来源会标注出来。

聊天接入：开关关时聊天原样走老路；开关开且用户没显式指定模型时，
``chat.py`` 用这里的 pick——但只在 picked 模型是该账号可见的已配模型时
才生效，否则原样回落（见 ``chat._assistant_for``）。

双引擎唯一权威（第七十批 A）：选型判定（pinned→hard、light 选最便宜
已定价/全未定价选首个、hard 用默认不降级、默认参照回落最贵已定价、
节省估算与未知价永不报 0、空候选判定）只在 TS 核心
``sidecar/src/model-pick.ts``（IPC ``model.pick``），本模块的 Python
判定已删除、只剩适配：用户文本、难度分级（``grade_turn`` 关键词）、
token 估算、候选发现、模型配置中心与 model id/name 留 Python 单一
真相，只送难度枚举 / token 数 / 价格转换事实进 IPC，用户文本、
model id/name、路径、密钥不进。核心不可用 fail-closed 抛错，
不编造选型结论（聊天调用方的既有回落不在本模块）。
"""

from __future__ import annotations

import itertools
import logging
import os
import threading
from typing import Any, Dict, List, Optional

from src.ai.context_budget import estimate_tokens
from src.ai.cost_routing import grade_turn
from src.common.data_paths import workspace_store_path
from src.models.registry import registry_price_per_1k as _registry_price
from src.common.candidate_value import (
    MAX_CANDIDATES, MAX_SCAN, enabled_flag, judged_candidate, judged_pool,
    path_or_none, price_or_none, stored_enabled, text_or_empty)
from src.common.catalog_value import label_or_none

logger = logging.getLogger(__name__)

_FILENAME = "jarvis_auto_pick_settings.json"
_SETTINGS_LOCK = threading.Lock()

#: 输出 token 估算：回复按 256 token 估（与用量账本的估算口径同量级，
#: 只用于「省多少」的估算，不进账本）。
ASSUMED_OUTPUT_TOKENS = 256


def default_settings_path() -> str:
    return workspace_store_path(_FILENAME)


def get_auto_pick_settings(path: Optional[str] = None) -> Dict[str, Any]:
    """读自动选模型开关；文件不存在/损坏时默认关（不拦聊天老路）。"""
    target = path_or_none(path) if path is not None else default_settings_path()
    if target is None:
        return {"enabled": False}
    # model-check c: strict bounded read (duplicate keys / NaN /
    # symlink / oversize read unreadable -> default off).
    from src.common.upgrade_value import read_marker_json_file

    status, raw = read_marker_json_file(target)
    if status != "ok" or raw is None:
        return {"enabled": False}
    return {"enabled": stored_enabled(raw.get("enabled", False))}


def set_auto_pick_settings(enabled: bool, path: Optional[str] = None) -> Dict[str, Any]:
    """写自动选模型开关（原子替换写盘）。"""
    target = path_or_none(path) if path is not None else default_settings_path()
    if target is None:
        raise ValueError("invalid settings path")
    if os.path.isdir(target):
        raise ValueError("invalid settings path")
    payload = {"enabled": enabled_flag(enabled)}
    # pick-check-b: atomic_write_json is the sole atomic authority
    # (temp-check); the hand-rolled mkstemp/replace copy reset
    # permissions and skipped the directory fsync. Errors stay
    # neutral: parent-is-file etc. must not echo the caller path
    # (secret-shaped segments) -- candidate-check-c.
    from src.common.atomic_write import atomic_write_json

    with _SETTINGS_LOCK:
        try:
            atomic_write_json(target, payload)
        except (OSError, ValueError):
            raise ValueError("invalid settings path") from None
    return dict(payload)


def auto_pick_enabled(path: Optional[str] = None) -> bool:
    """聊天接入点：开关是否开（读不到按关处理，绝不拖垮聊天）。"""
    try:
        return bool(get_auto_pick_settings(path).get("enabled", False))
    except Exception:  # noqa: BLE001 - 设置故障 = 关
        return False


# ─── 候选发现 ────────────────────────────────────────────────


def _discover_candidates() -> List[Dict[str, Any]]:
    """候选模型：优先 live 模型配置中心（已启用），空时退回静态目录。

    每项 ``{model_id, model_name, price_per_1k_tokens, price_source}``；
    ``price_source`` 为 ``registry``（注册表价）/``catalog_proxy``（静态目录
    预算代理价）/``unknown``（无价）。
    """
    candidates: List[Dict[str, Any]] = []
    try:
        from src.ai.model_router import catalog_from_store

        profiles = catalog_from_store()
    except Exception as exc:  # noqa: BLE001 - 配置中心故障退回静态目录
        logger.warning("auto_pick: model config store unavailable (%s)", type(exc).__name__)
        profiles = {}
    # candidate-check-c: bounded scan (MAX_SCAN), never materialise
    # or walk an unbounded garbage profile table.
    values = (itertools.islice(profiles.values(), MAX_SCAN)
              if type(profiles) is dict else ())
    seen_ids: set = set()
    for profile in values:
        if len(candidates) >= MAX_CANDIDATES:
            break
        try:
            raw_id, raw_name = profile.model_id, profile.model_name
        except Exception:  # noqa: BLE001 - evil profile shape, skip row
            continue
        if type(raw_id) is not str or type(raw_name) is not str:
            continue
        model_id = label_or_none(raw_id)
        model_name = label_or_none(raw_name)
        if model_id is None or model_name is None or model_id in seen_ids:
            continue
        try:
            price = price_or_none(_registry_price(model_name))
        except Exception:  # noqa: BLE001 - price failure = unknown row
            price = None
        judged = judged_candidate({
            "model_id": model_id, "model_name": model_name,
            "price_per_1k_tokens": price,
            "price_source": "registry" if price is not None else "unknown"})
        if judged is None:
            continue
        seen_ids.add(model_id)
        candidates.append(judged)
    if candidates:
        return candidates
    # 无已配模型：静态目录（预算代理价，来源标注，不冒充实时价）。
    try:
        from src.ai.model_router import DEFAULT_CATALOG

        # pick-check-b: never list()-materialise the catalog (a
        # tampered unbounded iterable hung/OOMed then read
        # fake-empty); bounded scan like the live store, bare
        # string/dict shapes read no rows.
        catalog = DEFAULT_CATALOG
        import types as _types

        rows = (itertools.islice(catalog, MAX_SCAN)
                if type(catalog) in (list, tuple, _types.GeneratorType)
                else ())
        for profile in rows:
            if len(candidates) >= MAX_CANDIDATES:
                break
            try:
                raw_id, raw_name = profile.model_id, profile.model_name
                raw_cost = profile.cost_per_1k_tokens
            except Exception:  # noqa: BLE001 - evil profile shape, skip row
                continue
            if type(raw_id) is not str or type(raw_name) is not str:
                continue
            model_id, model_name = label_or_none(raw_id), label_or_none(raw_name)
            if model_id is None or model_name is None or model_id in seen_ids:
                continue
            try:
                price = price_or_none(_registry_price(model_name))
            except Exception:  # noqa: BLE001 - price failure = unknown row
                price = None
            if price is None:
                price = price_or_none(raw_cost)
                source = "catalog_proxy" if price is not None else "unknown"
            else:
                source = "registry"
            judged = judged_candidate({
                "model_id": model_id, "model_name": model_name,
                "price_per_1k_tokens": price, "price_source": source})
            if judged is None:
                continue
            seen_ids.add(model_id)
            candidates.append(judged)
    except Exception as exc:  # noqa: BLE001 - 静态目录也读不到时返回空候选
        logger.warning("auto_pick: static catalog unavailable (%s)", type(exc).__name__)
    return candidates


def _discover_default(candidates: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """默认/最强参照模型：模型配置中心的默认模型；没有时取最贵的一档。

    「最贵」只是「最强」的代理（静态目录里 gpt-5 一档最贵、能力最强）；
    有已配默认模型时一律以它为准，不拿代理价冒充默认。
    """
    try:
        from src.ai.model_config import get_model_config_store

        records = get_model_config_store().list_models()
        rows = records if type(records) in (list, tuple) else []
        # candidate-check-c: bounded scan; a garbage-identity or
        # disabled default row must not block a later valid default
        # or pose as the reference (disabled models never resolve).
        model_id = model_name = None
        for row in rows[:MAX_SCAN]:
            if type(row) is not dict or not stored_enabled(row.get("is_default")):
                continue
            if not stored_enabled(row.get("enabled", True)):
                continue
            raw_id, raw_name = row.get("id"), row.get("model")
            cand_id = label_or_none(raw_id) if type(raw_id) is str else None
            cand_name = label_or_none(raw_name) if type(raw_name) is str else None
            if cand_id is None or cand_name is None:
                continue
            if judged_candidate({"model_id": cand_id,
                                 "model_name": cand_name}) is None:
                continue
            model_id, model_name = cand_id, cand_name
            break
        if model_id is not None:
            match = next(
                (c for c in candidates if c["model_id"] == model_id), None
            )
            if match is not None:
                return dict(match)
            try:
                price = price_or_none(_registry_price(model_name))
            except Exception:  # noqa: BLE001 - price failure = unknown
                price = None
            return judged_candidate({
                "model_id": model_id, "model_name": model_name,
                "price_per_1k_tokens": price,
                "price_source": "registry" if price is not None else "unknown"})
    except Exception as exc:  # noqa: BLE001 - 配置中心故障时退回最贵一档
        logger.warning("auto_pick: default model lookup failed (%s)", type(exc).__name__)
    # 回落判定（最贵已定价 / 首个 / 无）是 TS 核心的；这里只送
    # 价格事实、按返回下标取回候选本体（id/name 不进 IPC）。
    verdict = _judged_reference([_price_fact(c) for c in candidates])
    _pick_raise(verdict)
    index = verdict.get("reference_index")
    return dict(candidates[index]) if index is not None else None


# ─── 双引擎适配（形状转换 only，判定在 TS 核心） ─────────────


def _price_fact(candidate: Any) -> dict[str, Any]:
    """Candidate price -> typed fact (pick-check: exact judged price
    only; bool/negative/NaN/container/evil shapes read unknown,
    model id/name never enter the fact)."""
    price = price_or_none(candidate.get("price_per_1k_tokens")) \
        if type(candidate) is dict else None
    return {"present": price is not None, "error": None,
            "kind": "finite", "value": price, "get_error": False}


def _pick_call(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.model_pick import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, facts)


def _judged_reference(facts: list) -> dict[str, Any]:
    from src.common.model_value import reference_verdict_or_none

    verdict = reference_verdict_or_none(
        _pick_call("reference", {"candidates": facts}), facts)
    if verdict is None:
        raise ValueError("model pick verdict rejected")
    return verdict


def _judged_pick(difficulty: str, tokens: int, facts: list,
                 reference: Any) -> dict[str, Any]:
    from src.common.model_value import pick_verdict_or_none

    verdict = pick_verdict_or_none(
        _pick_call("pick", {
            "difficulty": difficulty,
            "estimated_tokens": tokens,
            "candidates": facts,
            "reference": reference,
        }),
        difficulty=difficulty, estimated_tokens=tokens,
        candidates=facts, reference=reference)
    if verdict is None:
        raise ValueError("model pick verdict rejected")
    return verdict


def _pick_raise(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}.get(
                   error, ValueError)(
                       f"model pick conversion failed: {error}")


def _savings_value(fact: dict[str, Any] | None) -> float | None:
    # savings-check: tampered verdict kind/value must not read
    # as NaN/inf savings or crash; unknown reads None.
    from src.common.savings_value import (
        judged_savings, savings_fact_or_none)

    if type(fact) is dict and "kind" not in fact:
        # Legacy read face (savings-check): a kind-less fact with
        # a finite value still reads; savings_fact_or_none stays
        # strict for the dual-engine verdict shape (check-b).
        # neg_zero counts only on true True.
        if fact.get("neg_zero") is True:
            return -0.0
        value = fact.get("value")
        if type(value) in (int, float):
            return judged_savings(value)
        return None
    return savings_fact_or_none(fact)


# ─── 主入口 ──────────────────────────────────────────────────


def pick_model(
    task_text: str,
    context: Optional[str] = None,
    *,
    candidates: Optional[List[Dict[str, Any]]] = None,
    default_model: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """按任务难度自动选模型，并估算相对默认/最强模型的节省。

    ``candidates`` / ``default_model`` 为测试接缝（不传时走 live 发现）；
    每项 ``{model_id, model_name, price_per_1k_tokens}``（价格缺失 = 未知）。

    返回 ``{model_id, model_name, difficulty, reason, estimated_savings_usd,
    estimated_tokens, reference_model_id, price_known, note}``；价格未知时
    ``estimated_savings_usd`` 为 None、note 写「未知价」，永不报 0。
    """
    text = text_or_empty(task_text)
    combined = text + ("\n" + text_or_empty(context) if text_or_empty(context) else "")
    estimated_tokens = estimate_tokens(combined) + ASSUMED_OUTPUT_TOKENS
    difficulty = grade_turn(message=text, context_tokens=estimate_tokens(combined))

    pool = judged_pool(candidates) if candidates is not None else judged_pool(_discover_candidates())
    if not pool:
        verdict = _judged_pick(difficulty, estimated_tokens, [], None)
        _pick_raise(verdict)
        return {
            "model_id": None,
            "model_name": None,
            "difficulty": verdict["difficulty"],
            "reason": "没有可用的模型（模型配置中心为空，静态目录也读不到），无法自动选模型。",
            "estimated_savings_usd": None,
            "estimated_tokens": estimated_tokens,
            "reference_model_id": None,
            "price_known": False,
            "note": "未知价：没有可用模型。",
        }
    judged_default = judged_candidate(default_model) if default_model is not None else None
    reference = judged_default if judged_default is not None else _discover_default(pool)
    verdict = _judged_pick(
        difficulty, estimated_tokens,
        [_price_fact(c) for c in pool],
        _price_fact(reference) if reference is not None else None)
    if verdict.get("error_stage") != "savings":
        _pick_raise(verdict)
    if reference is None:
        reference = dict(pool[verdict["reference_index"]])
    picked = (
        reference if verdict["picked_is_reference"]
        else pool[verdict["picked_index"]]
    )
    reason_kind = verdict["reason_kind"]
    if reason_kind == "light_cheapest":
        reason = (
            "任务较轻（light：短问候/翻译改写/摘要类），"
            f"选用最便宜的可用模型 {picked['model_name']}。"
        )
    elif reason_kind == "light_unpriced":
        reason = (
            "任务较轻（light），但全部候选模型都未定价，"
            f"无法按价格挑便宜的，先用第一个可用模型 {picked['model_name']}。"
        )
    else:
        reason = (
            "任务较重（hard），用默认/最强模型 "
            f"{picked['model_name']}，不降级。"
        )
    # Savings-stage conversion errors raise after the
    # reason renders, matching the old evaluation order.
    _pick_raise(verdict)
    note_kind = verdict["note_kind"]
    savings = _savings_value(verdict.get("savings"))
    if note_kind == "missing_reference":
        note = "未知价：默认模型暂无价格，节省算不出来（不是 0 元，也不是免费）。"
    elif note_kind == "missing_picked":
        note = "未知价：选中模型暂无价格，节省算不出来（不是 0 元，也不是免费）。"
    elif savings is not None and savings < 0:
        # pick-check-b: an external default cheaper than every
        # candidate makes savings honestly negative; say so
        # instead of an empty note beside a negative figure.
        note = "选中模型比默认模型贵，预计多花（节省为负数）。"
    else:
        note = ""
    return {
        "model_id": picked.get("model_id"),
        "model_name": picked.get("model_name"),
        "difficulty": verdict["difficulty"],
        "reason": reason,
        "estimated_savings_usd": savings,
        "estimated_tokens": estimated_tokens,
        "reference_model_id": reference.get("model_id"),
        "reference_model_name": reference.get("model_name"),
        "price_known": verdict["price_known"],
        "note": note,
    }


__all__ = [
    "ASSUMED_OUTPUT_TOKENS",
    "auto_pick_enabled",
    "get_auto_pick_settings",
    "pick_model",
    "set_auto_pick_settings",
]
