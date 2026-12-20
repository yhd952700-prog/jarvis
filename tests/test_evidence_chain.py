"""证据链账本+守卫+学术源+HTTP Space 门测试（能力建议第1项）。

守卫口径：无有效证据绝不 supported；数值不在摘录逐字出现降
not_found；同 topic 数值互异 conflict 并排；查不到明说；
OpenAlex/Crossref 失败诚实降级；非成员中立 404、viewer 只读。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.ai import evidence_chain as ev

SRC_A = {"title": "NASA Saturn moons", "url": "https://science.nasa.gov/saturn/moons/",
         "excerpt": "Saturn has 293 confirmed moons as of August 2026.",
         "published_at": "2026-09-22"}
SRC_B = {"title": "Space.com", "url": "https://www.space.com/saturn-moons",
         "excerpt": "bringing its total to an astonishing 274 moons.",
         "published_at": "2025-03-11"}


def test_supported_claim_with_evidence(tmp_path):
    run = ev.record_run(
        space_id="sp-a", question="Saturn moons?",
        claims=[{"text": "293 moons", "topic": "saturn_moons",
                 "value": "293", "sources": [SRC_A]}],
        path=tmp_path / "ev.json")
    assert run["status"] == "supported"
    claim = run["claims"][0]
    assert claim["status"] == "supported"
    src = claim["sources"][0]
    assert src["trust_tier"] == "primary"  # .gov
    assert src["fetched_at"] and len(src["sha256"]) == 64
    assert src["valid"] is True


def test_no_evidence_never_supported(tmp_path):
    run = ev.record_run(
        space_id="sp-a", question="q",
        claims=[{"text": "编造结论", "value": "42", "sources": []},
                {"text": "只有链接没摘录",
                 "sources": [{"url": "https://example.com/x"}]}],
        path=tmp_path / "ev.json")
    assert run["status"] == "not_found"
    assert all(c["status"] == "not_found" for c in run["claims"])
    assert "insufficient" in run["not_found_reason"]


def test_value_not_in_excerpt_downgraded(tmp_path):
    run = ev.record_run(
        space_id="sp-a", question="q",
        claims=[{"text": "999 moons", "topic": "saturn_moons",
                 "value": "999", "sources": [SRC_A]}],
        path=tmp_path / "ev.json")
    assert run["claims"][0]["status"] == "not_found"
    assert "999" in run["claims"][0]["guard_note"]


def test_conflict_side_by_side(tmp_path):
    run = ev.record_run(
        space_id="sp-a", question="How many moons does Saturn have?",
        claims=[
            {"text": "293 confirmed moons", "topic": "saturn_moons",
             "value": "293", "sources": [SRC_A]},
            {"text": "274 moons total", "topic": "saturn_moons",
             "value": "274", "sources": [SRC_B]}],
        path=tmp_path / "ev.json")
    assert run["status"] == "conflict"
    assert [c["status"] for c in run["claims"]] == ["conflict"] * 2
    assert len(run["conflicts"]) == 1
    values = {e["value"] for e in run["conflicts"][0]["values"]}
    assert values == {"293", "274"}
    for entry in run["conflicts"][0]["values"]:
        assert entry["sources"] and entry["sources"][0]["url"]


def test_space_isolation_and_latest(tmp_path):
    path = tmp_path / "ev.json"
    ev.record_run(space_id="sp-a", question="q1", task_id="t1",
                  claims=[{"text": "293", "value": "293",
                           "sources": [SRC_A]}], path=path)
    assert ev.list_runs(space_id="sp-b", path=path) == []
    latest = ev.latest_evidence(space_id="sp-b", path=path)
    assert latest["status"] == "not_found" and latest["claims"] == []
    assert latest["not_found_reason"]
    mine = ev.latest_evidence(space_id="sp-a", task_id="t1", path=path)
    assert mine["status"] == "supported" and mine["checked_at"]
    run_id = mine["run_id"]
    assert ev.get_run(run_id, space_id="sp-b", path=path) is None
    assert ev.get_run(run_id, space_id="sp-a", path=path)["run_id"] == run_id
    st = ev.status(space_id="sp-a", path=path)
    assert st["runs"] == 1 and st["claims"] == 1 and st["sources"] == 1


def test_file_and_screenshot_evidence(tmp_path):
    sha = "a" * 64
    run = ev.record_run(
        space_id="sp-a", question="q",
        claims=[{"text": "文件结论", "sources": [{
            "kind": "file", "title": "report.pdf",
            "file_path": "docs/report.pdf", "file_version": "v3",
            "sha256": sha, "excerpt": "关键数字 293 在此"}]}],
        path=tmp_path / "ev.json")
    src = run["claims"][0]["sources"][0]
    assert run["status"] == "supported"
    assert src["sha256"] == sha and src["file_version"] == "v3"


def test_openalex_crossref_parse_and_degrade():
    oa = ev.search_openalex("x", getter=lambda url, timeout: {
        "results": [{"display_name": "Paper", "doi": "https://doi.org/10.1/a",
                     "publication_date": "2024-01-01",
                     "abstract_inverted_index": {"Hello": [0],
                                                 "world": [1]}}]})
    assert oa["error"] == "" and oa["sources"][0]["excerpt"] == "Hello world"
    assert oa["sources"][0]["trust_tier"] == "authoritative"
    cr = ev.search_crossref("x", getter=lambda url, timeout: {
        "message": {"items": [{"DOI": "10.1/b", "title": ["T"],
                               "abstract": "<jats:p>Abs tract</jats:p>",
                               "published": {"date-parts": [[2023, 5]]}}]}})
    assert cr["sources"][0]["url"] == "https://doi.org/10.1/b"
    assert "Abs tract" in cr["sources"][0]["excerpt"]
    assert cr["sources"][0]["published_at"] == "2023-5"

    def boom(url, timeout):
        raise TimeoutError()
    for fn in (ev.search_openalex, ev.search_crossref):
        out = fn("x", getter=boom)
        assert out["sources"] == [] and out["error"] == "timeout"


def test_tier_classification():
    assert ev.classify_tier("https://arxiv.org/abs/1") == "authoritative"
    assert ev.classify_tier("https://www.gov.uk/x") == "secondary"
    assert ev.classify_tier("https://example.gov/x") == "primary"
    assert ev.classify_tier("https://github.com/a/b") == "community"
    assert ev.classify_tier("https://example.com/x") == "secondary"
    assert ev.classify_tier("") == "unknown"


def _client(monkeypatch, tmp_path, *, member=True, write_ok=True):
    import src.gateway.evidence_api as api
    from src.gateway.account_context import (
        AccountContext, require_account_principal,
        require_write_account_principal)
    from src.kernels.identity import _accounts

    store = tmp_path / "ev.json"
    monkeypatch.setattr(api, "_store_path", lambda: store)

    def fake_space_context(context, space_id, required_roles=None):
        if not member:
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        if required_roles and not write_ok:
            raise HTTPException(403, detail={
                "code": "space_role_required",
                "message": "该操作需要更高的 Space 角色。"})
        return object()

    monkeypatch.setattr(api, "require_space_context", fake_space_context)
    app = FastAPI()
    app.include_router(api.router)
    node = _accounts.AccountNode(principal="jarvis", parent_id=None,
                                 depth=0, root_id="jarvis")
    ctx = AccountContext(principal="jarvis", node=node,
                         subtree=("jarvis",))
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = \
        lambda: ctx
    return TestClient(app, raise_server_exceptions=False)


def test_api_contract_and_gates(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    # 无记录明说 not_found（与未接通分开）
    resp = client.get("/v1/evidence", params={"space_id": "sp-a"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "not_found"
    assert resp.json()["not_found_reason"]
    resp = client.post("/v1/evidence/runs", json={
        "space_id": "sp-a", "question": "Saturn moons?",
        "claims": [
            {"text": "293", "topic": "saturn_moons", "value": "293",
             "sources": [SRC_A]},
            {"text": "274", "topic": "saturn_moons", "value": "274",
             "sources": [SRC_B]}]})
    assert resp.status_code == 201, resp.text
    assert resp.json()["status"] == "conflict"
    resp = client.get("/v1/evidence", params={"space_id": "sp-a"})
    body = resp.json()
    assert body["status"] == "conflict" and len(body["claims"]) == 2
    src = body["claims"][0]["sources"][0]
    for key in ("source_id", "title", "url", "publisher", "excerpt",
                "fetched_at", "published_at", "trust_tier", "stance",
                "kind", "file_path", "file_version", "sha256",
                "screenshot_url"):
        assert key in src, key
    resp = client.get("/v1/evidence/status", params={"space_id": "sp-a"})
    assert resp.json()["runs"] == 1
    resp = client.get("/v1/evidence/runs", params={"space_id": "sp-a"})
    assert resp.json()["total"] == 1
    run_id = resp.json()["runs"][0]["run_id"]
    resp = client.get(f"/v1/evidence/runs/{run_id}",
                      params={"space_id": "sp-other"})
    assert resp.status_code == 404  # 跨 Space 中立 404


def test_api_nonmember_404_viewer_readonly(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path, member=False)
    assert client.get("/v1/evidence",
                      params={"space_id": "sp-b"}).status_code == 404
    assert client.get("/v1/evidence/status",
                      params={"space_id": "sp-b"}).status_code == 404
    assert client.post("/v1/evidence/runs", json={
        "space_id": "sp-b", "question": "q"}).status_code == 404
    assert client.post("/v1/evidence/research", json={
        "space_id": "sp-b", "question": "q"}).status_code == 404
    viewer = _client(monkeypatch, tmp_path, write_ok=False)
    assert viewer.get("/v1/evidence",
                      params={"space_id": "sp-a"}).status_code == 200
    assert viewer.post("/v1/evidence/runs", json={
        "space_id": "sp-a", "question": "q"}).status_code == 403
    assert viewer.post("/v1/evidence/research", json={
        "space_id": "sp-a", "question": "q"}).status_code == 403
