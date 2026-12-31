"""vault/security cluster57: input-sanitizer guard census.

Static counting audit (2026-12-31): cluster47-56 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector and the command-string judgement
authority, but the input-validation scanner was still outside
every census -- ``src/security/input_sanitizer.py`` carries the
SQL-injection table (21 labelled pattern pairs), the
command-injection table (10), the path-traversal table (9), the
XSS dangerous-attribute set (55) and the upload dangerous
extension/MIME sets (34/10) that decide whether caller input is
valid, suspicious or blocked.  None of it was registered anywhere;
exact-text comparison shows zero of its 40 table patterns shared
with the redaction/leak_scan/scan_value mirrors -- a divergent
copy: redaction gaining a shape never reaches input validation,
and pasting a mirror pattern in is invisible.  This guard
censuses the module by AST (no imports, no probe construction):
exact compile/literal/constructed/inline inventory, table shapes
and label uniqueness, floors against shrink-to-green, the one
registered duplicate (``.exe`` listed twice in the dangerous
extensions), mirror overlap pinned to the registered empty set,
version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src/security/input_sanitizer.py"
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")
# (class, attribute) -> (entries, unique values)
STR_TABLES = {
    ("CommandInjectionGuard", "_INJECTION_PATTERNS"): (10, 10),
    ("PathTraversalGuard", "_TRAVERSAL_PATTERNS"): (9, 9),
    ("XssGuard", "_DANGEROUS_ATTRIBUTES"): (55, 55),
    ("FileUploadSecurity", "_DANGEROUS_EXTENSIONS"): (34, 33),
    ("FileUploadSecurity", "_DANGEROUS_MIME_TYPES"): (10, 10),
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


def _class_attr(tree, cls, name):
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for item in node.body:
                target = None
                if (isinstance(item, ast.Assign)
                        and len(item.targets) == 1
                        and isinstance(item.targets[0], ast.Name)):
                    target = item.targets[0].id
                elif (isinstance(item, ast.AnnAssign)
                        and isinstance(item.target, ast.Name)):
                    target = item.target.id
                if target == name:
                    return item.value
    raise AssertionError(f"{cls}.{name} not found")


def _str_values(node):
    assert isinstance(node, (ast.List, ast.Tuple, ast.Set))
    assert all(isinstance(e, ast.Constant)
               and isinstance(e.value, str) for e in node.elts)
    return [e.value for e in node.elts]


def _pattern_texts(tree):
    sql = _class_attr(tree, "SqlInjectionGuard",
                      "_INJECTION_PATTERNS").elts
    texts = [e.elts[1].value for e in sql]
    for cls in ("CommandInjectionGuard", "PathTraversalGuard"):
        name = ("_INJECTION_PATTERNS" if cls.startswith("Command")
                else "_TRAVERSAL_PATTERNS")
        texts += _str_values(_class_attr(tree, cls, name))
    return texts


def test_inventory_exact():
    tree = _tree(TARGET)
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
            len(compiles) - len(literals), inline) == (9, 6, 3, 11)


def test_table_shapes_and_labels():
    tree = _tree(TARGET)
    sql = _class_attr(tree, "SqlInjectionGuard",
                      "_INJECTION_PATTERNS").elts
    assert len(sql) == 21
    assert all(isinstance(e, ast.Tuple) and len(e.elts) == 2
               and all(isinstance(x, ast.Constant)
                       and isinstance(x.value, str) for x in e.elts)
               for e in sql)
    labels = [e.elts[0].value for e in sql]
    assert len(set(labels)) == 21
    for (cls, name), (count, unique) in STR_TABLES.items():
        values = _str_values(_class_attr(tree, cls, name))
        assert len(values) == count, (cls, name)
        assert len(set(values)) == unique, (cls, name)
    safe = _class_attr(tree, "FileUploadSecurity",
                       "_SAFE_MIME_TYPES")
    assert isinstance(safe, ast.Dict) and len(safe.keys) == 12
    assert all(isinstance(k, ast.Constant)
               and isinstance(k.value, str) for k in safe.keys)


def test_duplicates_and_mirror_overlap():
    tree = _tree(TARGET)
    texts = _pattern_texts(tree)
    assert len(texts) == 40
    duplicates = {t for t, n in collections.Counter(texts).items()
                  if n > 1}
    assert duplicates == set()
    exts = _str_values(_class_attr(tree, "FileUploadSecurity",
                                   "_DANGEROUS_EXTENSIONS"))
    ext_dups = {t for t, n in collections.Counter(exts).items()
                if n > 1}
    assert ext_dups == {".exe"}
    mirror_texts = set()
    for mirror in MIRRORS:
        mirror_texts |= set(_literals(_tree(ROOT / mirror)))
    assert len(mirror_texts) >= 300
    assert not (mirror_texts & set(texts))
    assert not (mirror_texts & set(_literals(tree)))


def test_redaction_version_pin():
    for node in _tree(ROOT / "src/common/redaction.py").body:
        if (isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "REDACTION_VERSION"):
            assert isinstance(node.value, ast.Constant)
            assert node.value.value == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
