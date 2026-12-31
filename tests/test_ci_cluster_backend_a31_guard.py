"""Backend A31: json.loads(path.read_text()) whole-file faces bounded.

A30 capped the ``json.load(open(...))`` spelling; the
``json.loads(path.read_text())`` spelling survived next door in store /
manifest / status faces, materialising the whole file before any
judgement.  All such faces in src/ (outside dual_engine, common,
documents, integrations) now go through ``load_json_file``; a new one
fails here.
"""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKIP = ("src/dual_engine/", "src/common/", "src/documents/", "src/integrations/")


def test_no_json_loads_read_text_faces():
    found = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(SKIP):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "loads"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "json"
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Call)
                and isinstance(node.args[0].func, ast.Attribute)
                and node.args[0].func.attr == "read_text"
            ):
                found.append(f"{rel}:{node.lineno}")
    assert found == [], found


def test_load_json_file_bounded_and_sig(tmp_path):
    from src.common.atomic_write import load_json_file

    ok = tmp_path / "ok.json"
    ok.write_text('{"a": 1}', encoding="utf-8")
    assert load_json_file(ok) == {"a": 1}
    bom = tmp_path / "bom.json"
    bom.write_bytes(b"\xef\xbb\xbf{\"a\": 2}")
    assert load_json_file(bom, encoding="utf-8-sig") == {"a": 2}
    with pytest.raises(OSError):
        load_json_file(ok, max_bytes=2)
    with pytest.raises(FileNotFoundError):
        load_json_file(tmp_path / "missing.json")
