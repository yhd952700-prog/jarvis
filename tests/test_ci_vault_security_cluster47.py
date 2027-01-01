"""vault/security cluster47: satellite redactor pattern census guard.

Static counting audit (2026-12-31): clusters 39-46 censused the three
mirror modules (redaction/leak_scan/scan_value) by name, text,
container, constructed and inline shapes.  Three satellite redactors
sat outside every census: ``src/ai/distill.py`` (its own 12-entry
``_SECRET_PATTERNS`` table feeding ``sanitize_text``),
``src/knowledge/pii.py`` (formerly 12 module-level PII patterns;
regex core deleted in the Presidio face, now a policy shell
delegating to presidio_pii/redaction) and
``src/common/screen_privacy.py`` (5 masking
patterns).  None of their module-level compiles was registered
anywhere, and exact-text comparison against the mirror modules shows
zero shared pattern texts -- they are divergent weaker copies, so a
pattern added to redaction never reaches them and a copy pasted into
one of them would be invisible.  This guard censuses the satellites by
AST (no imports, no probe construction): exact container inventory,
literal/constructed floors against shrink-to-green, zero exact-text
duplicates within the satellites or against the mirror modules, the
single inline ``re.*`` literal, and the version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIRRORS = ("redaction", "leak_scan", "scan_value")
SATELLITES = {
    "distill": "src/ai/distill.py",
    "pii": "src/knowledge/pii.py",
    "screen_privacy": "src/common/screen_privacy.py",
}
EXPECTED_CONTAINERS = {
    "distill": {"_SECRET_PATTERNS": 12, "_TOKEN_RE": 1},
    # Presidio face deleted the hand-written regex core: zero
    # module-level compiles may return (no second authority).
    "pii": {},
    "screen_privacy": {name: 1 for name in (
        "_CARD_CANDIDATE", "_PASSWORD_FIELD", "_PASSWORD_BARE",
        "_LABELLED_ACCOUNT", "_LABELLED_PHONE")},
}
MIN_LITERAL = {"distill": 13, "pii": 0, "screen_privacy": 5}
MIN_CONSTRUCTED = {"distill": 0, "pii": 0, "screen_privacy": 0}
EXPECTED_INLINE = {"distill": 0, "pii": 0, "screen_privacy": 1}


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


def _satellite_census(name):
    tree = _tree(SATELLITES[name])
    containers = collections.Counter()
    literal, constructed = [], 0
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
                    constructed += 1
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
        tree = _tree(f"src/common/{module}.py")
        for node in ast.walk(tree):
            if _is_compile(node):
                text = _literal_text(node)
                if text is not None:
                    texts.add(text)
    return texts


def test_satellite_container_inventory():
    for name in SATELLITES:
        containers, literal, constructed, _ = _satellite_census(name)
        assert dict(containers) == EXPECTED_CONTAINERS[name], (
            name, dict(containers))
        assert len(literal) >= MIN_LITERAL[name], (name, len(literal))
        assert constructed >= MIN_CONSTRUCTED[name], (name, constructed)


def test_satellite_patterns_not_mirror_copies():
    mirror = _mirror_literal_texts()
    assert len(mirror) >= 300, len(mirror)
    seen = collections.Counter()
    for name in SATELLITES:
        _, literal, _, _ = _satellite_census(name)
        for text in literal:
            seen[text] += 1
            assert text not in mirror, (name, text[:60])
    duplicates = {t: c for t, c in seen.items() if c > 1}
    assert duplicates == {}, duplicates


def test_pii_shell_delegates_no_own_patterns():
    text = (ROOT / SATELLITES["pii"]).read_text("utf-8")
    assert "re.compile" not in text
    assert "from src.common.presidio_pii import" in text
    assert "from src.common.redaction import" in text


def test_satellite_inline_census():
    for name in SATELLITES:
        _, _, _, inline = _satellite_census(name)
        assert inline == EXPECTED_INLINE[name], (name, inline)


def test_version_pin():
    tree = _tree("src/common/redaction.py")
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
