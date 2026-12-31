"""vault/security cluster78: judgement-authority census XVII.

Static counting audit (2026-12-31): cluster47-77 censused the
satellite redactors and every src/common judgement authority down
through diagnostics_value (reserved_boundary stays out, forbidden
probe surface); the next four 2-compile authorities alphabetically
still outside every census were ``evaluator_value.py`` (evaluator
label judgement), ``evidence_value.py`` (evidence claim judgement),
``executor_value.py`` (executor plan judgement) and
``export_value.py`` (export sensitivity judgement).  None registered
anywhere; exact-text comparison shows zero of their 7 literal
compile patterns shared with the redaction/leak_scan/scan_value
mirrors and none duplicated among themselves -- divergent copies: a
mirror gaining a shape never reaches these authorities, pasting one
in is invisible.  This guard censuses the four by AST (no imports,
no probe construction): exact compile/literal/constructed/inline
inventory, table shapes and label uniqueness, floors against
shrink-to-green, duplicate and mirror overlap pinned, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/evaluator_value.py": (2, 1, 1, 0),
    "src/common/evidence_value.py": (2, 2, 0, 8),
    "src/common/executor_value.py": (2, 2, 0, 0),
    "src/common/export_value.py": (2, 2, 0, 2),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
REGISTERED_DUPLICATES = set()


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
        "src/common/evaluator_value.py", (("_LABELLED_STEMS", 55),))
    _check_tables(
        "src/common/evidence_value.py",
        (("CLAIM_STATUSES", 4), ("TRUST_TIERS", 5), ("STANCES", 3),
         ("SOURCE_KINDS", 3), ("TIERS", 5), ("GUARD_KINDS", 3)),
        (("_RUN_REASONS", 4),))
    _check_tables(
        "src/common/executor_value.py",
        (("SCOPES", 8), ("_JOURNAL_METHODS", 4),
         ("_FAILURE_STATUSES", 10), ("_SUCCESS_STATUSES", 6),
         ("PLAN_MODES", 3), ("RESERVED_CRITERIA_KEYS", 4),
         ("CLAIMED_ARTIFACT_KEYS", 3), ("_NEGATION_TOKENS", 11),
         ("_NEGATION_CANCEL", 4), ("_CJK_NEGATIONS", 7),
         ("PINNED_SPEC_FIELDS", 9)))
    _check_tables(
        "src/common/export_value.py",
        (("_SENSITIVE", 19), ("_SENSITIVE_SUFFIXES", 12)))
    # Numeric caps: MAX_/DEFAULT_/_MAX_ module constants per authority.
    for rel, expected in (("src/common/evaluator_value.py", 6),
                          ("src/common/evidence_value.py", 13),
                          ("src/common/executor_value.py", 11),
                          ("src/common/export_value.py", 0)):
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
    assert len(texts) == 7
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
