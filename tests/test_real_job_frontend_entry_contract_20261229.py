"""Frontend-entry contract: line2 generic panel must render every job.

Repayment honesty: contract complete != Hughes can click. frontend
stays False until beauty line panel + real backend cutover land.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_every_job_has_complete_frontend_entry():
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["total"] == len(body["jobs"]) >= 98
    assert body["api_pending"] == 0
    for j in body["jobs"]:
        e = j["frontend_entry"]
        assert e["method"] == "POST"
        assert e["endpoint"] == f"/v1/real-jobs/run/{j['id']}"
        assert e["group"] and e["src_label"] and e["out_label"]
        assert e["src_placeholder"] and e["out_placeholder"]
        assert isinstance(e["options"], list)
        for o in e["options"]:
            assert o["key"] and o["label"]
            assert o["min"] <= o["default"] <= o["max"]
    by_id = {j["id"]: j for j in body["jobs"]}
    opts = {i: by_id[i]["frontend_entry"]["options"] for i in by_id}
    assert opts["images-webp"][0]["key"] == "quality"
    assert opts["images-webp"][0]["default"] == 85
    assert opts["images-resize"][0]["key"] == "max_width"
    assert opts["images-contact-sheet"][0]["key"] == "cols"
    assert opts["freemind-to-csv"] == []


def test_entry_run_roundtrip_via_contract_endpoint(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.mm").write_text('<map><node TEXT="x"/></map>', encoding="utf-8")
    out = tmp_path / "out" / "r.csv"
    body = _client().get("/v1/real-jobs/catalog").json()
    entry = next(j for j in body["jobs"] if j["id"] == "freemind-to-csv")
    r = _client().post(entry["frontend_entry"]["endpoint"],
                       json={"src": str(src), "out": str(out)})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["converted"] == 1
    assert out.exists()
