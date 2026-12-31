"""Guard: folder of spreadsheets merges into one workbook (real job 4)."""
import hashlib
import json

import pytest
from openpyxl import Workbook, load_workbook

from src.documents.sheets_job import merge_sheets


def _make_xlsx(path, rows):
    wb = Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    wb.save(path)


def test_merge_xlsx_and_csv_into_one_workbook(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    _make_xlsx(src / "sales.xlsx", [["name", "qty"], ["apple", 3], ["pear", 5]])
    (src / "notes.csv").write_text("city,temp\nTaipei,28\n", encoding="utf-8")
    (src / "broken.xlsx").write_bytes(b"not a zip")
    (src / "readme.txt").write_text("skip me", encoding="utf-8")
    out = tmp_path / "out" / "merged.xlsx"

    manifest = merge_sheets(src, out)

    assert manifest["merged"] == 2
    assert manifest["failed"] == 1
    assert manifest["skipped"] == 1
    wb = load_workbook(out, read_only=True)
    assert wb.sheetnames == ["notes", "sales"]
    sales = list(wb["sales"].iter_rows(values_only=True))
    assert sales[0] == ("name", "qty")
    assert sales[1] == ("apple", 3)
    notes = list(wb["notes"].iter_rows(values_only=True))
    assert notes[1] == ("Taipei", "28")
    saved = json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))
    assert saved["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()


def test_output_inside_source_refused(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    _make_xlsx(src / "a.xlsx", [["x"], [1]])
    with pytest.raises(ValueError):
        merge_sheets(src, src / "merged.xlsx")
