"""cluster11: Bandit HIGH gate covers every shipped (non-tests) Python tree.

cluster10 expanded the gate to src/plugins/packaging/scripts, but the
--hard face in security_gate.scan_bandit still scanned src/ only, and
examples/alembic/sdk/ui2*/release-lock/... shipped Python sat outside
every bandit line (3 unlabelled md5 fingerprints included).
"""
import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _shipped_python_tops():
    try:
        out = subprocess.run(
            ["git", "ls-files", "*.py"], cwd=ROOT,
            capture_output=True, text=True, timeout=60, check=True).stdout
        paths = out.splitlines()
    except Exception:
        paths = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*.py")]
    tops = set()
    for rel in paths:
        parts = Path(rel).parts
        if parts[0] in ("tests",) or parts[0].startswith("."):
            continue
        tops.add(parts[0])
    return tops


def _bandit_targets():
    tree = ast.parse((ROOT / "scripts/security_gate.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "BANDIT_TARGETS"
                for t in node.targets):
            return set(ast.literal_eval(node.value))
    raise AssertionError("BANDIT_TARGETS missing in security_gate.py")


def test_bandit_covers_all_shipped_python():
    tops = _shipped_python_tops()
    targets = _bandit_targets()
    assert tops <= targets, sorted(tops - targets)
    for rel in (".github/workflows/ci.yml", ".github/workflows/ci-cd.yml"):
        lines = [ln for ln in (ROOT / rel).read_text(encoding="utf-8").splitlines()
                 if "bandit" in ln and " -r src/" in ln]
        assert lines, rel
        for line in lines:
            for top in tops:
                token = top if top.endswith(".py") else top + "/"
                assert token in line, (rel, top, line)
    gate = (ROOT / "scripts/security_gate.py").read_text(encoding="utf-8")
    assert '["-r", *BANDIT_TARGETS,' in gate
    assert '["-r", "src/",' not in gate
    assert "default=list(BANDIT_TARGETS)" in gate


def test_no_unlabelled_weak_hash_in_newly_covered_trees():
    bad = []
    for top in ("ui2-clean", "ui2-workbench", "examples", "alembic", "sdk",
                "solutions", "Jarvis-O", "release-lock", "skills", "config",
                "oss-ecosystem", "eap", "spikes", "fuzz"):
        base = ROOT / top
        if not base.is_dir():
            continue
        for path in base.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fn = node.func
                if (isinstance(fn, ast.Attribute) and fn.attr in ("md5", "sha1")
                        and isinstance(fn.value, ast.Name) and fn.value.id == "hashlib"
                        and not any(k.arg == "usedforsecurity" for k in node.keywords)):
                    bad.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert bad == []
