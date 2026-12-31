"""vault/security cluster61: judgement-authority census.

Static counting audit (2026-12-31): cluster47-60 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner, four leftover secret/induction
scanners, three command-approval gates and four leftover security
gates, but four judgement authorities in ``src/common`` were still
outside every census -- ``grant_value.py`` (connect-apps/RBAC/
consent grant shape, the face deciding whether a grant row grants),
``vault_value.py`` (SecretManager/VaultClient/vault-posture shape:
path-segment traversal, plaintext-http non-loopback, namespace
synonyms, transit key types), ``archive_value.py`` (untrusted
release-archive member judgement: sensitive segments, ADS/reserved
names, zip-bomb caps) and ``path_value.py`` (store-filename/glob
protection judgement).  None of it was registered anywhere;
exact-text comparison shows zero of their 23 literal compile
patterns shared with the redaction/leak_scan/scan_value mirrors --
divergent copies: redaction gaining a shape never reaches these
authorities, and pasting a mirror pattern in is invisible.  Two
pattern texts are duplicated between archive_value and path_value
(the word-run and non-ASCII-run shapes) and are pinned as the exact
registered duplicate set.  This guard censuses the four modules by
AST (no imports, no probe construction): exact compile/literal/
constructed/inline inventory, table shapes and label uniqueness,
floors against shrink-to-green, mirror overlap pinned to the
registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/grant_value.py": (9, 7, 2, 5),
    "src/common/vault_value.py": (5, 5, 0, 6),
    "src/common/archive_value.py": (6, 6, 0, 10),
    "src/common/path_value.py": (5, 5, 0, 1),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
REGISTERED_DUPLICATES = {
    "[^\\W_]+",
    "(?<=[A-Za-z0-9_-])[^\\x00-\\x7f]+(?=[A-Za-z0-9_-])",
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
    _check_tables("src/common/grant_value.py", (("__all__", 20),))
    _check_tables(
        "src/common/vault_value.py",
        (("__all__", 32), ("_NAMESPACE_SYNONYMS", 6),
         ("_TRANSIT_KEY_TYPES", 13)),
        (("_WRAPPERS", 5),))
    _check_tables(
        "src/common/archive_value.py",
        (("__all__", 6), ("_SENSITIVE_SEGMENTS", 18),
         ("_SENSITIVE_SQUASHED", 6)),
        (("_SUPERSCRIPT", 3),))
    _check_tables("src/common/path_value.py", (("__all__", 10),))
    # Illegal-component character sets: frozenset of one literal.
    for rel, name in (("src/common/archive_value.py",
                       "_ILLEGAL_SEGMENT"),
                      ("src/common/path_value.py",
                       "_ILLEGAL_COMPONENT")):
        node = _module_attr(_tree(ROOT / rel), name)
        assert isinstance(node, ast.Call), name
        assert isinstance(node.args[0], ast.Constant), name
        assert node.args[0].value == '<>:"|?*', name
    # Grant numeric caps: MAX_/DEFAULT_ module constants.
    caps = 0
    for node in _tree(ROOT / "src/common/grant_value.py").body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id.startswith(("MAX_", "DEFAULT_"))):
            caps += 1
    assert caps == 10


def test_duplicates_and_mirror_overlap():
    texts = []
    for rel in TARGETS:
        texts += _literals(_tree(ROOT / rel))
    assert len(texts) == 23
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
