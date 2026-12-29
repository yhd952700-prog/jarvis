import csv, hashlib, io, json
from openpyxl import Workbook
from src.documents.sheets_job import export_sheets_csv

def test_xlsx_folder_to_csv_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    wb = Workbook(); ws = wb.active; ws.title = "价格表"
    ws.append(["城市", "价格", "备注"]); ws.append(["深圳", 12.5, "含,逗号"]); ws.append(["广州", 9, None])
    ws2 = wb.create_sheet("库存"); ws2.append(["sku", "qty"]); ws2.append(["A-1", 3])
    wb.save(src / "报价2026.xlsx")
    (src / "坏表.xlsx").write_bytes(b"not a workbook")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = export_sheets_csv(src, out)
    assert m["converted"] == 1 and m["exported_sheets"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1 and m["total_rows"] == 5
    rows = list(csv.reader(io.StringIO((out / "报价2026__价格表.csv").read_text(encoding="utf-8"))))
    assert rows == [["城市", "价格", "备注"], ["深圳", "12.5", "含,逗号"], ["广州", "9"]]
    rows2 = list(csv.reader(io.StringIO((out / "报价2026__库存.csv").read_text(encoding="utf-8"))))
    assert rows2 == [["sku", "qty"], ["A-1", "3"]]
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["entries"] if e["status"] == "exported"][0]
    assert entry["output_sha256"] == hashlib.sha256((out / entry["output"]).read_bytes()).hexdigest()

def test_sheets_to_csv_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_sheets_csv(src, src / "out"); assert False
    except ValueError:
        pass
