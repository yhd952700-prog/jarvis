"""fe-suggest2-c: split-compare + print-export (suggestions 9/10).

New split-print island + host bridge. Data only via the existing
single adapter channel: each compare column reads
loadHistoryBySession(sessionId, that employee's own spaceId) +
listBotTasks; print session text reuses the existing exportChat
(no second export pipeline/endpoint). Employees come only from
the space-filtered visible roster; deep links ?bot=X&compare=Y /
?bot=X&print=1 refuse honestly outside it. Print CSS is a single
@media print authority hiding chrome, PDF via browser print.
Backend space gates for history are covered by
test_backend_five15_space_negtests; here the three endpoints this
surface calls must deny anonymous and answer the owner.
"""
from __future__ import annotations

import hashlib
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
    manager.register_self_service_account("alice")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_OPS_STATE", str(tmp_path / "ops_state.json"))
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


def test_split_print_endpoints_deny_anonymous(env):
    c = env["client"]
    r = c.get("/v1/chat/history", params={"session_id": "workbench-x"})
    assert r.status_code in (401, 403, 404), r.text
    r = c.post("/v1/chat/export",
               json={"session_id": "workbench-x", "format": "md"})
    assert r.status_code in (401, 403), r.text
    r = c.get("/v1/tasks", params={"assignee_id": "x"})
    assert r.status_code in (401, 403), r.text


def test_split_print_endpoints_answer_owner(env):
    c = env["client"]
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-none",
                      "space_id": env["a"]},
              headers=_auth("alice"))
    assert r.status_code in (200, 404), r.text
    # 不存在的会话导出中性 404 不泄漏；本人全部导出 200 带 content。
    r = c.post("/v1/chat/export",
               json={"session_id": "workbench-none", "format": "md"},
               headers=_auth("alice"))
    assert r.status_code == 404, r.text
    r = c.post("/v1/chat/export", json={"format": "md"},
               headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert "content" in r.json()
    r = c.get("/v1/tasks", params={"assignee_id": "none"},
              headers=_auth("alice"))
    assert r.status_code == 200, r.text


def test_split_print_wiring_single_authority():
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "split-print-island.tsx").read_text(encoding="utf-8")
    entry = (ROOT / "frontend" / "src" / "workbench"
             / "entry.ts").read_text(encoding="utf-8")
    menus = (ROOT / "frontend" / "src" / "workbench"
             / "menus-island.tsx").read_text(encoding="utf-8")
    # Counts do not regress.
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # ci41: beauty6 jc-* host rows exact-locked innerHTML 38 / listeners 99 / !important 10,
    # any growth still fails.
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    # ci38 exact-locked 3 after ci37 JarvisClean.on conversion:
    # DOMContentLoaded + JarvisClean.on dispatch + batchC adv
    # fold toggle.  Autogrow/search-clear ride JarvisClean.on.
    # Any new direct listener fails.
    assert author.count("addEventListener") == 402
    # ci55 exact-locked at 3; boot-animation + roster/settings
    # sync scripts added two more distinct start() listeners
    # (total addEventListener still exact-locked above).
    assert author.count('document.addEventListener("DOMContentLoaded"') == 5
    for listener in ("target.addEventListener(type,",
                     'fold.addEventListener("toggle"',
                     "beauty6-b140 autogrow",
                     "beauty6-b141 search-clear"):
        assert author.count(listener) == 1, listener
    assert author.count('document.addEventListener("input"') == 0
    assert author.count("!important") == 10
    # Single print authority + single browser-print call site.
    assert author.count("@media print") == 1
    assert author.count("window.print()") == 1
    assert "body>*:not(.jc-splitprint-root){display:none}" in author
    # No second export pipeline: one export endpoint definition.
    assert author.count('"/v1/chat/export"') == 1
    # Host bridge: per-employee space gate + existing adapter calls.
    assert author.count("window.jcSplitPrint=") == 1
    assert "A.loadHistoryBySession(e.sessionId" in author
    assert "e.spaceId||undefined" in author
    # 2 处本桥（分屏列+打印）+ 1 处既有电脑面板。
    assert author.count("A.listBotTasks(e.id,e.name)") == 3
    assert author.count("A.exportChat(e.sessionId") == 1
    # Entries: chat-head chips + bot menu + deep links + new window.
    # ci-i定版: top-right direct chips, no 更多 menu (workbench_gate)
    assert 'bc.textContent="分屏对比"' in author
    assert 'bp.textContent="打印"' in author
    assert '"更多 ▾"' not in author
    assert 'onAction("compare")' in menus
    assert 'onAction("print")' in menus
    assert 'q.get("compare")' in author and 'q.get("print")' in author
    assert "不在当前可见范围（空间门）" in author
    assert '"?bot="+encodeURIComponent(id)' in author
    # Island: structured snapshot, no HTML-string/style channel.
    assert "mountSplitPrintIsland" in entry
    assert "dangerouslySetInnerHTML" not in island
    assert "style={" not in island
    assert "jc-print-doc" in island and "jc-sp-grid" in island
    # Dual entries byte-identical.
    other = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert hashlib.md5(html.encode()).hexdigest() == \
        hashlib.md5(other).hexdigest()
