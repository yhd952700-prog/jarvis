"""vault/security cluster62: judgement-authority census II.

Static counting audit (2026-12-31): cluster47-61 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner, four leftover secret/induction
scanners, three command-approval gates, four leftover security
gates and the grant/vault/archive/path judgement authorities, but
the next four judgement authorities in ``src/common`` were still
outside every census -- ``schema_value.py`` (schema/JSON-schema/
OpenAPI shape judgement incl. the catastrophic-pattern face and
secret-prefix segments), ``sbom_value.py`` (SBOM/lockfile shape:
pinned/version/hash/purl/vuln-id patterns, licence and secret-label
tables), ``session_value.py`` (session identity/shape judgement,
secret-shaped text) and ``installer_value.py`` (installer-gate
shape: stamp/version/manifest-URL/backup-root judgement).  None of
it was registered anywhere; exact-text comparison shows zero of
their 32 literal compile patterns shared with the
redaction/leak_scan/scan_value mirrors -- divergent copies:
redaction gaining a shape never reaches these authorities, and
pasting a mirror pattern in is invisible.  One pattern text is
duplicated inside schema_value itself (the name-shape pattern,
twice) and is pinned as the exact registered duplicate set.  This
guard censuses the four modules by AST (no imports, no probe
construction): exact compile/literal/constructed/inline inventory,
table shapes and label uniqueness, floors against shrink-to-green,
mirror overlap pinned to the registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/schema_value.py": (16, 13, 3, 33),
    "src/common/sbom_value.py": (9, 8, 1, 18),
    "src/common/session_value.py": (8, 7, 1, 25),
    "src/common/installer_value.py": (6, 6, 0, 0),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
REGISTERED_DUPLICATES = {
    "[A-Za-z0-9][A-Za-z0-9_.\\-]*\\Z",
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
    if isinstance(node, ast.Name):
        # Aliased authority table (e.g. SECRET_PREFIX_SEGMENTS
        # from policy_value): census the authority literal.
        node = _module_attr(
            _tree(ROOT / "src/common/policy_value.py"), node.id)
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
        "src/common/schema_value.py",
        (("_RULE_KEYS", 8), ("_JSON_SCHEMA_TYPES", 7),
         ("_JSON_SCHEMA_KEYWORDS", 65), ("_SUBSCHEMA_KEYS", 12),
         ("_SCHEMA_LIST_KEYS", 4), ("_SCHEMA_MAP_KEYS", 5),
         ("_NUMBER_KEYS", 5), ("_COUNT_KEYS", 8),
         ("_TEXT_KEYS", 12), ("_BOOL_KEYS", 5),
         ("_OPENAPI_METHODS", 8), ("_SECRET_PREFIX_SEGMENTS", 6),
         ("_OPENAPI_OPERATION_KEYS", 12),
         ("_OPENAPI_PARAMETER_KEYS", 13), ("_OPENAPI_TOP_KEYS", 10),
         ("_OPENAPI_COMPONENT_KEYS", 10)),
        (("TYPE_MAP", 11),))
    _check_tables(
        "src/common/sbom_value.py",
        (("_NO_LICENSE", 12), ("_COMPONENT_TYPES", 14),
         ("_COMPONENT_SCOPES", 3), ("_SEVERITY_TYPES", 3),
         ("_MARKER_VARS", 10), ("_MARKER_OPS", 8),
         ("_SECRET_LABEL_SEGMENTS", 15)),
        (("_HASH_LENGTHS", 12),))
    _check_tables(
        "src/common/session_value.py",
        (("_KNOWN_VOCAB", 41), ("_LABELLED_STEMS", 52)))
    _check_tables(
        "src/common/installer_value.py",
        (("_SYSTEM_DIRS", 7),))
    # Numeric caps: MAX_/DEFAULT_ module constants per authority.
    for rel, expected in (("src/common/schema_value.py", 10),
                          ("src/common/sbom_value.py", 5),
                          ("src/common/session_value.py", 1),
                          ("src/common/installer_value.py", 5)):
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
    assert len(texts) == 34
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
