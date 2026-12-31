"""台账 list_tasks 参数 fail-closed：无效 sort/limit/offset 不静默回落。"""
import pytest
from src.gateway.task_ledger import LedgerError, TaskLedger

@pytest.fixture
def ledger(tmp_path):
    led = TaskLedger(str(tmp_path / "t.db"))
    led.create_task(title="a", owner_account_id="o1")
    return led

@pytest.mark.parametrize("kw", [
    {"sort_by": "bogus"}, {"sort_by": "created_at; DROP"},
    {"sort_order": "sideways"}, {"limit": 0}, {"limit": -1},
    {"offset": -1},
])
def test_invalid_list_params_rejected(ledger, kw):
    with pytest.raises(LedgerError) as e:
        ledger.list_tasks(**kw)
    assert e.value.status_code == 400

def test_valid_sort_still_works(ledger):
    assert ledger.list_tasks(sort_by="title", sort_order="ASC")["total"] == 1
    assert ledger.list_tasks(sort_by="priority")["total"] == 1
