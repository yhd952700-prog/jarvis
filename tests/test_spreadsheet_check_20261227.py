"""spreadsheet-check 20261227 guards: xlsx read surface fail-closed.

Probes (temp dirs only) proved: unbounded cols/cell text/sheet
list, garbage max_rows crash or fake-empty, container sheet
KeyError repr riding secret, no zip-bomb declared-size guard
(unlike the extraction path), evil str subclass accepted by
the tool wrapper.
"""
import zipfile

import pytest

openpyxl = pytest.importorskip("openpyxl")

from src.ai.tools.oss_tools import data_openpyxl_read
from src.knowledge.extractors import read_xlsx_rows


def _book(tmp_path, wide=0, sheets=0):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["x" * 9000, 3] + list(range(wide)))
    ws.append(["苹果", 2])
    for i in range(sheets):
        wb.create_sheet(f"S{i}")
    path = tmp_path / "t.xlsx"
    wb.save(str(path))
    return path


def test_read_caps_cols_cell_and_sheets(tmp_path):
    out = read_xlsx_rows(_book(tmp_path, wide=500, sheets=150))
    assert len(out["rows"][0]) <= 100
    assert len(out["rows"][0][0]) <= 5000
    assert len(out["sheets"]) <= 100
    assert out["truncated"] is True
    assert out["rows"][1][:2] == ["苹果", 2]


def test_read_garbage_params_neutral(tmp_path):
    path = _book(tmp_path)
    for bad in ("false", -1, None, True, 0, 1001):
        with pytest.raises(ValueError):
            read_xlsx_rows(path, max_rows=bad)
    for bad_sheet in ({"api_key": "SECRET"}, ["Data"], "x" * 5000):
        with pytest.raises((ValueError, KeyError)) as exc:
            read_xlsx_rows(path, sheet=bad_sheet)
        assert "SECRET" not in str(exc.value)
        assert len(str(exc.value)) < 200
    for bad_path in ({"api_key": "SECRET"}, 123, None):
        with pytest.raises((ValueError, TypeError)) as exc:
            read_xlsx_rows(bad_path)
        assert "SECRET" not in str(exc.value)


def test_read_zip_bomb_declared_size_refused(tmp_path):
    src = _book(tmp_path)
    bomb = tmp_path / "bomb.xlsx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(
            bomb, "w", zipfile.ZIP_DEFLATED) as zout:
        for name in zin.namelist():
            zout.writestr(name, zin.read(name))
        zout.writestr("xl/worksheets/big.xml", b"0" * (200 * 1024 * 1024))
    with pytest.raises(ValueError):
        read_xlsx_rows(bomb)


def test_wrapper_rejects_evil_subclass_and_garbage(tmp_path):
    path = _book(tmp_path)

    class Evil(str):
        def __eq__(self, other):
            raise RuntimeError("SECRET-EVIL")

        __hash__ = str.__hash__

    out = data_openpyxl_read(Evil(str(path)))
    assert out["success"] is False
    assert "SECRET" not in str(out)
    out = data_openpyxl_read(str(path), sheet=Evil("Data"))
    assert out["success"] is False
    assert "SECRET" not in str(out)
    out = data_openpyxl_read(str(path), sheet={"api_key": "SECRET"})
    assert out["success"] is False and "SECRET" not in str(out)
    out = data_openpyxl_read(str(path))
    assert out["success"] is True and out["sheet"] == "Data"
