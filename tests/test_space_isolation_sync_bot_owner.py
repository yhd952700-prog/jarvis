"""Space isolation next: sync bots put/delete must not steal foreign bot."""
from __future__ import annotations
import pytest
import src.kernels.identity as identity_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.kernels.identity import get_identity_manager
from src.sync.adapters import SyncAdapter
from src.workbench.store import _reset_workbench_store, get_workbench_store

@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path/"cs.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path/"data"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path/"wb.db"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store(); _reset_workbench_store()
    m=get_identity_manager(); m.register_root_account("boss", permissions={"*"})
    m.create_member_account(actor="boss", principal="alice", role="operator")
    m.create_member_account(actor="boss", principal="dave", role="operator")
    wb=get_workbench_store()
    wb.create_bot("alice", {"id":"bot-a","name":"甲员工","job":"研究"})
    wb.create_bot("dave", {"id":"bot-d","name":"乙员工","job":"研究"})
    yield wb
    _reset_company_space_store(); _reset_workbench_store()
    monkeypatch.setattr(identity_module, "_global_manager", None)

def test_foreign_put_cannot_steal_bot(env):
    SyncAdapter("dave", workbench=env).put("workbench_bots",
        {"id":"bot-a","updated_at":"","payload":{"name":"被抢","job":"x"}})
    row=env.get_bot_unscoped("bot-a")
    assert row["owner"]=="alice" and row["name"]=="甲员工"

def test_foreign_delete_cannot_tombstone_bot(env):
    a=SyncAdapter("dave", workbench=env); a.delete("workbench_bots","bot-a")
    assert env.get_bot_unscoped("bot-a") is not None
    assert a.local_doc("workbench_bots","bot-a") is None

def test_own_put_still_works(env):
    SyncAdapter("alice", workbench=env).put("workbench_bots",
        {"id":"bot-a","updated_at":"","payload":{"name":"甲员工改","job":"研究"}})
    assert env.get_bot_unscoped("bot-a")["name"]=="甲员工改"
