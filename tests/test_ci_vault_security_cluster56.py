"""vault/security cluster56: command-string judgement census guard.

Static counting audit (2026-12-31): cluster47-55 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector and the terminal
dangerous-command detector, but the single authority both command
faces delegate to was still outside every census --
``src/common/command_value.py`` carries every command-string
pattern for the terminal risk face and the host-command danger
face: ESCALATION_PATTERNS (12 labelled pairs, hit means DENY),
DANGER_PATTERNS (21), _SENSITIVE_RES (20 pattern/description
pairs) and _HARD_DENY_RES (2), plus the sudo detectors -- 57
``re.compile`` calls in 6 module-level containers and 4 inline
``re.*`` calls.  None of it was registered anywhere; exact-text
comparison shows zero literal patterns shared with the
redaction/leak_scan/scan_value mirrors -- a divergent copy:
redaction gaining a shape never reaches command judgement, and
pasting a mirror pattern in is invisible.  This guard censuses
the module by AST (no imports, no probe construction): exact
compile/literal/constructed/inline/container inventory, table
shapes and label uniqueness, literal floors against
shrink-to-green, duplicate literal texts pinned to the registered
empty set, mirror overlap pinned to the registered empty set,
version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src/common/command_value.py"
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
CONTAINERS = ["_SUDO_RE", "_SUDO_STDIN_RE", "ESCALATION_PATTERNS",
              "DANGER_PATTERNS", "_SENSITIVE_RES", "_HARD_DENY_RES"]
# name -> (entries, label index, unique labels)
TABLES = {
    "ESCALATION_PATTERNS": (12, 0, 12),
    "DANGER_PATTERNS": (21, 0, 21),
    "_SENSITIVE_RES": (20, 1, 16),
    "_HARD_DENY_RES": (2, 0, 2),
}
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")


def _tree(path):
    return ast.parse(Path(path).read_text("utf-8"))


def _is_compile(node):
    return (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "compile")


def _literals(tree):
    return [n.args[0].value for n in ast.walk(tree)
            if _is_compile(n) and n.args
            and isinstance(n.args[0], ast.Constant)
            and isinstance(n.args[0].value, str)]


def _stats(tree):
    compiles = [n for n in ast.walk(tree) if _is_compile(n)]
    literals = _literals(tree)
    inline = sum(
        1 for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in INLINE_VERBS
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "re")
    containers = []
    for node in tree.body:
        target = None
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            target = node.targets[0].id
        elif (isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)):
            target = node.target.id
        if target and any(_is_compile(n) for n in ast.walk(node)):
            containers.append(target)
    return ((len(compiles), len(literals),
             len(compiles) - len(literals), inline, len(containers)),
            containers, literals)


def _table(name):
    for node in _tree(TARGET).body:
        target = None
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            target = node.targets[0].id
        elif (isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)):
            target = node.target.id
        if target == name:
            return node.value.elts
    raise AssertionError(f"{name} not found")


def test_inventory_exact():
    stats, containers, _ = _stats(_tree(TARGET))
    # Literal floors against shrink-to-green.
    assert stats == (57, 32, 25, 4, 6)
    assert containers == CONTAINERS


def test_table_shapes_and_labels():
    for name, (count, label_idx, unique) in TABLES.items():
        entries = _table(name)
        assert len(entries) == count, name
        assert all(isinstance(e, ast.Tuple) and len(e.elts) == 2
                   for e in entries), name
        labels = [e.elts[label_idx].value for e in entries
                  if isinstance(e.elts[label_idx], ast.Constant)]
        assert len(labels) == count, name
        assert len(set(labels)) == unique, name
        pattern_idx = 1 - label_idx
        assert all(_is_compile(e.elts[pattern_idx])
                   for e in entries), name


def test_duplicates_and_mirror_overlap():
    literals = _literals(_tree(TARGET))
    duplicates = {t for t, n in collections.Counter(literals).items()
                  if n > 1}
    assert duplicates == set()
    mirror_texts = set()
    for mirror in MIRRORS:
        mirror_texts |= set(_literals(_tree(ROOT / mirror)))
    assert len(mirror_texts) >= 300
    assert not (mirror_texts & set(literals))


def test_redaction_version_pin():
    for node in _tree(ROOT / "src/common/redaction.py").body:
        if (isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "REDACTION_VERSION"):
            assert isinstance(node.value, ast.Constant)
            assert node.value.value == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
