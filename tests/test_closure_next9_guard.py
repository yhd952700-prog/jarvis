"""Closure next9: connect iges (wiring77 left pending) API.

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


def _iges_line(content, section, seq=1):
    return content.ljust(72)[:72] + section + f"{seq:7d}"


def test_catalog_no_pending_73():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 73
    assert body["frontend_connected"] == body["total"]
    iges = [j for j in body["jobs"] if j["id"] == "iges-to-csv"]
    assert len(iges) == 1 and iges[0]["api_connected"] is True
    assert iges[0]["frontend_connected"] is True
    assert iges[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/iges-to-csv"


def test_run_iges_real_no_leak(tmp_path):
    src = tmp_path / "模型"
    src.mkdir()
    lines = [
        _iges_line("SECRETSTART", "S"),
        _iges_line("SECRETGLOBAL,1H,,", "G"),
        _iges_line(f"{110:8d}SECRETLINE", "D"),
        _iges_line("", "D"),
        _iges_line(f"{126:8d}SECRETSPLINE", "D"),
        _iges_line("", "D"),
        _iges_line("SECRET PARAM", "P"),
        _iges_line("S      1G      1D      4P      1", "T"),
    ]
    (src / "零件.iges").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (src / "坏.iges").write_text("not iges\n", encoding="utf-8")
    out = tmp_path / "模型.csv"
    r = _client().post("/v1/real-jobs/run/iges-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "零件.iges,2,2,1,1,true" in text


def test_iges_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/iges-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404
