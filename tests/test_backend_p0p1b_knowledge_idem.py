"""后端审计 P1-7/P1-5 修复负测（2026-12-21 片2）。

P1-7 企业知识入库 space_id：省略时服务端解析（唯一 Space 自动
归属、多 Space 422 须明示、无 Space 落 global_legacy），body/
form 可带 space_id（服务端验 membership，非成员中性 404，query
与 body 冲突 422）；查询按 space_id 物理隔离，跨 Space 列表/
搜索/单查一律不可见。
P1-5 Idempotency-Replayed：公司/Bot 新建无头、回放带
``Idempotency-Replayed: true`` 且同 id；CORS expose_headers
含该头，跨域浏览器 JS 可读（区分新建/回放）。
真实 HTTP / 真实 store，无业务 Mock。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.gateway.idempotency import _reset_idempotency_store
    from src.kernels.identity import get_identity_manager
    from src.knowledge.documents import reset_knowledge_service
    from src.workbench.store import _reset_workbench_store

    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE",
                       str(tmp_path / "identities.json"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", "p0p1b-key")
    monkeypatch.setenv("JARVIS_AUTH_SECRETS_FILE",
                       str(tmp_path / "auth_secrets.json"))
    monkeypatch.setenv("JARVIS_SECRET_DEV_EPHEMERAL", "1")
    import src.kernels.identity as _identity
    monkeypatch.setattr(_identity, "_global_manager", None)
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "dave"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB",
                       str(tmp_path / "idempotency.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB",
                       str(tmp_path / "kb_enterprise.db"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_MEMORY_DB",
                       str(tmp_path / "kb_memory.db"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_FILES_DIR", str(tmp_path / "kfiles"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_DB", str(tmp_path / "vectors.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "memory.db"))
    _reset_company_space_store()
    _reset_workbench_store()
    _reset_idempotency_store()
    reset_knowledge_service()
    store = get_company_space_store()
    a = store.create_company("甲公司P1", "alice")
    b = store.create_company("乙公司P1", "bob")

    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "store": store}
    reset_knowledge_service()
    _reset_company_space_store()
    _reset_workbench_store()
    _reset_idempotency_store()


def _ingest(c, who, title, **extra):
    body = {"text": f"{title}正文内容全文", "title": title,
            "doc_key": title, "visibility": "enterprise",
            "category_id": "cat_enterprise"}
    body.update(extra)
    return c.post("/v1/knowledge/enterprise/documents/text",
                  json=body, headers=_auth(who))


# ------------------------------------------------------------- P1-7 入库
def test_knowledge_write_space_resolution_and_isolation(env):
    c, sa, sb = env["client"], env["a"], env["b"]

    # alice 恰一个 Space：省略 space_id 自动归属甲，不落 legacy 空桶。
    r = _ingest(c, "alice", "甲省略归属")
    assert r.status_code == 201, r.text
    assert r.json()["space_id"] == sa, r.text
    doc_a = r.json()["id"]
    # 物理隔离：甲上下文可见；省略（legacy 视图）不可见；单查 404。
    r = c.get(f"/v1/knowledge/enterprise/documents?space_id={sa}",
              headers=_auth("alice"))
    assert "甲省略归属" in r.text, r.text
    r = c.get("/v1/knowledge/enterprise/documents", headers=_auth("alice"))
    assert "甲省略归属" not in r.text, r.text
    r = c.get(f"/v1/knowledge/enterprise/documents/{doc_a}",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.post("/v1/knowledge/enterprise/search",
               json={"query": "甲省略归属正文"}, headers=_auth("alice"))
    assert r.json()["hits"] == [], r.text

    # body 带 space_id：本人 Space 可写；他人 Space 中性 404 零副作用。
    r = _ingest(c, "alice", "甲body归属", space_id=sa)
    assert r.status_code == 201 and r.json()["space_id"] == sa, r.text
    r = _ingest(c, "alice", "甲串乙", space_id=sb)
    assert r.status_code == 404, r.text
    r = c.get(f"/v1/knowledge/enterprise/documents?space_id={sb}",
              headers=_auth("bob"))
    assert "甲串乙" not in r.text, r.text
    # query 与 body 冲突 422。
    r = c.post(f"/v1/knowledge/enterprise/documents/text?space_id={sa}",
               json={"text": "冲突正文", "title": "冲突", "space_id": sb},
               headers=_auth("alice"))
    assert r.status_code == 422, r.text

    # bob 省略归属乙；alice 甲上下文列表/搜索/单查均不见乙文档。
    r = _ingest(c, "bob", "乙省略归属")
    assert r.status_code == 201 and r.json()["space_id"] == sb, r.text
    doc_b = r.json()["id"]
    r = c.get(f"/v1/knowledge/enterprise/documents?space_id={sa}",
              headers=_auth("alice"))
    assert "乙省略归属" not in r.text, r.text
    r = c.get(f"/v1/knowledge/enterprise/documents/{doc_b}?space_id={sa}",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text

    # boss root 可见多 Space：省略写入 422 须明示；明示甲归属甲。
    r = _ingest(c, "boss", "根省略")
    assert r.status_code == 422, r.text
    assert r.json().get("code") == "space_id_required" or \
        "space_id_required" in r.text, r.text
    r = c.post(f"/v1/knowledge/enterprise/documents/text?space_id={sa}",
               json={"text": "根明示正文", "title": "根明示",
                     "doc_key": "根明示", "category_id": "cat_enterprise"},
               headers=_auth("boss"))
    assert r.status_code == 201 and r.json()["space_id"] == sa, r.text

    # dave 无 Space：省略落 global_legacy（显式空亦然），不报错。
    r = _ingest(c, "dave", "无空间文档")
    assert r.status_code == 201 and r.json()["space_id"] == "", r.text

    # 记忆/分类省略同口径归属；同名分类跨 Space 不冲突（物理隔离）。
    r = c.post("/v1/knowledge/enterprise/memory",
               json={"content": "甲记忆内容", "scope": "enterprise"},
               headers=_auth("alice"))
    assert r.status_code == 201 and r.json()["space_id"] == sa, r.text
    r = c.get("/v1/knowledge/enterprise/memory", headers=_auth("alice"))
    assert "甲记忆内容" not in r.text, r.text
    for who, sid in (("alice", sa), ("bob", sb)):
        r = c.post("/v1/knowledge/enterprise/categories",
                   json={"name": "同名分类", "visibility": "team"},
                   headers=_auth(who))
        assert r.status_code == 201, (who, r.text)
        assert r.json()["space_id"] == sid, r.text


# ------------------------------------------------------------- P1-5 回放头
def test_company_bot_replay_header_and_cors_expose(env):
    c = env["client"]
    origin = {"Origin": "http://localhost:3000"}

    h = {**_auth("boss"), **origin, "Idempotency-Key": "p1-co-1"}
    r1 = c.post("/v1/companies", json={"name": "回放头公司"}, headers=h)
    assert r1.status_code == 201, r1.text
    assert r1.headers.get("idempotency-replayed") is None, r1.headers
    r2 = c.post("/v1/companies", json={"name": "回放头公司"}, headers=h)
    assert r2.status_code == 201, r2.text
    assert r2.headers.get("idempotency-replayed") == "true", r2.headers
    assert r2.json()["company"]["company_id"] == \
        r1.json()["company"]["company_id"]
    expose = (r2.headers.get("access-control-expose-headers") or "").lower()
    assert "idempotency-replayed" in expose, r2.headers

    h = {**_auth("boss"), **origin, "Idempotency-Key": "p1-bot-1"}
    r1 = c.post("/v1/workbench/bots", json={"name": "回放头员工"},
                headers=h)
    assert r1.status_code == 201, r1.text
    assert r1.headers.get("idempotency-replayed") is None, r1.headers
    r2 = c.post("/v1/workbench/bots", json={"name": "回放头员工"},
                headers=h)
    assert r2.status_code == 201, r2.text
    assert r2.headers.get("idempotency-replayed") == "true", r2.headers
    assert r2.json()["bot"]["id"] == r1.json()["bot"]["id"]
    expose = (r2.headers.get("access-control-expose-headers") or "").lower()
    assert "idempotency-replayed" in expose, r2.headers
