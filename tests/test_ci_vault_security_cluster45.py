"""vault/security cluster45: list-embedded compiled-pattern census.

Static counting audit (2026-12-31): cluster44 censused only named
module-level assignments whose value is directly a compile call
(redaction 55 / leak_scan 4 / scan_value 3).  Most compiled patterns
live inside tuple containers instead -- _SECRET_PATTERNS,
_LEAK_FEATURES, _LABELLED_PII_RES, leak_scan.RULES and friends --
so the literal module-level census is really 302 / 72 / 3, and
20 pattern texts are duplicated across containers (named single
mirrored into _LEAK_FEATURES, _ENV_NAME_PATTERNS and
_SECRET_PATTERNS entries mirrored into _LEAK_FEATURES, three of
them also into leak_scan.RULES).  None of those copies was pinned:
editing one side would silently split redaction from the
leak/export detection faces.  This guard censuses every literal
module-level compile call by AST (no imports, no probe
construction), registers the exact duplicate container-sets with
counts, forbids within-container duplicates, and floors the census
against shrink-to-green.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("redaction", "leak_scan", "scan_value")
MIN_LITERAL_COMPILES = {"redaction": 302, "leak_scan": 72,
                        "scan_value": 3}
MIN_CONTAINERS = {"redaction": 63, "leak_scan": 5, "scan_value": 3}
REGISTERED_DUPLICATES = {
    frozenset({("redaction", "_CRED_LABEL_VARIANT"),
               ("leak_scan", "_CRED_LABEL_VARIANT")}): 1,
    frozenset({("redaction", "_ENCODED_TOKEN"),
               ("leak_scan", "_ENCODED_TOKEN")}): 1,
    frozenset({("redaction", "_DECODED_LABEL"),
               ("leak_scan", "_DECODED_LABEL")}): 1,
    frozenset({("redaction", "_ENCODED_LETTER"),
               ("leak_scan", "_ENCODED")}): 1,
    frozenset({("redaction", "_ENV_NAME_PATTERNS"),
               ("redaction", "_LEAK_FEATURES")}): 4,
    frozenset({("redaction", "_SECRET_PATTERNS"),
               ("redaction", "_LEAK_FEATURES")}): 4,
    frozenset({("redaction", "_HIERARCHY_WORD"),
               ("redaction", "_LEAK_FEATURES")}): 1,
    frozenset({("redaction", "_TELEGRAM_TOKEN"),
               ("redaction", "_LEAK_FEATURES")}): 1,
    frozenset({("redaction", "_VENDOR_EXTRA"),
               ("redaction", "_LEAK_FEATURES")}): 1,
    frozenset({("redaction", "_B64_LABEL"),
               ("redaction", "_LEAK_FEATURES"),
               ("leak_scan", "RULES")}): 1,
    frozenset({("redaction", "_SPLIT_SK"),
               ("redaction", "_LEAK_FEATURES"),
               ("leak_scan", "RULES")}): 1,
    frozenset({("redaction", "_BTC_WIF"),
               ("redaction", "_LEAK_FEATURES"),
               ("leak_scan", "RULES")}): 1,
    frozenset({("redaction", "_LEAK_FEATURES"),
               ("leak_scan", "RULES")}): 2,
}


def _sites(module):
    tree = ast.parse(
        (ROOT / "src" / "common" / f"{module}.py").read_text("utf-8"))
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            target = node.target
        else:
            continue
        if not isinstance(target, ast.Name):
            continue
        for sub in ast.walk(node):
            if not (isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "compile" and sub.args):
                continue
            try:
                text = ast.literal_eval(sub.args[0])
            except (ValueError, SyntaxError):
                continue
            if not isinstance(text, str):
                continue
            flags = tuple(ast.unparse(a) for a in sub.args[1:])
            flags += tuple(ast.unparse(k.value) for k in sub.keywords)
            out.append((text, flags, target.id))
    return out


def _duplicate_groups():
    by_key = collections.defaultdict(list)
    for module in MODULES:
        for text, flags, container in _sites(module):
            by_key[(text, flags)].append((module, container))
    groups = collections.Counter()
    for sites in by_key.values():
        if len(sites) > 1:
            groups[frozenset(sites)] += 1
    return dict(groups)


def test_literal_compile_census_floors():
    for module in MODULES:
        sites = _sites(module)
        assert len(sites) >= MIN_LITERAL_COMPILES[module], module
        containers = {container for _, _, container in sites}
        assert len(containers) >= MIN_CONTAINERS[module], module


def test_duplicate_pattern_groups_registered():
    assert _duplicate_groups() == REGISTERED_DUPLICATES


def test_no_within_container_duplicates():
    for module in MODULES:
        seen = collections.Counter(_sites(module))
        dupes = [key for key, count in seen.items() if count > 1]
        assert dupes == [], (module, dupes)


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
