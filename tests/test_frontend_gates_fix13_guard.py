"""frontend-gates-fix13: lazy 预算必须量出货 chunk，不得量空目录。

旧口径量 frontend/dist-islands/*.js（构建中间目录，仓内不存在，
CI 时仅入口 islands.js 被排除）恒为 0，lazy 预算从未真拦。
真懒 chunk 由各 vite config 出货到 ui2-clean/assets/*.js。
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "frontend_gates", ROOT / "scripts/frontend_gates.py")
gates = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gates)


def _shipped_sizes():
    return [p.stat().st_size
            for p in sorted((ROOT / "ui2-clean/assets").glob("*.js"))]


def test_lazy_budget_measures_shipped_assets():
    sizes = _shipped_sizes()
    assert sizes, "出货懒 chunk 不得为空"
    measured = gates.measure_budget(ROOT)
    assert measured["_lazy_chunk_count"] == len(sizes)
    assert measured["lazy_chunk_max_raw_bytes"] == max(sizes)
    assert measured["lazy_chunks_total_max_raw_bytes"] == sum(sizes)


def test_lazy_budget_registered_not_inflated():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    sizes = _shipped_sizes()
    # 登记预算须覆盖实测且不虚高（实测+约5%先例，上限放宽到+10%）
    assert max(sizes) <= budget["lazy_chunk_max_raw_bytes"] \
        <= max(sizes) * 1.10
    assert sum(sizes) <= budget["lazy_chunks_total_max_raw_bytes"] \
        <= sum(sizes) * 1.10
    assert "frontend-gates-fix13" in budget["$comment"]


def test_lazy_budget_tightened_fails():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    budget["lazy_chunk_max_raw_bytes"] = 1
    budget["lazy_chunks_total_max_raw_bytes"] = 1
    failures = gates.check_budget(ROOT, budget)
    assert any("lazy_chunk_max_raw_bytes" in f for f in failures)
    assert any("lazy_chunks_total_max_raw_bytes" in f for f in failures)
