"""vault/security cluster63: judgement-authority census III.

Static counting audit (2026-12-31): cluster47-62 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner, four leftover secret/induction
scanners, three command-approval gates, four leftover security
gates and the grant/vault/archive/path plus schema/sbom/session/
installer judgement authorities, but the next four judgement
authorities in ``src/common`` were still outside every census --
``jira_value.py`` (Jira issue/project/user/sprint/board/comment/
attachment write+read shape judgement), ``intel_value.py`` (Intel
client/budget verdict shape), ``api_usage_value.py`` (API-usage
observation-ledger method/template/status/row shapes; the ledger is
deletion-gate evidence, so a leaked id/token shape must never be
stored) and ``desktop_value.py`` (desktop verdict/input shape:
window-icon, stop-log, no-window-flags, shell capability).  None of
it was registered anywhere; exact-text comparison shows zero of
their 25 literal compile patterns shared with the
redaction/leak_scan/scan_value mirrors -- divergent copies:
redaction gaining a shape never reaches these authorities, and
pasting a mirror pattern in is invisible.  One pattern text is
duplicated across the four (the bounded name-shape pattern, twice)
and is pinned as the exact registered duplicate set.  This guard
censuses the four modules by AST (no imports, no probe
construction): exact compile/literal/constructed/inline inventory,
table shapes and label uniqueness, floors against shrink-to-green,
mirror overlap pinned to the registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/jira_value.py": (7, 7, 0, 0),
    "src/common/intel_value.py": (6, 6, 0, 1),
    "src/common/api_usage_value.py": (6, 6, 0, 1),
    "src/common/desktop_value.py": (6, 6, 0, 0),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
REGISTERED_DUPLICATES = {
    "[A-Za-z0-9_.\\-]{1,64}",
}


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


def _check_tables(rel, tables, dicts=()):
    tree = _tree(ROOT / rel)
    for name, size in tables:
        values = _str_table(_module_attr(tree, name))
        assert len(values) == size, name
        assert len(set(values)) == size, name
    for name, size in dicts:
        node = _module_attr(tree, name)
        assert isinstance(node, ast.Dict), name
        keys = [k.value for k in node.keys
                if isinstance(k, ast.Constant)]
        assert len(node.keys) == size, name
        assert len(keys) == size, name
        assert len(set(keys)) == size, name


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
    _check_tables(
        "src/common/jira_value.py",
        (("__all__", 34), ("_TRANSITION_FORBIDDEN", 5)))
    _check_tables(
        "src/common/intel_value.py",
        (("_GAP_STATES", 4),))
    _check_tables(
        "src/common/api_usage_value.py",
        (("STATUS_CLASSES", 5), ("CALLER_CLASSES", 5)))
    _check_tables(
        "src/common/desktop_value.py",
        (("SHELL_CAPABILITY_ORIGINS", 2),
         ("SHELL_CAPABILITY_SCOPES", 2),
         ("_CONTENT_KINDS", 2), ("_BOUND_EFFECTS", 3),
         ("_BUILD_MODES", 3), ("_BUILD_FEATURES", 5)),
        (("_CATEGORY_CANON", 3), ("_RENDERER_FLAGS", 6)))
    # Numeric caps: MAX_/DEFAULT_ module constants per authority.
    for rel, expected in (("src/common/jira_value.py", 0),
                          ("src/common/intel_value.py", 0),
                          ("src/common/api_usage_value.py", 2),
                          ("src/common/desktop_value.py", 0)):
        caps = 0
        for node in _tree(ROOT / rel).body:
            if (isinstance(node, ast.Assign)
                    and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id.startswith(
                        ("MAX_", "DEFAULT_"))):
                caps += 1
        assert caps == expected, rel


def test_duplicates_and_mirror_overlap():
    texts = []
    for rel in TARGETS:
        texts += _literals(_tree(ROOT / rel))
    assert len(texts) == 25
    duplicates = {t for t, n in collections.Counter(texts).items()
                  if n > 1}
    assert duplicates == REGISTERED_DUPLICATES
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
