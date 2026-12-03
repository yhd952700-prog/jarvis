"""F1（第三季修复线）：角标真值链回归。

覆盖规格卡 F1 的后端真值口径：
1. ReminderStore.count_pending_ack 与 latest_pending_ack 完全同 WHERE
   （摘要条目不计、已确认不计）；count_upcoming 只计在册未到期
   （status='active' AND run_at > now）；
2. GET /v1/reminders/pending 保持 {"pending": ...} 旧形状，附加
   counts {pending_ack, upcoming}；
3. GET /v1/a2a/notifications 附加 counts {reminders_pending_ack,
   approvals_pending, notifications_unacked, total}，三端点对账一致；
4. 确认投递 / ack 通知 / 处理待批后计数回落到 0；
5. overlay pollTodoCount 轮询聚合面 counts.total，counts 缺失时
   回退 /v1/approvals/summary（源码静态核对）。
"""

from __future__ import annotations

import base64
from datetime import timedelta
from pathlib import Path
from typing import Dict

import pytest
from fastapi.testclient import TestClient

PASSWORD = base64.b64decode("b3duZXItY291bnRzLXRlc3QtcHdkLTEyMzQ1Njc4OTA=").decode()

REPO = Path(__file__).resolve().parents[2]
OWNER = "boss"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "todo-counts-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_DATA_DIR": str(base / "data"),
        "JARVIS_REMINDERS_DB": str(base / "reminders.db"),
        "JARVIS_WORKFLOW_DB": str(base / "workflow.db"),
        "JARVIS_WORKFLOW_SCHEDULER": "0",
        "JARVIS_A2A_STATE_FILE": str(base / "a2a_state.json"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    import src.tasks.reminders as reminders_module

    monkeypatch.setattr(reminders_module, "_default_service", None)
    import src.workflow.store as workflow_store_module

    workflow_store_module.reset_workflow_stores()
    # runtime 单例绑着旧 store（上一用例的临时库），不重置则审批决定
    # 会落到旧库报 approval_not_found（与 test_workflow_api 同款处置）。
    import src.workflow.engine as workflow_engine_module
    import src.workflow.scheduler as workflow_scheduler_module

    workflow_engine_module.reset_workflow_runtime()
    workflow_scheduler_module.reset_workflow_scheduler()
    yield values
    workflow_engine_module.reset_workflow_runtime()
    workflow_scheduler_module.reset_workflow_scheduler()
    workflow_store_module.reset_workflow_stores()


@pytest.fixture()
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _register_root(client: TestClient) -> Dict[str, str]:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": OWNER, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    login = client.post(
        "/v1/auth/login", json={"principal": OWNER, "secret": PASSWORD}
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _seed(env) -> Dict[str, object]:
    """造数：2 条待确认投递 + 1 条摘要投递（不计）+ 1 条已确认投递（不计）
    + 1 条未到期提醒 + 1 条待批 + 2 条未确认通知。"""
    from src._time import utc_now
    from src.tasks.reminders import ReminderStore
    from src.tasks.reminder_time import ReminderSpec

    now = utc_now()
    store = ReminderStore(env["JARVIS_REMINDERS_DB"])

    def _mk(reminder_id: str, run_at, title: str) -> None:
        spec = ReminderSpec(
            title=title,
            run_at=run_at,
            repeat_kind="once",
            hour=run_at.hour,
            minute=run_at.minute,
            time_text="",
            source_text="",
        )
        store.create(
            reminder_id=reminder_id,
            user_id=OWNER,
            spec=spec,
            now_iso=now.isoformat(),
        )

    _mk("f1future0001", now + timedelta(days=1), "明天的会")
    _mk("f1past000001", now - timedelta(hours=2), "已响一")
    _mk("f1past000002", now - timedelta(hours=1), "已响二")
    past = (now - timedelta(hours=2)).isoformat()
    recent = (now - timedelta(hours=1)).isoformat()
    assert store.record_delivery(
        reminder_id="f1past000001", user_id=OWNER, occurrence=past,
        status="delivered", channels=[], error=None, now_iso=past,
    )
    assert store.record_delivery(
        reminder_id="f1past000002", user_id=OWNER, occurrence=recent,
        status="missed", channels=[], error=None, now_iso=recent,
    )
    # 摘要条目：与 latest_pending_ack 同口径，必须不计。
    assert store.record_delivery(
        reminder_id="__digest__", user_id=OWNER, occurrence=recent,
        status="delivered", channels=[], error=None, now_iso=recent,
    )
    # 已确认的投递：不计。
    assert store.record_delivery(
        reminder_id="f1past000001", user_id=OWNER,
        occurrence=(now - timedelta(hours=3)).isoformat(),
        status="delivered", channels=[], error=None,
        now_iso=(now - timedelta(hours=3)).isoformat(),
    )
    acked = [
        d for d in store.list_deliveries(OWNER)
        if d["occurrence"] == (now - timedelta(hours=3)).isoformat()
    ]
    assert len(acked) == 1
    assert store.ack_delivery(
        int(acked[0]["id"]), OWNER, "seen", now.isoformat()
    )

    from src.workflow.store import get_workflow_store

    card = get_workflow_store().create_action_card(
        title="F1 待批卡",
        action_text="批准一笔测试动作",
        targets=["target-1"],
        risk_note="",
        impact="",
        consequence="",
        proposer="jarvis",
        source="user_said",
        submitted_by=OWNER,
        owner_account_id=OWNER,
    )

    from src.gateway.a2a import push_notice

    n1 = push_notice("done", "做完了：甲", "结果在台账。", owner=OWNER)
    n2 = push_notice("stuck", "卡住了：乙", "缺的是：材料。", owner=OWNER)
    return {
        "approval_id": card["approval_id"],
        "notice_ids": [n1["id"], n2["id"]],
        "store": store,
    }


# --------------------------------------------------------------------------- #
# store 纯函数口径
# --------------------------------------------------------------------------- #

def test_store_counts_where_matches_latest_pending(env):
    seeded = _seed(env)
    store = seeded["store"]
    assert store.count_pending_ack(OWNER) == 2
    assert store.latest_pending_ack(OWNER) is not None
    # 别人名下不串账
    assert store.count_pending_ack("someone-else") == 0
    assert store.count_upcoming("someone-else") == 0


def test_store_count_upcoming_only_active_and_future(env):
    seeded = _seed(env)
    store = seeded["store"]
    from src._time import utc_now

    now_iso = utc_now().isoformat()
    assert store.count_upcoming(OWNER, now_iso=now_iso) == 1
    # 取消那条未到期提醒后回 0
    assert store.cancel("f1future0001", OWNER, now_iso)
    assert store.count_upcoming(OWNER, now_iso=now_iso) == 0


# --------------------------------------------------------------------------- #
# HTTP 三端点对账
# --------------------------------------------------------------------------- #

def test_pending_shape_compat_and_counts(client, env):
    headers = _register_root(client)
    _seed(env)
    body = client.get("/v1/reminders/pending", headers=headers).json()
    assert set(body.keys()) == {"pending", "counts"}
    assert body["pending"] is not None
    assert body["pending"]["reminder_id"] == "f1past000002"
    assert body["counts"] == {"pending_ack": 2, "upcoming": 1}


def test_notifications_counts_and_total(client, env):
    headers = _register_root(client)
    _seed(env)
    summary = client.get("/v1/approvals/summary", headers=headers).json()
    assert summary["pending"] == 1
    body = client.get("/v1/a2a/notifications", headers=headers).json()
    assert body["counts"] == {
        "reminders_pending_ack": 2,
        "approvals_pending": 1,
        "notifications_unacked": 2,
        "total": 5,
    }
    assert body["counts"]["approvals_pending"] == summary["pending"]
    assert len(body["notifications"]) == 2


def test_counts_fall_back_to_zero_after_handling(client, env):
    headers = _register_root(client)
    seeded = _seed(env)

    # 逐条确认两条待确认投递（走 HTTP ack 端点）
    for _ in range(2):
        pending = client.get("/v1/reminders/pending", headers=headers).json()
        assert pending["pending"] is not None
        delivery_id = pending["pending"]["id"]
        acked = client.post(
            f"/v1/reminders/deliveries/{delivery_id}/ack",
            json={"ack_status": "seen"},
            headers=headers,
        )
        assert acked.status_code == 200, acked.text
    pending = client.get("/v1/reminders/pending", headers=headers).json()
    assert pending["pending"] is None
    assert pending["counts"]["pending_ack"] == 0
    assert pending["counts"]["upcoming"] == 1

    # ack 两条通知
    for notice_id in seeded["notice_ids"]:
        res = client.post(
            f"/v1/a2a/notifications/{notice_id}/ack", headers=headers
        )
        assert res.status_code == 200, res.text
        assert res.json()["acked"] is True

    # 处理待批（走审批决定端点）
    decided = client.post(
        f"/v1/approvals/{seeded['approval_id']}/approve",
        json={"comment": "同意"},
        headers=headers,
    )
    assert decided.status_code == 200, decided.text

    body = client.get("/v1/a2a/notifications", headers=headers).json()
    assert body["counts"] == {
        "reminders_pending_ack": 0,
        "approvals_pending": 0,
        "notifications_unacked": 0,
        "total": 0,
    }
    summary = client.get("/v1/approvals/summary", headers=headers).json()
    assert summary["pending"] == 0


def test_counts_require_login(client):
    assert client.get("/v1/a2a/notifications").status_code == 401
    assert client.get("/v1/reminders/pending").status_code == 401


# --------------------------------------------------------------------------- #
# overlay 口径静态核对
# --------------------------------------------------------------------------- #

def test_overlay_polls_aggregate_with_summary_fallback():
    src = (REPO / "console" / "theme" / "jarvis-theme.js").read_text(
        encoding="utf-8"
    )
    start = src.index("function pollTodoCount()")
    fn = src[start:src.index("\n  }", start)]
    assert "/v1/a2a/notifications" in fn
    assert "counts.total" in fn
    assert "JARVIS_TODO.count = d.counts.total" in fn
    # 回退路径仍在（counts 缺失时用旧 summary）
    assert "/v1/approvals/summary" in fn
    assert "s.pending" in fn
