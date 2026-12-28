"""bulk-check-b 20261228 guards: residual shadow/evil/tamper shapes."""
import pytest

from src.common.bulk_value import (
    bulk_job_fields, bulk_job_id_or_raise, bulk_job_payload,
    bulk_records_or_raise, bulk_wait_or_raise, bulkhead_config_or_raise,
    bulkhead_name_or_none, bulkhead_timeout_or_raise,
    rules_container_or_raise,
)
from src.resilience.bulkhead import Bulkhead, BulkheadRegistry

SECRET = "sk-" + "a" * 30


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilStr(str):
    pass


def test_identity_second_spellings_rejected_or_folded():
    for bad in ["agent:database", "database:ads", "database::$DATA",
                "%64atabase", "CON", "con.txt", "database\ue000",
                SECRET, "s.k-" + "a" * 30, "́database",
                "../../etc", ".database", "a..b"]:
        assert bulkhead_name_or_none(bad) is None, bad
        with pytest.raises(ValueError):
            bulk_job_id_or_raise(bad)
    # Case/fullwidth/human: spellings are one bulkhead identity.
    assert bulkhead_name_or_none("DATABASE") == "database"
    assert bulkhead_name_or_none("ｄａｔａｂａｓｅ") == "database"
    assert bulkhead_name_or_none("human:database") == "database"
    assert bulkhead_name_or_none("café") == "café"
    assert bulkhead_name_or_none("中文池") == "中文池"
    assert bulkhead_name_or_none("ai_provider") == "ai_provider"
    registry = BulkheadRegistry()
    first = registry.get_or_create("database", max_concurrent=1)
    assert registry.get_or_create("DATABASE", max_concurrent=1) is first
    assert registry.get_or_create("ｄａｔａｂａｓｅ",
                                   max_concurrent=1) is first
    # Salesforce object identity keeps case, refuses secret/shadow.
    assert bulk_job_payload("Account", "insert")["object"] == "Account"
    with pytest.raises(ValueError):
        bulk_job_payload(SECRET, "insert")


def test_exact_numeric_and_enum_judgement():
    with pytest.raises(ValueError):
        bulk_wait_or_raise(True, 10 ** 400)
    with pytest.raises(ValueError):
        bulkhead_timeout_or_raise(10 ** 400)
    assert bulkhead_timeout_or_raise(-0.0) == 0.0
    assert str(bulkhead_timeout_or_raise(-0.0)) == "0.0"
    with pytest.raises(ValueError):
        bulkhead_config_or_raise(EvilInt(10 ** 9), 10, 5.0, "x")
    with pytest.raises(ValueError):
        bulkhead_config_or_raise(2, EvilInt(10 ** 9), 5.0, "x")
    with pytest.raises(ValueError):
        bulk_job_payload("Account", EvilStr("insert"))
    with pytest.raises(ValueError):
        bulk_job_payload("Account", "insert", content_type=EvilStr("JSON"))
    assert bulkhead_config_or_raise(2, -1, 1.5, "DB") == (2, -1, 1.5, "db")


def test_records_finite_bounded_exact():
    for bad in [[{"x": float("nan")}], [{"x": float("inf")}],
                [{"x": "a" * 2_000_000}], [{1: "a"}], [{True: "a"}]]:
        with pytest.raises(ValueError):
            bulk_records_or_raise(bad)

    class EvilDict(dict):
        pass

    with pytest.raises(ValueError):
        bulk_records_or_raise([EvilDict(x=1)])
    deep = {}
    cursor = deep
    for _ in range(200):
        cursor["a"] = {}
        cursor = cursor["a"]
    with pytest.raises(ValueError):
        bulk_records_or_raise([deep])
    good = bulk_records_or_raise([{"Name": "café", "n": 1.5, "ok": True}])
    assert good == [{"Name": "café", "n": 1.5, "ok": True}]

    class EvilList(list):
        def __len__(self):
            return 1

        def __iter__(self):
            return iter([object()] * 5000)

    with pytest.raises(ValueError):
        rules_container_or_raise(EvilList())


def test_job_fields_read_face_cleaned():
    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("boom")

    assert bulk_job_fields(EvilDict())["id"] == ""
    fields = bulk_job_fields({
        "id": "job1", "state": EvilStr("JobComplete"),
        "createdDate": "9999-99-99", "systemModstamp": "not-a-date",
        "numberRecordsProcessed": 1, "numberRecordsFailed": 50,
        "numberRecordsSuccessful": 50,
        "nested": {"a": 1}, "api_key": SECRET, "note": SECRET,
    })
    assert fields["state"] == ""
    assert fields["created_date"] == "" and fields["system_modstamp"] == ""
    assert fields["number_records_processed"] == 0
    assert fields["number_records_failed"] == 0
    assert fields["number_records_successful"] == 0
    assert SECRET not in repr(fields["extra"])
    assert "api_key" not in fields["extra"]
    fields["extra"]["nested"]["a"] = 99
    again = bulk_job_fields({"id": "job1", "state": "JobComplete",
                             "createdDate": "2026-12-28T00:00:00.000Z",
                             "numberRecordsProcessed": 3,
                             "numberRecordsFailed": 1,
                             "numberRecordsSuccessful": 2})
    assert again["state"] == "JobComplete"
    assert again["created_date"] == "2026-12-28T00:00:00.000Z"
    assert again["number_records_processed"] == 3


def test_metrics_tamper_never_crashes_or_rides():
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=0, name="m")
    bulkhead._metrics.total_calls = "x"
    bulkhead._metrics.total_wait_time = float("inf")
    assert bulkhead.acquire() is True
    bulkhead._metrics.completed_calls = "x"
    bulkhead.release()
    assert bulkhead.active_count == 0
    assert bulkhead.metrics.total_calls == 1
    assert bulkhead.metrics.total_wait_time == 0.0
    bulkhead.acquire()
    bulkhead._metrics.rejected_calls = "x"
    assert bulkhead.acquire() is False
    assert bulkhead.metrics.rejected_calls == 1
    bulkhead.release()


def test_registry_tamper_remove_in_use_and_config_honesty():
    registry = BulkheadRegistry()
    registry._bulkheads = {"x": object(), "svc": Bulkhead(name="svc")}
    assert registry.get("x") is None
    assert set(registry.list_all()) == {"svc"}
    registry._bulkheads = []
    created = registry.get_or_create("y", max_concurrent=1)
    assert registry.get("y") is created
    registry._lock = "x"
    assert registry.get("y") is created

    registry = BulkheadRegistry()
    pool = registry.get_or_create("svc", max_concurrent=1)
    assert pool.acquire() is True
    assert registry.remove("svc") is False  # in use: no second pool
    assert registry.get_or_create("svc", max_concurrent=1) is pool
    pool.release()
    assert registry.remove("svc") is True

    registry = BulkheadRegistry()
    registry.get_or_create("svc", max_concurrent=100)
    with pytest.raises(ValueError):
        registry.get_or_create("svc", max_concurrent="garbage")
    with pytest.raises(ValueError):
        registry.get_or_create("svc", max_concurrent=1)


def test_exit_without_enter_never_steals_slot():
    bulkhead = Bulkhead(max_concurrent=1, max_queue_size=0, name="s")
    assert bulkhead.acquire() is True
    bulkhead.__exit__(None, None, None)  # no matching __enter__
    assert bulkhead.active_count == 1
    assert bulkhead.acquire() is False
    bulkhead.release()
    with bulkhead:
        assert bulkhead.active_count == 1
    assert bulkhead.active_count == 0
