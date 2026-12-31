"""vault/security cluster55: dangerous-command detection census guard.

Static counting audit (2026-12-31): cluster47-54 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio and the governance threat detector, but the terminal
dangerous-command detector was still outside every census --
``src/computer/terminal/detection/`` (23 modules ported from Hermes
approval/detection) classifies every shell command before the
terminal gate decides approval: DANGEROUS_PATTERNS (169 pattern/
description pairs), HARDLINE_PATTERNS (15 entries, never approvable)
and REMOTE_WRITE_PATTERNS (8), plus 69 ``re.compile`` calls and 44
inline ``re.*`` calls across the package.  None of it was registered
anywhere; exact-text comparison shows zero literal patterns shared
with the redaction/leak_scan/scan_value mirrors -- a divergent copy:
redaction gaining a shape never reaches command detection, and
pasting a mirror pattern in is invisible.  This guard censuses the
package by AST (no imports, no probe construction): exact per-file
compile/literal/constructed/inline/container inventory, pattern
table shapes, literal floors against shrink-to-green, duplicate
literal texts pinned to the registered pair, mirror overlap pinned
to the registered empty set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "src/computer/terminal/detection"
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
# file -> (compiles, literal, constructed, inline re.*, containers)
FILES = {
    "__init__.py": (0, 0, 0, 0, 0),
    "ansi_c.py": (2, 2, 0, 0, 1),
    "applescript.py": (6, 5, 1, 6, 5),
    "config_set.py": (0, 0, 0, 0, 0),
    "env_split.py": (3, 3, 0, 0, 3),
    "fetch_exec.py": (13, 10, 3, 5, 10),
    "git_options.py": (0, 0, 0, 2, 0),
    "grep_spans.py": (0, 0, 0, 0, 0),
    "hermes_store.py": (0, 0, 0, 0, 0),
    "home_fold.py": (3, 1, 2, 5, 1),
    "parser_budget.py": (2, 2, 0, 1, 1),
    "patterns.py": (20, 13, 7, 12, 20),
    "pipe_launchers.py": (0, 0, 0, 0, 0),
    "quoted_args.py": (1, 1, 0, 0, 1),
    "quoted_newlines.py": (0, 0, 0, 0, 0),
    "remote_power.py": (3, 3, 0, 1, 3),
    "remote_vcs.py": (1, 0, 1, 0, 1),
    "shell_heredoc.py": (3, 1, 2, 0, 3),
    "shell_tokens.py": (0, 0, 0, 0, 0),
    "variation_selectors.py": (1, 0, 1, 0, 1),
    "windows_hardline.py": (2, 1, 1, 1, 2),
    "wmic.py": (3, 3, 0, 3, 3),
    "wrappers.py": (6, 5, 1, 8, 5),
}
REGISTERED_DUPLICATES = {
    "[A-Za-z_][A-Za-z0-9_]*=",
    r"\b(?:curl|wget)\b",
}
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")


def _tree(path):
    return ast.parse(Path(path).read_text("utf-8"))


def _is_compile(node):
    return (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "compile")


def _literal(node):
    if (node.args and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)):
        return node.args[0].value
    return None


def _stats(tree):
    compiles = [n for n in ast.walk(tree) if _is_compile(n)]
    literals = [t for t in (_literal(n) for n in compiles)
                if t is not None]
    inline = sum(
        1 for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in INLINE_VERBS
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "re")
    containers = 0
    for node in tree.body:
        target = None
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            target = node.targets[0].id
        elif (isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)):
            target = node.target.id
        if target and any(_is_compile(n) for n in ast.walk(node)):
            containers += 1
    stats = (len(compiles), len(literals),
             len(compiles) - len(literals), inline, containers)
    return stats, literals


def _table(filename, name):
    for node in _tree(PKG / filename).body:
        if (isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == name):
            return node.value.elts
    raise AssertionError(f"{name} not found in {filename}")


def test_package_inventory_exact():
    on_disk = {p.name for p in PKG.glob("*.py")}
    assert on_disk == set(FILES)
    totals = [0] * 5
    for name, expected in FILES.items():
        stats, _ = _stats(_tree(PKG / name))
        assert stats == expected, name
        totals = [a + b for a, b in zip(totals, stats)]
    # Literal floors against shrink-to-green.
    assert totals == [69, 50, 19, 44, 60]


def test_pattern_tables_shape():
    dangerous = _table("patterns.py", "DANGEROUS_PATTERNS")
    assert len(dangerous) == 169
    assert all(isinstance(e, ast.Tuple) and len(e.elts) == 2
               for e in dangerous)
    descriptions = [e.elts[1].value for e in dangerous
                    if isinstance(e.elts[1], ast.Constant)]
    assert len(descriptions) == 163
    assert len(set(descriptions)) == 152
    hardline = _table("patterns.py", "HARDLINE_PATTERNS")
    assert len(hardline) == 15
    tuples = [e for e in hardline if isinstance(e, ast.Tuple)]
    starred = [e for e in hardline if isinstance(e, ast.Starred)]
    assert len(tuples) == 14 and len(starred) == 1
    assert all(len(e.elts) == 2 for e in tuples)
    hard_descs = [e.elts[1].value for e in tuples
                  if isinstance(e.elts[1], ast.Constant)]
    assert len(hard_descs) == 14
    assert len(set(hard_descs)) == 14
    remote = _table("remote_vcs.py", "REMOTE_WRITE_PATTERNS")
    assert len(remote) == 8
    assert all(isinstance(e, ast.Tuple) and len(e.elts) == 2
               for e in remote)


def test_duplicates_and_mirror_overlap():
    literals = []
    for name in FILES:
        literals += _stats(_tree(PKG / name))[1]
    duplicates = {t for t, n in collections.Counter(literals).items()
                  if n > 1}
    assert duplicates == REGISTERED_DUPLICATES
    mirror_texts = set()
    for mirror in MIRRORS:
        mirror_texts |= set(_stats(_tree(ROOT / mirror))[1])
    assert len(mirror_texts) >= 300
    assert not (mirror_texts & set(literals))


def test_redaction_version_pin():
    for node in _tree(ROOT / "src/common/redaction.py").body:
        if (isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "REDACTION_VERSION"):
            assert isinstance(node.value, ast.Constant)
            assert node.value.value == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
