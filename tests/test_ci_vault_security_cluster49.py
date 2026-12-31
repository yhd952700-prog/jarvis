"""vault/security cluster49: dual-engine gate pattern census guard.

Static counting audit (2026-12-31): cluster47/48 censused the
satellite redactors and the export sentinel, but a fifth satellite
credential scanner was still outside every census --
``src/dual_engine/gate.py``, the sole Python adjudication point
before a Node sidecar call executes.  Its ``_SECRET_VALUE_PATTERNS``
table (6 plaintext-secret shapes: private-key header, sk-, AKIA,
gh[pousr]_, xox[baprs]-, Bearer) rejects secret-shaped strings in any
field value, yet none of its 28 module-level compiles was registered
anywhere and exact-text comparison shows zero overlap with the
redaction/leak_scan/scan_value mirrors -- a divergent weak copy:
redaction gaining a secret shape never reaches the sidecar gate, and
pasting a mirror pattern in is invisible.  This guard censuses the
gate by AST (no imports, no probe construction): exact container
inventory, literal floors against shrink-to-green, inline ``re.*``
literal census, no duplicate pattern text, mirror overlap pinned to
the registered (empty) set, and the version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = "src/dual_engine/gate.py"
MIRRORS = ("redaction", "leak_scan", "scan_value")
EXPECTED_CONTAINERS = {
    "_TOKEN_RE": 1,
    "_VAULT_REF_RE": 1,
    "_SECRET_VALUE_PATTERNS": 6,
    "_FORBIDDEN_SIDECAR_PATTERNS": 7,
    "_FLOOR_PATTERNS": 6,
    "_DETECTION_PATTERNS": 7,
}
MIN_INLINE = 4
REGISTERED_MIRROR_COPIES = set()


def _tree(path):
    return ast.parse((ROOT / path).read_text("utf-8"))


def _is_compile(node):
    return (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "compile"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "re")


def _literal_text(node):
    if node.args and isinstance(node.args[0], ast.Constant) \
            and isinstance(node.args[0].value, str):
        return node.args[0].value
    return None


def _gate_census():
    tree = _tree(GATE)
    containers = collections.Counter()
    literal, constructed = [], []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = node.targets[0] if isinstance(node, ast.Assign) \
            else node.target
        if not isinstance(target, ast.Name):
            continue
        for sub in ast.walk(node):
            if _is_compile(sub):
                containers[target.id] += 1
                text = _literal_text(sub)
                if text is None:
                    constructed.append(sub)
                else:
                    literal.append(text)
    inline = sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "re"
        and node.func.attr != "compile"
        and _literal_text(node) is not None)
    return containers, literal, constructed, inline


def _mirror_literal_texts():
    texts = set()
    for module in MIRRORS:
        for node in ast.walk(_tree(f"src/common/{module}.py")):
            if _is_compile(node):
                text = _literal_text(node)
                if text is not None:
                    texts.add(text)
    return texts


def test_gate_container_inventory():
    containers, literal, constructed, _ = _gate_census()
    assert dict(containers) == EXPECTED_CONTAINERS, dict(containers)
    assert len(literal) >= sum(EXPECTED_CONTAINERS.values()), len(literal)
    assert constructed == [], len(constructed)


def test_gate_no_duplicate_pattern_text():
    _, literal, _, _ = _gate_census()
    duplicates = {t: c for t, c in collections.Counter(literal).items()
                  if c > 1}
    assert duplicates == {}, duplicates


def test_gate_mirror_overlap_registered():
    _, literal, _, _ = _gate_census()
    mirror = _mirror_literal_texts()
    assert len(mirror) >= 300, len(mirror)
    assert set(literal) & mirror == REGISTERED_MIRROR_COPIES, \
        sorted(set(literal) & mirror)


def test_gate_inline_census_and_version_pin():
    _, _, _, inline = _gate_census()
    assert inline >= MIN_INLINE, inline
    for node in _tree("src/common/redaction.py").body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
