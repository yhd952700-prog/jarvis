"""fe23/buttons: anti-merge-loss re-audit + two true wirings.

Full audit vs fe22: adapter keys 391 -> 395 at baseline 91d5e32a
(post-fe22 merges added disposeApprovalCard/endChatSession/
opsEvolution/opsLearningStats, all host-called; fe22 zero-call 26
item-for-item identical, no merge loss).  Two real gaps wired, no
new top-level entry, zero new CSS:
1. usageByTask: usage island only renders summary by_task top-10;
   the by-task endpoint (limit 50, total/has_more, days + space_id
   membership gate) had no surface.  Wired into the existing p35e
   settings surface (usage stays in settings), unpriced cost shown
   as unknown, never zero.
2. testConnection: host testProvider went through the
   testProviderConn wrapper which dropped space_id (providers are
   listed per current Space, so a Space-isolated provider was
   tested in the wrong scope) and read r.is_mock while the adapter
   returns isMock.  Host now calls testConnection(id, curSpaceId)
   directly and the dead wrapper key is deleted (keys 395 -> 394,
   zero-call 26 -> 24).
Static guard pins both wirings, the wrapper deletion, and the fe22
probes so a future merge cannot silently drop them.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token

ROOT = Path(__file__).resolve().parents[1]


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.ai import ops_console as ops
    from src.company_space import (
        _reset_company_space_store, get_company_space_store)
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import _reset_workbench_store

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob"):
        manager.register_self_service_account(name)
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_OPS_STATE", str(tmp_path / "ops_state.json"))
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB",
                       str(tmp_path / "usage.sqlite3"))
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"]}
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()


def test_usage_by_task_space_gate(env):
    c = env["client"]
    # 无令牌拒绝，不泄露用量。
    r = c.get(f"/v1/usage/by-task?space_id={env['a']}")
    assert r.status_code in (401, 403), r.text
    assert "tasks" not in r.text
    # 跨账号 Space：bob 查 alice 的空间中性 404。
    r = c.get(f"/v1/usage/by-task?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text
    assert "tasks" not in r.text
    # 不存在的 Space 同样中性 404。
    r = c.get("/v1/usage/by-task?space_id=sp-nope", headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：本人空间可读，带 total/has_more 分页字段。
    r = c.get(f"/v1/usage/by-task?limit=50&space_id={env['a']}",
              headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["limit"] == 50 and "total" in body
    assert isinstance(body["tasks"], list) and "has_more" in body


def test_test_connection_space_gate(env):
    c = env["client"]
    url = "/api/v2/model-hub/providers/nope/test-connection"
    # 无令牌拒绝。
    r = c.post(url)
    assert r.status_code in (401, 403), r.text
    # 非主人账号 403（owner 门先于 Space 门）。
    r = c.post(url + "?space_id=sp-nope", headers=_auth("alice"))
    assert r.status_code == 403, r.text
    # 主人 + 假 Space 中性 404（space_id 真达后端门，不借全局可见绕过）。
    r = c.post(url + "?space_id=sp-nope", headers=_auth("boss"))
    assert r.status_code == 404, r.text
    # 主人 + 真 Space + 不存在供应商同样 404，不泄露凭证/状态。
    r = c.post(url + f"?space_id={env['a']}", headers=_auth("boss"))
    assert r.status_code == 404, r.text
    assert "api_key" not in r.text


def test_fe23_wiring_not_lost_in_merge():
    """防合并丢失守卫：两真接单定义 + 死包装已删 + fe22 探针在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    assert "看任务用量" in island
    assert author.count("A.usageByTask(") == 1
    assert author.count('kind==="usage-by-task"') == 1
    assert author.count("usageTasks:rows(L.usageTasks") == 1
    # testConnection 带当前 Space 单调用，isMock 字段对版，死包装已删。
    assert author.count("JarvisAdapter.testConnection(id,") == 1
    assert "curSpaceId()" in author.split(
        "JarvisAdapter.testConnection(id,", 1)[1][:120]
    assert "r.isMock" in author
    assert "testProviderConn" not in author
    # fe22 新面探针不回潮。
    assert author.count("A.evaluatePermission(") == 1
    assert author.count("A.checkMemberEmail(") == 1
    for label in ("试算权限", "检查邮箱"):
        assert label in island, label
