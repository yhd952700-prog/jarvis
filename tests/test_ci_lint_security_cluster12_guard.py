"""Lint/security cluster12 guard: no bare eval / ElementTree parse in shipped Python.

Cluster8 hardened plugins/ XML and the excel eval, cluster10/11 expanded
Bandit to every shipped tree -- but Bandit HIGH does not flag ET.parse
(MEDIUM B314) or a char-allowlisted eval in examples/, so three JUnit
ET.parse sites (entity expansion, billion-laughs) and one eval() that
hung on 9**9**9 stayed live. All four now delegate to the single
authorities (src.common.xml_parse / src.common.safe_math); this guard
AST-scans every BANDIT_TARGETS tree so the next copy cannot reappear.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"__pycache__", "node_modules", ".venv"}


def _bandit_targets():
    tree = ast.parse((ROOT / "scripts/security_gate.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "BANDIT_TARGETS" for t in node.targets
        ):
            return [elt.value for elt in node.value.elts]
    raise AssertionError("BANDIT_TARGETS not found in scripts/security_gate.py")


def _violations(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    if "eval" not in text and "ElementTree" not in text and "parseString" not in text:
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    bad = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == "eval":
            bad.append(f"{path.relative_to(ROOT)}:{node.lineno} bare eval()")
        elif isinstance(func, ast.Attribute) and (
            func.attr == "parseString"
            or (func.attr in {"parse", "fromstring"}
                and isinstance(func.value, ast.Name)
                and func.value.id in {"ET", "ElementTree"})
        ):
            bad.append(f"{path.relative_to(ROOT)}:{node.lineno} ElementTree parse")
    return bad


def test_no_bare_eval_or_elementtree_parse_in_shipped_python():
    bad = []
    for target in _bandit_targets():
        base = ROOT / target
        files = [base] if base.suffix == ".py" else sorted(base.rglob("*.py"))
        for path in files:
            if SKIP & set(path.parts):
                continue
            bad.extend(_violations(path))
    assert bad == []


def test_junit_and_example_delegate_to_authorities():
    for rel in ("eap/04-full-regression/run-regression.py",
                "scripts/self_improve/collectors.py",
                "scripts/verify_readiness.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "from src.common.xml_parse import parse_xml" in text, rel
        assert "ET.parse" not in text, rel
    text = (ROOT / "examples/advanced/react_pattern.py").read_text(encoding="utf-8")
    assert "evaluate_math_expression" in text
