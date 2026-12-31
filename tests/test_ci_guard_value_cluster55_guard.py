"""Guard: envelope/area/role key tables live once (cluster55).

Eleven literal tuples/sets stayed copied across 23 judgement
faces beside policy_value -- ok/result, ok/error and
ok/result/error envelope keys, error-part fields,
absolute-path prefixes, ok/success flags, private/shared
areas, secret-prefix segments, float class names,
user/assistant roles and t/v fact keys, three sites each.
One drifted copy (a key dropped, a prefix swapped) would
judge the same shape differently per slice. Faces reference
the policy_value authorities directly; membership/iteration
semantics unchanged. Wrap bracket pairs, local/cloud control
paths, priced/unknown_price and secret/token pairs are
different judgements and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGETS = {
    "OK_RESULT_KEYS": ("ok", "result"),
    "OK_ERROR_KEYS": ("ok", "error"),
    "OK_RESULT_ERROR_KEYS": ("ok", "result", "error"),
    "ERROR_PART_FIELDS": ("name", "message", "reason", "params"),
    "ABSOLUTE_PATH_PREFIXES": ("/", "~"),
    "OK_SUCCESS_FLAGS": ("ok", "success"),
    "PRIVATE_SHARED_AREAS": ("private", "shared"),
    "SECRET_PREFIX_SEGMENTS":
        ("sk", "ghp", "gho", "akia", "aiza", "xox"),
    "FLOAT_CLASS_NAMES": ("nan", "inf", "-inf", "finite"),
    "USER_ASSISTANT_ROLES": ("user", "assistant"),
    "TV_KEYS": ("t", "v"),
}
FROZEN = {"OK_RESULT_KEYS", "OK_ERROR_KEYS", "PRIVATE_SHARED_AREAS"}
POLICY = COMMON / "policy_value.py"
EXCLUDED = {POLICY, COMMON / "reserved_boundary.py"}


def _literal_copies(tree):
    hits = []
    wanted = {tuple(sorted(map(repr, v))) for v in TARGETS.values()}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, (str, int))
                         and not isinstance(e.value, bool))
            if len(vals) == len(node.elts) and \
                    tuple(sorted(map(repr, vals))) in wanted:
                hits.append(node.lineno)
    return hits


def test_no_literal_copies_in_common_outside_policy():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path in EXCLUDED:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_authorities_defined_once_with_exact_members():
    tree = ast.parse(POLICY.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in TARGETS:
            name = node.targets[0].id
            assert name not in found
            if name in FROZEN:
                assert isinstance(node.value, ast.Call)
                assert node.value.func.id == "frozenset"
                elts = node.value.args[0].elts
                assert {e.value for e in elts} == set(TARGETS[name])
                found[name] = TARGETS[name]
            else:
                assert isinstance(node.value, ast.Tuple)
                found[name] = tuple(e.value for e in node.value.elts)
    assert found == TARGETS


def test_faces_reference_authorities():
    refs = {name: 0 for name in TARGETS}
    files = set()
    for path in sorted(COMMON.glob("*.py")):
        if path == POLICY:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in refs \
                    and isinstance(node.ctx, ast.Load):
                refs[node.id] += 1
                files.add(path.name)
    assert refs == {name: 3 for name in TARGETS}
    assert len(files) >= 23
