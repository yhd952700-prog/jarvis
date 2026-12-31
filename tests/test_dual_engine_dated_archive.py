"""Dual-engine 238A: dated archive judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.dated_archive_judgement import build_request
from src.tasks.dated_archive import DatedArchive


def test_contract_shape():
    request = build_request("dated_archive", "global_legacy",
                            {"phase": "init"})
    assert request["method"] == "dated_archive"
    assert request["space_id"] == "global_legacy"


def test_init_precedence_and_refusal(tmp_path):
    archive = DatedArchive(root=tmp_path / "a",
                           default_dir=lambda: tmp_path / "b")
    assert archive.root == tmp_path / "a"
    archive = DatedArchive(default_dir=lambda: tmp_path / "b")
    assert archive.root == tmp_path / "b"
    with pytest.raises(ValueError, match="需要 root 或 default_dir"):
        DatedArchive()


def test_save_load_and_list_dates(tmp_path):
    archive = DatedArchive(root=tmp_path)
    assert archive.load("2026-12-23") is None
    assert archive.list_dates() == []
    path = archive.save("2026-12-23", "报告")
    assert path == tmp_path / "2026-12-23.md"
    archive.save("2026-12-22", "旧")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    (tmp_path / "dir.md").mkdir()
    assert archive.load("2026-12-23") == "报告"
    assert archive.list_dates() == ["2026-12-22", "2026-12-23"]


def test_record_and_list_runs(tmp_path):
    archive = DatedArchive(root=tmp_path)
    assert archive.list_runs() == []
    archive.record_run({"n": 1, "名": "甲"})
    archive.record_run({"n": 2})
    with (tmp_path / "runs.jsonl").open("a", encoding="utf-8") as fh:
        fh.write("\nnot json\n{\"n\": 3}\n")
    assert archive.list_runs() == [{"n": 1, "名": "甲"},
                                   {"n": 2}, {"n": 3}]
    assert archive.list_runs(limit=2) == [{"n": 2}, {"n": 3}]
    # Legacy quirk: rows[-0:] is the whole list.
    assert archive.list_runs(limit=0) == [{"n": 1, "名": "甲"},
                                          {"n": 2}, {"n": 3}]
    assert archive.list_runs(limit=-1) == [{"n": 2}, {"n": 3}]


def test_missing_root_listings(tmp_path):
    archive = DatedArchive(root=tmp_path / "nope")
    assert archive.list_dates() == []
    assert archive.list_runs() == []
    assert archive.load("2026-01-01") is None
