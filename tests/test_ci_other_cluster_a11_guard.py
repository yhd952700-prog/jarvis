"""ci-other-cluster-a11: strict JSON object-pairs hook single authority.

The duplicate-key ``object_pairs_hook`` was copied 33 times across
src under ``_no_dup``/``_no_dupes``/``_pairs``/``no_duplicates``
names; a copy dropping the check would silently let a later key
overwrite an earlier judged one.  All faces alias-import
``src.common.json_codec.strict_object_pairs``.
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _dup_hook_defs():
    hits = []
    for path in SRC.rglob("*.py"):
        if path.name == "json_codec.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef):
                continue
            if len(node.body) != 3:
                continue  # stricter shadow/canonical variants stay
            if "dup" not in node.name and node.name not in (
                    "_pairs", "_strict_object"):
                continue
            seg = ast.get_source_segment(
                path.read_text(encoding="utf-8"), node) or ""
            if 'raise ValueError("duplicate key")' in seg:
                hits.append(f"{path.relative_to(ROOT)}:{node.name}")
    return hits


def test_no_duplicate_key_hook_copies():
    assert _dup_hook_defs() == []
    aliases = sum(
        p.read_text(encoding="utf-8").count("strict_object_pairs as")
        for p in SRC.rglob("*.py"))
    assert aliases >= 33


def test_strict_object_pairs_behavior():
    from src.common.json_codec import strict_object_pairs
    assert strict_object_pairs([("a", 1), ("b", 2)]) == {"a": 1, "b": 2}
    assert strict_object_pairs([]) == {}
    try:
        strict_object_pairs([("a", 1), ("a", 2)])
    except ValueError as exc:
        assert str(exc) == "duplicate key"
    else:
        raise AssertionError("duplicate key not refused")
    assert json.loads('{"x": 1}', object_pairs_hook=strict_object_pairs) \
        == {"x": 1}
    try:
        json.loads('{"x": 1, "x": 2}',
                   object_pairs_hook=strict_object_pairs)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate json key not refused")
