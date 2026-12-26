"""改名断引用扫查：KB 标题 FTS / 员工改名质量统计 / 例程改名同名门。"""

from __future__ import annotations

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.tasks.routines as routines_module
from src.ai.knowledge import service
from src.ai.knowledge.service import Viewer
from src.gateway.ai_management import GoalViewer
from src.gateway.routines import build_router as build_routines_router

ALICE = Viewer("alice", ("alice",), False)
ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


@pytest.fixture()
def kb_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.sqlite3"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "memory.sqlite3"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_FILES_DIR", str(tmp_path / "files"))
    return tmp_path


def test_kb_title_rename_updates_fts_title(kb_env):
    created = service.ingest_text(
        ALICE, text="正文讲报销流程。", title="旧标题甲",
        doc_key="rename-doc", category_id="cat_enterprise",
    )
    service.update_document(ALICE, created["id"], title="新标题乙")
    conn = sqlite3.connect(str(kb_env / "kb.sqlite3"))
    rows = conn.execute(
        "SELECT title_seg FROM kb_chunk_fts WHERE document_id = ?",
        (created["id"],),
    ).fetchall()
    conn.close()
    assert rows, "FTS 行应存在"
    joined = " ".join(r[0] or "" for r in rows)
    assert "新" in joined and "乙" in joined
    assert "甲" not in joined


def test_employee_quality_survives_rename(tmp_path, monkeypatch):
    from src.gateway import employees_ext

    ledger = tmp_path / "jarvis_tasks.sqlite"
    conn = sqlite3.connect(str(ledger))
    conn.execute(
        "CREATE TABLE tasks (task_id TEXT, status TEXT, started_at REAL,"
        " completed_at REAL, attempt_count INTEGER, human_hold INTEGER,"
        " created_at REAL, archived INTEGER, assignee_name TEXT,"
        " assignee_id TEXT)"
    )
    conn.execute(
        "CREATE TABLE task_runs (task_id TEXT, detail_json TEXT,"
        " actor_id TEXT, event TEXT, actor_type TEXT)"
    )
    # 改名前落的行：assignee_name=旧名，assignee_id=不可变 stable_id
    conn.execute(
        "INSERT INTO tasks VALUES ('t1','completed',100.0,160.0,1,0,90.0,0,"
        "'旧名','stable-123')"
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(ledger))
    # default_ledger_path 的 env 名以实现为准，兜底直查
    from src.gateway import task_ledger

    if task_ledger.default_ledger_path() != str(ledger):
        monkeypatch.setattr(
            employees_ext, "_ledger_connection",
            lambda: _ro_conn(ledger),
        )
    quality = employees_ext._quality_for("新名", stable_id="stable-123")
    assert quality["sample"] == 1
    assert quality["completed"] == 1


def _ro_conn(path):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


@pytest.fixture()
def routine_env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    routines_module.reset_routine_store()
    yield
    routines_module.reset_routine_store()


def _routine_client():
    app = FastAPI()
    app.include_router(build_routines_router(lambda: ROOT))
    return TestClient(app)


def _payload(name):
    return {
        "name": name, "trigger_type": "schedule", "schedule": "0 9 * * *",
        "timezone": "Asia/Shanghai", "action_kind": "chat_message",
        "action_text": "早上好",
    }


def test_routine_rename_to_duplicate_needs_confirm(routine_env):
    with _routine_client() as client:
        first = client.post("/v1/routines", json=_payload("晨间简报"))
        assert first.status_code == 201, first.text
        second = client.post("/v1/routines", json=_payload("晚间简报"))
        assert second.status_code == 201, second.text
        second_id = second.json()["routine"]["routine_id"]
        # 改名成已有同名：与新建同门 409，名字不动
        dup = client.patch(f"/v1/routines/{second_id}", json={"name": "晨间简报"})
        assert dup.status_code == 409, dup.text
        assert dup.json()["detail"]["code"] == "duplicate_routine_name"
        kept = client.get(f"/v1/routines/{second_id}").json()["routine"]
        assert kept["name"] == "晚间简报"
        # 确认后放行
        ok = client.patch(
            f"/v1/routines/{second_id}",
            json={"name": "晨间简报", "confirm_duplicate": True},
        )
        assert ok.status_code == 200, ok.text
        assert ok.json()["routine"]["name"] == "晨间简报"
        # 改回自己的名字（同名自身）不拦
        same = client.patch(
            f"/v1/routines/{second_id}", json={"name": "晨间简报"})
        assert same.status_code == 200, same.text
