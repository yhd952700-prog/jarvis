"""vault/security cluster64: judgement-authority census IV.

Static counting audit (2026-12-31): cluster47-63 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner, four leftover secret/induction
scanners, three command-approval gates, four leftover security
gates and the grant/vault/archive/path, schema/sbom/session/
installer and jira/intel/api_usage/desktop judgement authorities,
but the next four judgement authorities in ``src/common`` were
still outside every census -- ``retention_value.py`` (retention /
legal-hold shape judgement: a garbage shape must never widen what
gets deleted or lift a legal hold), ``confluence_value.py``
(Confluence page/space/attachment/comment/label/template/user/
group/search write+read shape judgement), ``mascot_value.py``
(mascot avatar-state id/epoch/seq/detail/collaborator/payload
shape judgement) and ``notice_value.py`` (third-party-notices
licence-shape judgement: restrictive spellings must never read as
permissive).  None of it was registered anywhere; exact-text
comparison shows zero of their 19 literal compile patterns shared
with the redaction/leak_scan/scan_value mirrors -- divergent
copies: redaction gaining a shape never reaches these authorities,
and pasting a mirror pattern in is invisible.  No pattern text is
duplicated across the four.  The 19th pattern is retention's
``_PLAIN_WORD_RE`` (shard19, e8f60f54b): a plain-token gate for
memoising ``shadow_word`` judgement during budget-store scans --
only plain field-name tokens are cached (bounded), encoded or
secret-shaped spellings are never retained, semantics unchanged;
inventory synced 18 -> 19 / retention (5, 5, 0, 0) -> (6, 6, 0, 0)
after CI 53314051193 shard9 flagged the unsynced census.  This
guard censuses the four modules by AST (no imports, no probe
construction): exact
compile/literal/constructed/inline inventory, table shapes and
label uniqueness, floors against shrink-to-green, mirror overlap
pinned to the registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/retention_value.py": (6, 6, 0, 0),
    "src/common/confluence_value.py": (5, 5, 0, 0),
    "src/common/mascot_value.py": (4, 4, 0, 30),
    "src/common/notice_value.py": (4, 4, 0, 9),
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
        "src/common/retention_value.py",
        (("_DAY_KEYS", 4),))
    _check_tables(
        "src/common/confluence_value.py",
        (("__all__", 31),))
    _check_tables(
        "src/common/mascot_value.py",
        (("__all__", 23), ("_ACTIVITY_BADGE_KEYS", 7)),
        (("_DETAIL_KEYS_BY_STATE", 2),))
    _check_tables(
        "src/common/notice_value.py",
        (("_RESTRICTIVE_FAMILIES", 9), ("_RESTRICTIVE_PHRASES", 12),
         ("_KNOWN_PERMISSIVE", 15), ("_KNOWN_TERM_TOKENS", 38),
         ("_KNOWN_EXCEPTIONS", 23)))
    # Numeric caps: MAX_/DEFAULT_ module constants per authority.
    for rel, expected in (("src/common/retention_value.py", 10),
                          ("src/common/confluence_value.py", 0),
                          ("src/common/mascot_value.py", 3),
                          ("src/common/notice_value.py", 7)):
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
    assert len(texts) == 19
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
