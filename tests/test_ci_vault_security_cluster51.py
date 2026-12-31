"""vault/security cluster51: gateway display leak-gate census guard.

Static counting audit (2026-12-31): cluster47/48/49/50 censused the
satellite redactors, the export sentinel, the dual-engine gate and
the governance credential guard, but a seventh satellite scanner was
still outside every census -- ``src/gateway/display.py``, the last
gate before copy reaches the screen: ``is_public_5xx_detail_safe``
decides whether a 5xx detail may pass through unmasked and
``contains_exception_leak`` / ``sanitize_user_copy`` keep stack
traces, SQL, connection strings and secret shapes out of user copy.
None of its 35 module-level compiles (11 containers, incl. the
9-pattern exception-leak extension composed onto the 6-entry
forbidden-5xx table) was registered anywhere; exact-text comparison
shows only 2 patterns shared with the redaction/leak_scan/scan_value
mirrors (the policy-id and section-id shapes), the rest a divergent
weak copy: redaction gaining a leak shape never reaches the display
gate, and pasting a mirror pattern in is invisible.  This guard
censuses it by AST (no imports, no probe construction): exact
container inventory, composition of the two leak tables, literal
floors against shrink-to-green, inline ``re.*`` literal census, no
duplicate pattern text, mirror overlap pinned to the registered
set, and the version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISPLAY = "src/gateway/display.py"
MIRRORS = ("redaction", "leak_scan", "scan_value")
EXPECTED_CONTAINERS = {
    "_MACHINE_PATTERNS": 3,
    "_METRIC_VALUE_PATTERNS": 2,
    "GOVERNANCE_TERM_REPLACEMENTS": 11,
    "_POLICY_ID_RE": 1,
    "_SECTION_ID_RE": 1,
    "_SCRIPT_PATH_RE": 1,
    "_CJK_RE": 1,
    "_ABSOLUTE_PATH_RE": 1,
    "_FORBIDDEN_PUBLIC_5XX_RE": 4,
    "_EXCEPTION_LEAK_RE": 9,
    "_TIMEOUT_SECONDS_RE": 1,
}
REGISTERED_MIRROR_COPIES = {
    r"(?<![A-Za-z0-9])(?:LHX-[A-Z]-|OD-|C-)\d+(?:\.\d+)*(?![A-Za-z0-9])",
    r"§\s*\d+(?:\.\d+)*",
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


def _display_census():
    tree = _tree(DISPLAY)
    containers = collections.Counter()
    literal, constructed, assignments = [], [], {}
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = node.targets[0] if isinstance(node, ast.Assign) \
            else node.target
        if not isinstance(target, ast.Name):
            continue
        assignments[target.id] = node.value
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
    return containers, literal, constructed, assignments, inline


def _mirror_literal_texts():
    texts = set()
    for module in MIRRORS:
        for node in ast.walk(_tree(f"src/common/{module}.py")):
            if _is_compile(node):
                text = _literal_text(node)
                if text is not None:
                    texts.add(text)
    return texts


def test_display_container_inventory_and_composition():
    containers, literal, constructed, assignments, _ = _display_census()
    assert dict(containers) == EXPECTED_CONTAINERS, dict(containers)
    assert len(literal) >= sum(EXPECTED_CONTAINERS.values()), len(literal)
    assert constructed == [], len(constructed)
    forbidden = assignments["_FORBIDDEN_PUBLIC_5XX_RE"].elts
    assert [type(e).__name__ for e in forbidden] == \
        ["Call"] * 4 + ["Name", "Name"], forbidden
    assert [e.id for e in forbidden[4:]] == \
        ["_ABSOLUTE_PATH_RE", "_SCRIPT_PATH_RE"]
    leak = assignments["_EXCEPTION_LEAK_RE"]
    assert isinstance(leak, ast.BinOp) and isinstance(leak.op, ast.Add)
    assert isinstance(leak.left, ast.Name) \
        and leak.left.id == "_FORBIDDEN_PUBLIC_5XX_RE"
    assert len(leak.right.elts) == 9, len(leak.right.elts)
    pairs = assignments["GOVERNANCE_TERM_REPLACEMENTS"].elts
    assert len(pairs) == 11 and all(
        isinstance(p, ast.Tuple) and len(p.elts) == 2
        and _is_compile(p.elts[0])
        and isinstance(p.elts[1], ast.Constant)
        and isinstance(p.elts[1].value, str) for p in pairs)


def test_display_no_duplicate_pattern_text():
    _, literal, _, _, _ = _display_census()
    duplicates = {t: c for t, c in collections.Counter(literal).items()
                  if c > 1}
    assert duplicates == {}, duplicates


def test_display_mirror_overlap_registered():
    _, literal, _, _, _ = _display_census()
    mirror = _mirror_literal_texts()
    assert len(mirror) >= 300, len(mirror)
    assert set(literal) & mirror == REGISTERED_MIRROR_COPIES, \
        sorted(set(literal) & mirror)


def test_display_inline_census_and_version_pin():
    _, _, _, _, inline = _display_census()
    assert inline == 8, inline
    for node in _tree("src/common/redaction.py").body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
