"""vault/security cluster58: leftover secret/induction scanner census.

Static counting audit (2026-12-31): cluster47-57 censused the
satellite redactors, export sentinel, dual-engine gate, governance
credential guard, display gate, egress/MCP scrubbers, the Hermes
scanner trio, the governance threat detector, the terminal
dangerous-command detector, the command-string judgement authority
and the input-validation scanner, but four smaller scanners were
still outside every census -- ``src/security/authority_audit.py``
(3 secret patterns redacting host commands before they enter the
audit log), ``src/gateway/a3s.py`` (5 secret patterns blocking
group messages, 4 blocked kinds, 5 dangerous-voice rules),
``src/ai/host_command/induction.py`` (6 labelled induction
features plus 2 command-like patterns deciding whether external
content is trying to steer the host) and
``src/integrations/hermes/skills_guard_credentials.py`` (the
Hermes .env skill-only pattern and 3 env-read ids, sibling of the
cluster53 skills_guard census).  None of it was registered
anywhere; exact-text comparison shows zero of their 17 literal
compile patterns shared with the redaction/leak_scan/scan_value
mirrors -- divergent copies: redaction gaining a shape never
reaches these gates, and pasting a mirror pattern in is invisible.
This guard censuses the four modules by AST (no imports, no probe
construction): exact compile/literal/constructed/inline inventory,
table shapes and label uniqueness, floors against
shrink-to-green, mirror overlap pinned to the registered empty
set, version pin.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "src/security/authority_audit.py": (3, 3, 0, 0),
    "src/gateway/a3s.py": (5, 5, 0, 0),
    "src/ai/host_command/induction.py": (8, 8, 0, 0),
    "src/integrations/hermes/skills_guard_credentials.py": (2, 1, 1, 0),
}
MIRRORS = ("src/common/redaction.py", "src/common/leak_scan.py",
           "src/common/scan_value.py")
INLINE_VERBS = ("sub", "search", "match", "fullmatch", "findall",
                "finditer", "split")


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


def _str_pairs(node):
    assert isinstance(node, (ast.Tuple, ast.List))
    pairs = []
    for elt in node.elts:
        assert isinstance(elt, ast.Tuple) and len(elt.elts) >= 2
        assert all(isinstance(x, ast.Constant)
                   and isinstance(x.value, str) for x in elt.elts[:2])
        pairs.append((elt.elts[0].value, elt.elts[1].value))
    return pairs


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
    authority = _tree(ROOT / "src/security/authority_audit.py")
    secrets = _module_attr(authority, "_SECRET_PATTERNS")
    assert isinstance(secrets, ast.Tuple) and len(secrets.elts) == 3
    assert all(_is_compile(e) for e in secrets.elts)

    a3s = _tree(ROOT / "src/gateway/a3s.py")
    secrets = _module_attr(a3s, "_SECRET_PATTERNS")
    assert isinstance(secrets, ast.Tuple) and len(secrets.elts) == 5
    assert all(_is_compile(e) for e in secrets.elts)
    kinds = _str_pairs(_module_attr(a3s, "_GROUP_BLOCKED_CANONICAL"))
    assert [k for k, _ in kinds] == ["approval", "secret", "draft",
                                     "sensitive"]
    voice = _module_attr(a3s, "DANGEROUS_VOICE_RULES")
    assert isinstance(voice, ast.Tuple) and len(voice.elts) == 5
    voice_ids = []
    for elt in voice.elts:
        assert isinstance(elt, ast.Tuple) and len(elt.elts) == 3
        assert isinstance(elt.elts[0], ast.Constant)
        assert isinstance(elt.elts[2], ast.Tuple) and elt.elts[2].elts
        assert all(isinstance(x, ast.Constant)
                   and isinstance(x.value, str) for x in elt.elts[2].elts)
        voice_ids.append(elt.elts[0].value)
    assert len(set(voice_ids)) == 5

    induction = _tree(ROOT / "src/ai/host_command/induction.py")
    features = _str_pairs(_module_attr(induction, "_FEATURE_PATTERNS"))
    assert len(features) == 6
    assert len({name for name, _ in features}) == 6
    assert len({code for _, code in features}) == 6
    assert all(code == f"block:induction:{name}"
               for name, code in features)

    creds = _tree(
        ROOT / "src/integrations/hermes/skills_guard_credentials.py")
    skill_only = _module_attr(creds, "SKILL_ONLY_PATTERNS")
    assert isinstance(skill_only, ast.List) and len(skill_only.elts) == 1
    entry = skill_only.elts[0]
    assert isinstance(entry, ast.Tuple) and len(entry.elts) == 5
    assert _is_compile(entry.elts[0])
    assert [x.value for x in entry.elts[1:4]] == [
        "hermes_env_dotenv", "high", "exfiltration"]
    env_ids = _module_attr(creds, "_ENV_READ_IDS")
    assert isinstance(env_ids, ast.Call)
    assert env_ids.func.id == "frozenset"
    assert len(env_ids.args[0].elts) == 3


def test_duplicates_and_mirror_overlap():
    texts = []
    for rel in TARGETS:
        texts += _literals(_tree(ROOT / rel))
    assert len(texts) == 17
    duplicates = {t for t, n in collections.Counter(texts).items()
                  if n > 1}
    assert duplicates == set()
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
