"""Guard: empty-or-current-dir segments live once, whole src (46).

Cluster37/40/43 aliased the ("", ".", "..") triple and the
(".", "..") pair to policy_value, but fifteen faces kept spelling
the empty/current-dir pair ("", ".") inline (attachment three
times). One copy drifting ("" lost, ".." creeping in) would judge
the same segment empty/current-dir in one slice and a plain name
-- or traversal -- in the next. Faces reference
policy_value.EMPTY_OR_DOT_SEGMENTS directly; membership semantics
unchanged. The triple and dot/parent pair are different
judgements and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGET = ("", ".")
FACES = {
    "src/ai/host_command/validate.py",
    "src/backup/backup_manager.py",
    "src/common/archive_value.py",
    "src/common/attachment_value.py",
    "src/common/calendar_value.py",
    "src/common/chat_value.py",
    "src/common/log_value.py",
    "src/common/path_glob.py",
    "src/common/relay_value.py",
    "src/common/shell_value.py",
    "src/computer/terminal/credential_files.py",
    "src/desktop/tray.py",
    "src/gateway/files.py",
    "src/voice/wake.py",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and tuple(sorted(vals)) == tuple(sorted(TARGET))):
                hits.append(node.lineno)
    return hits


def test_no_literal_empty_or_dot_copies_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        if rel == "src/common/policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{rel}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 14
    for name in sorted(FACES):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert "EMPTY_OR_DOT_SEGMENTS" in src, name
        assert "policy_value import" in src, name


def test_authority_value():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    found = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id == "EMPTY_OR_DOT_SEGMENTS":
            found = ast.literal_eval(node.value)
    assert tuple(found) == TARGET
    # membership semantics the faces relied on
    assert "" in found
    assert "." in found
    assert ".." not in found
    assert "a" not in found
