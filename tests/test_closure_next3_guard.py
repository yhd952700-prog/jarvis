"""Closure next3: second batch of real jobs API-connected (12 -> 24).

Half-finished honesty: API connected != frontend clickable != repayment.
Catalog must mark the new batch connected and run_job must truly run
them in isolated temp dirs; still-pending jobs stay honest 501.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router

NEW_BATCH = [
    "images-contact-sheet", "images-to-pdf", "images-strip-metadata",
    "pdf-split", "sheets-to-csv", "contacts-to-csv", "contacts-merge",
    "calendar-to-csv", "calendar-merge", "mail-to-csv",
    "plist-to-json", "json-to-csv",
]


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_second_batch_connected():
    body = _client().get("/v1/real-jobs/catalog").json()
    by_id = {j["id"]: j for j in body["jobs"]}
    for job_id in NEW_BATCH:
        assert by_id[job_id]["api_connected"] is True, job_id
        assert by_id[job_id]["frontend_connected"] is True, job_id
    assert body["api_connected"] >= 24
    assert body["frontend_connected"] == body["total"]


def test_run_contacts_and_calendar_real(tmp_path):
    src = tmp_path / "vcf"
    src.mkdir()
    (src / "a.vcf").write_text(
        "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:张三\r\n"
        "EMAIL:z@example.com\r\nEND:VCARD\r\n", encoding="utf-8")
    out = tmp_path / "通讯录.csv"
    r = _client().post("/v1/real-jobs/run/contacts-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "张三" in out.read_text(encoding="utf-8-sig")

    src2 = tmp_path / "ics"
    src2.mkdir()
    (src2 / "a.ics").write_text(
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:1\r\n"
        "DTSTART:20261230T090000\r\nSUMMARY:开会\r\nEND:VEVENT\r\n"
        "END:VCALENDAR\r\n", encoding="utf-8")
    out2 = tmp_path / "日历.csv"
    r = _client().post("/v1/real-jobs/run/calendar-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert "开会" in out2.read_text(encoding="utf-8-sig")


def test_run_json_and_sheets_real(tmp_path):
    src = tmp_path / "json"
    src.mkdir()
    (src / "a.json").write_text('[{"name": "甲", "n": 1}]', encoding="utf-8")
    out = tmp_path / "记录.csv"
    r = _client().post("/v1/real-jobs/run/json-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert "甲" in out.read_text(encoding="utf-8-sig")

    src2 = tmp_path / "sheets"
    src2.mkdir()
    from openpyxl import Workbook
    wb = Workbook(); wb.active.append(["名", "数"]); wb.active.append(["乙", 2])
    wb.save(src2 / "a.xlsx")
    out2 = tmp_path / "表出"
    r = _client().post("/v1/real-jobs/run/sheets-to-csv",
                       json={"src": str(src2), "out": str(out2)})
    assert r.status_code == 200, r.text
    assert any(out2.rglob("*.csv"))
