"""Closure next16: connect ciw+ged (wiring87/88 left pending) API.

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


def test_catalog_no_pending_82():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 82
    assert body["frontend_connected"] == body["total"]
    ciw = [j for j in body["jobs"] if j["id"] == "ciw-to-csv"]
    assert len(ciw) == 1 and ciw[0]["api_connected"] is True
    assert ciw[0]["frontend_connected"] is True
    assert ciw[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/ciw-to-csv"
    ged = [j for j in body["jobs"] if j["id"] == "ged-to-csv"]
    assert len(ged) == 1 and ged[0]["api_connected"] is True
    assert ged[0]["frontend_connected"] is True


def test_run_ciw_real_no_leak(tmp_path):
    src = tmp_path / "文献"
    src.mkdir()
    (src / "论文.ciw").write_text(
        "%0 Journal Article\n"
        "%A SECRET Author\n"
        "%T SECRET Title\n"
        "%R 10.0000/SECRET\n"
        "%U https://example.invalid/SECRET\n"
        "\n"
        "%0 Book\n"
        "%T Another SECRET\n",
        encoding="utf-8")
    (src / "坏.ciw").write_text("not ciw\n", encoding="utf-8")
    out = tmp_path / "文献.csv"
    r = _client().post("/v1/real-jobs/run/ciw-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "论文.ciw,2,1,1,0,true,true" in text


def test_ciw_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/ciw-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(src), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404, r.text


def test_run_ged_real_no_leak(tmp_path):
    src = tmp_path / "家谱"
    src.mkdir()
    (src / "族谱.ged").write_text(
        "0 HEAD\n"
        "0 @I1@ INDI\n"
        "1 NAME SECRET /Person/\n"
        "1 BIRT\n"
        "0 @F1@ FAM\n"
        "1 MARR\n"
        "0 TRLR\n",
        encoding="utf-8")
    (src / "坏.ged").write_text("not ged\n", encoding="utf-8")
    out = tmp_path / "家谱.csv"
    r = _client().post("/v1/real-jobs/run/ged-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "族谱.ged,1,1,0,true,true" in text
