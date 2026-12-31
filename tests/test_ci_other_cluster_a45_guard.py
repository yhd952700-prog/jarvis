"""other a45: Dual run 52964883101 nine failures, five roots.

labelled_error_parts label (daily_summary, a43) and hyperframes
node surface registration (orphan47) and llm_eval sqlite-Row
summary (other-b37) already landed locally; this guard pins all
five faces so none regresses, and fixes the two still open:
finite_number_or_raise rejected its own callers' minimum=-inf
"no lower bound" (benchmark duration_ms/score, memory
importance), and epoch_not_yet_valid(False) read invalid instead
of the unset zero.
"""
import ast
import math
import pathlib
import sqlite3

import pytest

from src.common import cli_value, expiry
from src.common.dual_engine_registry import EXISTING_NODE_SURFACES
from src.common.eval_value import summary_row

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_finite_no_lower_bound_and_garbage_bounds():
    assert cli_value.finite_number_or_raise(
        50.0, "duration_ms", minimum=float("-inf")) == 50.0
    assert cli_value.finite_number_or_raise(
        -3.5, "importance", minimum=float("-inf")) == -3.5
    for bad_value in (math.inf, -math.inf, math.nan, 10 ** 400):
        with pytest.raises(ValueError):
            cli_value.finite_number_or_raise(
                bad_value, "n", minimum=float("-inf"))
    for bad_minimum in (math.inf, math.nan, None, "x", True):
        with pytest.raises(ValueError):
            cli_value.finite_number_or_raise(1.0, "n", minimum=bad_minimum)
    with pytest.raises(ValueError):
        cli_value.finite_number_or_raise(1.0, "n", minimum=2.0)


def test_epoch_not_yet_valid_false_is_unset_zero(monkeypatch):
    seen = []

    def fake_judge(method, space, facts):
        seen.append((method, facts))
        return {"not_yet": facts["state"] == "invalid"}

    monkeypatch.setattr(
        "src.dual_engine.expiry_judgement.judge", fake_judge)
    assert expiry.epoch_not_yet_valid(False, now=100) is False
    assert seen[-1][1]["state"] == "unset"
    assert expiry.epoch_not_yet_valid(True, now=100) is True
    assert seen[-1][1]["state"] == "invalid"
    assert expiry.epoch_not_yet_valid(0, now=100) is False


def test_labelled_error_parts_callers_all_pass_label():
    offenders = []
    for path in (ROOT / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "labelled_error_parts":
                        aliases.add(alias.asname or alias.name)
        if not aliases:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) \
                    and isinstance(node.func, ast.Name) \
                    and node.func.id in aliases \
                    and len(node.args) != 2:
                offenders.append(
                    f"{path.relative_to(ROOT)}:{node.lineno}")
    assert offenders == []


def test_hyperframes_node_surface_registered():
    surface = EXISTING_NODE_SURFACES["hyperframes_validator"]
    assert "hyperframes_status.py" in surface["evidence"]
    assert surface["disposition"]


def test_llm_eval_summary_row_reads_sqlite_row():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    row = connection.execute(
        "SELECT 'equals' AS metric, 1 AS n, 1.0 AS avg_value, "
        "1.0 AS min_value, 1.0 AS max_value").fetchone()
    assert summary_row(row) == {
        "metric": "equals", "count": 1, "avg": 1.0,
        "min": 1.0, "max": 1.0}
