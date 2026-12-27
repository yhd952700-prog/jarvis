"""content-check 2026-12-27 guards: ledger/report/run shapes fail closed.

Content-patrol dual-engine contract (patrol-check) is not redone;
this covers the ledger data plane: row/field parsing, JSON/CSV/XLSX
adapters, report assembly and the run record.
"""
import json
import zipfile

import pytest

from src.tasks import content_patrol as cp


def test_counts_and_dates_judged():
    assert cp._parse_int(float("inf")) is None
    assert cp._parse_int(float("nan")) is None
    assert cp._parse_int({"api_key": "sk-12345"}) is None
    assert cp._parse_int(10**30) is None
    assert cp._parse_int(-5) is None
    assert cp._parse_int(True) is None
    assert cp._parse_int("完成 3/10") == 3
    assert cp._parse_int(3.9) == 3
    assert cp._parse_date({"x": "2026-01-02"}) is None
    assert cp._parse_date(["2026-01-02"]) is None
    assert cp._parse_date("2026-01-02").isoformat() == "2026-01-02"


def test_entry_fields_no_repr_no_fake_done():
    entry = cp._entry_from_mapping({
        "item": {"api_key": "SECRET123"},
        "title": ["t"],
        "status": {"x": "done"},
        "group": "g" * 5000,
    })
    assert "SECRET123" not in entry.item
    assert entry.title == "" and entry.status == "" and entry.group == ""
    ok = cp._entry_from_mapping(
        {"item": "001", "title": "标题", "status": "已完成"})
    assert (ok.item, ok.title, ok.status) == ("001", "标题", "已完成")


def test_snapshot_rows_and_declared_judged():
    snap = cp.snapshot_from_rows(
        [{"item": "1"}, "bad", None, 42, {"item": "2"}],
        source=["SECRET"], declared_planned=True,
        declared_done=float("inf"), notes="hello")
    assert [e.item for e in snap.entries] == ["1", "2"]
    assert snap.source == "" and snap.declared_planned is None
    assert snap.declared_done is None and snap.notes == []
    assert cp.snapshot_from_rows("abc", source="s").entries == []
    assert cp.snapshot_from_rows({"item": "1"}, source="s").entries == []
    snap = cp.snapshot_from_rows(
        [], source="s", notes=["ok", {"api_key": "SECRET"}, "x" * 5000])
    assert snap.notes == ["ok"]


def test_json_shape_not_fake_empty(tmp_path):
    for payload in ({"entries": {"a": 1}}, {"entries": "abc"},
                    {"entries": 42}):
        path = tmp_path / "l.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(cp.LedgerLoadError):
            cp.FileLedgerSource(path).load()
    path = tmp_path / "l.json"
    path.write_text(json.dumps(
        {"entries": [{"item": "1"}, "bad", None],
         "declared_planned": {"api_key": "sk-9"}}), encoding="utf-8")
    snap = cp.FileLedgerSource(path).load()
    assert [e.item for e in snap.entries] == ["1"]
    assert snap.declared_planned is None


def test_file_source_garbage_path_neutral():
    for bad in ({"api_key": "SECRET"}, 42, None, ["x"]):
        with pytest.raises(cp.LedgerLoadError) as exc:
            cp.FileLedgerSource(bad).load()
        assert "SECRET" not in str(exc.value)


def test_xlsx_shared_index_and_column_cap(tmp_path):
    path = tmp_path / "l.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml",
                   "<sst><si><t>编号</t></si><si><t>标题</t></si></sst>")
        z.writestr(
            "xl/worksheets/sheet1.xml",
            "<worksheet><sheetData>"
            '<row><c r="A1" t="s"><v>0</v></c>'
            '<c r="B1" t="s"><v>1</v></c>'
            '<c r="ZZZZZZ1" t="inlineStr"><is><t>evil</t></is></c></row>'
            '<row><c r="A2" t="s"><v>-1</v></c>'
            '<c r="B2" t="inlineStr"><is><t>行一</t></is></c></row>'
            "</sheetData></worksheet>")
    snap = cp.FileLedgerSource(path).load()
    assert len(snap.entries) == 1
    assert snap.entries[0].item == ""  # -1 must not wrap to last shared
    assert snap.entries[0].title == "行一"


def test_stall_days_and_unreadable_judged(monkeypatch):
    monkeypatch.setenv(cp.STALL_DAYS_ENV, "99999999999999999999")
    assert cp.stall_days() == cp.DEFAULT_STALL_DAYS
    monkeypatch.setenv(cp.STALL_DAYS_ENV, "5")
    assert cp.stall_days() == 5
    report = cp.build_unreadable_report(
        {"api_key": "SECRET123"}, source=["x"], tz_name="No/Such")
    assert "SECRET123" not in report.text
    assert report.source == "" and report.notes
    assert "SECRET123" not in report.notes[0]


class _Arch:
    def __init__(self):
        self.records = []

    def save_report(self, date, text):
        from pathlib import Path
        return Path("/tmp/x.md")

    def record_run(self, record):
        self.records.append(record)


def test_run_error_neutral_and_delivered_real_true():
    class Boom:
        def load(self):
            raise RuntimeError("boom SECRET123")

    record = cp.run_content_patrol(
        Boom(), archive=_Arch(), notify=lambda text: True)
    assert record["status"] == "failed"
    assert "SECRET123" not in record["error"]

    class Unreadable:
        def load(self):
            raise cp.LedgerLoadError("{'api_key': 'SECRET123'}")

    record = cp.run_content_patrol(
        Unreadable(), archive=_Arch(), notify=lambda text: {"ok": 1})
    assert record["delivered"] is False
    record = cp.run_content_patrol(
        Unreadable(), archive=_Arch(), notify=lambda text: True)
    assert record["delivered"] is True
