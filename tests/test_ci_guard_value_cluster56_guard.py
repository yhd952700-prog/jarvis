"""Guard: flag/width/wrap-pair tables live once (cluster56).

Ten literal tuples stayed copied across 24 judgement faces
beside policy_value -- (0, 1) binary flag values ten sites,
(2, 3, 4) small segment widths and the parenthesis pair six
each, square/guillemet/corner bracket pairs five each, the
white corner pair four, black lenticular/curly pairs and
("magic", "link") three each. One drifted copy would judge
the same shape differently per slice. Faces reference the
policy_value authorities directly; membership/iteration
semantics unchanged. Each face's wrap-pair set stays its own
judgement; only the shared pair spellings live in policy.
(1, 0) return pairs, local/cloud control paths and
priced/unknown_price pairs are different judgements.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGETS = {
    "BINARY_FLAG_VALUES": (0, 1),
    "SMALL_SEGMENT_WIDTHS": (2, 3, 4),
    "PARENTHESIS_PAIR": ("(", ")"),
    "SQUARE_BRACKET_PAIR": ("[", "]"),
    "GUILLEMET_PAIR": ("«", "»"),
    "CORNER_BRACKET_PAIR": ("「", "」"),
    "WHITE_CORNER_BRACKET_PAIR": ("『", "』"),
    "BLACK_LENTICULAR_BRACKET_PAIR": ("【", "】"),
    "CURLY_BRACKET_PAIR": ("{", "}"),
    "MAGIC_LINK_PAIR": ("magic", "link"),
}
REFS = {
    "BINARY_FLAG_VALUES": 10,
    "SMALL_SEGMENT_WIDTHS": 6,
    "PARENTHESIS_PAIR": 6,
    "SQUARE_BRACKET_PAIR": 5,
    "GUILLEMET_PAIR": 5,
    "CORNER_BRACKET_PAIR": 5,
    "WHITE_CORNER_BRACKET_PAIR": 4,
    "BLACK_LENTICULAR_BRACKET_PAIR": 3,
    "CURLY_BRACKET_PAIR": 3,
    "MAGIC_LINK_PAIR": 3,
}
POLICY = COMMON / "policy_value.py"
EXCLUDED = {POLICY, COMMON / "reserved_boundary.py"}


def _literal_copies(tree):
    hits = []
    wanted = {tuple(map(repr, v)) for v in TARGETS.values()}
    for node in ast.walk(tree):
        if isinstance(node, ast.Tuple):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, (str, int))
                         and not isinstance(e.value, bool))
            if len(vals) == len(node.elts) and \
                    tuple(map(repr, vals)) in wanted:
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
    assert refs == REFS
    assert len(files) >= 24
