"""经营/创作/音乐簇网关测试（2026-12-24，候选首批 A 片）。

/v1/biz/* 8 项：合同到期/供应商比价/社媒排期/批量修图/SEO/
歌单/版权素材/编曲。Space 服务端验成员（假 Space 中性 404）、
跨 Space 不可见不可改、诚实字段恒 False（order_placed/published/
ranking_claim/copyright_cleared 等）、社媒无 publish 入口、
未建四项（短视频/直播/作曲/混音）无假路由。判定复用库层，
本文件只验网关适配面。
"""
from __future__ import annotations

import base64
import io
import struct
import wave
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import biz_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)

ROOT = Path(__file__).resolve().parents[1]


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_CONTRACT_EXPIRY_STORE",
                       str(tmp_path / "contract.json"))
    monkeypatch.setenv("JARVIS_SUPPLIER_OFFERS_STORE",
                       str(tmp_path / "supplier.json"))
    monkeypatch.setenv("JARVIS_SOCIAL_QUEUE_STORE",
                       str(tmp_path / "social.json"))
    monkeypatch.setenv("JARVIS_SEO_STORE", str(tmp_path / "seo.json"))
    monkeypatch.setenv("JARVIS_MUSIC_PLAYLISTS_DB",
                       str(tmp_path / "music.db"))

    def fake_space_gate(ctx, space_id, required_roles=None):
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(biz_api, "require_space_context", fake_space_gate)
    # Endpoints call the consolidated _read_gate/_write_gate
    # aliases (space_guard single authority); patching only
    # require_space_context left the real gate in place and
    # every s1/s2 request 404'd (CI 52920303145).
    def fake_read_gate(ctx, space_id):
        fake_space_gate(ctx, space_id)
        return space_id

    def fake_write_gate(ctx, space_id):
        fake_space_gate(ctx, space_id)
        return space_id

    monkeypatch.setattr(biz_api, "_read_gate", fake_read_gate)
    monkeypatch.setattr(biz_api, "_write_gate", fake_write_gate)
    app = FastAPI()
    app.include_router(biz_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    return TestClient(app, raise_server_exceptions=False)


def test_contract_expiry_gateway_space_isolation(client):
    r = client.post("/v1/biz/contracts", json={
        "space_id": "s1", "title": "供货框架协议",
        "counterparty": "Supplier X", "expires_on": "2027-01-15",
        "lead_days": 30})
    assert r.status_code == 201, r.text
    body = r.json()
    cid = body["contract"]["id"]
    assert body["auto_renewed"] is False
    assert body["sent_externally"] is False
    r = client.get("/v1/biz/contracts/due",
                   params={"space_id": "s1", "today": "2026-12-20"})
    assert [c["id"] for c in r.json()["contracts"]] == [cid]
    assert r.json()["contracts"][0]["days_left"] == 26
    # 跨 Space 不可见、不可续约；假 Space 中性 404
    r = client.get(f"/v1/biz/contracts/{cid}", params={"space_id": "s2"})
    assert r.status_code == 404
    r = client.get("/v1/biz/contracts", params={"space_id": "s2"})
    assert r.json()["contracts"] == []
    r = client.post(f"/v1/biz/contracts/{cid}/renew", json={
        "space_id": "s2", "expires_on": "2028-01-15"})
    assert r.status_code == 404
    r = client.get("/v1/biz/contracts", params={"space_id": "nope"})
    assert r.status_code == 404
    # 非法日期 422；本 Space 续约只改台账
    r = client.post("/v1/biz/contracts", json={
        "space_id": "s1", "title": "坏日期", "expires_on": "2027-13-40"})
    assert r.status_code == 422
    r = client.post(f"/v1/biz/contracts/{cid}/renew", json={
        "space_id": "s1", "expires_on": "2028-01-15"})
    assert r.status_code == 200, r.text
    assert r.json()["contract"]["expires_on"] == "2028-01-15"
    assert r.json()["auto_renewed"] is False


def test_supplier_compare_gateway_no_order(client):
    for supplier, cost, moq, freight in (
            ("sup-a", "1.39", 100, "0.10"),
            ("sup-b", "1.20", 1000, "0.05"),
            ("sup-c", "1.30", 100, "0.02")):
        r = client.post("/v1/biz/supplier-offers", json={
            "space_id": "s1", "sku": "CUSHION-01",
            "supplier": supplier, "unit_cost": cost, "moq": moq,
            "freight_per_unit": freight})
        assert r.status_code == 201, r.text
        assert r.json()["order_placed"] is False
    r = client.post("/v1/biz/supplier-compare", json={
        "space_id": "s1", "sku": "CUSHION-01", "qty": 500})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["best"]["supplier"] == "sup-c"
    assert body["order_placed"] is False
    rows = {row["supplier"]: row for row in body["rows"]}
    assert rows["sup-b"]["eligible"] is False
    # 跨 Space 空、非法金额/qty 422
    r = client.post("/v1/biz/supplier-compare", json={
        "space_id": "s2", "sku": "CUSHION-01", "qty": 500})
    assert r.json()["rows"] == [] and r.json()["best"] is None
    r = client.post("/v1/biz/supplier-offers", json={
        "space_id": "s1", "sku": "X", "supplier": "y",
        "unit_cost": "not-a-number"})
    assert r.status_code == 422
    r = client.post("/v1/biz/supplier-compare", json={
        "space_id": "s1", "sku": "CUSHION-01", "qty": 0})
    assert r.status_code == 422


def test_social_schedule_gateway_approval_only_no_publish(client):
    r = client.post("/v1/biz/social-drafts", json={
        "space_id": "s1", "platform": "instagram",
        "text": "New arrivals are here",
        "scheduled_at": "2026-12-25T09:00:00+08:00"})
    assert r.status_code == 201, r.text
    did = r.json()["draft"]["id"]
    assert r.json()["published"] is False
    r = client.get("/v1/biz/social-drafts/due", params={
        "space_id": "s1", "now": "2026-12-26T00:00:00+08:00"})
    assert [d["id"] for d in r.json()["drafts"]] == [did]
    assert r.json()["published"] is False
    # 只生成审批载荷，不发布
    r = client.post(f"/v1/biz/social-drafts/{did}/request-publish",
                    json={"space_id": "s1"})
    assert r.status_code == 200, r.text
    assert r.json()["requires_approval"] is True
    assert r.json()["published"] is False
    r = client.get("/v1/biz/social-drafts", params={"space_id": "s1"})
    assert r.json()["drafts"][0]["status"] == "pending_approval"
    # 跨 Space 不可见不可动；重复申请 422；无 publish 直达路由
    r = client.get("/v1/biz/social-drafts", params={"space_id": "s2"})
    assert r.json()["drafts"] == []
    r = client.post(f"/v1/biz/social-drafts/{did}/cancel",
                    json={"space_id": "s2"})
    assert r.status_code == 404
    r = client.post(f"/v1/biz/social-drafts/{did}/request-publish",
                    json={"space_id": "s1"})
    assert r.status_code == 422
    r = client.post(f"/v1/biz/social-drafts/{did}/publish",
                    json={"space_id": "s1"})
    assert r.status_code == 404
    # 非法平台/无时区 422
    r = client.post("/v1/biz/social-drafts", json={
        "space_id": "s1", "platform": "myspace", "text": "x",
        "scheduled_at": "2026-12-25T09:00:00+08:00"})
    assert r.status_code == 422
    r = client.post("/v1/biz/social-drafts", json={
        "space_id": "s1", "platform": "x", "text": "x",
        "scheduled_at": "2026-12-25T09:00:00"})
    assert r.status_code == 422


def _png_b64(w, h):
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (w, h), (200, 30, 30)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def test_image_batch_gateway_bytes_only_fail_closed(client):
    r = client.post("/v1/biz/image-batch/convert", json={
        "space_id": "s1",
        "images": [{"name": "a.png", "data_b64": _png_b64(800, 400)},
                   {"name": "bad.png",
                    "data_b64": base64.b64encode(b"junk").decode()},
                   {"name": "bad64.png", "data_b64": "!!!not-b64!!!"}],
        "target_format": "JPEG", "max_width": 400, "max_height": 400})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] == 1 and body["failed"] == 2
    assert body["saved"] is False
    first = body["results"][0]
    assert (first["width"], first["height"]) == (400, 200)
    assert base64.b64decode(first["data_b64"])[:2] == b"\xff\xd8"
    assert body["results"][1]["error"]
    assert body["results"][2]["error"]
    r = client.post("/v1/biz/image-batch/convert", json={
        "space_id": "s1", "images": [], "target_format": "TIFF"})
    assert r.status_code == 422
    r = client.post("/v1/biz/image-batch/convert", json={
        "space_id": "nope", "images": [], "target_format": "PNG"})
    assert r.status_code == 404


SEO_BODY = ("# Wholesale Skincare Guide\n\n"
            "Wholesale skincare sourcing helps buyers compare quality "
            "and price. A clear guide explains minimum orders, lead "
            "times and packaging. Buyers also check certificates "
            "before they place a first order.\n\n"
            "## Choosing a Supplier\n\n"
            "Compare samples from several suppliers. Ask about "
            "private label options and shipping terms. Wholesale "
            "skincare margins depend on repeat orders and steady "
            "quality control.\n")


def test_seo_gateway_no_ranking_claim_space_isolated(client):
    r = client.post("/v1/biz/seo/analyze", json={
        "space_id": "s1", "title": "Wholesale Skincare Guide",
        "body": SEO_BODY, "keywords": ["wholesale skincare"],
        "meta_description": "A practical wholesale guide."})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ranking_claim"] is False
    assert body["report"]["headings"]["h1"] == 1
    assert body["report"]["keywords"][0]["count"] >= 3
    assert 0 <= body["report"]["score"] <= 100
    r = client.get("/v1/biz/seo/reports", params={"space_id": "s1"})
    assert r.json()["count"] == 1
    r = client.get("/v1/biz/seo/reports", params={"space_id": "s2"})
    assert r.json()["reports"] == []
    r = client.post("/v1/biz/seo/analyze", json={
        "space_id": "s1", "title": "x", "body": ""})
    assert r.status_code == 422


def test_playlist_and_license_note_gateway(client):
    r = client.post("/v1/biz/playlists", json={
        "space_id": "s1", "name": "晨间歌单"})
    assert r.status_code == 201, r.text
    pid = r.json()["playlist"]["id"]
    r = client.post(f"/v1/biz/playlists/{pid}/tracks", json={
        "space_id": "s1", "title": "Song One", "artist": "Artist",
        "duration_seconds": 187.5, "source_path": "/music/one.wav",
        "license_note": "CC-BY-4.0"})
    assert r.status_code == 201, r.text
    assert r.json()["track"]["license_note"] == "CC-BY-4.0"
    assert r.json()["copyright_cleared"] is False
    r = client.get(f"/v1/biz/playlists/{pid}", params={"space_id": "s1"})
    assert [t["title"] for t in r.json()["tracks"]] == ["Song One"]
    assert r.json()["tracks"][0]["license_note"] == "CC-BY-4.0"
    # 跨 Space 不可见、加不进、删不掉
    r = client.get("/v1/biz/playlists", params={"space_id": "s2"})
    assert r.json()["playlists"] == []
    r = client.get(f"/v1/biz/playlists/{pid}", params={"space_id": "s2"})
    assert r.status_code == 404
    r = client.post(f"/v1/biz/playlists/{pid}/tracks", json={
        "space_id": "s2", "title": "Intruder"})
    assert r.status_code == 404
    r = client.delete(f"/v1/biz/playlists/{pid}",
                      params={"space_id": "s2"})
    assert r.status_code == 404
    r = client.delete(f"/v1/biz/playlists/{pid}",
                      params={"space_id": "s1"})
    assert r.status_code == 200 and r.json()["deleted"] is True
    r = client.post("/v1/biz/playlists", json={
        "space_id": "s1", "name": ""})
    assert r.status_code == 422


def _wav_b64():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(b"\x00\x00\x00\x00" * 44100)
    return base64.b64encode(buf.getvalue()).decode()


def test_audio_metadata_gateway_readonly(client):
    r = client.post("/v1/biz/audio-metadata/parse", json={
        "space_id": "s1", "filename": "tone.wav",
        "data_b64": _wav_b64(), "license_note": "CC-BY-4.0"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["metadata"]["format"] == "wav"
    assert body["metadata"]["channels"] == 2
    assert body["metadata"]["sample_rate"] == 44100
    assert body["license_note"] == "CC-BY-4.0"
    assert body["copyright_cleared"] is False
    assert body["saved"] is False
    # 不支持格式/坏文件/坏 base64/假 Space
    r = client.post("/v1/biz/audio-metadata/parse", json={
        "space_id": "s1", "filename": "x.flac", "data_b64": _wav_b64()})
    assert r.status_code == 422
    r = client.post("/v1/biz/audio-metadata/parse", json={
        "space_id": "s1", "filename": "x.wav",
        "data_b64": base64.b64encode(b"not wav").decode()})
    assert r.status_code == 422
    r = client.post("/v1/biz/audio-metadata/parse", json={
        "space_id": "s1", "filename": "x.wav", "data_b64": "!!!"})
    assert r.status_code == 422
    r = client.post("/v1/biz/audio-metadata/parse", json={
        "space_id": "nope", "filename": "x.wav", "data_b64": _wav_b64()})
    assert r.status_code == 404


def _midi_b64():
    def vlq(v):
        out = [v & 0x7F]
        v >>= 7
        while v:
            out.append((v & 0x7F) | 0x80)
            v >>= 7
        return bytes(reversed(out))

    def track(events):
        return b"MTrk" + struct.pack(">I", len(events)) + events

    midi = (b"MThd" + struct.pack(">IHHH", 6, 1, 2, 480)
            + track(b"\x00\xff\x51\x03\x07\xa1\x20\x00\xff\x2f\x00")
            + track(b"\x00\x90\x3c\x64" + vlq(480) + b"\x40\x64"
                    + vlq(480) + b"\x80\x3c\x40\x00\x40\x40"
                    + b"\x00\xff\x2f\x00"))
    return base64.b64encode(midi).decode()


def test_midi_gateway_parse_transpose_no_composition_claim(client):
    r = client.post("/v1/biz/midi/parse", json={
        "space_id": "s1", "data_b64": _midi_b64()})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["note_count"] == 2
    assert body["pitch_min"] == 60 and body["pitch_max"] == 64
    assert body["generated_composition"] is False
    r = client.post("/v1/biz/midi/transpose", json={
        "space_id": "s1", "data_b64": _midi_b64(), "semitones": 12})
    assert r.status_code == 200, r.text
    assert [n["pitch"] for n in r.json()["notes"]] == [72, 76]
    assert base64.b64decode(r.json()["data_b64"])[:4] == b"MThd"
    assert r.json()["generated_composition"] is False
    # 垃圾 MIDI/越界移调/假 Space
    r = client.post("/v1/biz/midi/parse", json={
        "space_id": "s1",
        "data_b64": base64.b64encode(b"not a midi file").decode()})
    assert r.status_code == 422
    r = client.post("/v1/biz/midi/transpose", json={
        "space_id": "s1", "data_b64": _midi_b64(), "semitones": 100})
    assert r.status_code == 422
    r = client.post("/v1/biz/midi/parse", json={
        "space_id": "nope", "data_b64": _midi_b64()})
    assert r.status_code == 404


def test_no_fake_routes_for_unbuilt_four_and_main_registration(client):
    paths = [route.path for route in biz_api.router.routes]
    for fake in ("/music", "/live", "/mixing", "/compose",
                 "/video-edit", "/short-video"):
        assert not any(fake in p for p in paths), fake
    assert not any(p.endswith("/publish") for p in paths)
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "from .biz_api import router as biz_router" in main
    assert ("app.include_router(biz_router, "
            "dependencies=[Depends(_require_human)])") in main
