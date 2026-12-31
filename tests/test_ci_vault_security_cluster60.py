"""vault/security cluster60: leftover security-gate census.

Static counting audit (2026-12-31): cluster47-59 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner, four leftover secret/induction
scanners and three command-approval gates, but four more security
gates were still outside every census -- ``src/security/phishing.py``
(brand-domain table, shortener/credential-param/urgency/credential-
ask tables feeding the phishing verdict), ``src/security/
protected_paths.py`` (sensitive name/dir/install tables deciding
write/host-command denial), ``src/security/upload_scan.py``
(macro-extension table of the upload safety scan) and
``src/gateway/skill_import.py`` (mapped-key/source-tier/dependency-
operator tables, default limits and bounds, interpreter suffixes and
the forbidden-environment table gating skill import).  None of it was
registered anywhere; exact-text comparison shows zero of their 5
literal compile patterns shared with the redaction/leak_scan/
scan_value mirrors -- divergent copies: redaction gaining a shape
never reaches these gates, and pasting a mirror pattern in is
invisible.  This guard censuses the four modules by AST (no imports,
no probe construction): exact compile/literal/constructed/inline
inventory, table shapes and label uniqueness, floors against
shrink-to-green, mirror overlap pinned to the registered empty set,
version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/security/phishing.py": (1, 1, 0, 0),
    "src/security/protected_paths.py": (0, 0, 0, 0),
    "src/security/upload_scan.py": (0, 0, 0, 0),
    "src/gateway/skill_import.py": (4, 4, 0, 2),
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
        "src/security/phishing.py",
        (("_SHORTENERS", 10), ("_CREDENTIAL_PARAMS", 10),
         ("_URGENCY", 13), ("_CREDENTIAL_ASK", 11),
         ("_TWO_LEVEL_SUFFIXES", 12)),
        (("BRAND_DOMAINS", 11),))
    _check_tables(
        "src/security/protected_paths.py",
        (("_PROTECTED_NAMES", 9), ("_PROTECTED_DIR_NAMES", 2),
         ("_PROTECTED_INSTALL_DIRS", 2),
         ("_PROTECTED_INSTALL_EXTS", 2)))
    _check_tables(
        "src/security/upload_scan.py",
        (("_MACRO_EXTS", 10),))
    _check_tables(
        "src/gateway/skill_import.py",
        (("_MAPPED_KEYS", 14), ("SOURCE_TIERS", 3),
         ("_DEP_OPERATORS", 7), ("_FORBIDDEN_ENV", 7),
         ("_FILENAME_STEMS_NOT_NAMES", 4)),
        (("DEFAULT_LIMITS", 6), ("_LIMIT_BOUNDS", 6),
         ("INTERPRETER_SUFFIX", 3)))


def test_duplicates_and_mirror_overlap():
    texts = []
    for rel in TARGETS:
        texts += _literals(_tree(ROOT / rel))
    assert len(texts) == 5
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
