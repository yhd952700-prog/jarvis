"""ci-other-cluster-a15: _fact x5 + *_error_parts x6 copies -> authorities.

count/size/ratio/rate/delivery each copied the same numeric
probe _fact body; probe/media/image/dependency/chunking/batch
each copied the same labelled error-parts body whose label rode
unbounded (100013-char message) beside failure_value's bounded
labelled_error_parts.  Authorities: count_value.numeric_probe_fact
and failure_value.labelled_error_parts; faces are alias imports.
"""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
FACTS = ["size_value", "ratio_value", "rate_value", "delivery_value"]
PARTS = {
    "probe_value": "probe_error_parts",
    "media_value": "media_error_parts",
    "image_value": "image_error_parts",
    "dependency_value": "dependency_error_parts",
    "chunking_value": "chunking_error_parts",
    "batch_result": "batch_error_parts",
}


def _funcs(rel):
    tree = ast.parse((ROOT / rel).read_text())
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def _exported(rel):
    """Function defs plus import aliases (authority may be a re-export)."""
    tree = ast.parse((ROOT / rel).read_text())
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for n in tree.body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            names |= {a.asname or a.name.split(".")[0] for a in n.names}
    return names


def test_copies_are_aliases_of_sole_authorities():
    assert "numeric_probe_fact" in _exported("src/common/count_value.py")
    assert "labelled_error_parts" in _funcs("src/common/failure_value.py")
    for mod in FACTS:
        assert "_fact" not in _funcs(f"src/common/{mod}.py"), mod
    for mod, name in PARTS.items():
        assert name not in _funcs(f"src/common/{mod}.py"), mod
    from src.common import (batch_result, chunking_value, count_value,
                            delivery_value, dependency_value, failure_value,
                            image_value, media_value, probe_value,
                            rate_value, ratio_value, size_value)
    for mod in (size_value, ratio_value, rate_value, delivery_value):
        assert mod._fact is count_value.numeric_probe_fact
    for mod, name in [(probe_value, "probe_error_parts"),
                      (media_value, "media_error_parts"),
                      (image_value, "image_error_parts"),
                      (dependency_value, "dependency_error_parts"),
                      (chunking_value, "chunking_error_parts"),
                      (batch_result, "batch_error_parts")]:
        assert getattr(mod, name) is failure_value.labelled_error_parts


def test_behaviour_preserved_and_label_bounded():
    from decimal import Decimal
    from fractions import Fraction

    from src.common.count_value import numeric_probe_fact
    from src.common.probe_value import probe_error_parts

    assert numeric_probe_fact(None) == {"kind": "none", "value": None}
    assert numeric_probe_fact(True) == {"kind": "bool", "value": None}
    assert numeric_probe_fact(3) == {"kind": "value", "value": "3.0"}
    assert numeric_probe_fact("2.5") == {"kind": "value", "value": "2.5"}
    assert numeric_probe_fact(Decimal("1.5"))["value"] == "1.5"
    assert numeric_probe_fact(Fraction(1, 2))["value"] == "0.5"
    assert numeric_probe_fact(object()) == {"kind": "invalid", "value": None}
    assert probe_error_parts(None, "pid_probe")["message"] == \
        "pid_probe core refused"
    assert len(probe_error_parts(None, "A" * 100000)["message"]) <= 160

    class Evil(str):
        def __format__(self, spec=""):
            raise RuntimeError("boom")

    assert probe_error_parts(None, Evil("x"))["message"] == \
        "model failure core refused"
