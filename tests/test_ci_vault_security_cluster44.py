"""vault/security cluster44: renamed-mirror compiled-pattern census.

Static counting audit (2026-12-31): cluster39 enumerates shared names
between redaction and leak_scan, so a mirror renamed on one side is
invisible to it.  Census of the three mirror modules found exactly
that: redaction._ENCODED_LETTER and leak_scan._ENCODED are the same
1084-char compiled pattern under different names, pinned by no guard
-- drift on either side would silently split the evasion view.
This guard censuses compiled-pattern text across redaction /
leak_scan / scan_value by AST (no imports, no probe construction):
every pattern text shared by two modules must be a registered pair
with identical flags, the renamed pair must stay registered, and
census floors stop shrink-to-green.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("redaction", "leak_scan", "scan_value")
# Census floors measured 2026-12-31: compiled patterns per module.
MIN_PATTERNS = {"redaction": 55, "leak_scan": 4, "scan_value": 3}
# Registered cross-module shared pattern pairs (module, name) x2.
REGISTERED = {
    frozenset({("redaction", "_CRED_LABEL_VARIANT"),
               ("leak_scan", "_CRED_LABEL_VARIANT")}),
    frozenset({("redaction", "_ENCODED_TOKEN"),
               ("leak_scan", "_ENCODED_TOKEN")}),
    frozenset({("redaction", "_DECODED_LABEL"),
               ("leak_scan", "_DECODED_LABEL")}),
    frozenset({("redaction", "_ENCODED_LETTER"),
               ("leak_scan", "_ENCODED")}),
}


def _patterns(module):
    tree = ast.parse(
        (ROOT / "src" / "common" / f"{module}.py").read_text("utf-8"))
    out = {}
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            continue
        value = node.value
        if not (isinstance(value, ast.Call)
                and isinstance(value.func, ast.Attribute)
                and value.func.attr == "compile" and value.args):
            continue
        try:
            text = ast.literal_eval(value.args[0])
        except (ValueError, SyntaxError):
            continue
        flags = tuple(ast.unparse(a) for a in value.args[1:])
        flags += tuple(ast.unparse(k.value) for k in value.keywords)
        out[node.targets[0].id] = (text, flags)
    return out


def _shared_pairs():
    by_text = {}
    for module in MODULES:
        for name, (text, flags) in _patterns(module).items():
            by_text.setdefault(text, []).append((module, name, flags))
    pairs = set()
    for entries in by_text.values():
        for i, (mod_a, name_a, flags_a) in enumerate(entries):
            for mod_b, name_b, flags_b in entries[i + 1:]:
                if mod_a != mod_b:
                    assert flags_a == flags_b, (mod_a, name_a, mod_b, name_b)
                    pairs.add(frozenset({(mod_a, name_a), (mod_b, name_b)}))
    return pairs


def test_pattern_census_floors():
    for module, floor in MIN_PATTERNS.items():
        assert len(_patterns(module)) >= floor, module


def test_shared_pattern_pairs_registered():
    assert _shared_pairs() == REGISTERED


def test_renamed_mirror_pair_present():
    renamed = frozenset({("redaction", "_ENCODED_LETTER"),
                         ("leak_scan", "_ENCODED")})
    assert renamed in _shared_pairs()


def test_redaction_version_pin():
    tree = ast.parse(
        (ROOT / "src" / "common" / "redaction.py").read_text("utf-8"))
    versions = [
        ast.literal_eval(node.value) for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "REDACTION_VERSION"
                for t in node.targets)
    ]
    assert versions == ["58"]
