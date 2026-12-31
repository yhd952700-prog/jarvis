"""ci-other-cluster-a14: _save x9 + _gate x5 copies -> sole authorities.

Nine ai/data_ops ledgers copied the same _save body and five
slices copied the same probe _gate body; either drifting makes
the same state/probe failure persist/judge differently per
slice.  Authorities: atomic_write.save_ledger_state and
policy_value.probe_gate; callers keep one-line delegates that
pass their own _store_path/_judge (call-time lookup).
"""
import ast
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAVES = [
    "src/data_ops/competitor_watch.py", "src/data_ops/anomaly_rules.py",
    "src/ai/supplier_compare.py", "src/ai/social_queue.py",
    "src/ai/seo_check.py", "src/ai/opinion_monitor.py",
    "src/ai/finance_ledger.py", "src/ai/external_requests.py",
    "src/ai/contract_expiry.py",
]
GATES = [
    "src/office/esign.py", "src/life/trips.py", "src/life/shopping.py",
    "src/life/household.py", "src/calendar_ledger/calendar_store.py",
]


def _funcs(rel):
    tree = ast.parse((ROOT / rel).read_text())
    return {n.name: n for n in tree.body
            if isinstance(n, ast.FunctionDef)}


def _calls(node):
    return [n.func.id for n in ast.walk(node)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]


def test_copies_delegate_to_sole_authorities():
    assert "save_ledger_state" in _funcs("src/common/atomic_write.py")
    assert "probe_gate" in _funcs("src/common/policy_value.py")
    for rel in SAVES:
        node = _funcs(rel)["_save"]
        assert _calls(node) == ["save_ledger_state"], rel
        assert "atomic_write_json" not in (ROOT / rel).read_text() \
            .split("def _save")[1].split("\ndef ")[0], rel
    for rel in GATES:
        funcs = _funcs(rel)
        node = funcs.get("_gate") or funcs["_probe_gate"]
        assert _calls(node) == ["probe_gate"], rel
        src = ast.get_source_segment((ROOT / rel).read_text(), node)
        assert "error_stage" not in src, rel


def test_authority_behavior(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT))
    from src.common.atomic_write import save_ledger_state
    from src.common.policy_value import probe_gate

    target = tmp_path / "ledger.json"
    seen = []
    save_ledger_state(lambda p: seen.append(p) or target,
                      {"a": 1}, path="given")
    assert seen == ["given"]
    assert json.loads(target.read_text()) == {"a": 1}

    calls = []
    def judge(method, envelope, facts, errors):
        calls.append((method, envelope, facts, errors))
        return {"action": "ok"}
    err = ValueError("boom")
    facts = {"x": 1}
    out = probe_gate(judge, "m", "env", "space", facts,
                     {"first": err, "second": err})
    assert out == {"action": "ok"}
    assert calls[0][2] == {"phase": "space", "x": 1,
                           "outcome": "error", "error_stage": "first"}
    assert facts == {"x": 1}  # caller dict never mutated
    probe_gate(judge, "m", "env", "space", {"x": 2}, {})
    assert calls[1][2] == {"phase": "space", "x": 2}
