"""vault/security cluster48: export sentinel pattern census guard.

Static counting audit (2026-12-31): cluster47 censused the three
satellite redactors (distill/pii/screen_privacy) but missed a fourth
satellite scanner -- ``src/portable_export/sentinel.py``, the export
credential sentinel whose 19-entry ``_PATTERNS`` table is the last
fail-closed gate before an export package is written.  None of its
19 compiles was registered anywhere, and exact-text comparison shows
2 of them (SendGrid ``SG.`` and Twilio ``SK``+32hex) are verbatim
copies of redaction patterns while the other 17 are divergent --
either side drifting was invisible.  This guard censuses the
sentinel by AST (no imports, no probe construction): exact container
and label inventory, literal/constructed floors against
shrink-to-green, the constructed patterns must build on the shared
``_PLACEHOLDER`` fragment, zero inline ``re.*`` literals, no
duplicate pattern text inside the table, the mirror overlap pinned
to exactly the 2 registered copies, and the version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SENTINEL = "src/portable_export/sentinel.py"
MIRRORS = ("redaction", "leak_scan", "scan_value")
EXPECTED_LABELS = 19
MIN_LITERAL = 17
MIN_CONSTRUCTED = 2
REGISTERED_MIRROR_COPIES = {
    r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}",
    r"\bSK[0-9a-f]{32}\b",
}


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


def _sentinel_census():
    tree = _tree(SENTINEL)
    containers = collections.Counter()
    literal, constructed = [], []
    labels = []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = node.targets[0] if isinstance(node, ast.Assign) \
            else node.target
        if not isinstance(target, ast.Name):
            continue
        if target.id == "_PATTERNS" and isinstance(node.value, ast.List):
            for entry in node.value.elts:
                if isinstance(entry, ast.Tuple) and entry.elts and \
                        isinstance(entry.elts[0], ast.Constant):
                    labels.append(entry.elts[0].value)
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
    return containers, literal, constructed, labels, inline


def _mirror_literal_texts():
    texts = set()
    for module in MIRRORS:
        for node in ast.walk(_tree(f"src/common/{module}.py")):
            if _is_compile(node):
                text = _literal_text(node)
                if text is not None:
                    texts.add(text)
    return texts


def test_sentinel_container_and_label_inventory():
    containers, literal, constructed, labels, _ = _sentinel_census()
    assert dict(containers) == {"_PATTERNS": EXPECTED_LABELS}, \
        dict(containers)
    assert len(labels) == EXPECTED_LABELS, len(labels)
    assert len(set(labels)) == EXPECTED_LABELS, labels
    assert len(literal) >= MIN_LITERAL, len(literal)
    assert len(constructed) >= MIN_CONSTRUCTED, len(constructed)


def test_sentinel_constructed_patterns_use_placeholder():
    _, _, constructed, _, _ = _sentinel_census()
    for node in constructed:
        names = {sub.id for sub in ast.walk(node)
                 if isinstance(sub, ast.Name)}
        assert "_PLACEHOLDER" in names, ast.dump(node)[:120]


def test_sentinel_mirror_overlap_registered():
    _, literal, _, _, _ = _sentinel_census()
    duplicates = {t: c for t, c in collections.Counter(literal).items()
                  if c > 1}
    assert duplicates == {}, duplicates
    mirror = _mirror_literal_texts()
    assert len(mirror) >= 300, len(mirror)
    assert set(literal) & mirror == REGISTERED_MIRROR_COPIES, \
        sorted(set(literal) & mirror)


def test_sentinel_inline_census_and_version_pin():
    _, _, _, _, inline = _sentinel_census()
    assert inline == 0, inline
    for node in _tree("src/common/redaction.py").body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
