"""ci-other-cluster-a12: intel probe scaffolding single authority.

The legacy-order probe class and the space gate were copied
verbatim into intelligence/decision, evaluate_plan and
recommend_intent; a copy drifting (stop/error/refusal shape,
space-claim kinds) would judge the same input differently per
slice.  All three now subclass/delegate to
``src.intelligence._common.IntelProbe`` / ``probe_space_gate``
with only their own TS ``_judge`` face injected.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTEL = ROOT / "src" / "intelligence"
MODULES = {
    "decision.py": "_DecisionProbe",
    "evaluate_plan.py": "_EvaluatePlanProbe",
    "recommend_intent.py": "_RecommendIntentProbe",
}


def test_probe_scaffolding_single_authority():
    for fname, probe_name in MODULES.items():
        src = (INTEL / fname).read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in tree.body:
            if isinstance(node, ast.ClassDef) \
                    and node.name == probe_name:
                bases = [ast.unparse(b) for b in node.bases]
                assert bases == ["IntelProbe"], (fname, bases)
                methods = [m.name for m in node.body
                           if isinstance(m, ast.FunctionDef)]
                assert methods == ["__init__"], (fname, methods)
            if isinstance(node, ast.FunctionDef) \
                    and node.name == "_space_gate":
                seg = ast.get_source_segment(src, node) or ""
                assert "probe_space_gate(" in seg, fname
                assert "space_probe" not in seg, fname
    common = (INTEL / "_common.py").read_text(encoding="utf-8")
    assert common.count("class IntelProbe") == 1
    assert common.count("def probe_space_gate") == 1


def test_intel_probe_behavior():
    from src.intelligence._common import IntelProbe, probe_space_gate

    seen = {}

    def fake_judge(method, envelope, facts, errors, refusals):
        seen.update(method=method, envelope=envelope,
                    facts=dict(facts), errors=dict(errors),
                    refusals=dict(refusals))
        return {"action": "continue"}

    probe = IntelProbe("forecast", fake_judge)
    assert probe.facts == {"phase": "body",
                           "method_kind": "forecast",
                           "stop": None, "error_source": None}
    assert not probe.stopped
    probe.refuse("refuse_x", "x required")
    assert probe.stopped
    assert probe.judge("m", "space-1") == {"action": "continue"}
    assert seen["refusals"] == {"refuse_x": "x required"}

    probe2 = IntelProbe("eval", fake_judge)
    boom = RuntimeError("boom")
    probe2.error("get_probe", boom)
    assert probe2.facts["stop"] == "error"
    assert probe2.facts["error_source"] == "get_probe"
    assert probe2.errors == {"get_probe": boom}

    # space gate: valid claim travels as itself, invalid under
    # global_legacy with the legacy kind, refusal message kept
    assert probe_space_gate(fake_judge, "global_legacy", "m",
                            "space-1", label="decision",
                            show_action=False) == "space-1"
    assert seen["facts"]["space_kind"] == "ok"
    assert probe_space_gate(fake_judge, "global_legacy", "m",
                            "  ", label="decision",
                            show_action=False) == "global_legacy"
    assert seen["facts"]["space_kind"] == "blank"
    assert probe_space_gate(fake_judge, "global_legacy", "m",
                            42, label="decision",
                            show_action=False) == "global_legacy"
    assert seen["facts"]["space_kind"] == "not_str"
    assert seen["refusals"] == {"refuse_space": "space_id required"}

    def bad_judge(method, envelope, facts, errors, refusals):
        return {"action": "refuse_space"}

    try:
        probe_space_gate(bad_judge, "global_legacy", "m", "s",
                         label="evaluate-plan")
    except TypeError as exc:
        assert str(exc) == ("intel evaluate-plan space verdict "
                            "unexpected: 'refuse_space'")
    else:
        raise AssertionError("unexpected verdict must raise")
    try:
        probe_space_gate(bad_judge, "global_legacy", "m", "s",
                         label="decision", show_action=False)
    except TypeError as exc:
        assert str(exc) == "intel decision space verdict unexpected"
    else:
        raise AssertionError("unexpected verdict must raise")
