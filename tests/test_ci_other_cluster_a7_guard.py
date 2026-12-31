"""Intelligence probe helpers live once in _common (other cluster a7).

decision/evaluate_plan/recommend_intent each carried verbatim copies of
_text_ok/_finite/_get/_same_space (plus _codepoints x2, _nonneg x1);
a fix to one copy silently left the other faces on the old judgement.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTEL = ROOT / "src" / "intelligence"
HELPERS = {
    "_text_ok": "probe_text_ok",
    "_finite": "probe_finite",
    "_get": "probe_get",
    "_same_space": "probe_same_space",
    "_codepoints": "codepoints",
    "_nonneg": "probe_nonneg",
}
MODULES = ["decision", "evaluate_plan", "recommend_intent"]


def _defs(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]


def test_probe_helpers_single_authority():
    common_defs = _defs(INTEL / "_common.py")
    for authority in HELPERS.values():
        assert common_defs.count(authority) == 1, authority
    for mod in MODULES:
        defs = _defs(INTEL / f"{mod}.py")
        for copy in HELPERS:
            assert copy not in defs, f"{mod} redefines {copy}"


def test_modules_alias_import_from_common():
    for mod in MODULES:
        text = (INTEL / f"{mod}.py").read_text(encoding="utf-8")
        for copy, authority in HELPERS.items():
            if copy == "_nonneg" and mod != "decision":
                continue
            if copy == "_codepoints" and mod == "decision":
                continue
            assert f"{authority} as {copy}" in text, f"{mod} missing {copy}"
