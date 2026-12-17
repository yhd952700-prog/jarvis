"""S-P0-4 / BUG-1：Idempotency-Key 落库回放 + 同名语义。

影子验证口径：同键同体重放多次，业务实体只一份、id 不变；
同键异体 409；公司同名（无键/异键）409；员工/records 同名合法。
"""
import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from src.company_space import _reset_company_space_store
from src.gateway.idempotency import (
    IdempotencyConflict, IdempotencyStore, _reset_idempotency_store,
    request_fingerprint)
from src.workbench.store import _reset_workbench_store

PASSWORD = "TestPass123!"


# ---- store 单元 ----

def test_store_replay_executes_once(tmp_path):
    store = IdempotencyStore(tmp_path / "idem.db")
    calls = []
    fp = request_fingerprint("POST", "/v1/companies", {"name": "甲"})
    fn = lambda: calls.append(1) or {"company": {"company_id": "co-1"}}
    s1, b1, r1 = store.execute("boss", "k1", fp, "POST /v1/companies", 201, fn)
    s2, b2, r2 = store.execute("boss", "k1", fp, "POST /v1/companies", 201, fn)
    assert (s1, r1) == (201, False) and (s2, r2) == (201, True)
    assert b1 == b2 and len(calls) == 1
    # (principal,key) 作用域：他人同键独立执行
    _, _, r3 = store.execute("other", "k1", fp, "POST /v1/companies", 201, fn)
    assert r3 is False and len(calls) == 2


def test_store_key_reuse_and_in_progress_and_failure_retry(tmp_path):
    store = IdempotencyStore(tmp_path / "idem.db")
    fp1 = request_fingerprint("POST", "/x", {"a": 1})
    fp2 = request_fingerprint("POST", "/x", {"a": 2})
    store.execute("boss", "k", fp1, "POST /x", 201, lambda: {"ok": 1})
    with pytest.raises(IdempotencyConflict) as e:
        store.execute("boss", "k", fp2, "POST /x", 201, lambda: {"ok": 2})
    assert e.value.code == "idempotency_key_reuse"
    # 执行中 claim（未过期）-> in_progress，不二次执行
    store._conn.execute(
        "INSERT INTO idempotency_keys VALUES('boss','busy',?,'POST /x',"
        "'in_progress',NULL,NULL,?,NULL)", (fp1, time.time()))
    store._conn.commit()
    with pytest.raises(IdempotencyConflict) as e:
        store.execute("boss", "busy", fp1, "POST /x", 201, lambda: {"ok": 1})
    assert e.value.code == "idempotency_in_progress"
    # 失败删 claim，同键可重试成功
    def boom():
        raise RuntimeError("boom")
    with pytest.raises(RuntimeError):
        store.execute("boss", "retry", fp1, "POST /x", 201, boom)
    _, body, replayed = store.execute(
        "boss", "retry", fp1, "POST /x", 201, lambda: {"ok": 3})
    assert body == {"ok": 3} and replayed is False
    # stale in_progress 可接管
    store._conn.execute(
        "INSERT INTO idempotency_keys VALUES('boss','stale',?,'POST /x',"
        "'in_progress',NULL,NULL,?,NULL)", (fp1, time.time() - 10000))
    store._conn.commit()
    _, body, _ = store.execute(
        "boss", "stale", fp1, "POST /x", 201, lambda: {"ok": 4})
    assert body == {"ok": 4}


def test_migration_backup_and_rollback(tmp_path):
    db = tmp_path / "existing.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE legacy(x TEXT)")
    conn.execute("INSERT INTO legacy VALUES('keep')")
    conn.commit(); conn.close()
    store = IdempotencyStore(db)
    backups = list(tmp_path.glob("existing.db.bak-pre-idempotency-*"))
    assert len(backups) == 1
    # 回滚路径：DROP 幂等表，业务/既有表不受影响
    store._conn.execute("DROP TABLE idempotency_keys")
    store._conn.commit()
    assert store._conn.execute("SELECT x FROM legacy").fetchone()[0] == "keep"
    store.close()
    # 备份可恢复：备份里有 legacy、无幂等表
    bconn = sqlite3.connect(backups[0])
    assert bconn.execute("SELECT x FROM legacy").fetchone()[0] == "keep"
    assert bconn.execute(
        "SELECT 1 FROM sqlite_master WHERE name='idempotency_keys'"
    ).fetchone() is None
    bconn.close()


# ---- 网关影子验证 ----

@pytest.fixture
def env(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "idem-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_IDEMPOTENCY_DB": str(tmp_path / "idempotency.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    _reset_workbench_store(); _reset_company_space_store()
    _reset_idempotency_store()
    yield vals
    _reset_workbench_store(); _reset_company_space_store()
    _reset_idempotency_store()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c


def _auth(client):
    r = client.post("/v1/accounts/register",
                    json={"principal": "boss", "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = client.post("/v1/auth/login",
                    json={"principal": "boss", "secret": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_company_bot_record_replay_only_one(client):
    h = _auth(client)
    hk = {**h, "Idempotency-Key": "accept-key-1"}
    r1 = client.post("/v1/companies", json={"name": "验收公司甲"}, headers=hk)
    r2 = client.post("/v1/companies", json={"name": "验收公司甲"}, headers=hk)
    assert r1.status_code == r2.status_code == 201
    assert r1.json()["company"]["company_id"] == \
        r2.json()["company"]["company_id"]
    assert r2.headers.get("idempotency-replayed") == "true"
    comp = r1.json()["company"]
    assert client.get("/v1/companies", headers=h).json()["count"] == 1
    # 同名无键 / 异键 -> 409 company_name_exists，不产生第二家
    for headers in (h, {**h, "Idempotency-Key": "other-key"}):
        r = client.post("/v1/companies",
                        json={"name": "验收公司甲"}, headers=headers)
        assert r.status_code == 409, r.text
        assert r.json()["code"] == "company_name_exists"
        assert r.json()["existing_company_id"] == comp["company_id"]
    assert client.get("/v1/companies", headers=h).json()["count"] == 1
    # 同键异体 -> 409 reuse
    r = client.post("/v1/companies", json={"name": "另一家"}, headers=hk)
    assert r.status_code == 409
    assert r.json()["code"] == "idempotency_key_reuse"

    # 建员工同键重放只一份；同名无键合法第二份
    bk = {**h, "Idempotency-Key": "bot-key-1"}
    payload = {"name": "员工甲", "company_id": comp["company_id"]}
    b1 = client.post("/v1/workbench/bots", json=payload, headers=bk)
    b2 = client.post("/v1/workbench/bots", json=payload, headers=bk)
    assert b1.status_code == b2.status_code == 201, b1.text
    assert b1.json()["bot"]["id"] == b2.json()["bot"]["id"]
    bots = client.get("/v1/workbench/bots?include_archived=true",
                      headers=h).json()["bots"]
    assert len([b for b in bots if b["name"] == "员工甲"]) == 1
    b3 = client.post("/v1/workbench/bots", json=payload, headers=h)
    assert b3.status_code == 201 and b3.json()["bot"]["id"] != b1.json()["bot"]["id"]

    # records 同键重放只一份；同文无键合法重复
    rk = {**h, "Idempotency-Key": "rec-key-1"}
    url = f"/v1/company-spaces/{comp['space_id']}/records"
    rec = {"kind": "task", "payload": "甲记录"}
    x1 = client.post(url, json=rec, headers=rk)
    x2 = client.post(url, json=rec, headers=rk)
    assert x1.status_code == x2.status_code == 201, x1.text
    assert x1.json()["record_id"] == x2.json()["record_id"]
    assert client.get(url, headers=h).json()["count"] == 1
    x3 = client.post(url, json=rec, headers=h)
    assert x3.status_code == 201
    assert client.get(url, headers=h).json()["count"] == 2

    # 重启（重置单例、DB 落盘）后重放仍回原结果，不新建
    _reset_idempotency_store(); _reset_company_space_store()
    _reset_workbench_store()
    r3 = client.post("/v1/companies", json={"name": "验收公司甲"}, headers=hk)
    assert r3.status_code == 201
    assert r3.json()["company"]["company_id"] == comp["company_id"]
    assert client.get("/v1/companies", headers=h).json()["count"] == 1
