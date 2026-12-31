"""
Economy layer for Jarvis AI OS (MASTER-SPEC 74-76).

§74 Resource Kernel (quotas)  - hard resource quotas live in src.kernels.resource.
§75 Budget Engine          - reserve / consume / release, with block/unblock freeze.
§76 Billing Engine         - per-model token cost accounting + usage reports.

Judgement sole authority is the dual-engine TS core
``sidecar/src/economy-billing.ts`` (IPC ``economy.billing``,
global_legacy bucket, dual-engine 104th batch A): budget
reservation/freeze verdicts, billing pricing (cache-ratio
prefix table, dict/float price forms, unknown price is
None never zero), usage-report rounding/totals and the
EconomyEngine execute flow all judge there; the former
Python judgement in this module was deleted. This module
is the adapter: reservation table, usage aggregates,
price table and model names stay Python single truth;
only typed facts cross IPC (numeric conversion outcomes,
cache-prefix hit booleans, price-entry numbers,
aggregate-row numbers), and model names, reservation ids
and message text refill locally. Core unavailable fails
closed (sidecar-unavailable errors keep their type so the
gateway can answer an honest 503; anything else is a
RuntimeError): no fabricated cost, no zero-price fallback,
no Python fallback judgement.

NO FAKE AI: all arithmetic is real; reservations are real; rejections are real.
"""

from __future__ import annotations

import math
import uuid
from typing import Any

from .observability import observe
from src.common.ledger_value import (
    ledger_batch_rows_or_none,
    ledger_count_or_none,
    ledger_flag_or_none,
    ledger_index_or_none,
    ledger_money_or_none,
    ledger_pricing_status_or_none,
)

# Pricing entry: a float means "cost per 1K tokens (input+output)"; a dict
# {"input": x, "output": y} gives separate input/output prices per 1K tokens.
PriceEntry = float | dict[str, float]
PriceTable = dict[str, PriceEntry]


def _encode_number(value: float) -> dict[str, Any]:
    if math.isnan(value):
        return {"status": "ok", "value": "nan"}
    if math.isinf(value):
        return {"status": "ok", "value": "inf" if value > 0 else "-inf"}
    if value == 0 and math.copysign(1.0, value) < 0:
        return {"status": "ok", "value": "-0"}
    return {"status": "ok", "value": value}


def _decode_number(fact: Any) -> float:
    from src.common.budget_value import decoded_number_or_none

    value = decoded_number_or_none(fact)
    if value is None:
        raise RuntimeError("economy billing core verdict invalid")
    return value


def _num_fact(value: Any) -> dict[str, Any]:
    """Typed fact for a value Python arithmetic would judge
    directly: numbers carry their float value, None and
    other types carry only their type name (the TS core
    refuses them with the old TypeError shape; Decimal /
    Fraction / str amounts are a registered tightening).
    Exact types only and type names allowlisted: an evil
    int subclass hook forged the fact and a secret-named
    class rode IPC as its type name (economy-check-b)."""
    if type(value) is bool:
        return {"status": "other", "type_name": "bool"}
    if type(value) in (int, float):
        try:
            return _encode_number(float(value))
        except OverflowError:
            return {"status": "error", "exc": "OverflowError",
                    "message": "invalid numeric value"}
    if value is None:
        return {"status": "none", "type_name": "NoneType"}
    from src.common.economy_value import fact_type_name
    return {"status": "other",
            "type_name": fact_type_name(type(value).__name__)}


def _convertible(value: Any) -> bool:
    """Exact conversion inputs only; subclass hooks never run."""
    from decimal import Decimal
    from fractions import Fraction
    return type(value) in (int, float, str, bool,
                           Decimal, Fraction)


def _float_fact(value: Any) -> dict[str, Any]:
    """float() conversion outcome as a fact (fact extraction,
    not judgement): the TS core decides when the conversion
    error fires, the adapter re-raises it verbatim."""
    if not _convertible(value):
        return {"status": "error", "exc": "TypeError",
                "message": "invalid numeric value"}
    try:
        return _encode_number(float(value))
    except Exception as exc:  # noqa: BLE001 - captured as fact
        # Conversion errors echo the input verbatim
        # (float("api_key=...")); only the type crosses.
        return {"status": "error", "exc": type(exc).__name__,
                "message": "invalid numeric value"}


def _int_fact(value: Any) -> dict[str, Any]:
    if not _convertible(value):
        return {"status": "error", "exc": "TypeError",
                "message": "invalid numeric value"}
    try:
        return _encode_number(float(int(value)))
    except Exception as exc:  # noqa: BLE001 - captured as fact
        return {"status": "error", "exc": type(exc).__name__,
                "message": "invalid numeric value"}


def _cache_fact(value: Any) -> dict[str, Any]:
    # Old clamp input: max(0, int(cache or 0)); the clamp
    # itself judges in the TS core.
    if value is not None and not _convertible(value):
        return {"status": "error", "exc": "TypeError",
                "message": "invalid numeric value"}
    try:
        return _encode_number(float(int(value or 0)))
    except Exception as exc:  # noqa: BLE001 - captured as fact
        return {"status": "error", "exc": type(exc).__name__,
                "message": "invalid numeric value"}


_EXC_TYPES = {
    "TypeError": TypeError,
    "ValueError": ValueError,
    "OverflowError": OverflowError,
}


def _raise_fact(fact: dict[str, Any]) -> None:
    # Facts are adapter-generated; a tampered fact message
    # is never echoed (secret ride, economy-check-b).
    from src.common.economy_value import verdict_field
    exc = verdict_field(fact, "exc")
    exc_type = _EXC_TYPES.get(
        exc if type(exc) is str else "", TypeError)
    raise exc_type("invalid numeric value")


def _call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.economy_billing import (
        GLOBAL_SPACE,
        default_client,
    )

    try:
        result = default_client().call(method, GLOBAL_SPACE, params)
    except Exception as exc:  # core unavailable: fail closed
        # Sidecar-unavailable truth keeps its type: the gateway's
        # global handler maps SidecarError /
        # SidecarUnavailableError to an honest 503
        # sidecar_unavailable, but wrapping them in RuntimeError
        # here bypassed it -- GET /v1/owner/usage (usage_summary
        # -> ledger_report -> this call) stayed 500 while every
        # other sidecar-dependent endpoint degraded to 503
        # (2026-12-23 live E2E run2 residual). Still fail
        # closed: no fabricated cost either way.
        from src.dual_engine.computer import (
            SidecarUnavailableError,
        )
        from src.dual_engine.protocol import SidecarError

        if isinstance(exc, (SidecarError, SidecarUnavailableError)):
            raise
        raise RuntimeError(
            "economy billing core unavailable: "
            f"{type(exc).__name__}") from exc
    if type(result) is not dict:
        raise RuntimeError("economy billing core verdict invalid")
    return result


def _raise_verdict_error(
    verdict: dict[str, Any], facts: dict[str, dict[str, Any]],
) -> None:
    from src.common.economy_value import (
        _CONFLICT, _MISSING, fact_type_name, verdict_field)
    error = verdict_field(verdict, "error")
    if error is _CONFLICT:
        raise RuntimeError("economy billing core verdict invalid")
    if error is _MISSING or not error:
        return
    if type(error) is not dict:
        raise RuntimeError("economy billing core verdict invalid")
    code = verdict_field(error, "code")
    if type(code) is str:
        import unicodedata
        code = unicodedata.normalize("NFKC", code).strip()
    type_name = fact_type_name(verdict_field(error, "type_name"))
    if code == "total_negative":
        raise ValueError("budget total must be >= 0")
    if code == "total_finite":
        raise ValueError("budget total must be finite")
    if code == "total_type":
        raise TypeError(
            "'<' not supported between instances of "
            f"'{type_name}' and 'int'")
    if code == "amount_type":
        raise TypeError(
            "'<=' not supported between instances of "
            f"'{type_name}' and 'int'")
    if code == "tokens_out_type":
        if verdict_field(error, "form") == "dict":
            raise TypeError(
                "unsupported operand type(s) for /: "
                f"'{type_name}' and 'float'")
        raise TypeError(
            "unsupported operand type(s) for +: 'int' and "
            f"'{type_name}'")
    if code == "agg_type":
        raise TypeError(
            "unsupported operand type(s) for +: 'float' and "
            f"'{type_name}'")
    if code == "fact_error":
        field = verdict_field(error, "field")
        fact = facts.get(field) if type(field) is str else None
        if type(fact) is not dict:
            raise RuntimeError(
                "economy billing core verdict invalid")
        _raise_fact(fact)
    raise RuntimeError("economy billing core refused")


class BudgetEngine:
    """§75 Budget Engine - two-phase reservation + block freeze.

    Invariant: remaining() == total - consumed. Reserved money is "promised" but
    not yet charged, so reserve() does NOT change remaining(); only consume() does.
    Verdicts judge in the TS economy core; the reservation
    table stays here.
    """

    def __init__(self, total: float):
        verdict = _call("budget_init", {"total": _num_fact(total)})
        _raise_verdict_error(verdict, {})
        from src.common.economy_value import verdict_field
        judged_total = _decode_number(
            verdict_field(verdict, "total"))
        # A fabricated verdict total beside the requested
        # total silently re-budgeted the engine.
        if type(total) in (int, float) and (
                not math.isfinite(total)
                or judged_total != float(total) + 0.0):
            raise RuntimeError(
                "economy billing core verdict malformed")
        self._total = judged_total + 0.0
        self._consumed = 0.0
        self._reserved: dict[str, float] = {}
        self._blocked = False

    def _state(self):
        from src.common.economy_value import (
            blocked_flag, budget_state_or_none)
        state = budget_state_or_none(
            self._total, self._consumed, self._reserved)
        if state is None:
            raise RuntimeError("budget state malformed")
        total, consumed, reserved = state
        return total, consumed, reserved, blocked_flag(
            self._blocked)

    def _report(self) -> dict[str, Any]:
        total, consumed, reserved, blocked = self._state()
        verdict = _call("budget_report", {
            "total": _encode_number(total),
            "consumed": _encode_number(consumed),
            "reserved_values": [
                _encode_number(v) for v in reserved.values()],
            "blocked": blocked,
        })
        return self._judged_report(
            verdict, total, consumed, reserved, blocked)

    @staticmethod
    def _judged_report(verdict, total, consumed, reserved,
                       blocked):
        from src.common.economy_value import budget_report_or_none
        judged = budget_report_or_none(
            verdict, total, consumed, reserved, blocked)
        if judged is None:
            raise RuntimeError(
                "economy billing core verdict malformed")
        return judged

    # --- reservation lifecycle ------------------------------------------------
    @observe("budget.reserve")
    def reserve(self, amount: float) -> str | None:
        """Hold `amount` of budget. Returns a reservation id, or None if refused.

        Refused when: engine is blocked, amount is not positive, or there is not
        enough free budget (total - consumed - reserved_sum).
        """
        total, consumed, reserved, blocked = self._state()
        if blocked:
            return None
        verdict = _call("budget_reserve", {
            "blocked": blocked,
            "amount": _num_fact(amount),
            "total": _encode_number(total),
            "consumed": _encode_number(consumed),
            "reserved_values": [
                _encode_number(v) for v in reserved.values()],
        })
        _raise_verdict_error(verdict, {})
        from src.common.budget_value import (
            amount_or_none, verdict_accepted)
        judged = amount_or_none(amount)
        if not verdict_accepted(verdict) or judged is None:
            return None
        rid = f"res-{uuid.uuid4().hex[:12]}"
        reserved[rid] = judged
        self._reserved = reserved
        return rid

    def consume(self, reservation_id: str) -> bool:
        """Convert a reservation into a real charge. Returns True on success."""
        from src.common.budget_value import (
            reservation_id_or_none, verdict_accepted)
        rid = reservation_id_or_none(reservation_id)
        try:
            _t, consumed, reserved, blocked = self._state()
        except RuntimeError:
            return False
        if blocked:
            return False
        verdict = _call("budget_consume", {
            "exists": rid is not None and rid in reserved,
            "blocked": blocked,
        })
        if not verdict_accepted(verdict) or rid not in reserved:
            return False
        amount = reserved.pop(rid)
        self._reserved = reserved
        self._consumed = consumed + amount
        return True

    def release(self, reservation_id: str) -> bool:
        """Cancel a reservation, returning the held money. True if it existed."""
        from src.common.budget_value import (
            reservation_id_or_none, verdict_accepted)
        rid = reservation_id_or_none(reservation_id)
        try:
            _t, _c, reserved, _b = self._state()
        except RuntimeError:
            return False
        verdict = _call("budget_release", {
            "exists": rid is not None and rid in reserved,
        })
        if not verdict_accepted(verdict) or rid not in reserved:
            return False
        del reserved[rid]
        self._reserved = reserved
        return True

    # --- freeze ----------------------------------------------------------------
    def block(self) -> None:
        """Freeze all consumption (reserve/consume refused until unblock)."""
        self._blocked = True

    def unblock(self) -> None:
        self._blocked = False

    @property
    def blocked(self) -> bool:
        from src.common.economy_value import blocked_flag
        return blocked_flag(self._blocked)

    # --- queries ---------------------------------------------------------------
    def remaining(self) -> float:
        """Money not yet charged (reserved money is still available to charge)."""
        return self._report()["remaining"]

    def reserved_total(self) -> float:
        verdict = self._report()
        if not verdict["reserved_count"]:
            return 0  # old sum([]) is int 0
        return verdict["reserved"]

    def usage_report(self) -> dict[str, float]:
        verdict = self._report()
        return {
            "total": verdict["total"],
            "reserved": (
                verdict["reserved"]
                if verdict["reserved_count"] else 0),
            "consumed": verdict["consumed"],
            "remaining": verdict["remaining"],
            "blocked": verdict["blocked"],
        }


class BillingEngine:
    """§76 Billing Engine - per-model token cost accounting.

    Pricing arithmetic: cost = (tokens_in + tokens_out) / 1000 * price_per_1k for
    the simple float form, and input/output split for the dict form.

    未知价格模型**不按 0 元入账**：成本返回 ``None``，报表里明确标记
    ``pricing_status="unknown"`` / ``暂无价格``，并且 ``total_cost`` 只汇总
    已知模型；``total_cost_complete=False`` 告诉调用方"这个合计不是全部"。
    token 用量仍然照记（用量是真实的，只是价格未知）。
    Pricing judgement lives in the TS economy core; the
    price table, usage aggregates and model names stay here.
    """

    UNKNOWN_COST_MESSAGE = "该模型暂无价格数据，未计入成本"

    #: Cache-ratio prefix strings, mirrored for fact
    #: extraction only (which prefixes the model name hits);
    #: the ratios and first-hit judgement live in the TS
    #: core, pinned equal by tests (contract mirror).
    _CACHE_PREFIXES = (
        "deepseek-v4-pro",
        "deepseek",
        "gpt-4o",
        "gpt-4.1",
        "grok",
        "claude",
        "kimi",
        "moonshot",
    )

    def __init__(self, price_table: PriceTable):
        from src.common.usage_value import price_table_or_none
        clean = price_table_or_none(price_table)
        if clean is None:
            raise ValueError("invalid price table")
        self._price_table: PriceTable = clean
        self._usage: dict[str, dict[str, float]] = {}

    @classmethod
    def _prefix_hits(cls, model: Any) -> list[bool]:
        from src.common.usage_value import usage_model_or_none
        clean = usage_model_or_none(model)
        if clean is None:
            raise ValueError("invalid model")
        name = clean.lower()
        return [name.startswith(prefix) for prefix in cls._CACHE_PREFIXES]

    @classmethod
    def cache_ratios(cls, model: str) -> tuple[float, float]:
        """按模型名前缀给 (缓存读比率, 缓存写比率)；价格表 dict 形可
        用 ``cached_input`` / ``cache_write`` 显式覆盖（见 ``_price``）。
        Ratio judgement in the TS economy core."""
        verdict = _call("cache_ratios", {
            "prefix_hits": cls._prefix_hits(model),
        })
        from src.common.economy_value import (
            cache_ratio_or_none, verdict_field)
        read = cache_ratio_or_none(
            verdict_field(verdict, "read_ratio"))
        write = cache_ratio_or_none(
            verdict_field(verdict, "write_ratio"))
        if read is None or write is None:
            raise RuntimeError(
                "economy billing core verdict malformed")
        return read, write

    def _price_params(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        cache_read: int = 0,
        cache_write: int = 0,
    ):
        from src.common.usage_value import usage_model_or_none
        clean_model = usage_model_or_none(model)
        if clean_model is None:
            raise ValueError("invalid model")
        model = clean_model
        from src.common.usage_value import price_table_or_none
        table = price_table_or_none(self._price_table)
        if table is None:
            raise RuntimeError("price table malformed")
        entry = table.get(model)
        facts: dict[str, dict[str, Any]] = {
            "cache_read": _cache_fact(cache_read),
            "cache_write": _cache_fact(cache_write),
            "tokens_in": _int_fact(tokens_in),
        }
        params: dict[str, Any] = {
            "prefix_hits": self._prefix_hits(model),
            "tokens_in": facts["tokens_in"],
            "tokens_out": _num_fact(tokens_out),
            "cache_read": facts["cache_read"],
            "cache_write": facts["cache_write"],
        }
        if entry is None:
            params["entry_kind"] = "missing"
        elif isinstance(entry, dict):
            params["entry_kind"] = "dict"
            cells: dict[str, Any] = {}
            for field in ("input", "output", "cached_input", "cache_write"):
                if field in entry:
                    fact = _float_fact(entry[field])
                    facts[f"entry_{field}"] = fact
                    cells[field] = {"present": True, "fact": fact}
                else:
                    cells[field] = {"present": False}
            params["entry"] = cells
        else:
            params["entry_kind"] = "number"
            facts["entry"] = _float_fact(entry)
            params["entry"] = facts["entry"]
        return params, facts

    def _price_verdict(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        cache_read: int = 0,
        cache_write: int = 0,
    ) -> dict[str, Any]:
        params, facts = self._price_params(
            model, tokens_in, tokens_out, cache_read, cache_write)
        verdict = _call("price", params)
        _raise_verdict_error(verdict, facts)
        verdict["_facts"] = facts
        return verdict

    def estimate_costs(self, rows) -> list[float | None]:
        """Batch estimate_cost: one TS core call for many
        (model, tokens_in, tokens_out, cache_read,
        cache_write) rows, same verdicts in row order.
        Ledger reports price thousands of rows; per-row IPC
        would make the report latency linear in spawns."""
        clean_rows = ledger_batch_rows_or_none(rows)
        if clean_rows is None:
            raise ValueError("invalid ledger batch rows")
        from src.common.usage_value import usage_model_or_none
        params_rows = []
        facts_rows = []
        for model, tokens_in, tokens_out, cache_read, cache_write in clean_rows:
            if usage_model_or_none(model) is None:
                raise ValueError("invalid model")
            params, facts = self._price_params(
                model, tokens_in, tokens_out, cache_read, cache_write)
            params_rows.append(params)
            facts_rows.append(facts)
        verdict = _call("price_batch", {"rows": params_rows})
        from src.common.economy_value import verdict_field
        rows = verdict_field(verdict, "rows")
        if type(rows) is not list or len(rows) != len(facts_rows):
            raise RuntimeError("economy billing core verdict malformed")
        costs: list[float | None] = []
        for row_verdict, facts in zip(rows, facts_rows, strict=True):
            if type(row_verdict) is not dict:
                raise RuntimeError("economy billing core verdict malformed")
            _raise_verdict_error(row_verdict, facts)
            judged_row = self._judged_price(row_verdict)
            costs.append(judged_row["cost"])
        return costs

    def _price(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        cache_read: int = 0,
        cache_write: int = 0,
    ):
        verdict = self._price_verdict(
            model, tokens_in, tokens_out, cache_read, cache_write)
        judged = self._judged_price(verdict)
        if judged["unknown"]:
            return None, True
        return judged["cost"], False

    @staticmethod
    def _judged_price(verdict):
        from src.common.economy_value import (
            economy_money_or_none, price_verdict_or_none)
        judged = price_verdict_or_none(verdict)
        if judged is None:
            raise RuntimeError(
                "economy billing core verdict malformed")
        from src.common.economy_value import (
            _MISSING, verdict_field)
        raw_cost = verdict_field(verdict, "cost")
        if judged["unknown"]:
            if raw_cost is not _MISSING and raw_cost is not None:
                raise RuntimeError(
                    "economy billing core verdict malformed")
            judged["cost"] = None
            return judged
        try:
            cost = _decode_number(raw_cost)
        except (TypeError, ValueError):
            raise RuntimeError(
                "economy billing core verdict malformed"
            ) from None
        if economy_money_or_none(cost) is None:
            raise RuntimeError(
                "economy billing core verdict malformed")
        judged["cost"] = cost + 0.0
        return judged

    def estimate_cost(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        cache_read: int = 0,
        cache_write: int = 0,
    ) -> float | None:
        """Pure cost estimate - no accounting side effects.

        未知价格返回 ``None``（**不是 0.0**）：0 元会被误读成"免费"。
        """
        cost, _ = self._price(model, tokens_in, tokens_out, cache_read, cache_write)
        return cost

    def ledger_report(self, rows) -> dict[str, object]:
        """Price + aggregate + report many usage rows in one
        TS core call (ledger reports; same verdicts and
        float accumulation order as per-row record_usage
        replay, model names stay local as identity indices).
        Rows are (model, tokens_in, tokens_out[, cache_read,
        cache_write])."""
        clean_rows = ledger_batch_rows_or_none(rows)
        if clean_rows is None:
            raise ValueError("invalid ledger batch rows")
        from src.common.economy_value import (
            _CONFLICT, _MISSING, report_totals_consistent,
            verdict_field)
        from src.common.usage_value import usage_model_or_none
        identities: dict[str, int] = {}
        models: list[str] = []
        params_rows = []
        facts_rows = []
        for model, tokens_in, tokens_out, cache_read, cache_write in clean_rows:
            # Shadow model spellings are one identity, never
            # a second ledger model beside the first.
            model = usage_model_or_none(model)
            if model is None:
                raise ValueError("invalid model")
            if model not in identities:
                identities[model] = len(models)
                models.append(model)
            params, facts = self._price_params(
                model, tokens_in, tokens_out, cache_read, cache_write)
            params_rows.append({
                "identity": identities[model],
                "price": params,
                "agg_tokens_in": _num_fact(tokens_in),
                "agg_tokens_out": _num_fact(tokens_out),
            })
            facts_rows.append(facts)
        verdict = _call("ledger_report", {"rows": params_rows})
        if type(verdict) is not dict:
            raise RuntimeError("economy billing core verdict malformed")
        error = verdict_field(verdict, "error")
        if error is _CONFLICT:
            raise RuntimeError("economy billing core verdict malformed")
        if error is not _MISSING and error:
            if type(error) is not dict:
                raise RuntimeError("economy billing core verdict malformed")
            row_index = ledger_index_or_none(
                verdict_field(error, "row"), len(facts_rows))
            if row_index is None:
                raise RuntimeError("economy billing core verdict malformed")
            _raise_verdict_error(verdict, facts_rows[row_index])
            raise RuntimeError("economy billing core verdict malformed")
        model_rows = verdict_field(verdict, "models")
        unknown_ids = verdict_field(verdict, "unknown_identities")
        model_count = ledger_count_or_none(
            verdict_field(verdict, "model_count"))
        known_count = ledger_count_or_none(
            verdict_field(verdict, "known_count"))
        complete = ledger_flag_or_none(
            verdict_field(verdict, "total_cost_complete"))
        total_cost = ledger_money_or_none(
            verdict_field(verdict, "total_cost"))
        if (type(model_rows) is not list
                or type(unknown_ids) is not list
                or model_count is None or known_count is None
                or complete is None or total_cost is None
                or len(model_rows) != len(models)):
            raise RuntimeError("economy billing core verdict malformed")
        try:
            total_tokens = _decode_number(
                verdict_field(verdict, "total_tokens"))
        except (TypeError, ValueError):
            raise RuntimeError(
                "economy billing core verdict malformed") from None
        if ledger_money_or_none(total_tokens) is None:
            raise RuntimeError("economy billing core verdict malformed")
        models_out: dict[str, dict[str, object]] = {}
        seen_identities: set = set()
        unknown_seen: set = set()
        cost_sum = 0.0
        token_sum = 0.0
        for row_verdict in model_rows:
            if type(row_verdict) is not dict:
                raise RuntimeError("economy billing core verdict malformed")
            identity = ledger_index_or_none(
                verdict_field(row_verdict, "identity"), len(models))
            unknown = ledger_flag_or_none(
                verdict_field(row_verdict, "unknown"))
            status = ledger_pricing_status_or_none(
                verdict_field(row_verdict, "pricing_status"))
            raw_cost = verdict_field(row_verdict, "cost")
            cost = ledger_money_or_none(raw_cost)
            if (identity is None or identity in seen_identities
                    or unknown is None or status is None
                    or status != ("unknown" if unknown else "priced")
                    or (unknown and raw_cost is not None)
                    or (not unknown and cost is None)):
                raise RuntimeError("economy billing core verdict malformed")
            seen_identities.add(identity)
            if unknown:
                unknown_seen.add(identity)
            else:
                cost_sum += cost
            try:
                tokens = {
                    field: _decode_number(
                        verdict_field(row_verdict, field))
                    for field in ("tokens_in", "tokens_out",
                                  "tokens_cache_read",
                                  "tokens_cache_write", "total_tokens")
                }
            except (TypeError, ValueError):
                raise RuntimeError(
                    "economy billing core verdict malformed") from None
            if any(ledger_money_or_none(v) is None
                   for v in tokens.values()):
                raise RuntimeError("economy billing core verdict malformed")
            tokens = {k: v + 0.0 for k, v in tokens.items()}
            if not math.isclose(
                    tokens["total_tokens"],
                    tokens["tokens_in"] + tokens["tokens_out"],
                    rel_tol=1e-9, abs_tol=1e-9):
                raise RuntimeError("economy billing core verdict malformed")
            token_sum += tokens["total_tokens"]
            models_out[models[identity]] = {
                **tokens,
                "cost": None if unknown else cost + 0.0,
                "pricing_status": status,
                "message": self.UNKNOWN_COST_MESSAGE if unknown else "",
            }
        unknown_models = []
        unknown_id_set = set()
        for index in unknown_ids:
            identity = ledger_index_or_none(index, len(models))
            if identity is None or identity in unknown_id_set:
                raise RuntimeError("economy billing core verdict malformed")
            unknown_id_set.add(identity)
            unknown_models.append(models[identity])
        # Fabricated counts/complete/totals beside the rows
        # rode the report whole (economy-check-b).  Row
        # costs are round6 each, the total round6 of the
        # unrounded sum: allow per-row rounding slack.
        if (unknown_id_set != unknown_seen
                or not report_totals_consistent(
                    model_count, known_count, complete,
                    len(unknown_seen), len(models))
                or not math.isclose(
                    total_tokens, token_sum,
                    rel_tol=1e-9, abs_tol=1e-9)
                or abs(total_cost - cost_sum)
                > 1e-6 * (len(models) + 1)):
            raise RuntimeError("economy billing core verdict malformed")
        return {
            "models": models_out,
            "total_tokens": total_tokens + 0.0 if model_count else 0,
            "total_cost": total_cost + 0.0 if known_count else 0,
            "total_cost_complete": complete,
            "unknown_models": unknown_models,
            "message": self.UNKNOWN_COST_MESSAGE if unknown_models else "",
            "model_count": model_count,
        }

    def has_price(self, model: str) -> bool:
        """Whether this model has a price entry."""
        from src.common.usage_value import (
            price_table_or_none, usage_model_or_none)
        # Same canonical identity estimate/record judge by:
        # a fullwidth model priced fine but has_price read
        # False beside it (economy-check-b).
        clean = usage_model_or_none(model)
        table = price_table_or_none(self._price_table)
        return clean is not None and table is not None \
            and clean in table

    @observe("billing.record_usage")
    def record_usage(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        cache_read: int = 0,
        cache_write: int = 0,
    ) -> dict[str, float | str | bool | None]:
        """Record one usage event, aggregate it, and return its cost breakdown."""
        from src.common.usage_value import (
            usage_aggregates_or_none, usage_model_or_none)
        clean_model = usage_model_or_none(model)
        if clean_model is None:
            raise ValueError("invalid model")
        model = clean_model
        if type(tokens_in) not in (int, float) \
                or type(tokens_out) not in (int, float):
            raise TypeError("invalid token count")
        # Tampered aggregate table judged whole before any
        # mutation: a secret/empty agg crashed mid-record
        # after pricing (economy-check-b).
        judged_rows = usage_aggregates_or_none(self._usage)
        if judged_rows is None:
            raise RuntimeError("usage aggregate malformed")
        usage = {name: dict(agg) for name, agg in judged_rows}
        verdict = self._price_verdict(
            model, tokens_in, tokens_out, cache_read, cache_write)
        judged = self._judged_price(verdict)
        unknown = judged["unknown"]
        cost = judged["cost"]
        facts = verdict.pop("_facts")
        agg = usage.setdefault(
            model,
            {
                "tokens_in": 0.0,
                "tokens_out": 0.0,
                "tokens_cache_read": 0.0,
                "tokens_cache_write": 0.0,
                "total_tokens": 0.0,
                "cost": 0.0,
                "unknown": 0.0,
            },
        )
        # Negative/non-finite counts never credit the ledger
        # (TS price verdict clamps the same way).  Exact
        # types checked above; -0.0 normalizes.
        agg["tokens_in"] += tokens_in + 0.0 if (
            math.isfinite(tokens_in) and tokens_in > 0) else 0
        agg["tokens_out"] += tokens_out + 0.0 if (
            math.isfinite(tokens_out) and tokens_out > 0) else 0
        # Cache clamps judged in the TS core; a deferred
        # conversion error fires here, in the old mutation
        # order (unknown-price path).
        if judged["cache_read"] is None:
            _raise_fact(facts["cache_read"])
        agg["tokens_cache_read"] += judged["cache_read"]
        if judged["cache_write"] is None:
            _raise_fact(facts["cache_write"])
        agg["tokens_cache_write"] += judged["cache_write"]
        agg["total_tokens"] = (
            agg["tokens_in"] + agg["tokens_out"])
        if unknown:
            agg["unknown"] = 1.0
        else:
            agg["cost"] += float(cost or 0.0)
        self._usage = usage

        return {
            "model": model,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "tokens_cache_read": judged["cache_read"],
            "tokens_cache_write": judged["cache_write"],
            # 未知价格明确返回 None，而不是 0.0
            "cost": None if unknown else cost,
            "unknown_model": unknown,
            "pricing_status": judged["pricing_status"],
            "message": self.UNKNOWN_COST_MESSAGE if unknown else "",
        }

    def usage_report(self) -> dict[str, object]:
        from src.common.usage_value import usage_aggregates_or_none
        rows = usage_aggregates_or_none(self._usage)
        if rows is None:
            raise RuntimeError("usage aggregate malformed")
        return self._report_from(rows)

    def _report_from(self, models) -> dict[str, object]:
        verdict = _call("usage_report", {
            "rows": [
                {
                    "cost": _num_fact(agg.get("cost")),
                    "total_tokens": _num_fact(agg.get("total_tokens")),
                    "unknown": bool(agg.get("unknown")),
                }
                for _model, agg in models
            ],
        })
        from src.common.economy_value import (
            report_totals_consistent, verdict_field)
        row_verdicts = verdict_field(verdict, "rows")
        unknown_indices = verdict_field(
            verdict, "unknown_indices")
        model_count = ledger_count_or_none(
            verdict_field(verdict, "model_count"))
        known_count = ledger_count_or_none(
            verdict_field(verdict, "known_count"))
        complete = ledger_flag_or_none(
            verdict_field(verdict, "total_cost_complete"))
        total_cost = ledger_money_or_none(
            verdict_field(verdict, "total_cost"))
        if (type(row_verdicts) is not list
                or len(row_verdicts) != len(models)
                or type(unknown_indices) is not list
                or model_count is None or known_count is None
                or complete is None or total_cost is None
                or model_count != len(models)):
            raise RuntimeError("economy billing core verdict malformed")
        models_out: dict[str, dict[str, object]] = {}
        unknown_seen: set = set()
        cost_sum = 0.0
        token_sum = 0.0
        for index, ((model, agg), row) in enumerate(
                zip(models, row_verdicts, strict=True)):
            if type(row) is not dict:
                raise RuntimeError(
                    "economy billing core verdict malformed")
            unknown = ledger_flag_or_none(
                verdict_field(row, "unknown"))
            status = ledger_pricing_status_or_none(
                verdict_field(row, "pricing_status"))
            raw_cost = verdict_field(row, "cost")
            cost = ledger_money_or_none(raw_cost)
            # Row verdict reconciles with the judged
            # aggregate it reports on (economy-check-b).
            if unknown is None or status is None \
                    or unknown is not bool(agg.get("unknown")) \
                    or status != ("unknown" if unknown
                                  else "priced") \
                    or (unknown and raw_cost is not None) \
                    or (not unknown and (
                        cost is None
                        or abs(cost - agg["cost"]) > 1e-6)):
                raise RuntimeError(
                    "economy billing core verdict malformed")
            if unknown:
                unknown_seen.add(index)
            else:
                cost_sum += agg["cost"]
            token_sum += agg["total_tokens"]
            models_out[model] = {
                "tokens_in": agg["tokens_in"],
                "tokens_out": agg["tokens_out"],
                "tokens_cache_read": agg.get("tokens_cache_read", 0.0),
                "tokens_cache_write": agg.get("tokens_cache_write", 0.0),
                "total_tokens": agg["total_tokens"],
                "cost": None if unknown else cost + 0.0,
                "pricing_status": status,
                "message": self.UNKNOWN_COST_MESSAGE if unknown else "",
            }
        unknown_models = []
        unknown_id_set = set()
        for index in unknown_indices:
            judged = ledger_index_or_none(index, len(models))
            if judged is None or judged in unknown_id_set:
                raise RuntimeError(
                    "economy billing core verdict malformed")
            unknown_id_set.add(judged)
            unknown_models.append(models[judged][0])
        try:
            total_tokens = _decode_number(
                verdict_field(verdict, "total_tokens"))
        except (TypeError, ValueError):
            raise RuntimeError(
                "economy billing core verdict malformed") from None
        if (ledger_money_or_none(total_tokens) is None
                or unknown_id_set != unknown_seen
                or not report_totals_consistent(
                    model_count, known_count, complete,
                    len(unknown_seen), len(models))
                or not math.isclose(
                    total_tokens, token_sum,
                    rel_tol=1e-9, abs_tol=1e-9)
                or abs(total_cost - cost_sum) > 1e-6):
            raise RuntimeError("economy billing core verdict malformed")
        return {
            "models": models_out,
            "total_tokens": total_tokens + 0.0 if model_count else 0,
            "total_cost": total_cost + 0.0 if known_count else 0,
            "total_cost_complete": complete,
            "unknown_models": unknown_models,
            "message": self.UNKNOWN_COST_MESSAGE if unknown_models else "",
            "model_count": model_count,
        }


class EconomyEngine:
    """§74-76 composition: budget control + billing in one execution path."""

    def __init__(self, budget: BudgetEngine, billing: BillingEngine):
        if type(budget) is not BudgetEngine \
                or type(billing) is not BillingEngine:
            raise TypeError("invalid economy composition")
        self._budget = budget
        self._billing = billing

    @observe("economy.execute")
    def execute(self, model: str, tokens_in: int, tokens_out: int) -> dict[str, object]:
        """Run one model call through budget + billing.

        Flow: estimate cost -> reserve -> record usage -> consume the reservation.
        Returns ok=True with the realized cost, or ok=False when blocked /
        over-budget (reservation refused). Nothing is faked.
        Flow judgement in the TS economy core.
        """
        from src.common.economy_value import (
            outcome_action_or_none, plan_action_or_none)
        from src.common.usage_value import usage_model_or_none
        clean_model = usage_model_or_none(model)
        if clean_model is None:
            raise ValueError("invalid model")
        model = clean_model
        if type(self._budget) is not BudgetEngine \
                or type(self._billing) is not BillingEngine:
            raise RuntimeError("economy composition malformed")
        plan = _call("execute_plan", {
            "blocked": self._budget.blocked,
            "estimated_unknown": None,
        })
        action = plan_action_or_none(plan)
        if action is None or action not in (
                "blocked", "estimate"):
            raise RuntimeError(
                "economy billing core verdict malformed")
        if action == "blocked":
            return {"ok": False, "status": "blocked", "model": model}

        estimated = self._billing.estimate_cost(model, tokens_in, tokens_out)
        plan = _call("execute_plan", {
            "blocked": False,
            "estimated_unknown": estimated is None,
        })
        action = plan_action_or_none(plan)
        if action is None or action not in (
                "unknown_price", "reserve") or (
                action == "unknown_price") != (
                estimated is None):
            raise RuntimeError(
                "economy billing core verdict malformed")
        if action == "unknown_price":
            # 未知价格：不预留、不扣费（0 元会骗过预算闸门），但用量照记，
            # 并把"暂无价格"明确返回给调用方。
            record = self._billing.record_usage(model, tokens_in, tokens_out)
            return {
                "ok": True,
                "status": "ok",
                "model": model,
                "cost": None,
                "estimated_cost": None,
                "unknown_model": True,
                "pricing_status": "unknown",
                "message": self._billing.UNKNOWN_COST_MESSAGE,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
            }

        rid = self._budget.reserve(estimated)
        outcome = _call("execute_outcome", {"reserved": rid is not None})
        outcome_action = outcome_action_or_none(outcome)
        if outcome_action is None or (
                outcome_action == "consume") != (
                rid is not None):
            raise RuntimeError(
                "economy billing core verdict malformed")
        if outcome_action == "over_budget":
            return {
                "ok": False,
                "status": "over_budget",
                "model": model,
                "estimated_cost": estimated,
            }

        record = self._billing.record_usage(model, tokens_in, tokens_out)
        if record["unknown_model"] or record["cost"] is None \
                or not math.isclose(
                    record["cost"], estimated,
                    rel_tol=1e-9, abs_tol=1e-9):
            self._budget.release(rid)
            raise RuntimeError(
                "economy billing core verdict malformed")
        # A failed consume beside ok=True charged the
        # ledger but never the budget (economy-check-b).
        if not self._budget.consume(rid):
            raise RuntimeError("budget consume failed")
        return {
            "ok": True,
            "status": "ok",
            "model": model,
            "cost": record["cost"],
            "estimated_cost": estimated,
            "unknown_model": record["unknown_model"],
            "pricing_status": record["pricing_status"],
        }
