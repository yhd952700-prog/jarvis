"""成本计量代码侧（E22）：mock 计量 + 节省对比 + 额度上限熔断判定。

口径（计划 E22 / V10）：
- 真 Keys 未齐（Claude/GPT/Gemini 待 Hughes 输入；DeepSeek 已接入，
  本模块不读、不打印任何 Key）：计量先行用 mock provider，**必须标
  mock**，且默认关——只有 ``JARVIS_MOCK_METERING=1`` 才允许写入，
  模型名带 ``mock:`` 前缀，绝不冒充真跑、绝不混进真实用量口径。
- 费用未知显未知价：价格表没有的模型 cost/savings 一律 ``None`` +
  ``pricing_status="unknown_price"``，绝不报 0、不编数字。
- 额度上限熔断判定与聊天热路径同一口径（``a2a.bot_cap_status``）；
  未定价用量不参与熔断（BUDGET_GUARD_NOTE），判定结果如实带 note。
- 不改 provider 基座 / chat_stream（P2(b) 边界，本轮不实施）。
- 计量判定（mock 启用门/负 token 门/mock: 前缀、节省对比未知价
  与 round6、熔断 bool 归一与 note 选取）唯一权威是 TS 核心
  ``sidecar/src/cost-metering-judgement.ts``（IPC
  ``cost.metering``，dual162 A）；本模块只做探针与 typed facts
  提取，模型名/bot_id/状态透传值不进 IPC 本地回填，探针异常按
  TS 选定的来源本地重抛，核心不可用 fail-closed 不编判定。
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from src.dual_engine.cost_metering_judgement import judge as _judge

MOCK_ENV = "JARVIS_MOCK_METERING"
MOCK_MODEL_PREFIX = "mock:"


def _probe(fn: Callable[[], Any]) -> tuple[dict[str, Any], Any,
                                           BaseException | None]:
    """Truthiness probe outcome fact; value/exception stay local."""
    try:
        value = fn()
    except Exception as exc:  # noqa: BLE001 - outcome is the fact
        return {"error": True, "truthy": False}, None, exc
    try:
        truthy = bool(value)
    except Exception as exc:  # noqa: BLE001 - outcome is the fact
        return {"error": True, "truthy": False}, value, exc
    return {"error": False, "truthy": truthy}, value, None


def _prefix_probe(model: Any) -> tuple[dict[str, Any],
                                       BaseException | None]:
    fact, _value, exc = _probe(
        lambda: model.startswith(MOCK_MODEL_PREFIX))
    return {"error": fact["error"], "has_prefix": fact["truthy"]}, exc


def _raise_selected(outcome: dict[str, Any],
                    errors: dict[str, BaseException | None]) -> None:
    # metering-check: a tampered error_source echoed raw
    # (secret included); only known sources name a probe.
    from src.common.billing_value import METERING_ERROR_SOURCES

    # billing-check-c: evil __bool__ source crashed/echoed;
    # exact known source only, checked before truthiness.
    # metering-check-c: shadow error_source field/word
    # swallowed the probe error entirely.
    from src.common.billing_value import (
        metering_outcome_word, metering_shadow_fields)

    fields = metering_shadow_fields(outcome, ("error_source",))
    source = metering_outcome_word(
        fields.get("error_source") if fields else None,
        tuple(METERING_ERROR_SOURCES)) \
        if fields and fields.get("error_source") is not None \
        else None
    if fields is None or \
            (fields.get("error_source") is not None
             and source is None):
        raise RuntimeError("cost metering probe failed")
    if source is not None:
        if True:
            exc = errors.get(source)
            if exc is not None:
                raise exc
        raise RuntimeError("cost metering probe failed")


def mock_metering_enabled() -> bool:
    outcome = _judge("mock_enabled",
                     {"env_raw": os.environ.get(MOCK_ENV)})
    from src.common.billing_value import metering_shadow_fields

    fields = metering_shadow_fields(outcome, ("enabled",))
    return bool(fields) and fields.get("enabled") is True


def record_mock_usage(
    *,
    bot_id: str,
    tokens_in: int,
    tokens_out: int,
    model: str = "mock-provider",
) -> dict[str, Any]:
    """记一条 mock 用量（默认关；开启才写账本，模型名强制 mock: 前缀）。

    billing-check: container bot/model stringified (secret
    included) toward the ledger write / crashed prefix
    concatenation; identity judged first, garbage refused
    neutrally before any write."""
    from src.common.billing_value import judged_billing_identity

    judged_bot = judged_billing_identity(bot_id)
    judged_model = judged_billing_identity(model)
    if judged_bot is None or judged_model is None:
        raise ValueError("bot_id/model 身份不合法")
    bot_id, model = judged_bot, judged_model
    tin_fact, _v, tin_exc = _probe(lambda: tokens_in < 0)
    tout_fact: dict[str, Any] | None = None
    tout_exc: BaseException | None = None
    if not tin_fact["error"] and not tin_fact["truthy"]:
        tout_fact, _v, tout_exc = _probe(lambda: tokens_out < 0)
    model_fact, model_exc = _prefix_probe(model)
    outcome = _judge("record_gate", {
        "env_raw": os.environ.get(MOCK_ENV),
        "tin_cmp": tin_fact,
        "tout_cmp": tout_fact,
        "model": model_fact,
    })
    _raise_selected(outcome, {"tin_cmp": tin_exc, "tout_cmp": tout_exc,
                              "model": model_exc})
    # metering-check: unknown tampered failure wrote anyway.
    from src.common.billing_value import metering_gate_failure

    failure = metering_gate_failure(outcome)
    if failure == "disabled":
        raise PermissionError(
            "mock 计量未开启（JARVIS_MOCK_METERING=1 才允许写入 mock 用量）"
        )
    if failure == "negative":
        raise ValueError("token 数不能为负")
    # metering-check: bool/float/huge tokens wrote mock
    # usage (True->1, 1.9->1, 10**18 as-is); judged first.
    from src.common.billing_value import judged_metering_tokens

    judged_in = judged_metering_tokens(tokens_in)
    judged_out = judged_metering_tokens(tokens_out)
    if judged_in is None or judged_out is None:
        raise ValueError("token 数不合法")
    tokens_in, tokens_out = judged_in, judged_out
    # billing-check-c: evil-eq prefix_action forged "keep",
    # leaving mock usage unlabelled; exact kind only.
    # metering-check-c: shadow prefix_action field/word
    # double-prefixed an already-mock model.
    from src.common.billing_value import (
        metering_outcome_word, metering_shadow_fields)

    gate_fields = metering_shadow_fields(
        outcome, ("prefix_action",)) or {}
    prefix_action = metering_outcome_word(
        gate_fields.get("prefix_action"), ("keep", "prepend"))
    mock_model = model if prefix_action == "keep" \
        else MOCK_MODEL_PREFIX + model
    actor = str(bot_id)
    key_owner = str(bot_id)

    def _int_probe(value: Any) -> tuple[dict[str, Any],
                                        BaseException | None]:
        try:
            return {"error": False, "value": str(int(value))}, None
        except Exception as exc:  # noqa: BLE001 - outcome is the fact
            return {"error": True, "value": "0"}, exc

    tin_int, tin_int_exc = _int_probe(tokens_in)
    tout_int, tout_int_exc = _int_probe(tokens_out)
    tokens = _judge("record_tokens",
                    {"tin_int": tin_int, "tout_int": tout_int})
    _raise_selected(tokens, {"tin_int": tin_int_exc,
                             "tout_int": tout_int_exc})
    # metering-check: tampered tokens verdict (negative/
    # huge/container) wrote or crashed int(); judged, and
    # must match the judged input counts.
    from src.common.billing_value import (
        judged_metering_verdict_tokens, metering_gate_failure)

    metering_gate_failure(tokens)
    from src.common.billing_value import metering_shadow_fields

    token_fields = metering_shadow_fields(
        tokens, ("tokens_in", "tokens_out"))
    if token_fields is None:
        raise RuntimeError("cost metering verdict malformed")
    verdict_in = judged_metering_verdict_tokens(
        token_fields.get("tokens_in"))
    verdict_out = judged_metering_verdict_tokens(
        token_fields.get("tokens_out"))
    if verdict_in != tokens_in or verdict_out != tokens_out:
        raise RuntimeError("cost metering verdict malformed")
    from src.gateway.account_usage import _default_space_resolver, record_usage

    session_id = f"workbench-{bot_id}"
    correlation_id = f"mock-metering:{uuid4()}"
    # metering-check-b: resolver garbage/secret container
    # rode into the ledger; judged space or global bucket.
    from src.common.billing_value import judged_billing_space

    space_id = judged_billing_space(
        _default_space_resolver(str(bot_id))) or "global_legacy"
    ok = record_usage(
        actor=actor,
        key_owner=key_owner,
        model=mock_model,
        tokens_in=verdict_in,
        tokens_out=verdict_out,
        session_id=session_id,
        correlation_id=correlation_id,
        estimated=True,
        space_id=space_id,
    )
    return {
        "mock": True,
        # metering-check-b: evil __bool__ forged recorded.
        "recorded": ok is True,
        "bot_id": str(bot_id),
        "model": mock_model,
        "tokens_in": verdict_in,
        "tokens_out": verdict_out,
        "note": "mock 计量（非真实模型调用）；费用未知价，不计入真实花费",
    }


def _estimate(model: str, tokens_in: int, tokens_out: int, price_table: dict[str, float] | None):
    from src.ai.economy import BillingEngine
    from src.gateway.account_usage import _price_table

    table = price_table if price_table is not None else _price_table([model])
    return BillingEngine(table).estimate_cost(model, tokens_in, tokens_out)


def savings_estimate(
    *,
    tokens_in: int,
    tokens_out: int,
    actual_model: str,
    baseline_model: str,
    price_table: dict[str, float] | None = None,
) -> dict[str, Any]:
    """节省对比（与 E2 成本对比 310 对齐）：实际模型 vs 基线模型同量试算。

    任一模型价格未知 → savings 为 None + 未知价，绝不报 0。
    """
    # savings-check: bool/huge/container tokens never price.
    from src.common.savings_value import savings_tokens

    tokens_in = savings_tokens(tokens_in)
    tokens_out = savings_tokens(tokens_out)
    # billing-check-c: secret/container/huge model identities
    # echoed raw in the reply and unknown list; judged first.
    from src.common.billing_value import judged_billing_identity

    judged_actual = judged_billing_identity(actual_model)
    judged_baseline = judged_billing_identity(baseline_model)
    if judged_actual is None or judged_baseline is None:
        raise ValueError("model 身份不合法")
    actual_model, baseline_model = judged_actual, judged_baseline
    actual = _estimate(actual_model, tokens_in, tokens_out, price_table)
    baseline = _estimate(baseline_model, tokens_in, tokens_out, price_table)

    def _cost_fact(cost: Any) -> tuple[dict[str, Any],
                                       BaseException | None]:
        if cost is None:
            return {"is_none": True,
                    "float_probe": {"error": False, "repr": "0"}}, None
        try:
            return {"is_none": False,
                    "float_probe": {"error": False,
                                    "repr": repr(float(cost))}}, None
        except Exception as exc:  # noqa: BLE001 - outcome is the fact
            return {"is_none": False,
                    "float_probe": {"error": True, "repr": "0"}}, exc

    actual_fact, actual_exc = _cost_fact(actual)
    baseline_fact, baseline_exc = _cost_fact(baseline)
    actual_model_fact, actual_model_exc = _prefix_probe(actual_model)
    baseline_model_fact, baseline_model_exc = _prefix_probe(baseline_model)
    outcome = _judge("savings", {
        "actual": actual_fact,
        "baseline": baseline_fact,
        "actual_model": actual_model_fact,
        "baseline_model": baseline_model_fact,
    })
    _raise_selected(outcome, {
        "actual_float": actual_exc, "baseline_float": baseline_exc,
        "actual_model": actual_model_exc,
        "baseline_model": baseline_model_exc})
    # metering-check-c: shadow outcome fields hid mock/
    # unknown/costs; savings inconsistent with its own
    # costs or unknown models rode raw.
    from src.common.billing_value import (
        metering_outcome_word, metering_shadow_fields,
        reconcile_metering_savings)
    from src.common.savings_value import judged_savings

    fields = metering_shadow_fields(outcome, (
        "mock", "unknown_actual", "unknown_baseline",
        "actual_cost", "baseline_cost", "savings",
        "pricing_status", "message_kind")) or {}
    unknown = []
    if fields.get("unknown_actual") is True:
        unknown.append(actual_model)
    if fields.get("unknown_baseline") is True:
        unknown.append(baseline_model)
    actual_cost = judged_savings(fields.get("actual_cost"))
    baseline_cost = judged_savings(fields.get("baseline_cost"))
    from src.common.billing_value import judged_pricing_status

    savings, pricing_status = reconcile_metering_savings(
        unknown, actual_cost, baseline_cost,
        judged_pricing_status(fields.get("pricing_status"))
        if metering_outcome_word(
            fields.get("pricing_status"),
            ("priced", "unknown_price")) else "unknown_price")
    message_kind = metering_outcome_word(
        fields.get("message_kind"), ("unknown", "empty"))
    return {
        "mock": fields.get("mock") is True,
        "actual_model": actual_model,
        "baseline_model": baseline_model,
        "actual_cost": actual_cost,
        "baseline_cost": baseline_cost,
        "savings": savings,
        "pricing_status": pricing_status,
        "unknown_models": unknown,
        "message": "未知价：价格表没有该模型，节省无法计算（不报 0）"
        if message_kind == "unknown"
        else "",
    }


def cap_fuse_check(bot_id: str) -> dict[str, Any]:
    """额度上限熔断判定（与聊天热路径 bot_cap_status 同一口径）。"""
    # metering-check: container/huge bot_id stringified
    # (secret included) into the reply and status lookup.
    from src.common.billing_value import judged_billing_identity

    judged_bot = judged_billing_identity(bot_id)
    if judged_bot is None:
        raise ValueError("bot_id 身份不合法")
    bot_id = judged_bot
    from src.gateway.a2a import bot_cap_status

    status = bot_cap_status(bot_id)
    if type(status) is not dict:
        status = {}
    # metering-check-c: shadow status fields hid capped/
    # cost (cap read uncapped); exact+shadow conflict
    # fails closed capped, amounts unknown.
    from src.common.billing_value import metering_shadow_fields

    status_fields = metering_shadow_fields(status, (
        "capped", "warning", "cap_usd", "cost",
        "cost_complete", "unknown_models", "usage_ratio"))
    status_conflict = status_fields is None
    if status_conflict:
        status_fields = {}
    errors: dict[str, BaseException | None] = {}
    params: dict[str, Any] = {}
    values: dict[str, Any] = {}

    try:
        bot_id_text: str | None = str(bot_id)
        params["bot_id"] = {"get_error": False, "truthy": False,
                            "truthy_error": False}
    except Exception as exc:  # noqa: BLE001 - outcome is the fact
        bot_id_text = None
        params["bot_id"] = {"get_error": True, "truthy": False,
                            "truthy_error": False}
        errors["bot_id_get"] = exc

    def _field(name: str, key: str, needs_truthy: bool) -> None:
        try:
            value = status_fields.get(key)
        except Exception as exc:  # noqa: BLE001 - outcome is the fact
            params[name] = {"get_error": True, "truthy": False,
                            "truthy_error": False}
            errors[f"{name}_get"] = exc
            values[name] = None
            return
        values[name] = value
        truthy = False
        truthy_error = False
        if needs_truthy:
            # metering-check: "false"/1 read capped/warning/
            # complete; only true True counts, unknown models
            # only a judged non-empty list.
            if name == "unknown_models":
                from src.common.billing_value import (
                    judged_metering_models)

                values[name] = judged_metering_models(value)
                truthy = bool(values[name])
            else:
                from src.common.billing_value import (
                    judged_metering_flag)

                truthy = judged_metering_flag(value)
        params[name] = {"get_error": False, "truthy": truthy,
                        "truthy_error": truthy_error}

    _field("capped", "capped", True)
    _field("warning", "warning", True)
    _field("cap_usd", "cap_usd", False)
    _field("cost", "cost", False)
    _field("cost_complete", "cost_complete", False)
    _field("unknown_models", "unknown_models", True)
    _field("usage_ratio", "usage_ratio", False)
    _field("cost_complete_again", "cost_complete", True)
    outcome = _judge("cap_fuse", params)
    _raise_selected(outcome, errors)
    # metering-check-c: shadow outcome fields/words hid
    # capped/warning/unknown/note; cost>=cap read
    # uncapped and a lying ratio rode raw.
    from src.common.billing_value import (
        judged_metering_amount, judged_metering_flag,
        metering_outcome_word, metering_shadow_fields,
        reconcile_metering_cap)

    fields = metering_shadow_fields(outcome, (
        "capped", "warning", "unknown_source",
        "note_kind")) or {}
    cap = judged_metering_amount(values["cap_usd"])
    cost = judged_metering_amount(values["cost"])
    unknown = values["unknown_models"] \
        if metering_outcome_word(
            fields.get("unknown_source"),
            ("status", "empty")) == "status" \
        or values["unknown_models"] else []
    view = reconcile_metering_cap(
        fields.get("capped") is True or status_conflict,
        fields.get("warning") is True,
        cap, cost,
        judged_metering_flag(values["cost_complete"]),
        unknown)
    note_kind = metering_outcome_word(
        fields.get("note_kind"), ("unpriced", "empty"))
    return {
        "bot_id": bot_id_text,
        "capped": view["capped"],
        "warning": view["warning"],
        "cap_usd": cap,
        "cost": cost,
        "cost_complete": view["cost_complete"],
        "unknown_models": unknown,
        "usage_ratio": view["usage_ratio"],
        "note": (
            "未定价模型只统计用量、不参与预算拦截（费用未知，既不按 0 元放行，"
            "也不因缺价拒绝）"
            if note_kind == "unpriced"
            else ""
        ),
    }
