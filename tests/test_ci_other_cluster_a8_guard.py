"""ci-other-cluster-a8: amount fact extraction sole authority.

Four CLI modules each copied _amount_fact with isinstance +
str()/repr(): an int/float subclass hook crashed extraction
and a giant int hit the 4300-digit str(int) limit. The
calendar ledger copy shared the crash. Pin the single
authority in src.common.money_amount and exact-type faces.
"""
import importlib

from src.common.money_amount import amount_fact, decimal_of_int


class _EvilInt(int):
    def __str__(self):
        raise RuntimeError("evil-str")


class _EvilFloat(float):
    def __repr__(self):
        raise RuntimeError("evil-repr")


def test_amount_fact_exact_types_and_bounds():
    assert amount_fact(True) == {"kind": "bool", "value": "1"}
    assert amount_fact(False) == {"kind": "bool", "value": "0"}
    assert amount_fact(42) == {"kind": "int", "value": "42"}
    assert amount_fact(-7) == {"kind": "int", "value": "-7"}
    assert amount_fact(0) == {"kind": "int", "value": "0"}
    assert amount_fact(1.5) == {"kind": "float", "value": "1.5"}
    assert amount_fact("x") == {"kind": "bad", "value": ""}
    assert amount_fact(None) == {"kind": "bad", "value": ""}
    # Subclass hooks never run; oversized ints read bad.
    assert amount_fact(_EvilInt(3)) == {"kind": "bad", "value": ""}
    assert amount_fact(_EvilFloat(1.5)) == {"kind": "bad", "value": ""}
    assert amount_fact(10 ** 5000) == {"kind": "bad", "value": ""}
    # Chunked decimal past the str(int) digit limit, bounded.
    big = 10 ** 1200 + 12345
    assert amount_fact(big) == {"kind": "int",
                                 "value": "1" + "0" * 1195 + "12345"}
    assert decimal_of_int(-1000000001) == "-1000000001"


def test_cli_faces_share_the_authority():
    for name in ("src.cli.cost_commands", "src.cli.org_commands",
                 "src.cli.solution_commands", "src.tasks.reminders_cli"):
        module = importlib.import_module(name)
        assert module._amount_fact is amount_fact, name


def test_calendar_amount_fact_exact_types():
    ledger = importlib.import_module("src.calendar_ledger.ledger")
    assert ledger._amount_fact(True) == {"kind": "int", "value": "1"}
    assert ledger._amount_fact(42) == {"kind": "int", "value": "42"}
    assert ledger._amount_fact(1.5) == {"kind": "float", "value": 1.5}
    for bad in (_EvilInt(3), _EvilFloat(1.5), 10 ** 5000, "x"):
        try:
            ledger._amount_fact(bad)
        except TypeError:
            pass
        else:  # pragma: no cover
            raise AssertionError(f"accepted {type(bad).__name__}")
