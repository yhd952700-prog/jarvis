"""other-cluster-b10 guard: float-repr numeric probe one authority.

count/delivery/rate/ratio/size shared a consolidated probe
(count_value.numeric_probe_fact, ci-other-cluster-a15) that
parsed unbounded text: a 200k-digit string, "nan", "1_000"
and non-ASCII digits all read as values, while
money_amount's probe bounds before parsing. The faces now
alias money_amount.numeric_fact.
"""
import ast
import importlib
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from src.common.money_amount import numeric_fact

ROOT = Path(__file__).resolve().parents[1]
FACES = ["count_value", "delivery_value", "rate_value",
         "ratio_value", "size_value"]


def test_faces_alias_single_authority():
    for name in FACES:
        mod = importlib.import_module(f"src.common.{name}")
        assert mod._fact is numeric_fact, name
        tree = ast.parse(
            (ROOT / "src" / "common" / f"{name}.py").read_text())
        assert not [n for n in tree.body
                    if isinstance(n, ast.FunctionDef)
                    and n.name in ("_fact", "numeric_probe_fact")], name


def test_bounded_probe_behaviour():
    assert numeric_fact(None) == {"kind": "none", "value": None}
    assert numeric_fact(True) == {"kind": "bool", "value": None}
    assert numeric_fact(3) == {"kind": "value", "value": "3.0"}
    assert numeric_fact(" 2.5 ") == {"kind": "value", "value": "2.5"}
    assert numeric_fact(Decimal("1.5"))["value"] == "1.5"
    assert numeric_fact(Fraction(1, 4))["value"] == "0.25"
    for bad in ("9" * 200000, "nan", "inf", "1_000", "١٢٣",
                Decimal("NaN"), Fraction(10 ** 2000, 3),
                10 ** 400, object()):
        assert numeric_fact(bad)["kind"] == "invalid", repr(bad)[:40]
