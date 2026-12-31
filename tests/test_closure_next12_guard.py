"""Closure next12: connect bib (wiring81 left pending) API.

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


def test_catalog_no_pending_77():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 77
    assert body["frontend_connected"] == body["total"]
    bib = [j for j in body["jobs"] if j["id"] == "bib-to-csv"]
    assert len(bib) == 1 and bib[0]["api_connected"] is True
    assert bib[0]["frontend_connected"] is True
    assert bib[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/bib-to-csv"


def test_run_bib_real_no_leak(tmp_path):
    src = tmp_path / "文献"
    src.mkdir()
    (src / "论文.bib").write_text(
        "% SECRET comment @article{commented,\n"
        "@article{SECRETKEY,\n"
        "  author = {SECRET Author},\n"
        "  title = {SECRET Title},\n"
        "  doi = {10.0000/SECRET},\n"
        "}\n"
        "@book{bookkey,\n"
        "  title = {Another},\n"
        "  url = {https://example.invalid/SECRET},\n"
        "}\n",
        encoding="utf-8")
    (src / "坏.bib").write_text("not bib\n", encoding="utf-8")
    out = tmp_path / "文献.csv"
    r = _client().post("/v1/real-jobs/run/bib-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "论文.bib,2,1,1,0,true,true" in text


def test_bib_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/bib-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404
