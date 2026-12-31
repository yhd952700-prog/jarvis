"""Guard: real duplicate-file scan job (stdlib hashlib, report only)."""
import hashlib
import json

import pytest

from src.documents.duplicates_job import scan_duplicates


def test_scan_groups_duplicates_and_writes_report(tmp_path):
    src = tmp_path / "src"
    (src / "子").mkdir(parents=True)
    (src / "报告一.txt").write_bytes("同一份内容".encode("utf-8"))
    (src / "子" / "报告副本.txt").write_bytes("同一份内容".encode("utf-8"))
    (src / "unique.txt").write_bytes(b"unique")
    (src / "empty1.bin").write_bytes(b"")
    (src / "empty2.bin").write_bytes(b"")
    out = tmp_path / "report.json"
    manifest = scan_duplicates(src, out)
    assert manifest["job"] == "files-duplicates"
    assert manifest["scanned"] == 5
    assert manifest["duplicate_groups"] == 2
    assert manifest["duplicate_files"] == 4
    assert manifest["reclaimable_bytes"] == len("同一份内容".encode("utf-8"))
    groups = {g["sha256"]: g for g in manifest["groups"]}
    digest = hashlib.sha256("同一份内容".encode("utf-8")).hexdigest()
    assert sorted(groups[digest]["files"]) == ["子/报告副本.txt", "报告一.txt"]
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["duplicate_groups"] == 2
    # report only: nothing deleted
    assert (src / "报告一.txt").exists() and (src / "子" / "报告副本.txt").exists()


def test_scan_rejects_bad_inputs(tmp_path):
    with pytest.raises(ValueError):
        scan_duplicates(tmp_path / "missing", tmp_path / "r.json")
    src = tmp_path / "src"
    src.mkdir()
    with pytest.raises(ValueError):
        scan_duplicates(src, src / "report.json")  # report inside source
    with pytest.raises(ValueError):
        scan_duplicates(src, tmp_path / "report.txt")  # not .json
