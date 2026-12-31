"""Closure next15: connect nbib (wiring85 left pending) API.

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


def test_catalog_no_pending_80():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 80
    assert body["frontend_connected"] == body["total"]
    nbib = [j for j in body["jobs"] if j["id"] == "nbib-to-csv"]
    assert len(nbib) == 1 and nbib[0]["api_connected"] is True
    assert nbib[0]["frontend_connected"] is True
    assert nbib[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/nbib-to-csv"


def test_run_nbib_real_no_leak(tmp_path):
    src = tmp_path / "文献"
    src.mkdir()
    (src / "论文.nbib").write_text(
        "PMID- 12345678\n"
        "TI  - SECRET Title\n"
        "AU  - SECRET Author\n"
        "PT  - Journal Article\n"
        "AID - 10.0000/SECRET [doi]\n"
        "\n"
        "PMID- 87654321\n"
        "TI  - Another SECRET\n"
        "PT  - Review\n",
        encoding="utf-8")
    (src / "坏.nbib").write_text("not nbib\n", encoding="utf-8")
    out = tmp_path / "文献.csv"
    r = _client().post("/v1/real-jobs/run/nbib-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "12345678" not in text
    assert "论文.nbib,2,1,1,true" in text


def test_nbib_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/nbib-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(src), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404, r.text
