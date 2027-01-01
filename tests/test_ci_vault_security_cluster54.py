"""vault/security cluster54: governance threat-detector census guard.

Static counting audit (2026-12-31): cluster47-53 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers and the Hermes
scanner trio, but the governance threat detector was still outside
every census -- ``src/ai/governance.py`` ThreatDetector._PATTERNS
(53 compiled patterns across 9 of the 11 ThreatCategory values,
feeding SecurityChain detect -> block -> audit via hardening) and
its evasion-fold helper ``src/common/threat_value.py`` (17 module
compiles decoding percent/QP/backslash/CSS/base64/base32/hex and
folding spaced/leet text before the detector scans).  None of the
70 compiles, the 11-category severity table or the blocking
severity set was registered anywhere; exact-text comparison shows
zero patterns shared with the redaction/leak_scan/scan_value
mirrors -- divergent copies: redaction gaining a shape never
reaches the threat detector, and pasting a mirror pattern in is
invisible.  This guard censuses both by AST (no imports, no probe
construction): exact category/pattern-count inventory, severity
table, compile-container inventory, literal floors against
shrink-to-green, no duplicate pattern text, mirror overlap pinned
to the registered empty set, inline ``re.*`` census, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIRRORS = ("redaction", "leak_scan", "scan_value")
GOVERNANCE = "src/ai/governance.py"
THREAT_VALUE = "src/common/threat_value.py"
CATEGORY_COUNTS = {
    "PROMPT_INJECTION": 11, "TOOL_ABUSE": 9, "CREDENTIAL_THEFT": 5,
    "DATA_EXFILTRATION": 4, "MALICIOUS_AGENT": 5, "SUPPLY_CHAIN": 5,
    "MEMORY_LEAKAGE": 4, "POLICY_BYPASS": 5, "NETWORK_ABUSE": 5,
}
CATEGORY_SEVERITY = {
    "PROMPT_INJECTION": "CRITICAL", "TOOL_ABUSE": "MEDIUM",
    "CREDENTIAL_THEFT": "HIGH", "PRIVILEGE_ESCALATION": "HIGH",
    "DATA_EXFILTRATION": "CRITICAL", "MALICIOUS_AGENT": "HIGH",
    "UNAUTHORIZED_DELEGATION": "MEDIUM", "SUPPLY_CHAIN": "HIGH",
    "MEMORY_LEAKAGE": "MEDIUM", "POLICY_BYPASS": "HIGH",
    "NETWORK_ABUSE": "HIGH",
}
THREAT_VALUE_CONTAINERS = {
    "_INVISIBLE_RE": 1, "_WS_RUN_RE": 1, "_PERCENT_RE": 1,
    "_QP_RE": 1, "_BACKSLASH_ESCAPE_RE": 1, "_CSS_ESCAPE_RE": 1,
    "_B64_TOKEN_RE": 1, "_B64_SEGMENTED_RE": 1, "_B64_MIME_RE": 1,
    "_B32_TOKEN_RE": 1, "_HEX_RUN_RE": 1, "_HEX0X_RUN_RE": 1,
    "_HEX_TOKEN_RE": 1, "_CAMEL_RE": 1, "_SPACED_LETTERS_RE": 1,
    "_LEET_TOKEN_RE": 1, "_SEPARATOR_RUN_RE": 1,
}


def _tree(path):
    return ast.parse((ROOT / path).read_text("utf-8"))


def _target(node):
    if isinstance(node, ast.Assign):
        return node.targets[0]
    if isinstance(node, ast.AnnAssign):
        return node.target
    return None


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


def _compile_texts(path):
    return [text for node in ast.walk(_tree(path))
            if _is_compile(node)
            for text in [_literal_text(node)] if text is not None]


def _inline_count(path):
    return sum(
        1 for node in ast.walk(_tree(path))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "re"
        and node.func.attr != "compile"
        and _literal_text(node) is not None)


def test_threat_detector_pattern_inventory():
    for node in _tree(GOVERNANCE).body:
        if isinstance(node, ast.ClassDef) \
                and node.name == "ThreatDetector":
            for sub in node.body:
                target = _target(sub)
                if isinstance(target, ast.Name) \
                        and target.id == "_PATTERNS":
                    counts = {}
                    for key, value in zip(sub.value.keys,
                                          sub.value.values):
                        assert isinstance(key, ast.Attribute)
                        assert all(_is_compile(e) for e in value.elts)
                        counts[key.attr] = len(value.elts)
                    assert counts == CATEGORY_COUNTS, counts
                    assert sum(counts.values()) >= 53
                    return
    raise AssertionError("ThreatDetector._PATTERNS not found")


def test_category_and_severity_inventory():
    categories = {}
    severities = {}
    blocking = None
    for node in _tree(GOVERNANCE).body:
        if isinstance(node, ast.ClassDef) and node.name in (
                "ThreatCategory", "GovernanceSeverity"):
            members = {sub.targets[0].id: sub.value.value
                       for sub in node.body
                       if isinstance(sub, ast.Assign)}
            if node.name == "ThreatCategory":
                categories = members
            else:
                severities = members
        target = _target(node)
        if isinstance(target, ast.Name) \
                and target.id == "_CATEGORY_SEVERITY":
            table = {key.attr: value.attr for key, value in zip(
                node.value.keys, node.value.values)}
            assert table == CATEGORY_SEVERITY, table
        if isinstance(target, ast.Name) \
                and target.id == "_BLOCKING_SEVERITIES":
            blocking = {elt.attr for elt in node.value.args[0].elts}
    assert set(categories) == set(CATEGORY_SEVERITY), categories
    assert len(set(categories.values())) == 11
    assert severities == {"LOW": "low", "MEDIUM": "medium",
                          "HIGH": "high", "CRITICAL": "critical"}
    assert blocking == {"HIGH", "CRITICAL"}, blocking


def test_threat_value_compile_inventory():
    containers = collections.Counter()
    for node in _tree(THREAT_VALUE).body:
        target = _target(node)
        if isinstance(target, ast.Name):
            for sub in ast.walk(node):
                if _is_compile(sub):
                    containers[target.id] += 1
    assert dict(containers) == THREAT_VALUE_CONTAINERS, dict(containers)
    assert len(_compile_texts(THREAT_VALUE)) >= 17
    assert len(_compile_texts(GOVERNANCE)) >= 53
    assert _inline_count(GOVERNANCE) == 0
    assert _inline_count(THREAT_VALUE) == 5


def test_no_duplicate_text_and_mirror_overlap_registered():
    mirror = set()
    for module in MIRRORS:
        mirror.update(_compile_texts(f"src/common/{module}.py"))
    assert len(mirror) >= 300, len(mirror)
    for path in (GOVERNANCE, THREAT_VALUE):
        texts = _compile_texts(path)
        duplicates = {t for t, c in collections.Counter(texts).items()
                      if c > 1}
        assert duplicates == set(), (path, duplicates)
        assert set(texts) & mirror == set(), \
            (path, sorted(set(texts) & mirror))


def test_version_pin():
    for node in _tree("src/common/redaction.py").body:
        target = _target(node)
        if isinstance(target, ast.Name) and \
                target.id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
