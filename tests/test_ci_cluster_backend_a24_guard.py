"""Guard: every subprocess run/call/check_* in scripts/** and src/** is bounded.

A23 bounded top-level scripts/*.py subprocess.run only. The same hole
remained one level down (scripts/acceptance, scripts/release,
scripts/ops e2e helpers: taskkill/icacls/git/CLI children with no
timeout) and in the sibling verbs (subprocess.call in
bump_release_page, check_output in lint_audit_claims). A hung child
burns the whole job budget and dies with no verdict. dual_engine
generated judgement faces are excluded (isolation transport, own
contract); Popen takes no timeout kwarg (communicate does).
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERBS = {"run", "call", "check_call", "check_output"}


def _calls():
    for base in ("scripts", "src"):
        for path in sorted((ROOT / base).rglob("*.py")):
            if "dual_engine" in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr in VERBS
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "subprocess"):
                    yield path.relative_to(ROOT).as_posix(), node


def test_every_subprocess_call_has_timeout():
    missing = [f"{name}:{node.lineno}" for name, node in _calls()
               if not any(k.arg == "timeout" for k in node.keywords)]
    assert missing == []


def test_guard_covers_the_known_faces():
    calls = list(_calls())
    assert len(calls) >= 45
    names = {name for name, _ in calls}
    assert {"scripts/acceptance/account_tree_e2e.py",
            "scripts/release/freeze_checks.py",
            "scripts/lint_audit_claims.py",
            "scripts/bump_release_page.py"} <= names
