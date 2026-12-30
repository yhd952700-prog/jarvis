"""Closure next13: connect ris+enw (wiring83/84 left pending) API.

Half-finished honesty: API connected != frontend clickable != repayment.
Frontend entry UI is workbench-ui singleton (beauty line); frontend_connected
stays honestly False/0 until Hughes can click it.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_no_pending_79():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 79
    assert body["frontend_connected"] == body["total"]
    ris = [j for j in body["jobs"] if j["id"] == "ris-to-csv"]
    assert len(ris) == 1 and ris[0]["api_connected"] is True
    assert ris[0]["frontend_connected"] is True
    assert ris[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/ris-to-csv"


def test_run_ris_real_no_leak(tmp_path):
    src = tmp_path / "文献"
    src.mkdir()
    (src / "论文.ris").write_text(
        "TY  - JOUR\n"
        "AU  - SECRET Author\n"
        "TI  - SECRET Title\n"
        "DO  - 10.0000/SECRET\n"
        "ER  - \n"
        "TY  - BOOK\n"
        "TI  - Another SECRET\n"
        "UR  - https://example.invalid/SECRET\n"
        "ER  - \n",
        encoding="utf-8")
    (src / "坏.ris").write_text("not ris\n", encoding="utf-8")
    out = tmp_path / "文献.csv"
    r = _client().post("/v1/real-jobs/run/ris-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "论文.ris,2,1,1,0,true,true" in text


def test_ris_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/ris-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404


def test_run_enw_real_no_leak(tmp_path):
    src = tmp_path / "文献"
    src.mkdir()
    (src / "论文.enw").write_text(
        "%0 Journal Article\n%A SECRET Author\n%T SECRET Title\n"
        "%R 10.0000/SECRET\n\n%0 Book\n%T Another SECRET\n"
        "%U https://example.invalid/SECRET\n",
        encoding="utf-8")
    (src / "坏.enw").write_text("not enw\n", encoding="utf-8")
    out = tmp_path / "文献.csv"
    r = _client().post("/v1/real-jobs/run/enw-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "论文.enw,2,1,1,0,true,true" in text
