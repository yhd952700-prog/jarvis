"""ci-other-cluster-a9: chunked decimal sole authority.

Six modules each copied the chunked int->decimal conversion
that ci-other-cluster-a8 made single-authority in
src.common.money_amount.decimal_of_int (calendar ledger
already imported it). Pin the aliases and forbid a seventh
copy of the divmod-by-10**9 chunking anywhere in src.
"""
import ast
import importlib
import pathlib

from src.common.money_amount import decimal_of_int

_FACES = (
    ("src.tasks.push_ledger", "_decimal_of_int"),
    ("src.integrations.rakazo.layout_ratios", "_decimal_of_int"),
    ("src.dual_engine.usage_grouping", "_decimal_of_int"),
    ("src.dual_engine.search_fusion", "_decimal_of_int"),
    ("src.dual_engine.dashboard_analytics", "_decimal_of_int"),
    ("src.ai.ops_console", "_overview_decimal_of_int"),
)


def test_faces_share_the_authority():
    for name, attr in _FACES:
        module = importlib.import_module(name)
        assert getattr(module, attr) is decimal_of_int, name


def test_decimal_of_int_past_digit_limit():
    assert decimal_of_int(0) == "0"
    assert decimal_of_int(-1000000001) == "-1000000001"
    big = -(10 ** 5000 + 12345)
    assert decimal_of_int(big) == "-" + "1" + "0" * 4995 + "12345"


def test_no_chunked_decimal_copy_in_src():
    root = pathlib.Path(__file__).resolve().parents[1] / "src"
    offenders = []
    for path in root.rglob("*.py"):
        if path == root / "common" / "money_amount.py":
            continue
        tree = ast.parse(path.read_text(errors="ignore"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "divmod"
                    and len(node.args) == 2
                    and isinstance(node.args[1], ast.BinOp)
                    and isinstance(node.args[1].op, ast.Pow)):
                offenders.append(str(path.relative_to(root)))
    assert offenders == []
