"""bulk-check 20261226 guards."""
import pytest

from src.common.bulk_value import (
    bulk_job_fields, bulk_records_or_raise, bulkhead_config_or_raise,
)
from src.integrations.salesforce_adapter import SalesforceAdapter
from src.observability.alerts.store import AlertRule, AlertStore
from src.resilience.bulkhead import Bulkhead, BulkheadRegistry


def _adapter():
    a = object.__new__(SalesforceAdapter)
    a.calls = []
    a._approval_gate = type("Gate", (), {"require": lambda self, *a, **k: True})()  # 自有门让行中央门（测形状判定）
    a._api_call = lambda m, p, **kw: a.calls.append((m, p, kw)) or {"id": "job1", "state": "Open"}
    a._call_bool = lambda m, p, **kw: a.calls.append((m, p, kw)) or True
    return a


def test_salesforce_bulk_write_shapes_rejected_before_call():
    a = _adapter()
    for args in [([], "insert"), ("Account", "explode"), ("Account", "upsert"),
                 ("Account", "insert", None, "XML"), ("A\nB", "insert")]:
        with pytest.raises(ValueError):
            a.create_bulk_job(*args)
    assert a.calls == []
    job = a.create_bulk_job("Account", "upsert", "Ext__c")
    assert job.id == "job1"
    for records in ["abc", [], [{"a": 1}, "x"], [{"a": object()}], None]:
        with pytest.raises(ValueError):
            a.upload_bulk_data("job1", records)
    with pytest.raises(ValueError):
        a.close_bulk_job("job1", state="false")
    with pytest.raises(ValueError):
        a.get_bulk_job(["job1"])


def test_salesforce_bulk_parse_and_insert_honesty():
    a = _adapter()
    job = a._parse_bulk_job({"id": ["x"], "state": 123,
                             "numberRecordsProcessed": True,
                             "numberRecordsFailed": "3",
                             "numberRecordsSuccessful": -1})
    assert (job.id, job.state) == ("", "")
    assert (job.number_records_processed, job.number_records_failed,
            job.number_records_successful) == (0, 0, 0)
    assert a._parse_bulk_job(None).id == ""
    # upload failure must not close/wait as success path
    a._call_bool = lambda *x, **kw: False
    with pytest.raises(ValueError):
        a.bulk_insert("Account", [{"Name": "x"}], wait_for_completion="false")
    with pytest.raises(RuntimeError):
        a.bulk_insert("Account", [{"Name": "x"}], wait_for_completion=False)
    with pytest.raises(ValueError):
        bulk_records_or_raise([{"a": 1}] * 10001)
    assert bulk_job_fields({"id": " j1 ", "state": "JobComplete"})["id"] == "j1"


def test_bulkhead_config_and_registry_shapes():
    for kw in [dict(max_concurrent=0), dict(max_concurrent=True),
               dict(max_concurrent="5"), dict(max_queue_size=-2),
               dict(queue_timeout=float("nan")), dict(queue_timeout=-1),
               dict(name=["x"]), dict(name="")]:
        with pytest.raises(ValueError):
            Bulkhead(**kw)
    b = Bulkhead(max_concurrent=1, max_queue_size=0, queue_timeout=None)
    assert b.acquire() is True
    with pytest.raises(ValueError):
        b.acquire(timeout="x")
    b.release()
    r = BulkheadRegistry()
    with pytest.raises(ValueError):
        r.get_or_create(["x"])
    assert r.get(["x"]) is None and r.remove(["x"]) is False
    assert bulkhead_config_or_raise(2, -1, 1.5, "db") == (2, -1, 1.5, "db")


def _rule(rid):
    return AlertRule.from_dict({"id": rid, "name": "R", "description": "",
                                "alert_type": "custom", "metric_name": "m",
                                "threshold": {"operator": "gt", "value": 1}})


def test_add_rules_container_and_duplicates(tmp_path):
    s = AlertStore(str(tmp_path / "a.json"))
    for rules in ["abc", None, [object()], [_rule("r1"), _rule("r1")]]:
        with pytest.raises((ValueError, TypeError)):
            s.add_rules(rules)
        assert s.list_rules() == []
    assert s.add_rules([_rule("r1"), _rule("r2")]) == 2
    assert s.add_rules([_rule("r1")]) == 0
