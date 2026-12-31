"""Guard: shared suffix/path/serialisation pairs live once (51).

Six literal tuples stayed copied across 43 judgement faces beside
policy_value: Windows ADS suffixes (14 sites), empty-or-root URL
paths (9), path-separator startswith/endswith prefixes (6), UTC Z
suffixes (7), JSON compact separators (7), non-finite class names
(7, two orders). One drifted copy ($data dropped, root path
creeping in, separator widened) would judge the same shape
differently per slice. Faces reference the policy_value
authorities directly; membership/startswith semantics unchanged.
Replace-argument separator pairs, the non-finite quad carrying
"finite", separator membership scans, and JSON separators
outside src/common are different judgements/batches and stay
separate.
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGETS = {
    "WINDOWS_ADS_SUFFIXES": (":ads", ":$data"),
    "EMPTY_OR_ROOT_URL_PATHS": ("", "/"),
    "PATH_SEPARATOR_PREFIXES": ("/", "\\"),
    "UTC_Z_SUFFIXES": ("Z", "z"),
    "JSON_COMPACT_SEPARATORS": (",", ":"),
    "NONFINITE_CLASS_NAMES": ("nan", "inf", "-inf"),
}
# Path-separator pair also appears as replace() arguments and a
# membership scan in src/common; only the startswith/endswith
# prefix judgement was unified, checked by shape below.
LITERAL_TARGETS = {k: v for k, v in TARGETS.items()
                   if k != "PATH_SEPARATOR_PREFIXES"}
POLICY = COMMON / "policy_value.py"


def _literal_copies(tree):
    hits = []
    wanted = {tuple(sorted(v)) for v in LITERAL_TARGETS.values()}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if len(vals) == len(node.elts) and \
                    tuple(sorted(vals)) in wanted:
                hits.append(node.lineno)
    return hits


def test_no_literal_copies_in_common_outside_policy():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path == POLICY:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_no_path_separator_prefix_literal_form():
    pat = re.compile(
        r'\.(?:startswith|endswith)\(\(\s*"/"\s*,\s*"\\\\"\s*\)\)')
    offenders = [path.name for path in sorted(COMMON.glob("*.py"))
                 if path != POLICY
                 and pat.search(path.read_text(encoding="utf-8"))]
    assert offenders == []


def test_authorities_defined_once_with_exact_members():
    tree = ast.parse(POLICY.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in TARGETS:
            assert node.targets[0].id not in found
            found[node.targets[0].id] = tuple(
                e.value for e in node.value.elts)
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
    assert refs == {
        "WINDOWS_ADS_SUFFIXES": 14,
        "EMPTY_OR_ROOT_URL_PATHS": 9,
        "PATH_SEPARATOR_PREFIXES": 6,
        "UTC_Z_SUFFIXES": 7,
        "JSON_COMPACT_SEPARATORS": 7,
        "NONFINITE_CLASS_NAMES": 7,
    }
    assert len(files) >= 43
