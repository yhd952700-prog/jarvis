"""后端融合第十二批分片 A：Space 负测扩面（新面）。

三面：企业知识+lt_memory / 向量知识（含 files search-all 企业腿）
省略 space_id 走旧账号全集（owner/enterprise 可见性绕成员门）；
account_memory space-bound 条目/决定 owner 命中绕成员门。
跨 Space、非成员、被移出成员、自报 space_id 一律拒绝/不可见且
零副作用；同 Space 成员带上下文 / root 正对照照常。真实
CompanySpaceStore / 真实账号树 / 真实 HTTP / 真实 store，无业务 Mock。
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
    from src.kernels.identity import get_identity_manager
    from src.knowledge.documents import reset_knowledge_service
    from src.workbench.store import _reset_workbench_store

    # 身份库显式隔离（同幂等扩展测）：否则完整性密钥漂移时账号树
    # 行被拒、alice 退化 standalone root，省略 space_id 不限域。
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE",
                       str(tmp_path / "identities.json"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY",
                       "five12-key")
    monkeypatch.setenv("JARVIS_AUTH_SECRETS_FILE",
                       str(tmp_path / "auth_secrets.json"))
    monkeypatch.setenv("JARVIS_SECRET_DEV_EPHEMERAL", "1")
    import src.kernels.identity as _identity
    monkeypatch.setattr(_identity, "_global_manager", None)
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "carol", "dave"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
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
    reset_knowledge_service()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")

    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "store": store, "tmp": tmp_path}
    reset_knowledge_service()
    _reset_company_space_store()
    _reset_workbench_store()


# ------------------------------------------------------- enterprise knowledge
def test_enterprise_knowledge_omitted_space_not_full_set(env):
    c = env["client"]
    # alice 在甲 Space 建 enterprise 可见性文档 + lt_memory；另建 legacy 文档。
    r = c.post(f"/v1/knowledge/enterprise/documents/text?space_id={env['a']}",
               json={"text": "甲公司机密制度全文", "title": "甲制度",
                     "doc_key": "policy-a", "visibility": "enterprise",
                     "category_id": "cat_enterprise"},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]
    r = c.post(f"/v1/knowledge/enterprise/memory?space_id={env['a']}",
               json={"content": "甲公司客户偏好机密", "scope": "enterprise"},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    mem_id = r.json()["id"]
    # P1-7 后省略写入自动归属唯一 Space；legacy 须明示空 space_id。
    r = c.post("/v1/knowledge/enterprise/documents/text?space_id=",
               json={"text": "无归属历史制度", "title": "历史制度",
                     "doc_key": "policy-legacy", "visibility": "enterprise",
                     "category_id": "cat_enterprise"},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text

    # bob（乙 owner、甲非成员）省略 space_id：甲文档/lt 不可见，
    # 计数不泄漏；单查/改/删中性 404 零副作用；自报甲同样 404。
    r = c.get("/v1/knowledge/enterprise/documents", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    assert "甲制度" not in r.text and "甲公司机密" not in r.text, r.text
    r = c.post("/v1/knowledge/enterprise/search",
               json={"query": "甲公司机密制度"}, headers=_auth("bob"))
    assert "甲制度" not in r.text and "甲公司机密制度全文" not in r.text, r.text
    r = c.get("/v1/knowledge/enterprise/status", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    r = c.get("/v1/knowledge/enterprise/memory", headers=_auth("bob"))
    assert "甲公司客户偏好" not in r.text, r.text
    for method, path in (
            ("get", f"/v1/knowledge/enterprise/documents/{doc_id}"),
            ("delete", f"/v1/knowledge/enterprise/documents/{doc_id}"),
            ("get", f"/v1/knowledge/enterprise/memory/{mem_id}"),
            ("delete", f"/v1/knowledge/enterprise/memory/{mem_id}")):
        r = getattr(c, method)(path, headers=_auth("bob"))
        assert r.status_code == 404, (method, path, r.text)
    r = c.get(f"/v1/knowledge/enterprise/documents?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text
    # files search-all 企业腿同口径：bob 省略不泄漏甲文档/计数，
    # alice 带甲上下文可搜到。
    r = c.get("/v1/files/search-all?q=甲公司机密制度", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    assert "甲制度" not in r.text and "甲公司机密制度全文" not in r.text, r.text
    r = c.get(f"/v1/files/search-all?q=甲公司机密制度&space_id={env['a']}",
              headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert "甲制度" in r.text, r.text
    # alice 本人省略：只看 legacy，不看甲 Space 全集（须带上下文）。
    r = c.get("/v1/knowledge/enterprise/documents", headers=_auth("alice"))
    assert "历史制度" in r.text and "甲制度" not in r.text, r.text
    # 正对照：alice/carol 带甲上下文可见；boss root 省略不限域可见甲文档。
    for who in ("alice", "carol"):
        r = c.get(
            f"/v1/knowledge/enterprise/documents?space_id={env['a']}",
            headers=_auth(who))
        assert "甲制度" in r.text, (who, r.text)
    r = c.get("/v1/knowledge/enterprise/documents", headers=_auth("boss"))
    assert "甲制度" in r.text, r.text
    # 零副作用：甲文档仍在。
    r = c.get(f"/v1/knowledge/enterprise/documents/{doc_id}"
              f"?space_id={env['a']}", headers=_auth("alice"))
    assert r.status_code == 200, r.text


# ------------------------------------------------------------ vector knowledge
def test_vector_knowledge_omitted_space_not_full_set(env):
    from src.knowledge.documents import KnowledgeDocumentService
    from src.knowledge.vector_store import PersistentVectorStore

    class _FakeEmbedder:
        name = "fake"
        model = "fake-1"
        local_fallback = False
        local_model = False

        def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    svc = KnowledgeDocumentService(
        vector_store=PersistentVectorStore(str(env["tmp"] / "vectors.db")),
        embedder=_FakeEmbedder())
    created = svc.ingest("甲公司机密报价单内容", doc_id="quote-a",
                         owner_account_id="alice", space_id=env["a"])
    svc.ingest("无归属历史文档内容", doc_id="legacy-doc",
               owner_account_id="alice")
    doc_id = created["document_id"]
    c = env["client"]
    # alice 省略：只看 legacy，甲文档不进列表/计数；分块/删除中性
    # 不可见零副作用；自报乙（非成员）404。
    r = c.get("/v1/knowledge/documents", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert "quote-a" not in r.text and "legacy-doc" in r.text, r.text
    r = c.get(f"/v1/knowledge/documents/{doc_id}/chunks",
              headers=_auth("alice"))
    assert r.status_code == 404 or "甲公司机密" not in r.text, r.text
    r = c.delete(f"/v1/knowledge/documents/{doc_id}", headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.get(f"/v1/knowledge/documents?space_id={env['b']}",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # bob 省略同样看不到甲文档（owner 口径本就不放行，钉死）。
    r = c.get("/v1/knowledge/documents", headers=_auth("bob"))
    assert "quote-a" not in r.text, r.text
    # 正对照：alice 带甲上下文可见，删除零副作用已证（仍可读分块）。
    r = c.get(f"/v1/knowledge/documents?space_id={env['a']}",
              headers=_auth("alice"))
    assert "quote-a" in r.text, r.text
    r = c.get(f"/v1/knowledge/documents/{doc_id}/chunks"
              f"?space_id={env['a']}", headers=_auth("alice"))
    assert r.status_code == 200 and "甲公司机密" in r.text, r.text
    # 聊天知识检索同口径：成员省略只看 legacy，根不限域，带上下文精确。
    from src.gateway.knowledge_context import _scope_for_principal

    assert _scope_for_principal("alice", None).space_id == ""
    assert _scope_for_principal("boss", None).space_id is None
    assert _scope_for_principal("alice", env["a"]).space_id == env["a"]


# ------------------------------------------------------------- account memory
def test_account_memory_space_bound_requires_membership(env):
    c = env["client"]
    r = c.post("/v1/memory/entries",
               json={"text": "甲公司报价底线机密", "source": "manual",
                     "tags": [], "space_id": env["a"]},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    entry_id = r.json()["entry"]["id"]
    r = c.post("/v1/memory/entries",
               json={"text": "个人历史记忆", "source": "manual", "tags": []},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    r = c.post("/v1/memory/decisions",
               json={"trigger": "甲公司报价时", "action": "守住甲底线",
                     "space_id": env["a"]},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    decision_id = r.json()["id"]
    # 正对照：alice 甲成员省略可见甲条目/决定。
    r = c.get("/v1/memory/entries", headers=_auth("alice"))
    assert "甲公司报价底线" in r.text, r.text
    # alice 被移出甲 Space 后 owner 命中不再放行：列表/单查/改/删/
    # 检索/决定/导出/分层计数全不见甲条目，零副作用。
    env["store"].set_member_role(env["a"], "carol", "owner", actor="alice")
    env["store"].remove_member(env["a"], "alice", actor="carol")
    r = c.get("/v1/memory/entries", headers=_auth("alice"))
    assert "甲公司报价底线" not in r.text, r.text
    assert "个人历史记忆" in r.text, r.text
    assert r.json()["count"] == 1, r.text
    r = c.get(f"/v1/memory/entries/{entry_id}", headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.patch(f"/v1/memory/entries/{entry_id}",
                json={"text": "被改"}, headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.delete(f"/v1/memory/entries/{entry_id}", headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.get("/v1/memory/search?q=甲公司报价底线", headers=_auth("alice"))
    assert "甲公司报价底线机密" not in r.text, r.text
    r = c.get("/v1/memory/decisions", headers=_auth("alice"))
    assert "守住甲底线" not in r.text, r.text
    r = c.get("/v1/memory/decisions/match?q=甲公司报价时",
              headers=_auth("alice"))
    assert "守住甲底线" not in r.text, r.text
    r = c.post(f"/v1/memory/decisions/{decision_id}/apply",
               headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.delete(f"/v1/memory/decisions/{decision_id}",
                 headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.post("/v1/memory/export", json={"scope": "self"},
               headers=_auth("alice"))
    assert "甲公司报价底线" not in r.text, r.text
    r = c.get("/v1/memory/layers", headers=_auth("alice"))
    layers = r.json()["layers"]
    assert layers["long_term"]["count"] == 1, layers
    assert layers["decisions"]["count"] == 0, layers
    # 零副作用 + root 正对照：boss 子树仍见甲条目原文未改。
    r = c.get("/v1/memory/entries?scope=subtree", headers=_auth("boss"))
    assert "甲公司报价底线机密" in r.text, r.text
    # alice 重新入甲后恢复可见。
    env["store"].add_member(env["a"], "alice", "member", actor="carol")
    r = c.get("/v1/memory/entries", headers=_auth("alice"))
    assert "甲公司报价底线" in r.text, r.text
