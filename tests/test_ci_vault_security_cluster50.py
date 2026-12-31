"""vault/security cluster50: governance credential-guard census guard.

Static counting audit (2026-12-31): cluster47/48/49 censused the
satellite redactors, the export sentinel and the dual-engine gate,
but a sixth satellite credential scanner was still outside every
census -- ``src/ai/governance_control.py``, whose
``_CREDENTIAL_PATTERNS`` table (12 plaintext-credential shapes:
sk-, gh[pousr]_, AKIA/ASIA, Bearer, private-key block, password /
generic-secret assignment, vendor tokens, JWT, URL userinfo,
Basic auth) backs ``find_credentials``/``scrub_credentials``, the
scrub applied before governed content moves on.  None of its 20
module-level compiles (12 credential + 8 instruction patterns) was
registered anywhere and exact-text comparison shows zero overlap
with the redaction/leak_scan/scan_value mirrors -- a divergent
weak copy: redaction gaining a credential shape never reaches the
governance scrub except via the contains_secret backstop, and
pasting a mirror pattern in is invisible.  This guard censuses it
by AST (no imports, no probe construction): exact container
inventory, label uniqueness, literal floors against
shrink-to-green, inline ``re.*`` literal census, no duplicate
pattern text, mirror overlap pinned to the registered (empty)
set, and the version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = "src/ai/governance_control.py"
MIRRORS = ("redaction", "leak_scan", "scan_value")
EXPECTED_CONTAINERS = {
    "_INSTRUCTION_PATTERNS": 8,
    "_CREDENTIAL_PATTERNS": 12,
}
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


def _governance_census():
    tree = _tree(GOVERNANCE)
    containers = collections.Counter()
    literal, constructed, labels = [], [], []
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
        if target.id in EXPECTED_CONTAINERS:
            for elt in node.value.elts:
                labels.append(elt.elts[0].value)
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


def test_governance_container_inventory_and_labels():
    containers, literal, constructed, labels, _ = _governance_census()
    assert dict(containers) == EXPECTED_CONTAINERS, dict(containers)
    assert len(literal) >= sum(EXPECTED_CONTAINERS.values()), len(literal)
    assert constructed == [], len(constructed)
    assert len(labels) == sum(EXPECTED_CONTAINERS.values()), labels
    assert len(set(labels)) == len(labels), labels


def test_governance_no_duplicate_pattern_text():
    _, literal, _, _, _ = _governance_census()
    duplicates = {t: c for t, c in collections.Counter(literal).items()
                  if c > 1}
    assert duplicates == {}, duplicates


def test_governance_mirror_overlap_registered():
    _, literal, _, _, _ = _governance_census()
    mirror = _mirror_literal_texts()
    assert len(mirror) >= 300, len(mirror)
    assert set(literal) & mirror == REGISTERED_MIRROR_COPIES, \
        sorted(set(literal) & mirror)


def test_governance_inline_census_and_version_pin():
    _, _, _, _, inline = _governance_census()
    assert inline == 0, inline
    for node in _tree("src/common/redaction.py").body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
