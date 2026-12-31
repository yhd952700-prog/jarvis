"""xlsx-check 20261227 guard: ledger XLSX residual shapes fail closed.

Probe-proven (temp dirs only): declared 400MB zip read fine (no
zip-bomb guard on the ledger parser), inf/NaN numeric cells crashed
raw OverflowError/ValueError, bool cells read as counts and error
cells scraped to 0, duplicate worksheet zip entries last-won
silently, 300 sheets produced unbounded notes, 20000 rows parsed
unbounded, and a veryHidden sheet was counted as ledger rows.
"""
import struct
import zipfile

import pytest

from src.common import spreadsheet_value
from src.tasks import content_patrol as cp

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
SHARED = ["编号", "标题", "计划数", "完成数"]


def _c(ref, val, t=None):
    attr = f' t="{t}"' if t else ""
    return f'<c r="{ref}"{attr}><v>{val}</v></c>'


HDR = _c("A1", 0, "s") + _c("B1", 1, "s") + _c("C1", 2, "s") + _c("D1", 3, "s")


def _row(item="id", planned="10", done="1", planned_t=None, done_t=None):
    return (_c("A2", item, "str") + _c("B2", "t", "str")
            + _c("C2", planned, planned_t) + _c("D2", done, done_t))


def _write(path, sheets, shared=SHARED, extra=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        if shared is not None:
            z.writestr(
                "xl/sharedStrings.xml",
                f"<sst {NS}>" + "".join(
                    f"<si><t>{s}</t></si>" for s in shared) + "</sst>")
        for name, rows in sheets:
            body = "".join(f"<row>{r}</row>" for r in rows)
            z.writestr(name, f"<worksheet {NS}><sheetData>{body}"
                             "</sheetData></worksheet>")
        for name, body in (extra or {}).items():
            z.writestr(name, body)
    return path


def test_declared_zip_bomb_rejected(tmp_path):
    path = _write(tmp_path / "bomb.xlsx",
                  [("xl/worksheets/sheet1.xml", [HDR, _row()])])
    data = bytearray(path.read_bytes())
    idx = 0
    while True:
        idx = data.find(b"PK\x01\x02", idx)
        if idx < 0:
            break
        struct.pack_into("<I", data, idx + 24, 200_000_000)
        idx += 4
    path.write_bytes(bytes(data))
    with pytest.raises(cp.LedgerLoadError):
        cp.FileLedgerSource(path).load()


def test_nonfinite_numeric_cells_do_not_crash(tmp_path):
    for i, val in enumerate(("1e999", "NaN", "-1e999", "inf")):
        path = _write(tmp_path / f"n{i}.xlsx",
                      [("xl/worksheets/sheet1.xml",
                        [HDR, _row(planned=val)])])
        snap = cp.FileLedgerSource(path).load()
        assert snap.entries[0].planned is None
        assert snap.entries[0].done == 1


def test_bool_and_error_cells_are_not_counts(tmp_path):
    path = _write(tmp_path / "b.xlsx",
                  [("xl/worksheets/sheet1.xml",
                    [HDR, _row(planned="1", planned_t="b",
                               done="#DIV/0!", done_t="e")])])
    snap = cp.FileLedgerSource(path).load()
    assert snap.entries[0].planned is None
    assert snap.entries[0].done is None


def test_duplicate_worksheet_entry_rejected(tmp_path):
    path = tmp_path / "dup.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml",
                   f"<sst {NS}>" + "".join(
                       f"<si><t>{s}</t></si>" for s in SHARED) + "</sst>")
        for item in ("good", "evil"):
            z.writestr(
                "xl/worksheets/sheet1.xml",
                f"<worksheet {NS}><sheetData><row>{HDR}</row>"
                f"<row>{_row(item=item)}</row></sheetData></worksheet>")
    with pytest.raises(cp.LedgerLoadError):
        cp.FileLedgerSource(path).load()


def test_sheet_and_row_caps_fail_closed(tmp_path, monkeypatch):
    sheets = [(f"xl/worksheets/sheet{i}.xml", [HDR, _row()])
              for i in range(1, 103)]
    path = _write(tmp_path / "many.xlsx", sheets)
    with pytest.raises(cp.LedgerLoadError):
        cp.FileLedgerSource(path).load()
    monkeypatch.setattr(spreadsheet_value, "MAX_LEDGER_ROWS", 5)
    rows = [HDR] + [_row(item=f"id{i}") for i in range(10)]
    path = _write(tmp_path / "rows.xlsx",
                  [("xl/worksheets/sheet1.xml", rows)])
    with pytest.raises(cp.LedgerLoadError):
        cp.FileLedgerSource(path).load()


def test_hidden_sheet_not_counted_and_normal_ledger_ok(tmp_path):
    workbook = (
        f'<workbook {NS} xmlns:r="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships"><sheets>'
        '<sheet name="Visible" sheetId="1" r:id="rId1"/>'
        '<sheet name="Hidden" sheetId="2" state="veryHidden" r:id="rId2"/>'
        "</sheets></workbook>")
    rels = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/'
        'package/2006/relationships">'
        '<Relationship Id="rId1" Type="x/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="x/worksheet" '
        'Target="worksheets/sheet2.xml"/></Relationships>')
    path = _write(
        tmp_path / "h.xlsx",
        [("xl/worksheets/sheet1.xml", [HDR, _row(item="vis")]),
         ("xl/worksheets/sheet2.xml", [HDR, _row(item="hid", done="9")])],
        extra={"xl/workbook.xml": workbook,
               "xl/_rels/workbook.xml.rels": rels})
    snap = cp.FileLedgerSource(path).load()
    assert [e.item for e in snap.entries] == ["vis"]
    assert snap.entries[0].planned == 10
