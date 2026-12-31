"""Backend A30 guard: no unbounded json.load in src.

``json.load(open(...))`` materialises the whole file before any
judgement runs; a tampered/corrupt multi-GB store OOMs the gateway
on startup. All store reads go through
``src.common.atomic_write.load_json_file`` (bounded reader, 64MiB
default). Two pre-capped faces stay allowlisted with their caps.
"""
import ast
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
# Pre-capped before A30: files.py getsize>65536 refuse;
# shadow_migrate.py getsize>64MiB refuse.
ALLOWLIST = {
    "src/gateway/files.py",
    "src/kernels/identity/shadow_migrate.py",
}


def _json_load_sites():
    sites = []
    for path in sorted((REPO / "src").rglob("*.py")):
        rel = path.relative_to(REPO).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), rel)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "load"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "json"):
                sites.append(rel)
    return sites


def test_no_unbounded_json_load_in_src():
    sites = _json_load_sites()
    assert set(sites) <= ALLOWLIST, sites
    assert len(sites) <= 2, sites


def test_load_json_file_normal_and_oversize(tmp_path):
    from src.common.atomic_write import StorageWriteError, load_json_file

    good = tmp_path / "good.json"
    good.write_text(json.dumps({"a": [1, 2]}), encoding="utf-8")
    assert load_json_file(good) == {"a": [1, 2]}
    assert load_json_file(str(good)) == {"a": [1, 2]}

    big = tmp_path / "big.json"
    big.write_text(json.dumps({"pad": "x" * 4096}), encoding="utf-8")
    with pytest.raises(StorageWriteError):
        load_json_file(big, max_bytes=1024)
    # Oversize is an OSError so existing store handlers catch it.
    with pytest.raises(OSError):
        load_json_file(big, max_bytes=1024)

    bad = tmp_path / "bad.json"
    bad.write_text("{nope", encoding="utf-8")
    with pytest.raises(ValueError):
        load_json_file(bad)
    with pytest.raises(FileNotFoundError):
        load_json_file(tmp_path / "missing.json")
