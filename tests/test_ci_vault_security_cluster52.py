"""vault/security cluster52: egress + MCP log scrubber census guard.

Static counting audit (2026-12-31): cluster47/48/49/50/51 censused
the satellite redactors, the export sentinel, the dual-engine gate,
the governance credential guard and the gateway display gate, but
two more satellite scanners were still outside every census --
``src/ai/web_research.py``, whose ``scrub_personal_data`` /
``sanitize_phrase`` strip email/phone/secret/URL shapes from a
question before any keyword leaves the machine to a third-party
search index, and ``src/adapters/mcp/mcp_adapter.py``, whose
``_redact_text`` masks credential values out of MCP connection
failure text before it lands in the log.  None of their 10
module-level compiles (7 PII patterns + 3 secret patterns) was
registered anywhere; exact-text comparison shows zero patterns
shared with the redaction/leak_scan/scan_value mirrors -- divergent
weak copies: redaction gaining a shape never reaches the egress
scrub or the MCP log mask, and pasting a mirror pattern in is
invisible.  This guard censuses both by AST (no imports, no probe
construction): exact container inventory, literal floors against
shrink-to-green, inline ``re.*`` literal census, no duplicate
pattern text, mirror overlap pinned to the registered empty set,
and the version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIRRORS = ("redaction", "leak_scan", "scan_value")
EXPECTED = {
    "src/ai/web_research.py": ({"_PII_PATTERNS": 7}, 3),
    "src/adapters/mcp/mcp_adapter.py": ({"_SECRET_PATTERNS": 3}, 0),
}


def _tree(path):
    return ast.parse((ROOT / path).read_text("utf-8"))


def _is_compile(node):
    return (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "compile"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "re")


def _literal_text(node):
    if node.args and isinstance(node.args[0], ast.Constant) \
            and isinstance(node.args[0].value, str):
        return node.args[0].value
    return None


def _census(path):
    tree = _tree(path)
    containers = collections.Counter()
    literal, constructed = [], []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = node.targets[0] if isinstance(node, ast.Assign) \
            else node.target
        if not isinstance(target, ast.Name):
            continue
        for sub in ast.walk(node):
            if _is_compile(sub):
                containers[target.id] += 1
                text = _literal_text(sub)
                if text is None:
                    constructed.append(sub)
                else:
                    literal.append(text)
    inline = sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "re"
        and node.func.attr != "compile"
        and _literal_text(node) is not None)
    return containers, literal, constructed, inline


def _mirror_literal_texts():
    texts = set()
    for module in MIRRORS:
        for node in ast.walk(_tree(f"src/common/{module}.py")):
            if _is_compile(node):
                text = _literal_text(node)
                if text is not None:
                    texts.add(text)
    return texts


def test_satellite_container_inventory():
    for path, (expected, _inline) in EXPECTED.items():
        containers, literal, constructed, _ = _census(path)
        assert dict(containers) == expected, (path, dict(containers))
        assert len(literal) >= sum(expected.values()), (path, len(literal))
        assert constructed == [], (path, len(constructed))


def test_satellite_no_duplicate_pattern_text():
    for path in EXPECTED:
        _, literal, _, _ = _census(path)
        duplicates = {t: c for t, c in collections.Counter(literal).items()
                      if c > 1}
        assert duplicates == {}, (path, duplicates)


def test_satellite_mirror_overlap_registered():
    mirror = _mirror_literal_texts()
    assert len(mirror) >= 300, len(mirror)
    for path in EXPECTED:
        _, literal, _, _ = _census(path)
        assert set(literal) & mirror == set(), \
            (path, sorted(set(literal) & mirror))


def test_satellite_inline_census_and_version_pin():
    for path, (_expected, inline) in EXPECTED.items():
        assert _census(path)[3] == inline, path
    for node in _tree("src/common/redaction.py").body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
