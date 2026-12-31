"""vault/security cluster59: command/selfmod gate scanner census.

Static counting audit (2026-12-31): cluster47-58 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner and four leftover secret/induction
scanners, but three command-approval gates were still outside every
census -- ``src/ai/runtime_self_protection.py`` (5 compile patterns
plus deleting/directory-change command tables wired into the
approval floor, unbypassable by yolo/approvals-off/cron modes),
``src/ai/host_command/validate.py`` (6 compile patterns for
encoded/spliced/base64 commands plus dangerous-flag, protected-
basename and delete/install/system program tables deciding DENY vs
human approval, sibling of the cluster58 induction census) and
``src/selfmod/gates.py`` (7 compile patterns plus the G0-G14 gate
order and the permanent forbidden prefix/name tables re-checked
independently of PathPolicy).  None of it was registered anywhere;
exact-text comparison shows zero of their 18 literal compile
patterns shared with the redaction/leak_scan/scan_value mirrors --
divergent copies: redaction gaining a shape never reaches these
gates, and pasting a mirror pattern in is invisible.  This guard
censuses the three modules by AST (no imports, no probe
construction): exact compile/literal/constructed/inline inventory,
table shapes and label uniqueness, floors against shrink-to-green,
mirror overlap pinned to the registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/ai/runtime_self_protection.py": (5, 5, 0, 7),
    "src/ai/host_command/validate.py": (6, 6, 0, 7),
    "src/selfmod/gates.py": (7, 7, 0, 1),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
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


def _module_attr(tree, name):
    for node in tree.body:
        target = None
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            target = node.targets[0].id
        elif (isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)):
            target = node.target.id
        if target == name:
            return node.value
    raise AssertionError(f"{name} not found")


def _str_table(node):
    # frozenset({...}) / frozenset((...)) or a plain tuple/list of str.
    if isinstance(node, ast.Call):
        assert isinstance(node.func, ast.Name)
        assert node.func.id == "frozenset"
        node = node.args[0]
    assert isinstance(node, (ast.Tuple, ast.List, ast.Set))
    values = []
    for elt in node.elts:
        assert isinstance(elt, ast.Constant)
        assert isinstance(elt.value, str)
        values.append(elt.value)
    return values


def test_inventory_exact():
    for rel, expected in TARGETS.items():
        tree = _tree(ROOT / rel)
        compiles = [n for n in ast.walk(tree) if _is_compile(n)]
        literals = _literals(tree)
        inline = sum(
            1 for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr in INLINE_VERBS
            and isinstance(n.func.value, ast.Name)
            and n.func.value.id == "re")
        # Literal floors against shrink-to-green.
        assert (len(compiles), len(literals),
                len(compiles) - len(literals), inline) == expected, rel


def test_table_shapes_and_labels():
    runtime = _tree(ROOT / "src/ai/runtime_self_protection.py")
    for name, size in (("_COMMAND_PREFIXES", 7),
                       ("_DELETING_COMMANDS", 7),
                       ("_DIRECTORY_CHANGE_COMMANDS", 2),
                       ("_DIRECTORY_POP_COMMANDS", 1)):
        values = _str_table(_module_attr(runtime, name))
        assert len(values) == size, name
        assert len(set(values)) == size, name

    validate = _tree(ROOT / "src/ai/host_command/validate.py")
    for name, size in (("DANGEROUS_FLAGS", 11),
                       ("_CODE_EXTENSIONS", 21),
                       ("_WRITE_VERBS", 8),
                       ("_PROTECTED_BASENAMES", 6),
                       ("_DELETE_PROGRAMS", 6),
                       ("_INSTALL_PROGRAMS", 10),
                       ("_SYSTEM_PROGRAMS", 14)):
        values = _str_table(_module_attr(validate, name))
        assert len(values) == size, name
        assert len(set(values)) == size, name

    gates = _tree(ROOT / "src/selfmod/gates.py")
    order = _str_table(_module_attr(gates, "GATE_ORDER"))
    assert order == [f"G{i}" for i in range(15)]
    names = _module_attr(gates, "GATE_NAMES")
    assert isinstance(names, ast.Dict) and len(names.keys) == 15
    assert [k.value for k in names.keys] == order
    for name, size in (("FRONTEND_PREFIXES", 2),
                       ("PACKAGING_PREFIXES", 2),
                       ("PACKAGING_ARTIFACT_PREFIXES", 3),
                       ("PACKAGING_ARTIFACT_SUFFIXES", 4),
                       ("FORBIDDEN_PREFIXES", 18),
                       ("FORBIDDEN_NAMES", 18),
                       ("GOVERNANCE_DOCS", 6)):
        values = _str_table(_module_attr(gates, name))
        assert len(values) == size, name
        assert len(set(values)) == size, name


def test_duplicates_and_mirror_overlap():
    texts = []
    for rel in TARGETS:
        texts += _literals(_tree(ROOT / rel))
    assert len(texts) == 18
    duplicates = {t for t, n in collections.Counter(texts).items()
                  if n > 1}
    assert duplicates == set()
    mirror_texts = set()
    for mirror in MIRRORS:
        mirror_texts |= set(_literals(_tree(ROOT / mirror)))
    assert len(mirror_texts) >= 300
    assert not (mirror_texts & set(texts))


def test_redaction_version_pin():
    for node in _tree(ROOT / "src/common/redaction.py").body:
        if (isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "REDACTION_VERSION"):
            assert isinstance(node.value, ast.Constant)
            assert node.value.value == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
