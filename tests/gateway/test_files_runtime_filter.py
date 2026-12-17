"""文件区运行期/内部文件过滤回归（sup4-filefilter）。

残余：根目录 list 下发 jarvis_*.db 等运行期文件，预览/下载 404 拒绝
但列表暴露内部文件名。口径：
* 存储类（*.db/.sqlite/.sqlite3 + -wal/-shm/-journal）list 全区过滤，
  与既有搜索/预览/下载/上传拒绝同口径；
* 内部状态/密钥精确名只过滤工作区根一级（list + search），
  Space 共享/私有、旧账号区、公共区子目录的同名用户文件不误杀；
* 用户文件照常列/搜/读，Space 区不回归。
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from src.company_space import _reset_company_space_store
from src.gateway import files as files_mod
from src.gateway.account_context import AccountContext
from src.kernels.identity import _accounts


def _ctx(principal, *, root=False, subtree=None):
    node = _accounts.AccountNode(
        principal=principal,
        parent_id=None if root else "root-a",
        depth=0 if root else 1,
        root_id=principal if root else "root-a",
    )
    return AccountContext(
        principal=principal, node=node,
        subtree=tuple(subtree or (principal,)))


ROOT_A = _ctx("root-a", root=True, subtree=("root-a", "alice"))
ALICE = _ctx("alice")

INTERNAL_ROOT = [
    "jarvis_employees.json", "liuhao_employees.json",
    "jarvis_employee_budgets.json", ".jarvis_auto_pick_settings.json",
    "jarvis_correction_rules.json", "planner_state.json",
    "master.key", "auth_secrets.json", "models.json",
    "authority_mode.json", "host_command_allowlist.json",
    "host_command_confirm.json",
]
STORAGE_ROOT = [
    "jarvis_artifacts.db", "jarvis_team.db-wal", "jarvis_team.db-shm",
    "knowledge_memory.sqlite3", "vault.db-journal", "audit_store.db",
]


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "dataroot"))
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "cs.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    _reset_company_space_store()
    from src.workflow.store import reset_workflow_stores
    reset_workflow_stores()
    from src.company_space import get_company_space_store
    store = get_company_space_store()
    comp = store.create_company("甲公司", "root-a")
    sa = comp["space_id"]
    store.add_member(sa, "alice", "member")

    def w(rel, text="x"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    for name in INTERNAL_ROOT + STORAGE_ROOT:
        if name == "host_command_confirm.json":
            # 内部名是目录时子文件同样不得被搜出（walk 剪枝）
            w(f"{name}/inner.txt", "needle-internal-dir")
            continue
        w(name, "needle-internal")
    w("public-report.txt", "needle public-report")
    w("jarvis_notes.txt", "needle user-notes")       # jarvis_ 前缀用户文件
    w("mydata.db.txt", "needle user-db-txt")          # 非存储后缀
    w("projects/jarvis_employees.json", "needle proj-user")
    w("projects/notes.db", "needle proj-db")
    w(".data/file_trash/abc/backup.json", "needle-trash")
    w("accounts/alice/jarvis_employees.json", "needle alice-user")
    w("accounts/alice/alice.db", "needle alice-db")
    w("accounts/alice/alice-note.txt", "needle alice-note")
    w(f"spaces/{sa}/shared/jarvis_employees.json", "needle shared-user")
    w(f"spaces/{sa}/shared/shared.db", "needle shared-db")
    w(f"spaces/{sa}/shared/team.txt", "needle team")
    w(f"spaces/{sa}/accounts/alice/planner_state.json", "needle priv-user")
    w(f"spaces/{sa}/accounts/alice/priv.db-wal", "needle priv-db")
    w(f"spaces/{sa}/accounts/alice/priv-note.txt", "needle priv-note")
    yield {"ws": tmp_path, "sa": sa}
    _reset_company_space_store()
    reset_workflow_stores()


def _names(body):
    return {e["name"] for e in body["entries"]}


def _paths(body):
    return [e["rel_path"] for e in body["entries"]]


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value.status_code


# ── 根 list ──────────────────────────────────────────────────
def test_root_list_hides_runtime_and_internal_keeps_user_files(env):
    names = _names(files_mod.list_files(path="", account=None, context=ROOT_A))
    for hidden in INTERNAL_ROOT + STORAGE_ROOT + [".data"]:
        assert hidden not in names, hidden
    assert {"public-report.txt", "jarvis_notes.txt", "mydata.db.txt",
            "projects", "accounts", "spaces"} <= names


def test_public_subdir_same_name_user_file_kept_storage_hidden(env):
    names = _names(files_mod.list_files(
        path="projects", account=None, context=ROOT_A))
    assert names == {"jarvis_employees.json"}


# ── 旧账号区 / Space 区不误杀 ────────────────────────────────
def test_legacy_account_area_same_name_kept_storage_hidden(env):
    names = _names(files_mod.list_files(path="", account=None, context=ALICE))
    assert "jarvis_employees.json" in names
    assert "alice-note.txt" in names
    assert "alice.db" not in names


def test_space_shared_private_same_name_kept_storage_hidden(env):
    sa = env["sa"]
    names = _names(files_mod.list_files(
        path=f"spaces/{sa}/shared", account=None, context=ALICE))
    assert names == {"jarvis_employees.json", "team.txt"}
    names = _names(files_mod.list_files(
        path=f"spaces/{sa}/accounts/alice", account=None, context=ALICE))
    assert "planner_state.json" in names
    assert "priv-note.txt" in names
    assert "priv.db-wal" not in names


# ── search / search-all 不暴露 ───────────────────────────────
def test_root_search_hides_internal_root_and_storage(env):
    body = files_mod.search_files(
        q="needle", limit=100, account=None, context=ROOT_A)
    paths = _paths(body)
    for hidden in INTERNAL_ROOT + STORAGE_ROOT:
        assert hidden not in paths, hidden
    assert not any(p.endswith((".db", ".db-wal", ".sqlite3"))
                   for p in paths)
    # 用户文件与用户区同名文件仍可搜（含内容命中）
    assert "public-report.txt" in paths
    assert "projects/jarvis_employees.json" in paths
    assert any(p.endswith("shared/jarvis_employees.json") for p in paths)
    # 内部文件内容片段不外泄，内部名目录子文件不下钻
    assert not any("needle-internal" in (e.get("snippet") or "")
                   for e in body["entries"])
    assert not any("inner.txt" in p for p in paths)


def test_root_search_by_internal_name_not_exposed(env):
    for q in ("jarvis_employees", "master.key", "jarvis_artifacts"):
        paths = _paths(files_mod.search_files(
            q=q, limit=100, account=None, context=ROOT_A))
        assert not any("/" not in p for p in paths), (q, paths)


def test_member_search_own_same_name_file_still_found(env):
    paths = _paths(files_mod.search_files(
        q="jarvis_employees", limit=50, account=None, context=ALICE))
    assert any("jarvis_employees.json" in p for p in paths)
    assert not any(p.endswith(".db") for p in paths)


def test_search_all_workspace_leg_hides_internal_root(env):
    body = files_mod.search_all_files(
        q="needle", limit=100, account=None, context=ROOT_A)
    ws_paths = [e["rel_path"] for e in body["entries"]
                if e.get("library") == "workspace"]
    for hidden in INTERNAL_ROOT + STORAGE_ROOT:
        assert hidden not in ws_paths, hidden
    assert "public-report.txt" in ws_paths


# ── 预览/下载仍 404，用户文件与 Space 区不回归 ───────────────
def test_content_download_storage_still_404_user_files_ok(env):
    sa = env["sa"]
    for path in ("jarvis_artifacts.db", "vault.db-journal",
                 "jarvis_team.db-wal", f"spaces/{sa}/shared/shared.db"):
        assert _status(lambda p=path: files_mod.read_file(
            path=p, account=None, context=ROOT_A)) == 404, path
        assert _status(lambda p=path: files_mod.download_file(
            path=p, account=None, context=ROOT_A)) == 404, path
    body = files_mod.read_file(
        path="public-report.txt", account=None, context=ROOT_A)
    assert "public-report" in body["content"]
    body = files_mod.read_file(
        path=f"spaces/{sa}/shared/jarvis_employees.json",
        account=None, context=ALICE)
    assert "shared-user" in body["content"]
    resp = files_mod.download_file(
        path=f"spaces/{sa}/shared/team.txt", account=None, context=ALICE)
    assert resp.status_code == 200
