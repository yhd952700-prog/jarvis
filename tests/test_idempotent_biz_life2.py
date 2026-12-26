"""建单幂等扫查第四批（登记面）：biz 歌单/曲目 + life 旅行项/关怀人。

重试/双击此前每发新建一行：歌单重复、曲目重复进单、旅行项费用
重复计入汇总、关怀人重复提醒。口径与 gateway/idempotency.py
一致：同键同体回放原结果、同键异体 409、无键行为不变（同文
两份合法）。Space 写门在幂等包装前执行，非成员不落幂等表。
子资源路径（playlist_id/trip_id）入指纹，跨父对象同键不串。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import biz_api, life_api
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.idempotency import _reset_idempotency_store


def _ctx(principal="root"):
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal, parent_id=None, depth=0, root_id=principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_MUSIC_PLAYLISTS_DB",
                       str(tmp_path / "playlists.db"))
    monkeypatch.setenv("JARVIS_LIFE_TRIPS_STORE",
                       str(tmp_path / "trips.json"))
    monkeypatch.setenv("JARVIS_LIFE_CARE_STORE",
                       str(tmp_path / "care.json"))
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB", str(tmp_path / "idem.db"))
    _reset_idempotency_store()

    def fake_space_gate(ctx, space_id, required_roles=None):
        if space_id not in ("s1", "s2"):
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        return None

    monkeypatch.setattr(biz_api, "require_space_context", fake_space_gate)
    monkeypatch.setattr(life_api, "require_space_context", fake_space_gate)
    app = FastAPI()
    app.include_router(biz_api.router)
    app.include_router(life_api.router)
    app.dependency_overrides[require_account_principal] = lambda: _ctx()
    app.dependency_overrides[require_write_account_principal] = (
        lambda: _ctx())
    yield TestClient(app, raise_server_exceptions=False)
    _reset_idempotency_store()


def test_playlist_and_track_same_key_replay_one(client):
    payload = {"space_id": "s1", "name": "通勤歌单"}
    r1 = client.post("/v1/biz/playlists", json=payload,
                     headers={"Idempotency-Key": "pl-1"})
    r2 = client.post("/v1/biz/playlists", json=payload,
                     headers={"Idempotency-Key": "pl-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    pid = r1.json()["playlist"]["id"]
    assert pid == r2.json()["playlist"]["id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    rows = client.get("/v1/biz/playlists",
                      params={"space_id": "s1"}).json()["playlists"]
    assert len(rows) == 1
    # 无键同名仍可建第二份（合法同名歌单）
    r3 = client.post("/v1/biz/playlists", json=payload)
    assert r3.status_code == 201, r3.text
    rows = client.get("/v1/biz/playlists",
                      params={"space_id": "s1"}).json()["playlists"]
    assert len(rows) == 2

    track = {"space_id": "s1", "title": "Song A", "artist": "Artist"}
    t1 = client.post(f"/v1/biz/playlists/{pid}/tracks", json=track,
                     headers={"Idempotency-Key": "tr-1"})
    t2 = client.post(f"/v1/biz/playlists/{pid}/tracks", json=track,
                     headers={"Idempotency-Key": "tr-1"})
    assert t1.status_code == t2.status_code == 201, t2.text
    assert t1.json()["track"]["id"] == t2.json()["track"]["id"]
    assert t2.json()["copyright_cleared"] is False
    tracks = client.get(f"/v1/biz/playlists/{pid}/tracks",
                        params={"space_id": "s1"}).json()["tracks"]
    assert len(tracks) == 1
    # 同键异体 409，不新增
    t3 = client.post(f"/v1/biz/playlists/{pid}/tracks",
                     json=dict(track, title="Song B"),
                     headers={"Idempotency-Key": "tr-1"})
    assert t3.status_code == 409, t3.text
    tracks = client.get(f"/v1/biz/playlists/{pid}/tracks",
                        params={"space_id": "s1"}).json()["tracks"]
    assert len(tracks) == 1


def test_trip_item_same_key_replays_one(client):
    trip = client.post(
        "/v1/life/trips",
        json={"space_id": "s1", "title": "大阪行", "start": "2027-03-01",
              "end": "2027-03-04", "destination": "Osaka"})
    assert trip.status_code == 201, trip.text
    tid = trip.json()["trip"]["id"]
    item = {"space_id": "s1", "kind": "transport", "title": "机票",
            "start": "2027-03-01T09:00", "end": "2027-03-01T13:00",
            "cost": "1200", "currency": "CNY"}
    r1 = client.post(f"/v1/life/trips/{tid}/items", json=item,
                     headers={"Idempotency-Key": "ti-1"})
    r2 = client.post(f"/v1/life/trips/{tid}/items", json=item,
                     headers={"Idempotency-Key": "ti-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["item"]["id"] == r2.json()["item"]["id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    summary = client.get(f"/v1/life/trips/{tid}/summary",
                         params={"space_id": "s1"}).json()
    assert len(summary["items"]) == 1


def test_care_person_same_key_replays_one(client):
    payload = {"space_id": "s1", "name": "妈妈", "relation": "母亲",
               "birthday": "1960-05-01"}
    r1 = client.post("/v1/life/care/people", json=payload,
                     headers={"Idempotency-Key": "cp-1"})
    r2 = client.post("/v1/life/care/people", json=payload,
                     headers={"Idempotency-Key": "cp-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["person"]["id"] == r2.json()["person"]["id"]
    assert r2.json()["sent_externally"] is False
    rows = client.get("/v1/life/care/people",
                      params={"space_id": "s1"}).json()
    people = rows["people"] if isinstance(rows, dict) else rows
    assert len(people) == 1
    r3 = client.post("/v1/life/care/people",
                     json=dict(payload, name="爸爸"),
                     headers={"Idempotency-Key": "cp-1"})
    assert r3.status_code == 409, r3.text
