"""Cost management CLI commands for Jarvis AI OS.

Provides command-line interface for cost tracking and budgeting:
- cost overview, cost breakdown
- cost daily, cost weekly, cost monthly
- cost budget, cost alerts
- cost forecast

Dual-engine 151A: CostReportManager aggregation / grouping /
slicing / existence / rounding judgement sole authority
is the TS core sidecar/src/cost-cli-judgement.ts (IPC
cost.cli, global_legacy envelope); this module only
extracts typed facts (amount kind + decimal string,
equality codes, lexicographic ranks, strptime / ISO
probes, truthiness / hashability probes, index
outcomes) and refills dates / category / budget names
locally -- original text never crosses IPC. Argparse
registration / dispatch, demo seed data generation,
CliBudget dataclass and in-memory storage, and the
forecast_series least-squares core stay Python data
plane; core unavailable fails closed, no cost verdict
is fabricated.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from src.common.env_parse import demo_seed_enabled as _demo_seed_enabled
from src.common.cli_value import command_label, namespace_or_raise
from src.common.cost_value import (
    cost_cli_alert_view_or_none,
    cost_cli_budget_view_or_none,
)


class CliCostCategory(str, Enum):
    """Cost categories."""
    AI_PROVIDER = "ai_provider"
    STORAGE = "storage"
    COMPUTE = "compute"
    NETWORK = "network"
    THIRD_PARTY = "third_party"


@dataclass
class BudgetAlert:
    """A budget alert configuration."""
    name: str
    threshold_pct: float
    triggered: bool = False
    triggered_at: str | None = None

    def __post_init__(self) -> None:
        view = cost_cli_alert_view_or_none(self)
        if view is None:
            raise ValueError("invalid budget alert")
        self.name = view["name"]
        self.threshold_pct = view["threshold_pct"]
        self.triggered = view["triggered"]
        self.triggered_at = view["triggered_at"]


@dataclass
class CliBudget:
    """A budget configuration."""
    name: str
    amount: float
    period: str  # daily, weekly, monthly
    category: str | None = None
    spent: float = 0.0
    alerts: list[BudgetAlert] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self) -> None:
        if not isinstance(self.alerts, list) or not all(
                isinstance(a, BudgetAlert) for a in self.alerts):
            raise ValueError("alerts must be a list of BudgetAlert")
        view = cost_cli_budget_view_or_none(self)
        if view is None or len(view["alerts"]) != len(self.alerts):
            raise ValueError("invalid budget")
        self.name = view["name"]
        self.amount = view["amount"]
        self.period = view["period"]
        self.category = view["category"]
        self.spent = view["spent"]
        self.created_at = view["created_at"]


def _amount_fact(value: Any) -> dict[str, Any]:
    """Numeric fact extraction (not judgement): kind + decimal string."""
    if isinstance(value, bool):
        return {"kind": "bool", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "value": repr(value)}
    return {"kind": "bad", "value": ""}


def _decode_num(fact: dict[str, Any]) -> Any:
    if fact.get("kind") == "int":
        return int(fact["value"])
    return float(fact["value"])


def _codes(values: list[Any], key: bool = False) -> Any:
    """Equality codes: equal values share a code; text stays local.

    ``key=True`` mirrors dict-key identity: the same object
    (e.g. a NaN) is the same key even though it is not
    equal to itself. Pure equality (filter matching) must
    not use it.
    """
    reps: list[Any] = []
    codes: list[int] = []
    for value in values:
        for index, rep in enumerate(reps):
            if (key and rep is value) or rep == value:
                codes.append(index)
                break
        else:
            reps.append(value)
            codes.append(len(reps) - 1)
    return codes, reps


def _hashable(value: Any) -> bool:
    try:
        hash(value)
    except TypeError:
        return False
    return True


def _index_fact(value: Any) -> dict[str, Any]:
    """operator.index outcome fact (range/slice judgement is the core's)."""
    import operator

    try:
        return {"kind": "ok", "value": str(operator.index(value))}
    except TypeError:
        return {"kind": "bad", "value": ""}


def _check(result: dict[str, Any]) -> dict[str, Any]:
    """Map a core error verdict back to the old exception class."""
    error = result.get("error_kind")
    if error == "type":
        raise TypeError("cost cli judgement: type error in cost data")
    if error == "value":
        raise ValueError("cost cli judgement: value error in cost data")
    if error == "overflow":
        raise OverflowError("cost cli judgement: numeric overflow")
    return result


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import cost_cli as contract

    return _check(contract.judge(method, contract.GLOBAL_SPACE, params))


def _record_facts(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Typed facts per record: amounts, equality codes, date probes."""
    amounts = [_amount_fact(r["amount"]) for r in records]
    dates = [r["date"] for r in records]
    categories = [r["category"] for r in records]
    date_codes, _ = _codes(dates)
    category_codes, _ = _codes(categories)
    parsed: list[Any] = []
    for date in dates:
        if not isinstance(date, str):
            parsed.append(("type", None))
            continue
        try:
            parsed.append(("ok", datetime.strptime(date, "%Y-%m-%d")))
        except ValueError:
            parsed.append(("value", None))
    daily_keys = [d if isinstance(d, str) else "" for d in dates]
    monthly_keys = [d[:7] if isinstance(d, str) else "" for d in dates]
    weekly_keys = [
        f"{p.isocalendar()[0]}-W{p.isocalendar()[1]:02d}"
        if kind == "ok" else ""
        for kind, p in parsed
    ]

    def _ranks(keys: list[str]) -> list[int]:
        order = {key: i for i, key in enumerate(sorted(set(keys)))}
        return [order[key] for key in keys]

    daily_ranks = _ranks(daily_keys)
    monthly_ranks = _ranks(monthly_keys)
    weekly_ranks = _ranks(weekly_keys)
    monthly_codes, _ = _codes(monthly_keys)
    facts = []
    for i, _record in enumerate(records):
        kind, moment = parsed[i]
        facts.append({
            "amount": amounts[i],
            "date_code": date_codes[i],
            "category_code": category_codes[i],
            "category_hashable": _hashable(categories[i]),
            "date_hashable": _hashable(dates[i]),
            "date_parse": kind,
            "daily_rank": daily_ranks[i],
            "monthly_rank": monthly_ranks[i],
            "monthly_code": monthly_codes[i],
            "weekly_rank": weekly_ranks[i],
            "iso_year": moment.isocalendar()[0] if kind == "ok" else 0,
            "iso_week": moment.isocalendar()[1] if kind == "ok" else 0,
            "rep_index": i,
        })
    return facts


def _period_code(period: Any) -> int:
    if period == "daily":
        return 0
    if period == "weekly":
        return 1
    if period == "monthly":
        return 2
    return 3


class CostReportManager:
    """In-memory cost manager for CLI operations.

    Aggregation / grouping / slicing / existence /
    rounding judgement is the TS core's
    (sidecar/src/cost-cli-judgement.ts, IPC cost.cli);
    this class only extracts typed facts, refills
    dates / category / budget names locally, and
    holds the in-memory records and budgets.
    """

    def __init__(self) -> None:
        self._cost_records: list[dict[str, Any]] = []
        self._budgets: dict[str, CliBudget] = {}
        if _demo_seed_enabled():
            self._seed_sample_data()

    def _seed_sample_data(self) -> None:
        """Seed with sample cost data for demonstration (demo mode only).

        Only runs when JARVIS_DEMO_SEED=1. Amounts are deterministic
        (category index, not hash(), which is salted per process).
        """
        now = datetime.utcnow()
        for i in range(30):
            day = now - timedelta(days=i)
            for idx, category in enumerate(CliCostCategory):
                self._cost_records.append({
                    "date": day.strftime("%Y-%m-%d"),
                    "category": category.value,
                    "amount": round(10 + i * 0.5 + idx * 1.7, 2),
                    "details": {},
                })

    def get_overview(self) -> dict[str, Any]:
        """Get overall cost overview (judgement: TS core)."""
        records = self._cost_records
        today = datetime.utcnow().strftime("%Y-%m-%d")
        facts = _record_facts(records)
        date_codes, _ = _codes([r["date"] for r in records] + [today])
        category_codes, category_reps = _codes(
            [r["category"] for r in records], key=True)
        for fact, code in zip(facts, category_codes, strict=True):
            fact["category_code"] = code
        result = _judge("overview", {
            "records": facts,
            "today_code": date_codes[-1],
        })
        return {
            "total_cost": _decode_num(result["total"]),
            "today_cost": _decode_num(result["today"]),
            "currency": "USD",
            "by_category": {
                category_reps[item["code"]]: _decode_num(item["value"])
                for item in result["by_category"]
            },
            "record_count": result["record_count"],
        }

    def _breakdown_items(
        self, result: dict[str, Any], period: Any,
    ) -> dict[str, Any]:
        breakdown: dict[str, Any] = {}
        for item in result["items"]:
            if period == "weekly":
                key = f"{item['iso_year']}-W{item['iso_week']:02d}"
            elif period == "monthly":
                key = self._cost_records[item["rep"]]["date"][:7]
            else:
                key = self._cost_records[item["rep"]]["date"]
            breakdown[key] = _decode_num(item["value"])
        return breakdown

    def get_breakdown(
        self,
        category: str | None = None,
        period: str = "monthly",
    ) -> dict[str, Any]:
        """Get cost breakdown by category and period (judgement: TS core)."""
        records = self._cost_records
        facts = _record_facts(records)
        category_codes, _ = _codes(
            [r["category"] for r in records] + [category])
        for fact, code in zip(facts, category_codes, strict=False):
            fact["category_code"] = code
        result = _judge("breakdown", {
            "records": facts,
            "category_present": bool(category),
            "category_code": category_codes[-1],
            "period_code": _period_code(period),
        })
        return {
            "period": period,
            "category": category if result["category_echo"] == "param"
            else "all",
            "breakdown": self._breakdown_items(result, period),
            "total": _decode_num(result["total"]),
        }

    def get_daily_cost(self, days: int = 7) -> dict[str, Any]:
        """Get daily cost for the last N days (judgement: TS core)."""
        days_fact = _index_fact(days)
        today = datetime.utcnow().date()
        records = self._cost_records if days_fact["kind"] == "ok" else []
        categories = [r["category"] for r in records]
        category_codes, category_reps = _codes(categories, key=True)
        enum_values = [cat.value for cat in CliCostCategory]
        facts = []
        for i, record in enumerate(records):
            date = record["date"]
            offset = -1
            if isinstance(date, str):
                try:
                    moment = datetime.strptime(date, "%Y-%m-%d")
                except ValueError:
                    moment = None
                if moment is not None and \
                        moment.strftime("%Y-%m-%d") == date:
                    offset = (today - moment.date()).days
            enum_index = -1
            for index, value in enumerate(enum_values):
                if categories[i] == value:
                    enum_index = index
                    break
            facts.append({
                "amount": _amount_fact(record["amount"]),
                "day_offset": offset,
                "category_code": category_codes[i],
                "enum_index": enum_index,
                "category_hashable": _hashable(categories[i]),
                "date_hashable": _hashable(date),
            })
        result = _judge("daily", {"days": days_fact, "records": facts})
        daily: dict[str, dict[str, Any]] = {}
        for day in result["days"]:
            label = (today - timedelta(days=day["offset"])).strftime(
                "%Y-%m-%d")
            entries: dict[str, Any] = {}
            for entry in day["entries"]:
                if entry["enum_index"] >= 0:
                    name = enum_values[entry["enum_index"]]
                else:
                    # Per-day dict key: first contributing
                    # record's category object is the key.
                    name = categories[entry["rep_index"]]
                entries[name] = _decode_num(entry["value"])
            daily[label] = entries
        return {"days": days, "daily": daily}

    def _period_cost(self, period: str, count_key: str,
                     count: int) -> dict[str, Any]:
        """weekly/monthly cost judgement (TS core tail slice)."""
        facts = _record_facts(self._cost_records)
        result = _judge("period", {
            "records": facts,
            "period_code": _period_code(period),
            "count": _index_fact(count),
        })
        return {
            count_key: result["sliced_len"],
            period: self._breakdown_items(result, period),
            "total": _decode_num(result["total"]),
        }

    def get_weekly_cost(self, weeks: int = 4) -> dict[str, Any]:
        """Get weekly cost for the last N weeks."""
        return self._period_cost("weekly", "weeks", weeks)

    def get_monthly_cost(self, months: int = 6) -> dict[str, Any]:
        """Get monthly cost for the last N months."""
        return self._period_cost("monthly", "months", months)

    def _budget_views(self) -> list[dict[str, Any]]:
        """Judged budget views; tampered rows skip, never crash."""
        if not isinstance(self._budgets, dict):
            return []
        views = []
        for raw in self._budgets.values():
            view = cost_cli_budget_view_or_none(raw)
            if view is not None:
                views.append(view)
        return views

    def list_budgets(self) -> dict[str, Any]:
        """List all budget configurations (judgement: TS core)."""
        budgets = self._budget_views()
        result = _judge("budgets", {
            "budgets": [
                {
                    "amount": _amount_fact(b["amount"]),
                    "spent": _amount_fact(b["spent"]),
                }
                for b in budgets
            ],
        })
        return {
            "budgets": [
                {
                    "name": b["name"],
                    "amount": b["amount"],
                    "period": b["period"],
                    "category": b["category"],
                    "spent": b["spent"],
                    "remaining": _decode_num(row["remaining"]),
                    "pct_used": _decode_num(row["pct_used"]),
                    "alerts": [
                        {"name": a["name"],
                         "threshold_pct": a["threshold_pct"],
                         "triggered": a["triggered"]}
                        for a in b["alerts"]
                    ],
                }
                for b, row in zip(budgets, result["rows"], strict=True)
            ]
        }

    def _existence(self, method: str, name: Any) -> dict[str, Any]:
        keys = list(self._budgets) if isinstance(
            self._budgets, dict) else []
        codes, _ = _codes(keys + [name], key=True)
        return _judge(method, {
            "name_hashable": _hashable(name),
            "existing_codes": codes[:-1],
            "name_code": codes[-1],
        })

    def create_budget(
        self,
        name: str,
        amount: float,
        period: str = "monthly",
        category: str | None = None,
    ) -> dict[str, Any]:
        """Create a new budget (existence judgement: TS core).

        Raises:
            ValueError: If budget name already exists.
        """
        budget = CliBudget(name=name, amount=amount, period=period, category=category)
        result = self._existence("create_budget", budget.name)
        if result["verdict"] == "exists":
            raise ValueError(f"Budget already exists: {budget.name}")
        self._budgets[budget.name] = budget
        return {
            "name": budget.name,
            "amount": budget.amount,
            "period": budget.period,
            "category": budget.category,
            "created_at": budget.created_at,
        }

    def add_budget_alert(
        self,
        budget_name: str,
        alert_name: str,
        threshold_pct: float,
    ) -> dict[str, Any]:
        """Add an alert to a budget (existence judgement: TS core).

        Raises:
            ValueError: If budget not found.
        """
        alert = BudgetAlert(name=alert_name, threshold_pct=threshold_pct)
        result = self._existence("add_alert", budget_name)
        if result["verdict"] == "missing":
            raise ValueError("Budget not found")
        budget = self._budgets[budget_name]
        if cost_cli_budget_view_or_none(budget) is None \
                or not isinstance(budget.alerts, list):
            raise ValueError("Budget not found")
        budget.alerts.append(alert)
        return {
            "budget": budget.name,
            "alert": alert.name,
            "threshold_pct": alert.threshold_pct,
        }

    def list_alerts(self) -> dict[str, Any]:
        """List all budget alerts (flattening judgement: TS core)."""
        budgets = self._budget_views()
        result = _judge("alerts", {
            "alert_counts": [len(b["alerts"]) for b in budgets],
        })
        alerts = []
        for pair in result["pairs"]:
            budget = budgets[pair["budget"]]
            alert = budget["alerts"][pair["alert"]]
            alerts.append({
                "budget": budget["name"],
                "alert": alert["name"],
                "threshold_pct": alert["threshold_pct"],
                "triggered": alert["triggered"],
                "triggered_at": alert["triggered_at"],
            })
        return {"alerts": alerts, "total": result["total"]}

    def get_forecast(self, days: int = 30) -> dict[str, Any]:
        """Forecast future costs via the single forecast authority.

        Daily-total ordering and projected rounding
        aggregation are the TS cost core's; the
        least-squares projection itself delegates to
        ``src.common.forecast.forecast_series`` (existing
        TS authority).
        """
        from src.common.forecast import forecast_series

        records = self._cost_records
        dates = [r["date"] for r in records]
        date_codes, date_reps = _codes(dates, key=True)
        sort_error = False
        ranks = [0] * len(date_reps)
        try:
            order = sorted(range(len(date_reps)),
                           key=lambda i: date_reps[i])
            for rank, index in enumerate(order):
                ranks[index] = rank
        except TypeError:
            sort_error = True
        facts = [
            {
                "amount": _amount_fact(record["amount"]),
                "date_code": date_codes[i],
                "date_rank": ranks[date_codes[i]],
                "date_hashable": _hashable(dates[i]),
            }
            for i, record in enumerate(records)
        ]
        prepared = _judge("forecast_prepare", {
            "records": facts,
            "sort_error": sort_error,
        })
        values = [_decode_num(fact) for fact in prepared["values"]]
        result = forecast_series(values, steps=days)
        finalized = _judge("forecast_finalize", {
            "has_values": bool(values),
            "projected": [_amount_fact(v) for v in result.projected],
            "historical_avg": _amount_fact(result.historical_avg),
        })
        now = datetime.utcnow()
        forecast = {
            (now + timedelta(days=i + 1)).strftime("%Y-%m-%d"):
                _decode_num(fact)
            for i, fact in enumerate(finalized["projected"])
        }
        return {
            "forecast_days": days,
            "avg_daily": _decode_num(finalized["avg_daily"]),
            "total_forecast": _decode_num(finalized["total"]),
            "daily_forecast": forecast,
            "trend": result.trend,
            "confidence": result.confidence,
            "method": "least_squares",
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_cost_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register cost subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_cost = subparsers.add_parser("cost", help="Cost tracking and budgeting")
    cost_sub = p_cost.add_subparsers(dest="cost_command", required=True)

    # cost overview
    cost_sub.add_parser("overview", help="Show overall cost overview")

    # cost breakdown
    p_breakdown = cost_sub.add_parser("breakdown", help="Cost breakdown by category")
    p_breakdown.add_argument("--category", help="Filter by category")
    p_breakdown.add_argument(
        "--period",
        default="monthly",
        choices=["daily", "weekly", "monthly"],
        help="Aggregation period",
    )

    # cost daily
    p_daily = cost_sub.add_parser("daily", help="Daily cost report")
    p_daily.add_argument("--days", type=int, default=7, help="Number of days")

    # cost weekly
    p_weekly = cost_sub.add_parser("weekly", help="Weekly cost report")
    p_weekly.add_argument("--weeks", type=int, default=4, help="Number of weeks")

    # cost monthly
    p_monthly = cost_sub.add_parser("monthly", help="Monthly cost report")
    p_monthly.add_argument("--months", type=int, default=6, help="Number of months")

    # cost budget list
    p_budget = cost_sub.add_parser("budget", help="Budget management")
    budget_sub = p_budget.add_subparsers(dest="budget_command", required=True)

    budget_sub.add_parser("list", help="List budgets")

    p_budget_create = budget_sub.add_parser("create", help="Create a budget")
    p_budget_create.add_argument("--name", required=True, help="Budget name")
    p_budget_create.add_argument("--amount", type=float, required=True, help="Budget amount")
    p_budget_create.add_argument(
        "--period", default="monthly", choices=["daily", "weekly", "monthly"], help="Budget period"
    )
    p_budget_create.add_argument("--category", help="Category restriction")

    # cost alerts
    p_alerts = cost_sub.add_parser("alerts", help="Budget alerts")
    alerts_sub = p_alerts.add_subparsers(dest="alerts_command", required=True)

    alerts_sub.add_parser("list", help="List all alerts")

    p_alert_add = alerts_sub.add_parser("add", help="Add a budget alert")
    p_alert_add.add_argument("--budget", required=True, help="Budget name")
    p_alert_add.add_argument("--name", required=True, help="Alert name")
    p_alert_add.add_argument("--threshold", type=float, required=True, help="Threshold percentage")

    # cost forecast
    p_forecast = cost_sub.add_parser("forecast", help="Cost forecast")
    p_forecast.add_argument("--days", type=int, default=30, help="Days to forecast")


# =====================================================================
# Command Handler
# =====================================================================


def handle_cost_command(
    args: argparse.Namespace, manager: CostReportManager
) -> int:
    """Dispatch a cost CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        manager: CostReportManager instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        namespace_or_raise(args)
        if args.cost_command == "overview":
            result = manager.get_overview()
        elif args.cost_command == "breakdown":
            result = manager.get_breakdown(
                category=args.category, period=args.period
            )
        elif args.cost_command == "daily":
            result = manager.get_daily_cost(days=args.days)
        elif args.cost_command == "weekly":
            result = manager.get_weekly_cost(weeks=args.weeks)
        elif args.cost_command == "monthly":
            result = manager.get_monthly_cost(months=args.months)
        elif args.cost_command == "budget":
            if args.budget_command == "list":
                result = manager.list_budgets()
            elif args.budget_command == "create":
                result = manager.create_budget(
                    name=args.name,
                    amount=args.amount,
                    period=args.period,
                    category=args.category,
                )
            else:
                print(f"Unknown budget command: {command_label(args.budget_command)}")
                return 1
        elif args.cost_command == "alerts":
            if args.alerts_command == "list":
                result = manager.list_alerts()
            elif args.alerts_command == "add":
                result = manager.add_budget_alert(
                    budget_name=args.budget,
                    alert_name=args.name,
                    threshold_pct=args.threshold,
                )
            else:
                print(f"Unknown alerts command: {command_label(args.alerts_command)}")
                return 1
        elif args.cost_command == "forecast":
            result = manager.get_forecast(days=args.days)
        else:
            print(f"Unknown cost command: {command_label(args.cost_command)}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
