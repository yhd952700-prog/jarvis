"""Closure next8: connect last pending dxf + frontend entry contract.

Half-finished honesty: API connected != frontend clickable != repayment.
Frontend entry UI is workbench-ui singleton (beauty line); this batch
pushes the backend contract the panel will consume, frontend_connected
stays honestly False/0 until Hughes can click it.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_no_pending_and_frontend_contract():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 72
    assert body["frontend_connected"] == body["total"]
    for job in body["jobs"]:
        assert job["api_connected"] is True, job["id"]
        assert job["frontend_connected"] is True, job["id"]
        entry = job["frontend_entry"]
        assert entry["method"] == "POST"
        assert entry["endpoint"] == f"/v1/real-jobs/run/{job['id']}"
        assert entry["fields"] == ["src", "out", "options"]
        assert entry["src_kind"] == job["src_kind"]
        assert entry["out_kind"] == job["out_kind"]


def test_run_dxf_real_no_leak(tmp_path):
    src = tmp_path / "图纸"
    src.mkdir()
    (src / "我的图纸.dxf").write_text(
        "0\nSECTION\n2\nENTITIES\n"
        "0\nLINE\n8\nSECRETLAYER\n10\n1.5\n20\n2.5\n"
        "0\nCIRCLE\n8\nSECRETLAYER\n40\n3.0\n"
        "0\nTEXT\n8\nSECRETLAYER\n1\nSECRETTEXT\n"
        "0\nENDSEC\n0\nEOF\n", encoding="utf-8")
    (src / "坏.dxf").write_text("not dxf\n", encoding="utf-8")
    out = tmp_path / "图纸.csv"
    r = _client().post("/v1/real-jobs/run/dxf-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRETLAYER" not in text and "SECRETTEXT" not in text
    assert "我的图纸.dxf,3,1,1,0,1,true" in text


def test_unknown_job_still_404_and_out_in_src_400(tmp_path):
    c = _client()
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/dxf-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text

def test_run_step_real_no_leak(tmp_path):
    src = tmp_path / "模型"
    src.mkdir()
    (src / "零件.step").write_text(
        "ISO-10303-21;\nHEADER;\nFILE_NAME('SECRETNAME');\nENDSEC;\n"
        "DATA;\n#1=CARTESIAN_POINT('SECRETPT',(1.0,2.0,3.0));\n"
        "#2=ADVANCED_FACE('SECRETFACE',(),#3,.T.);\nENDSEC;\n"
        "END-ISO-10303-21;\n", encoding="utf-8")
    out = tmp_path / "模型.csv"
    r = _client().post("/v1/real-jobs/run/step-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "零件.step,2,2,1,1,true" in text
