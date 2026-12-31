"""ci-orphan-cluster41 guard: own compat titles must not read
secret-shaped (rollback refused its own finding), and deployment
gate refs use symbol anchors that survive line insertions."""
import ast
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_compat_finding_titles_judged_clean(tmp_path):
    from src.common.compat_value import judged_required_field
    from src.upgrade.compat import assess_rollback

    tree = ast.parse((ROOT / "src/upgrade/compat.py").read_text(
        encoding="utf-8"))
    titles = [kw.value.value for node in ast.walk(tree)
              if isinstance(node, ast.Call)
              for kw in node.keywords
              if kw.arg == "title" and isinstance(kw.value, ast.Constant)]
    assert len(titles) >= 15
    for title in titles:
        assert judged_required_field(title) is not None, title
    report = assess_rollback(
        tmp_path, target_version="0.1.0", target_schema=1)
    assert len(report.findings) >= 6


def test_deployment_gate_symbol_anchors_resolve():
    spec = importlib.util.spec_from_file_location(
        "gate41", ROOT / "scripts/verify_deployment_gate_vars.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    audit = next(e for e in gate.SEED_GATES if e["var"] == "AUDIT_DB_PATH")
    assert gate.drifted_refs(
        "AUDIT_DB_PATH", tuple(audit["refs"]), ()) == []
    assert gate.drifted_refs(
        "JARVIS_POSTURE_STRICT",
        ["src/security/posture.py::_strict_enabled"], (),
        gate.constant_aliases(["JARVIS_POSTURE_STRICT"]).get(
            "JARVIS_POSTURE_STRICT", ())) == []
    # A job that does not pin the var is still drift, not a free pass.
    assert gate.drifted_refs(
        "AUDIT_DB_PATH", [".github/workflows/ci.yml::lint"], ())
