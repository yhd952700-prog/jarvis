"""Upgrade file manifest judgement: TS sole authority (dual147 A)."""
from __future__ import annotations

import hashlib
import io
import zipfile

import pytest

from src.dual_engine import upgrade_file_manifest as contract
from src.upgrade.errors import PackageValidationError
from src.upgrade.filemanifest import (
    FileEntry,
    normalize_entries,
    normalize_entry,
    verify_file_manifest,
)

SHA = "a" * 64


def test_contract_methods_and_envelope():
    assert frozenset({
        "normalize", "verify_expected", "verify_plan", "verify_final",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_normalize_entry_and_entries():
    entry = normalize_entry(
        {"path": " src/a.py ", "sha256": " " + "A" * 64 + " ", "size": 3},
        context="ctx")
    assert entry == FileEntry(path="src/a.py", sha256=SHA, size=3)
    with pytest.raises(PackageValidationError, match="非对象"):
        normalize_entry([1], context="ctx")
    with pytest.raises(PackageValidationError, match="缺少 path"):
        normalize_entry({"path": "  "}, context="ctx")
    with pytest.raises(PackageValidationError, match="路径不安全"):
        normalize_entry({"path": "../x", "sha256": SHA, "size": 1},
                        context="ctx")
    with pytest.raises(PackageValidationError, match="sha256"):
        normalize_entry({"path": "x", "sha256": "zz", "size": 1},
                        context="ctx")
    with pytest.raises(PackageValidationError, match="size 无效"):
        normalize_entry({"path": "x", "sha256": SHA, "size": True},
                        context="ctx")
    with pytest.raises(PackageValidationError, match="非空数组"):
        normalize_entries([], context="ctx")
    with pytest.raises(PackageValidationError, match="重复路径"):
        normalize_entries(
            [{"path": "x", "sha256": SHA, "size": 1},
             {"path": "x/", "sha256": SHA, "size": 2}], context="ctx")


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, payload in members:
            zf.writestr(name, payload)
    buf.seek(0)
    return zipfile.ZipFile(buf)


def test_verify_ok_and_problems():
    payload = b"hello"
    entry = FileEntry(
        path="src/a.py",
        sha256=hashlib.sha256(payload).hexdigest(), size=len(payload))
    with _zip([("src/a.py", payload), ("dir/", b"")]) as zf:
        out = verify_file_manifest(zf, [entry])
    assert out["files"] == 1
    assert out["bytes"] == 5
    assert out["checked_bytes"] == 5
    assert out["digest"]
    with _zip([("src/b.py", b"hi!")]) as zf, pytest.raises(
            PackageValidationError, match="缺少 1 个文件"):
        verify_file_manifest(zf, [entry])
    with pytest.raises(
            PackageValidationError, match="缺少文件级清单"), _zip([]) as zf:
        verify_file_manifest(zf, [])
    with pytest.raises(
            PackageValidationError, match="重复路径"), _zip([]) as zf:
        verify_file_manifest(zf, [entry, entry])
