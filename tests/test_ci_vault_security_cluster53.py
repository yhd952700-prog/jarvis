"""vault/security cluster53: Hermes scanner trio census guard.

Static counting audit (2026-12-31): cluster47-52 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate and egress/MCP scrubbers, but the
Hermes scanner trio was still outside every census --
``src/integrations/hermes/skills_guard.py`` (135-entry
THREAT_PATTERNS table scanned over every skill install),
``src/integrations/hermes/threat_patterns.py`` (37-entry _PATTERNS
table scanned over context files, memory and tool results) and
``src/integrations/hermes/text_sanitize.py`` (7 compiles stripping
escapes/control/bidi before display).  None of their 172 table
entries or 22 module-level compiles was registered anywhere;
exact-text comparison shows zero patterns shared with the
redaction/leak_scan/scan_value mirrors -- divergent copies:
redaction gaining a shape never reaches the install/context
scanners, and pasting a mirror pattern in is invisible.  This
guard censuses all three by AST (no imports, no probe
construction): exact table shape/id/severity/scope inventory,
compile-container inventory, literal floors against
shrink-to-green, no duplicate pattern text, mirror overlap pinned
to the registered empty set, inline ``re.*`` census, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIRRORS = ("redaction", "leak_scan", "scan_value")
THREAT = "src/integrations/hermes/threat_patterns.py"
SKILLS = "src/integrations/hermes/skills_guard.py"
SANITIZE = "src/integrations/hermes/text_sanitize.py"
COMPILE_CONTAINERS = {
    THREAT: ({"_NEGATED_FORGET": 1, "EMOJI_TAG_SEQUENCE_RE": 1,
              "_WS_RUN": 1}, 1, 0),
    SKILLS: ({"_COMPILED_THREAT_PATTERNS": 1,
              "_CONTINUED_ARGUMENT_PATTERNS": 1,
              "_ASSIGNMENT_WORD": 1, "_DENYLIST_OWNER_RE": 1,
              "_ACTION_ON_LINE_RE": 1, "_QUOTED_SPAN_RE": 1,
              "_TRIPLE_QUOTE_OPEN_RE": 1, "_FENCE_LINE": 1,
              "_CONTAINER_PREFIX": 1, "_PATH_SPAN_LIST_ITEM": 1,
              "_PADDED_CODE": 1, "_CODE_WORD": 1}, 9, 1),
    SANITIZE: ({"_ESCAPE_RE": 1, "_MAYBE_ESCAPE_RE": 1,
                "_BARE_CONTROL_RE": 1, "_MAYBE_CONTROL_RE": 1,
                "_TAG_RE": 1, "_MAYBE_TAG_RE": 1, "_BIDI_RE": 1}, 7, 0),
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


def _table(path, name):
    for node in _tree(path).body:
        target = _target(node)
        if isinstance(target, ast.Name) and target.id == name:
            return node.value.elts
    raise AssertionError(f"{name} not found in {path}")


def _const(node):
    return node.value if isinstance(node, ast.Constant) else None


def _compile_census(path):
    tree = _tree(path)
    containers = collections.Counter()
    literal = []
    for node in tree.body:
        target = _target(node)
        if not isinstance(target, ast.Name):
            continue
        for sub in ast.walk(node):
            if _is_compile(sub):
                containers[target.id] += 1
                text = _literal_text(sub)
                if text is not None:
                    literal.append(text)
    inline = sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "re"
        and node.func.attr != "compile"
        and _literal_text(node) is not None)
    return containers, literal, inline


def _table_literal_texts(path):
    texts = []
    for node in _tree(path).body:
        target = _target(node)
        if isinstance(target, ast.Name) and isinstance(node.value, ast.List):
            for entry in node.value.elts:
                if isinstance(entry, ast.Tuple) and entry.elts:
                    text = _const(entry.elts[0])
                    if isinstance(text, str):
                        texts.append(text)
    return texts


def test_threat_patterns_table_inventory():
    entries = _table(THREAT, "_PATTERNS")
    assert len(entries) >= 37, len(entries)
    assert all(isinstance(e, ast.Tuple) and len(e.elts) == 3
               for e in entries)
    ids = [_const(e.elts[1]) for e in entries]
    assert len(set(ids)) == len(ids), ids
    scopes = collections.Counter(_const(e.elts[2]) for e in entries)
    assert scopes == {"all": 12, "context": 17, "strict": 8}, scopes
    assert len(_table_literal_texts(THREAT)) >= 21


def test_skills_guard_table_inventory():
    entries = _table(SKILLS, "THREAT_PATTERNS")
    assert len(entries) >= 135, len(entries)
    assert all(isinstance(e, ast.Tuple) and len(e.elts) == 5
               for e in entries)
    ids = [_const(e.elts[1]) for e in entries]
    duplicates = {i for i, c in collections.Counter(ids).items() if c > 1}
    assert duplicates == {"shell_rc_mod", "setuid_setgid"}, duplicates
    assert len(set(ids)) == 133, len(set(ids))
    severity = collections.Counter(_const(e.elts[2]) for e in entries)
    assert severity == {"critical": 50, "high": 46,
                        "medium": 34, "low": 5}, severity
    categories = collections.Counter(_const(e.elts[3]) for e in entries)
    assert categories == {
        "exfiltration": 28, "injection": 20, "destructive": 8,
        "persistence": 20, "network": 9, "obfuscation": 14,
        "execution": 7, "traversal": 5, "mining": 2,
        "supply_chain": 10, "privilege_escalation": 5,
        "credential_exposure": 7}, categories
    assert len(_table_literal_texts(SKILLS)) >= 117


def test_compile_container_inventory():
    for path, (expected, literal_floor, inline) in \
            COMPILE_CONTAINERS.items():
        containers, literal, got_inline = _compile_census(path)
        assert dict(containers) == expected, (path, dict(containers))
        assert len(literal) >= literal_floor, (path, len(literal))
        assert got_inline == inline, (path, got_inline)


def test_no_duplicate_text_and_mirror_overlap_registered():
    mirror = set()
    for module in MIRRORS:
        for node in ast.walk(_tree(f"src/common/{module}.py")):
            if _is_compile(node):
                text = _literal_text(node)
                if text is not None:
                    mirror.add(text)
    assert len(mirror) >= 300, len(mirror)
    for path in COMPILE_CONTAINERS:
        texts = _table_literal_texts(path) + _compile_census(path)[1]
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
