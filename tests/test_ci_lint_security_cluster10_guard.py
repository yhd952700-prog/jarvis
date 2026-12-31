"""cluster10: Bandit HIGH gate must cover plugins/packaging/scripts, not src only."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = tuple(t if t.endswith('.py') else t + '/' for t in (
    "src", "plugins", "packaging", "scripts", "examples", "solutions", "Jarvis-O", "release-lock", "skills", "alembic", "sdk", "ui2-clean", "config", "ui2-workbench", "oss-ecosystem", "eap", "spikes", "fuzz", "main.py", "error_types.py"))


def test_bandit_gate_covers_all_shipped_python():
    for rel in (".github/workflows/ci.yml", ".github/workflows/ci-cd.yml"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        lines = [ln for ln in text.splitlines() if "bandit" in ln and " -r src/" in ln]
        assert lines, rel
        for line in lines:
            for target in TARGETS:
                assert target in line, (rel, line)
    gate = (ROOT / "scripts/security_gate.py").read_text(encoding="utf-8")
    assert "default=list(BANDIT_TARGETS)" in gate


def test_no_weak_hash_without_usedforsecurity_outside_src():
    bad = []
    for top in ("plugins", "packaging", "scripts"):
        for path in (ROOT / top).rglob("*.py"):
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


def test_backup_extractall_uses_data_filter_only():
    text = (ROOT / "scripts/ops/backup.py").read_text(encoding="utf-8")
    assert 'tar.extractall(target_dir, filter="data")' in text
    assert "tar.extractall(target_dir)\n" not in text
