"""CI 53200894096 shard 5/13 回归：生产者 hex 身份撞 secret/PII 判定。

根因同族：系统生成的 hex 身份/哈希偶然长得像标注 PII/secret——
reminder uuid 全数字 id 的 concurrency_key/job_key 被判 bank/pin
（shard 13，292 条提醒约 8% 撞一次）；数据集 sha256 以 "00" 开头
被判 secret、training_data_hash 清空后学生登记被拒（shard 5，
1/256）；example_id 数字段被判银行卡、ds-<全数字> 版本被判标注
PII 同理。修法是判定层只放行精确生产者形状，secret/PII 本体仍拒。
"""

from __future__ import annotations

import hashlib
import json

import pytest

from src.common.job_value import job_identity_or_none, job_snapshot_or_none
from src.common.scheduler_value import judged_job_identity
from src.tasks.local_scheduler import LocalScheduler
from src.tasks.reminders import reminder_job_key, reminder_key_prefix

# 实测被 label_or_empty 判 labelled-bad 的随机 id 形状。
BAD_REMINDER_IDS = ("096849906464", "c257c3b1f689", "032803846870")
BAD_EXAMPLE_ID = "ex-eb672459c9e043f3"  # 数字段被判银行卡
BAD_SHA = "00d658be8167b60c9177fd39fffd1299d0f7b0024dfbeb8cc8241600200ff1cf"


def test_reminder_producer_keys_judged_ok():
    for reminder_id in BAD_REMINDER_IDS:
        assert judged_job_identity(
            f"reminder:{reminder_id}", 200) == f"reminder:{reminder_id}"
        job_key = reminder_job_key(
            reminder_id, 1, "2026-01-01T00:05:00")
        assert judged_job_identity(job_key, 500) == job_key
        dispatch = reminder_job_key(
            reminder_id, 2, "snooze:abcdef1234") + ":dispatch"
        assert judged_job_identity(dispatch, 500) == dispatch


def test_reminder_enqueue_with_all_digit_id(tmp_path):
    """CI shard 13 原 traceback 路径：create -> _enqueue -> enqueue。"""
    scheduler = LocalScheduler(str(tmp_path / "sched.db"))
    try:
        reminder_id = BAD_REMINDER_IDS[0]
        job_id = scheduler.enqueue(
            "jarvis.reminder.fire",
            run_at="2027-01-02T00:00:00",
            job_key=reminder_job_key(
                reminder_id, 1, "2027-01-02T00:00:00"),
            payload={"reminder_id": reminder_id, "version": 1,
                     "occurrence": "2027-01-02T00:00:00",
                     "user_id": "u1", "title": "x"},
            concurrency_key=f"reminder:{reminder_id}",
        )
        assert job_id > 0
        assert scheduler.cancel_jobs_by_prefix(
            reminder_key_prefix(reminder_id)) == 1
    finally:
        scheduler.close()


def test_labelled_pii_still_refused_as_job_identity():
    for bad in ("pin code 1234", "bank_account-123456",
                "reminder:sk-abcdef123456", "reminder:09684990646"):
        assert judged_job_identity(bad, 500) is None


def test_producer_hex_identities_judged_ok():
    for value in ("ds-066103463458", "stub-job-067053629251",
                  "stub-student-045955460727",
                  "stub-student-ds-066103463458"):
        assert job_identity_or_none(value) == value
    assert job_identity_or_none("magic_link-abcdef") is None


def _snapshot(example_id, *, user_content="问题0 简报要点",
              version="ds-066103463458"):
    line = json.dumps(
        {"messages": [
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": "结论0：要点0明确。"}],
         "metadata": {"example_id": example_id, "category": "briefing",
                      "classification": "internal"}},
        ensure_ascii=False, sort_keys=True) + "\n"
    return {"version": version,
            "sha256": hashlib.sha256(line.encode()).hexdigest(),
            "count": 1, "jsonl": line}


def test_snapshot_with_bank_card_shaped_example_id():
    snap = _snapshot(BAD_EXAMPLE_ID)
    assert job_snapshot_or_none(snap) is not None


def test_snapshot_secret_content_still_refused():
    snap = _snapshot(BAD_EXAMPLE_ID,
                     user_content="key sk-SENTINELKEY-9f8e7d6c5b4a")
    assert job_snapshot_or_none(snap) is None
    # 非生产者形状的 example_id 不享受豁免。
    snap = _snapshot("sk-SENTINELKEY-9f8e7d6c5b4a")
    assert job_snapshot_or_none(snap) is None


def test_register_student_with_00_prefixed_dataset_sha(tmp_path):
    """CI shard 5 原路径：sha 以 00 开头时学生仍须登记成功。"""
    from src.ai import distill_finetune as ft
    from src.models.registry import ModelRegistry

    # 找一条 sha 以 00 开头的真实快照（确定性搜索，约 256 次内命中）。
    snap = None
    for nonce in range(100000):
        candidate = _snapshot(
            BAD_EXAMPLE_ID, user_content=f"问题{nonce} 简报要点")
        if candidate["sha256"].startswith("00"):
            snap = candidate
            break
    assert snap is not None

    registry = ModelRegistry(
        storage_path=str(tmp_path / "reg.json"),
        pricing_path=str(tmp_path / "no-pricing.json"))
    ok = ft.register_student(
        registry, output_model="stub-student-x",
        exam_report={
            "passed": True, "status": "evaluated", "total": 10,
            "student_pass_rate": 0.9, "teacher_pass_rate": 1.0,
            "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0,
            "student_cheaper": True,
            "results": [{"student_passed": i < 9,
                         "teacher_passed": i < 10,
                         "question": f"q{i}",
                         "source_example_id": f"ex{i}"}
                        for i in range(10)]},
        dataset_snapshot=snap, is_stub=True)
    assert ok["registered"] is True
    models = registry.get_model_by_name("stub-student-x")
    assert len(models) == 1
    assert models[0].training_data_hash == snap["sha256"]


def test_registry_training_hash_shape_gate(tmp_path):
    from src.models.registry import ModelRegistry

    registry = ModelRegistry(
        storage_path=str(tmp_path / "reg.json"),
        pricing_path=str(tmp_path / "no-pricing.json"))
    model = registry.register_model(
        name="stub-student-x", model_type="llm", description="d",
        training_data_hash=BAD_SHA, tags=["stub"])
    assert model.training_data_hash == BAD_SHA
    with pytest.raises(ValueError, match="model registration is invalid"):
        registry.register_model(
            name="bad", model_type="llm", description="d",
            training_data_hash="nothex", tags=[])


# CI 53211470804 shard 30 复红：上批只修 job_key/concurrency 身份，
# payload 清洗面仍把全数字 reminder_id 判 labelled-bad 置 None，
# enqueue 存下 reminder_id=None，handle_fire 跳过 "not found"，
# occurrence 静默漏排 1 条（089944411012 @ 21:20 UTC）。
CI_SHARD30_REMINDER_ID = "089944411012"


def test_reminder_payload_identity_survives_cleaning():
    from src.common.scheduler_value import (
        judged_claimed_payload,
        judged_enqueue_payload,
        judged_payload_dict,
        judged_result_text,
    )

    payload = {"reminder_id": CI_SHARD30_REMINDER_ID, "version": 1,
               "occurrence": "2025-12-31T21:20:00",
               "user_id": "u1", "title": "R063"}
    assert judged_enqueue_payload(payload) == payload
    assert judged_claimed_payload(json.dumps(payload)) == payload
    job_key = reminder_job_key(
        CI_SHARD30_REMINDER_ID, 1, "2025-12-31T21:20:00")
    assert judged_payload_dict({"job_key": job_key}) == {
        "job_key": job_key}
    assert json.loads(judged_result_text(
        {"status": "delivered",
         "reminder_id": CI_SHARD30_REMINDER_ID}))["reminder_id"] \
        == CI_SHARD30_REMINDER_ID
    # 同一串数字挂在非生产者键下仍是 labelled PII，照拒；
    # 非 12hex 的 reminder_id 也不享受豁免。
    assert judged_payload_dict(
        {"title": CI_SHARD30_REMINDER_ID}) == {"title": None}
    assert judged_payload_dict(
        {"reminder_id": "08994441101"}) == {"reminder_id": None}
    assert judged_payload_dict(
        {"job_key": "reminder:sk-abcdef123456"}) == {"job_key": None}


def test_all_digit_reminder_id_fires_end_to_end(tmp_path, monkeypatch):
    """CI shard 30 原路径：create -> enqueue(payload) -> 到点投递。

    确定性复现：uuid 钉死为实红 id，假时钟跳到 occurrence，
    用排程器存下的 payload 真跑 handle_fire，必须 delivered
    且投递账恰好一条，不许静默 skip。
    """
    from datetime import datetime, timedelta, timezone

    import src.tasks.reminders as reminders_module
    from src.tasks.reminder_notify import NotifyResult
    from src.tasks.reminders import ReminderService, ReminderStore

    class _PinnedUUID:
        hex = CI_SHARD30_REMINDER_ID + "0" * 20

    monkeypatch.setattr(
        reminders_module.uuid, "uuid4", lambda: _PinnedUUID())
    tz = timezone(timedelta(hours=8))
    clock = {"t": datetime(2025, 12, 31, 16, 0)}
    calls = []

    class _Notifier:
        channel = "test"

        def notify(self, title, body, *, idempotency_key=None):
            calls.append((title, body))
            return [NotifyResult("test", True, "")]

    scheduler = LocalScheduler(
        str(tmp_path / "sched.db"), max_concurrency=1,
        tick_seconds=0.002, now_fn=lambda: clock["t"],
        audit_sink=lambda *args: None)
    store = ReminderStore(str(tmp_path / "reminders.db"))
    try:
        service = ReminderService(
            scheduler, store=store, notifier=_Notifier(), tz=tz)
        service.update_settings(
            {"quiet_enabled": False, "missed_threshold_minutes": 1})
        created = service.create(
            "u1", "320分钟后提醒我R063", now=clock["t"])
        assert created["id"] == CI_SHARD30_REMINDER_ID
        pending = scheduler.list_jobs("pending", 10)
        assert len(pending) == 1
        payload = pending[0]["payload"]
        assert payload["reminder_id"] == CI_SHARD30_REMINDER_ID
        clock["t"] = datetime(2025, 12, 31, 21, 20)
        result = service.handle_fire(payload)
        assert result["status"] == "delivered", result
        assert len(calls) == 1
        deliveries = store.list_deliveries("u1", limit=10)
        assert [(row["reminder_id"], row["occurrence"],
                 row["status"]) for row in deliveries] == [
            (CI_SHARD30_REMINDER_ID,
             "2025-12-31T21:20:00", "delivered")]
        assert store.get(CI_SHARD30_REMINDER_ID)["status"] \
            == "completed"
    finally:
        scheduler.close()
        store.close()
