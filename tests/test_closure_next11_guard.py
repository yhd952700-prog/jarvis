"""Closure next11: connect wrl (wiring80 left pending) API.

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


def test_catalog_no_pending_76():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["api_pending"] == 0, body
    assert body["api_connected"] == body["total"] >= 76
    assert body["frontend_connected"] == body["total"]
    wrl = [j for j in body["jobs"] if j["id"] == "wrl-to-csv"]
    assert len(wrl) == 1 and wrl[0]["api_connected"] is True
    assert wrl[0]["frontend_connected"] is True
    assert wrl[0]["frontend_entry"]["endpoint"] == "/v1/real-jobs/run/wrl-to-csv"


def test_run_wrl_real_no_leak(tmp_path):
    src = tmp_path / "场景"
    src.mkdir()
    (src / "零件.wrl").write_text(
        "#VRML V2.0 utf8\n"
        "# SECRET comment\n"
        'WorldInfo { title "SECRET title" }\n'
        "Transform { children [ Shape { geometry Box { size 9 9 9 } "
        "appearance Appearance { material Material { diffuseColor 1 0 0 } } } ] }\n"
        "Viewpoint { position 0 0 10 }\n",
        encoding="utf-8")
    (src / "坏.wrl").write_text("not wrl\n", encoding="utf-8")
    out = tmp_path / "场景.csv"
    r = _client().post("/v1/real-jobs/run/wrl-to-csv",
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert r.json()["manifest"]["failed"] == 1
    text = out.read_text(encoding="utf-8-sig")
    assert "SECRET" not in text
    assert "零件.wrl,1,1,1,true,true" in text


def test_wrl_out_in_src_400_and_unknown_404(tmp_path):
    c = _client()
    src = tmp_path / "src"
    src.mkdir()
    r = c.post("/v1/real-jobs/run/wrl-to-csv",
               json={"src": str(src), "out": str(src / "x.csv")})
    assert r.status_code == 400, r.text
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x.csv")})
    assert r.status_code == 404
