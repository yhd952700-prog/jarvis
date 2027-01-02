"""vault/security cluster70: judgement-authority census X.

Static counting audit (2026-12-31): cluster47-69 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority,
the input-validation scanner, four leftover secret/induction
scanners, three command-approval gates, four leftover security
gates and the grant/vault/archive/path, schema/sbom/session/
installer, jira/intel/api_usage/desktop, retention/confluence/
mascot/notice, zendesk/text/supervisor/salesforce,
clickup/gitlab/governance/locale, packaging/pagerduty/relay/
remote, cert/crm/data/device and document/engine/env/handoff
judgement authorities, but the next four judgement authorities in
``src/common`` were still outside every census --
``image_value.py`` (image generation shape judgement),
``index_value.py`` (index record shape judgement),
``invite_value.py`` (invite shape judgement) and
``journal_value.py`` (log/journal shape judgement).  None of it
was registered anywhere; exact-text comparison shows zero of their
12 literal compile patterns shared with the
redaction/leak_scan/scan_value mirrors -- divergent copies:
redaction gaining a shape never reaches these authorities, and
pasting a mirror pattern in is invisible.  Exactly two pattern
texts are duplicated, both intra-module (index name shape,
journal field shape).  This guard censuses the four modules by AST
(no imports, no probe construction): exact
compile/literal/constructed/inline inventory, table shapes and
label uniqueness, floors against shrink-to-green, mirror overlap
pinned to the registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/common/image_value.py": (3, 3, 0, 1),
    "src/common/index_value.py": (2, 2, 0, 1),
    "src/common/invite_value.py": (3, 3, 0, 1),
    "src/common/journal_value.py": (3, 3, 0, 0),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
REGISTERED_DUPLICATES = {r"^[A-Za-z0-9_.:-]+$",
                         r"[A-Za-z0-9_.\-]{1,128}"}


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
        "src/common/index_value.py",
        (("RESERVED_META_KEYS", 3), ("INDEX_EMBEDDERS", 3),
         ("INDEX_SOURCES", 2), ("CODE_GRAPH_DERIVATIONS", 2),
         ("CODE_GRAPH_STORES", 2), ("CODE_GRAPH_FRESHNESS", 3),
         ("CODE_GRAPH_SURFACES", 3), ("CODE_GRAPH_TELEMETRY", 3),
         ("CODE_GRAPH_INSTALLS", 2)))
    # Numeric caps: MAX_/DEFAULT_/_MAX_ module constants per authority.
    for rel, expected in (("src/common/image_value.py", 3),
                          ("src/common/index_value.py", 23),
                          ("src/common/invite_value.py", 2),
                          ("src/common/journal_value.py", 17)):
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
    assert len(texts) == 11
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
