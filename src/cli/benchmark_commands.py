"""Benchmark CLI commands for Jarvis AI OS.

Provides command-line interface for benchmarking operations:
- benchmark run, benchmark list
- benchmark compare, benchmark report
- benchmark baseline
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.cli_value import (
    bool_or_raise,
    command_label,
    dict_or_raise,
    enum_or_raise,
    finite_number_or_raise,
    namespace_or_raise,
    optional_text_or_raise,
    text_or_raise,
)

# Benchmark judgement (list filtering/order/pagination,
# compare best/fastest/winner, report aggregation,
# baseline presence) is the TypeScript core's sole
# authority (sidecar/src/benchmark-judgement.ts, IPC
# benchmark.judgement); this module is the adapter: run
# registry, baseline mutation, timestamps and rendering
# stay Python, only typed facts cross IPC (type/status
# enum strings, score/duration numbers, started_at code
# points, presence booleans, indices -- never a run id,
# name, metrics, description, user text or credential).
# Core unavailable fails closed: the call raises, no
# benchmark verdict is fabricated.


def _num_fact(value: Any) -> Any:
    from src.common.benchmark_value import num_fact
    return num_fact(value)


def _num_out(value: Any) -> Any:
    from src.common.benchmark_value import num_out
    return num_out(value)


def _call(method: str, params: dict) -> dict:
    from src.dual_engine.benchmark_judgement import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, params)


def _run_fact(run: BenchmarkRun) -> dict:
    from src.common.benchmark_value import enum_value
    started = run.started_at or ""
    return {
        "type": enum_value(run.benchmark_type,
                           {t.value for t in BenchmarkType}, "type"),
        "status": enum_value(run.status,
                             {t.value for t in BenchmarkStatus}, "status"),
        "started": [ord(ch) for ch in started]
        if isinstance(started, str) else [],
        "score": _num_fact(run.score),
        "duration": _num_fact(run.duration_ms),
    }


def _filter_fact(value: Any) -> tuple:
    return (bool(value), value if isinstance(value, str) else None)


class BenchmarkStatus(str, Enum):
    """Benchmark run status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BenchmarkType(str, Enum):
    """Types of benchmarks."""
    PERFORMANCE = "performance"
    QUALITY = "quality"
    COST = "cost"
    INTEGRATION = "integration"
    STRESS = "stress"


@dataclass
class BenchmarkRun:
    """A single benchmark run."""
    run_id: str
    name: str
    benchmark_type: BenchmarkType
    status: BenchmarkStatus = BenchmarkStatus.PENDING
    duration_ms: float = 0.0
    score: float = 0.0
    metrics: Dict[str, Any] = field(default_factory=dict)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    baseline: bool = False
    description: str = ""

    def __post_init__(self) -> None:
        text_or_raise(self.run_id, "run_id")
        text_or_raise(self.name, "name")
        enum_or_raise(self.benchmark_type, "benchmark_type", BenchmarkType)
        enum_or_raise(self.status, "status", BenchmarkStatus)
        self.duration_ms = finite_number_or_raise(
            self.duration_ms, "duration_ms", minimum=float("-inf"))
        self.score = finite_number_or_raise(
            self.score, "score", minimum=float("-inf"))
        dict_or_raise(self.metrics, "metrics")
        optional_text_or_raise(self.started_at, "started_at")
        optional_text_or_raise(self.completed_at, "completed_at")
        bool_or_raise(self.baseline, "baseline")
        text_or_raise(self.description, "description", allow_empty=True)


class BenchmarkManager:
    """Benchmark manager for CLI operations.

    There is no benchmark execution wired to this CLI. It used to fabricate
    results: five seeded runs and ``score = 85.0 + hash(name) % 150 / 10``.
    A fake score is worse than a missing feature, so ``run_benchmark`` now
    fails explicitly and the listing surfaces only runs that actually exist
    (none, unless a runner registers them). The real evaluation machinery
    lives in ``src/evaluation/golden_regression.py`` and
    ``src/benchmarks/sizing.py``; neither is driven by this argparse surface.
    """

    def __init__(self) -> None:
        self._runs: Dict[str, BenchmarkRun] = {}
        self._baselines: Dict[str, BenchmarkRun] = {}

    def run_benchmark(
        self,
        name: str,
        benchmark_type: str = "performance",
        duration: int = 60,
        concurrency: int = 1,
        description: str = "",
    ) -> Dict[str, Any]:
        """Refuse to fabricate a result.

        Raises:
            NotImplementedError: always. No benchmark harness is wired to this
                CLI; the previous implementation derived ``score`` from
                ``hash(name)``, which looks like a measurement but is not one.
        """
        raise NotImplementedError(
            "`benchmark run` is not implemented: this CLI has no wired "
            "benchmark harness (no dataset, no eval function, no target model). "
            "The old scores were derived from hash(name), not measured. Use "
            "src/evaluation/golden_regression.py or src/benchmarks/sizing.py "
            "directly for real benchmarking."
        )

    def list_benchmarks(
        self,
        benchmark_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List benchmark runs.

        Args:
            benchmark_type: Filter by type.
            status: Filter by status.
            limit: Result limit.
            offset: Pagination offset.

        Returns:
            Dict with paginated benchmark list.
        """
        runs = list(self._runs.values())
        type_truthy, type_filter = _filter_fact(benchmark_type)
        status_truthy, status_filter = _filter_fact(status)
        verdict = _call("list", {
            "runs": [_run_fact(r) for r in runs],
            "type_filter_truthy": type_truthy,
            "type_filter": type_filter,
            "status_filter_truthy": status_truthy,
            "status_filter": status_filter,
            "limit": limit,
            "offset": offset,
        })
        return {
            "total": verdict["total"],
            "limit": limit,
            "offset": offset,
            "items": [
                {
                    "run_id": runs[i].run_id,
                    "name": runs[i].name,
                    "type": runs[i].benchmark_type.value,
                    "status": runs[i].status.value,
                    "score": runs[i].score,
                    "duration_ms": runs[i].duration_ms,
                    "started_at": runs[i].started_at,
                    "baseline": runs[i].baseline,
                }
                for i in verdict["indices"]
            ],
        }

    def compare_benchmarks(self, run_ids: List[str]) -> Dict[str, Any]:
        """Compare multiple benchmark runs.

        Args:
            run_ids: List of run identifiers to compare.

        Returns:
            Dict with comparison data.

        Raises:
            ValueError: If any run not found.
        """
        from src.common.benchmark_value import run_ids as _judged_ids
        run_ids = _judged_ids(run_ids)
        slots = [self._runs.get(rid) for rid in run_ids]
        verdict = _call("compare", {
            "slots": [
                {"present": run is not None,
                 "score": _num_fact(run.score) if run else None,
                 "duration": _num_fact(run.duration_ms) if run else None}
                for run in slots
            ],
        })
        if verdict.get("error") == "not_found":
            raise ValueError(
                "Benchmark run not found: "
                f"{run_ids[verdict['missing_index']]}")
        if verdict.get("error") == "empty":
            raise ValueError("max() iterable argument is empty")
        runs = [run for run in slots if run is not None]
        return {
            "run_ids": run_ids,
            "score_comparison": {r.run_id: r.score for r in runs},
            "duration_comparison_ms": {
                r.run_id: r.duration_ms for r in runs},
            "metrics": {r.run_id: r.metrics for r in runs},
            "best_score": _num_out(verdict["best_score"]),
            "fastest_ms": _num_out(verdict["fastest_ms"]),
            "winner": runs[verdict["winner_index"]].run_id,
        }

    def generate_report(
        self,
        run_id: Optional[str] = None,
        benchmark_type: Optional[str] = None,
        format: str = "json",
    ) -> Dict[str, Any]:
        """Generate a benchmark report.

        Args:
            run_id: Optional specific run to report on.
            benchmark_type: Optional type filter.
            format: Report format (json, text).

        Returns:
            Dict with report data.
        """
        if run_id:
            from src.common.benchmark_value import identity_or_none
            judged = identity_or_none(run_id)
            if judged is None:
                raise ValueError("Benchmark run not found: invalid run id")
            run_id = judged
            run = self._runs.get(run_id)
            if not _call("baseline", {"present": run is not None})["present"]:
                raise ValueError(f"Benchmark run not found: {run_id}")
            assert run is not None
            return {
                "format": format,
                "generated_at": datetime.utcnow().isoformat(),
                "run": {
                    "run_id": run.run_id,
                    "name": run.name,
                    "type": run.benchmark_type.value,
                    "status": run.status.value,
                    "score": run.score,
                    "duration_ms": run.duration_ms,
                    "metrics": run.metrics,
                },
                "summary": f"Benchmark {run.name} scored {run.score:.2f}",
            }

        runs = list(self._runs.values())
        type_truthy, type_filter = _filter_fact(benchmark_type)
        verdict = _call("report", {
            "runs": [_run_fact(r) for r in runs],
            "type_filter_truthy": type_truthy,
            "type_filter": type_filter,
        })
        return {
            "format": format,
            "generated_at": datetime.utcnow().isoformat(),
            "total_runs": verdict["total_runs"],
            "avg_score": _num_out(verdict["avg_score"]),
            "by_type": {
                btype: {"count": row["count"],
                        "avg_score": _num_out(row["avg_score"])}
                for btype, row in verdict["by_type"].items()
            },
        }

    def get_baseline(self, benchmark_type: Optional[str] = None) -> Dict[str, Any]:
        """Get baseline benchmark data.

        Args:
            benchmark_type: Optional type filter.

        Returns:
            Dict with baseline data.
        """
        if benchmark_type:
            from src.common.benchmark_value import identity_or_none
            benchmark_type = identity_or_none(benchmark_type)
            if benchmark_type is None:
                return {"baseline": None, "type": None}
            baseline = self._baselines.get(benchmark_type)
            if not _call("baseline", {"present": baseline is not None})["present"]:
                return {"baseline": None, "type": benchmark_type}
            return {
                "type": benchmark_type,
                "baseline": {
                    "run_id": baseline.run_id,
                    "name": baseline.name,
                    "score": baseline.score,
                    "duration_ms": baseline.duration_ms,
                    "metrics": baseline.metrics,
                },
            }
        return {
            "baselines": {
                btype: {
                    "run_id": b.run_id,
                    "name": b.name,
                    "score": b.score,
                    "duration_ms": b.duration_ms,
                }
                for btype, b in self._baselines.items()
            },
        }

    def set_baseline(self, run_id: str) -> Dict[str, Any]:
        """Set a benchmark run as the baseline for its type.

        Args:
            run_id: Run identifier.

        Returns:
            Dict confirming baseline set.

        Raises:
            ValueError: If run not found.
        """
        from src.common.benchmark_value import identity_or_none
        judged = identity_or_none(run_id)
        if judged is None:
            raise ValueError("Benchmark run not found: invalid run id")
        run_id = judged
        run = self._runs.get(run_id)
        if not _call("baseline", {"present": run is not None})["present"]:
            raise ValueError(f"Benchmark run not found: {run_id}")
        assert run is not None
        # Unset existing baseline for this type
        old_baseline = self._baselines.get(run.benchmark_type.value)
        if old_baseline:
            old_baseline.baseline = False
        run.baseline = True
        self._baselines[run.benchmark_type.value] = run
        return {
            "status": "baseline_set",
            "run_id": run_id,
            "type": run.benchmark_type.value,
            "score": run.score,
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_benchmark_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register benchmark subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_bench = subparsers.add_parser("benchmark", help="Benchmark management")
    bench_sub = p_bench.add_subparsers(dest="benchmark_command", required=True)

    # benchmark run
    p_run = bench_sub.add_parser("run", help="Run a benchmark")
    p_run.add_argument("--name", required=True, help="Benchmark name")
    p_run.add_argument(
        "--type",
        default="performance",
        choices=["performance", "quality", "cost", "integration", "stress"],
        help="Benchmark type",
    )
    p_run.add_argument("--duration", type=int, default=60, help="Duration in seconds")
    p_run.add_argument("--concurrency", type=int, default=1, help="Concurrency level")
    p_run.add_argument("--description", default="", help="Benchmark description")

    # benchmark list
    p_list = bench_sub.add_parser("list", help="List benchmark runs")
    p_list.add_argument("--type", help="Filter by benchmark type")
    p_list.add_argument("--status", help="Filter by status")
    p_list.add_argument("--limit", type=int, default=20, help="Result limit")
    p_list.add_argument("--offset", type=int, default=0, help="Pagination offset")

    # benchmark compare
    p_compare = bench_sub.add_parser("compare", help="Compare benchmark runs")
    p_compare.add_argument(
        "--run",
        action="append",
        dest="run_ids",
        required=True,
        help="Run ID to compare (repeatable)",
    )

    # benchmark report
    p_report = bench_sub.add_parser("report", help="Generate benchmark report")
    p_report.add_argument("--run-id", help="Specific run to report")
    p_report.add_argument("--type", help="Filter by benchmark type")
    p_report.add_argument(
        "--format", default="json", choices=["json", "text"], help="Report format"
    )

    # benchmark baseline
    p_baseline = bench_sub.add_parser("baseline", help="Manage baselines")
    baseline_sub = p_baseline.add_subparsers(dest="baseline_command", required=True)

    p_base_get = baseline_sub.add_parser("get", help="Get baseline")
    p_base_get.add_argument("--type", help="Filter by benchmark type")

    p_base_set = baseline_sub.add_parser("set", help="Set a run as baseline")
    p_base_set.add_argument("run_id", help="Run identifier")


# =====================================================================
# Command Handler
# =====================================================================


def handle_benchmark_command(
    args: argparse.Namespace, manager: BenchmarkManager
) -> int:
    """Dispatch a benchmark CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        manager: BenchmarkManager instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        namespace_or_raise(args)
        if args.benchmark_command == "run":
            result = manager.run_benchmark(
                name=args.name,
                benchmark_type=args.type,
                duration=args.duration,
                concurrency=args.concurrency,
                description=args.description,
            )
        elif args.benchmark_command == "list":
            result = manager.list_benchmarks(
                benchmark_type=getattr(args, "type", None),
                status=getattr(args, "status", None),
                limit=getattr(args, "limit", 20),
                offset=getattr(args, "offset", 0),
            )
        elif args.benchmark_command == "compare":
            result = manager.compare_benchmarks(getattr(args, "run_ids", []))
        elif args.benchmark_command == "report":
            result = manager.generate_report(
                run_id=getattr(args, "run_id", None),
                benchmark_type=getattr(args, "type", None),
                format=getattr(args, "format", "json"),
            )
        elif args.benchmark_command == "baseline":
            if getattr(args, "baseline_command", None) == "get":
                result = manager.get_baseline(
                    benchmark_type=getattr(args, "type", None)
                )
            elif getattr(args, "baseline_command", None) == "set":
                result = manager.set_baseline(getattr(args, "run_id", ""))
            else:
                print(f"Unknown baseline command: {command_label(getattr(args, 'baseline_command', None))}")
                return 1
        else:
            print(f"Unknown benchmark command: {command_label(args.benchmark_command)}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
    except NotImplementedError as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
