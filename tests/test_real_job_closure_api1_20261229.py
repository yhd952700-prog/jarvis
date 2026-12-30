"""Closure API1: real jobs catalog + first-batch run via backend API.

Half-finished honesty: API connected != frontend clickable. Catalog marks
api_connected per job; unconnected jobs must say so (501), never fake.
"""
import hashlib
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_catalog_lists_all_72_with_connected_flags():
    r = _client().get("/v1/real-jobs/catalog")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == len(body["jobs"]) >= 98
    ids = [j["id"] for j in body["jobs"]]
    assert len(set(ids)) == body["total"]
    connected = [j for j in body["jobs"] if j["api_connected"]]
    assert body["api_connected"] == len(connected) >= 10
    assert body["api_pending"] == body["total"] - len(connected)
    assert "freemind-to-csv" in ids
    for j in body["jobs"]:
        assert j["cli"] and j["title"] and j["src_kind"] and j["out_kind"]


def test_run_text_merge_real_isolated(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "02-b.md").write_text("第二章\n", encoding="utf-8")
    (src / "01-a.txt").write_text("第一章\n", encoding="utf-8")
    out = tmp_path / "合集.md"
    r = _client().post(
        "/v1/real-jobs/run/text-merge",
        json={"src": str(src), "out": str(out)},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True and body["job_id"] == "text-merge"
    assert body["manifest"]["merged"] == 2
    text = out.read_text(encoding="utf-8")
    assert text.index("第一章") < text.index("第二章")
    man = json.loads((tmp_path / "合集.md.manifest.json").read_text("utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()


def test_run_archive_zip_and_duplicates_real(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("same", encoding="utf-8")
    (src / "b.txt").write_text("same", encoding="utf-8")
    c = _client()
    r = c.post("/v1/real-jobs/run/archive-zip",
               json={"src": str(src), "out": str(tmp_path / "包.zip")})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["archived"] == 2
    assert (tmp_path / "包.zip").exists()
    r = c.post("/v1/real-jobs/run/files-duplicates",
               json={"src": str(src), "out": str(tmp_path / "报告.json")})
    assert r.status_code == 200, r.text
    assert r.json()["manifest"]["duplicate_groups"] == 1


def test_run_pending_job_is_honest_501_and_unknown_404(tmp_path):
    c = _client()
    cat = c.get("/v1/real-jobs/catalog").json()
    pending = [j["id"] for j in cat["jobs"] if not j["api_connected"]]
    if pending:  # closure next7 connected the final batch; pending may be 0
        r = c.post(f"/v1/real-jobs/run/{pending[0]}",
                   json={"src": str(tmp_path), "out": str(tmp_path / "x")})
        assert r.status_code == 501
    r = c.post("/v1/real-jobs/run/no-such-job",
               json={"src": str(tmp_path), "out": str(tmp_path / "x")})
    assert r.status_code == 404


def test_run_rejects_out_inside_src_400(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("x", encoding="utf-8")
    r = _client().post("/v1/real-jobs/run/text-merge",
                       json={"src": str(src), "out": str(src / "out.md")})
    assert r.status_code == 400
