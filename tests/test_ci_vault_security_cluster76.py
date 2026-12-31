"""vault/security cluster76: judgement-authority census XV.

Static counting audit (2026-12-31): cluster47-75 censused the
satellite redactors and every src/common judgement authority down
through the first 2-compile authority (reserved_boundary stays
out, forbidden probe surface); the next four 2-compile
authorities alphabetically still outside every census were
``atomic_value.py`` (atomic-write shape judgement),
``auth_value.py`` (token/claim judgement), ``automation_value.py``
(flow/home-action judgement) and ``boot_value.py`` (boot shape
judgement).  None registered anywhere; exact-text comparison
shows zero of their 8 literal compile patterns shared with the
redaction/leak_scan/scan_value mirrors and exactly one duplicated
among themselves (the slug shape) -- divergent copies: a mirror
gaining a shape never reaches these authorities, pasting one in
is invisible.  This guard censuses the four by AST (no imports,
no probe construction): exact compile/literal/constructed/inline
inventory, table shapes and label uniqueness, floors against
shrink-to-green, duplicate and mirror overlap pinned, version
pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/atomic_value.py": (2, 2, 0, 0),
    "src/common/auth_value.py": (2, 2, 0, 12),
    "src/common/automation_value.py": (2, 2, 0, 0),
    "src/common/boot_value.py": (2, 2, 0, 0),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
REGISTERED_DUPLICATES = {"[a-z0-9][a-z0-9._-]{0,63}"}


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
        "src/common/atomic_value.py", (("_ENCODINGS", 4),))
    _check_tables(
        "src/common/auth_value.py",
        (("ALGORITHMS", 13), ("RESERVED_CLAIMS", 9),
         ("TOKEN_TYPES", 5), ("_SENSITIVE_SEGMENTS", 43)),
        (("_WRAP_PAIRS", 7),))
    _check_tables(
        "src/common/automation_value.py",
        (("_EXECUTION_MODES", 4), ("_HOME_ACTION_KINDS", 10),
         ("_HOME_DANGEROUS_KINDS", 4), ("_DEPLOY_MODES", 3)))
    # Numeric caps: MAX_/DEFAULT_/_MAX_ module constants per authority.
    for rel, expected in (("src/common/atomic_value.py", 5),
                          ("src/common/auth_value.py", 0),
                          ("src/common/automation_value.py", 4),
                          ("src/common/boot_value.py", 0)):
        caps = 0
        for node in _tree(ROOT / rel).body:
            if (isinstance(node, ast.Assign)
                    and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id.startswith(
                        ("MAX_", "DEFAULT_", "_MAX_"))):
                caps += 1
        assert caps == expected, rel


def test_duplicates_and_mirror_overlap():
    texts = []
    for rel in TARGETS:
        texts += _literals(_tree(ROOT / rel))
    assert len(texts) == 8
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
