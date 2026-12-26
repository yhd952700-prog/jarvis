"""S3-2 手机批文：待批 Web Push 直达 + 审批账一致性。

覆盖（定版第六节「手机批文」）：
1. 待批直达——decision_approval 决策审批与 ApprovalWorkflow 两面进入
   待批时各推一条；推送内容（标题/正文/深链）与审批记录一致，深链
   id == 审批 id；
2. 去重——同一条待批只尝试推送一次，台账留痕；
3. best-effort——推送发送抛错不阻塞审批创建，失败如实记账；
4. 开关/订阅口径——开关关记 skipped_disabled，开了没订阅记
   skipped_no_subscriptions，不假装发过；
5. 双端一致——手机面（深链落点 = 既有 /v1/approvals 处置面）批完，
   桌面 API 查同条为已批；桌面批完，手机面查同条为已批（同一存储）；
6. SW 深链——推送 SW 点击按 payload.url 打开、tag 逐条折叠。

真推送发不出去（无真实订阅）时以捕获发送函数验证，不假装真发过。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.ai.approval import ApprovalWorkflow
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import build_router as build_approvals_router
from src.gateway.decision_approval import create_decision_approval
from src.tasks import approval_push, webpush

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


class _RecordingAudit:
    def __init__(self) -> None:
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.fixture(autouse=True)
def _data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda host: ["8.8.8.8"])
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    approval_push._ATTEMPTED.clear()
    yield tmp_path
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


@pytest.fixture()
def captured(monkeypatch):
    """捕获 webpush.send_push 的调用（假发送端点），返回调用列表。"""
    calls = []

    def fake_send(payload, *, account=None, poster=None):
        calls.append({"payload": dict(payload), "account": account})
        return {"sent": 1, "failed": 0}

    monkeypatch.setattr(webpush, "send_push", fake_send)
    return calls


def _decision(**overrides):
    kwargs = {
        "title": "删除旧备份目录",
        "operation": "shell.dangerous",
        "reason": "命令会删除 /data/backups/old，需要你确认",
        "submitted_by": "bot-mia",
        "owner_account_id": "root",
    }
    kwargs.update(overrides)
    return create_decision_approval(**kwargs)


# ── 1. 待批直达：两面覆盖 + 内容/深链与审批记录一致 ──────────────


def test_decision_approval_pushes_with_matching_content_and_deep_link(captured):
    created = _decision()
    approval = created["approval"]
    assert approval["status"] == "pending"
    assert len(captured) == 1
    push = captured[0]
    # 只推给审批归属账号的订阅
    assert push["account"] == "root"
    payload = push["payload"]
    # 标题/正文与审批记录一致：批什么（title）、谁提交、动作摘要（reason）
    assert approval["title"] in payload["title"]
    assert "bot-mia" in payload["body"]
    assert approval["title"] in payload["body"]
    assert "删除" in payload["body"]
    # 深链 id 与审批 id 对应
    assert payload["url"] == approval_push.approval_deep_link(created["approval_id"])
    assert payload["url"] == f"/?approval={created['approval_id']}"
    assert payload["tag"] == f"jarvis-approval-{created['approval_id']}"
    # 台账留痕且与发送一致
    entry = approval_push.push_ledger()["entries"][
        f"workflow:{created['approval_id']}"
    ]
    assert entry["status"] == "sent"
    assert entry["sent"] == 1
    assert entry["url"] == payload["url"]
    assert entry["title"] == payload["title"]


def test_action_card_also_pushes(captured):
    store = store_module.get_workflow_store()
    card = store.create_action_card(
        title="格式化移动硬盘",
        action_text="格式化 /dev/sdb",
        targets=["/dev/sdb"],
        risk_note="数据不可恢复",
        impact="硬盘全部数据丢失",
        consequence="不可恢复",
        proposer="jarvis",
        source="user_said",
        submitted_by="root",
        owner_account_id="root",
    )
    assert card["status"] == "pending"
    assert len(captured) == 1
    assert captured[0]["payload"]["url"] == f"/?approval={card['approval_id']}"


def test_ai_approval_without_owner_account_fails_closed(captured):
    # P1 N3：ApprovalRequest 不带归属账号 → 不广播全部订阅，只记台账。
    workflow = ApprovalWorkflow(audit_store=_RecordingAudit())
    req = workflow.submit(
        subject="执行高危工具 shell",
        action="运行 rm 命令清理临时目录",
        requester="bot-chloe",
        risk_level="HIGH",
    )
    assert req.status.value == "pending"
    assert captured == []
    entry = approval_push.push_ledger()["entries"][f"ai:{req.id}"]
    assert entry["status"] == "skipped_no_account"
    assert entry["kind"] == "ai"


# ── 2. 去重 ──────────────────────────────────────────────────────


def test_same_approval_never_pushed_twice(captured):
    created = _decision()
    assert len(captured) == 1
    again = approval_push.notify_workflow_approval_pending(created["approval"])
    assert again["status"] == "duplicate_skipped"
    assert len(captured) == 1
    # 台账里仍只有一条尝试记录
    entries = approval_push.push_ledger()["entries"]
    assert list(entries) == [f"workflow:{created['approval_id']}"]


# ── 3. best-effort：推送失败不阻塞审批 ───────────────────────────


def test_push_failure_does_not_block_approval_creation(monkeypatch):
    def boom(payload, *, account=None, poster=None):
        raise RuntimeError("push service unreachable")

    monkeypatch.setattr(webpush, "send_push", boom)
    created = _decision()  # 不许抛
    approval = store_module.get_workflow_store().get_approval(created["approval_id"])
    assert approval is not None and approval["status"] == "pending"
    entry = approval_push.push_ledger()["entries"][
        f"workflow:{created['approval_id']}"
    ]
    assert entry["status"] == "failed"
    assert "RuntimeError" in entry["reason"]


def test_push_failure_does_not_block_ai_submit(monkeypatch):
    def boom(payload, *, account=None, poster=None):
        raise RuntimeError("down")

    monkeypatch.setattr(webpush, "send_push", boom)
    workflow = ApprovalWorkflow(audit_store=_RecordingAudit())
    req = workflow.submit(subject="s", action="a", requester="bot-x")
    assert req.status.value == "pending"
    entry = approval_push.push_ledger()["entries"][f"ai:{req.id}"]
    # 无归属账号 fail-closed（P1 N3）：发送函数根本不被调用。
    assert entry["status"] == "skipped_no_account"


# ── 4. 开关/订阅口径：静默跳过 + 如实记状态 ─────────────────────


def test_disabled_push_is_skipped_and_recorded(_data_dir):
    # 不打桩：真 webpush，开关默认关
    created = _decision()
    entry = approval_push.push_ledger()["entries"][
        f"workflow:{created['approval_id']}"
    ]
    assert entry["status"] == "skipped_disabled"
    assert entry["sent"] == 0


def test_enabled_without_subscriptions_is_skipped_and_recorded(_data_dir):
    webpush.set_push_enabled(True)
    created = _decision()
    entry = approval_push.push_ledger()["entries"][
        f"workflow:{created['approval_id']}"
    ]
    assert entry["status"] == "skipped_no_subscriptions"
    assert entry["sent"] == 0


# ── 5. 双端一致：同一审批账，手机面批完桌面查已批（反之亦然） ──


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(build_approvals_router(lambda: ROOT))
    return TestClient(app)


def test_phone_face_decision_visible_from_desktop_api(captured):
    """手机面与桌面端是同一个 /v1/approvals 处置面（深链落点）：
    在该面批准后，桌面端 GET 同条必须为 approved，且底层存储同值。"""
    created = _decision()
    approval_id = created["approval_id"]
    with _client() as client:
        # 深链落点先能读到同一条待批
        before = client.get(f"/v1/approvals/{approval_id}")
        assert before.status_code == 200, before.text
        assert before.json()["approval"]["status"] == "pending"
        assert before.json()["approval"]["can_decide"] is True
        # 手机视口在这同一个面上批准（同一端点、同一条记录）
        decided = client.post(
            f"/v1/approvals/{approval_id}/approve", json={"comment": "手机批的"}
        )
        assert decided.status_code == 200, decided.text
        assert decided.json()["approval"]["status"] == "approved"
        # 桌面端再查：已批，不许「已批又待批」
        after = client.get(f"/v1/approvals/{approval_id}")
        assert after.json()["approval"]["status"] == "approved"
        listing = client.get("/v1/approvals", params={"status": "pending"})
        assert all(
            item["approval_id"] != approval_id
            for item in listing.json()["approvals"]
        )
    # 底层存储（审批账本体）同值
    stored = store_module.get_workflow_store().get_approval(approval_id)
    assert stored["status"] == "approved"


def test_desktop_decision_visible_from_phone_face(captured):
    created = _decision(title="重启网关服务", reason="例行维护重启")
    approval_id = created["approval_id"]
    with _client() as client:
        # 桌面端先驳回
        decided = client.post(
            f"/v1/approvals/{approval_id}/reject", json={"comment": "桌面驳的"}
        )
        assert decided.status_code == 200, decided.text
        # 手机面（同一处置面）再打开同条：已驳回，且不可重复处置
        after = client.get(f"/v1/approvals/{approval_id}")
        assert after.json()["approval"]["status"] == "rejected"
        assert after.json()["approval"]["can_decide"] is False
        repeat = client.post(f"/v1/approvals/{approval_id}/approve", json={})
        assert repeat.status_code == 409
    stored = store_module.get_workflow_store().get_approval(approval_id)
    assert stored["status"] == "rejected"


# ── 6. SW 深链与 webpush 负载透传 ────────────────────────────────


def test_sw_opens_payload_url_with_per_approval_tag():
    from src.gateway.push import PUSH_SW_JS

    assert "data.url" in PUSH_SW_JS
    assert "event.notification.data" in PUSH_SW_JS
    # push-check 硬化：tag/url/title/body 全经 clean* 判定，同源路径 only
    assert "tag: cleanText(data.tag, 'jarvis-push', 128)" in PUSH_SW_JS
    assert "data: { url: cleanUrl(data.url) }" in PUSH_SW_JS
    assert "cleanUrl(event.notification.data && event.notification.data.url)" in PUSH_SW_JS


def test_send_push_carries_url_and_tag(_data_dir):
    import base64
    import json
    import os

    from cryptography.hazmat.primitives.asymmetric import ec

    webpush.set_push_enabled(True)
    key = ec.generate_private_key(ec.SECP256R1())
    numbers = key.public_key().public_numbers()
    raw = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    webpush.add_subscription(
        "root",
        {
            "endpoint": "https://fcm.googleapis.com/fcm/send/abc",
            "keys": {"p256dh": b64(raw), "auth": b64(os.urandom(16))},
        },
    )
    seen = {}

    def poster(url, body, headers):
        seen["body"] = body
        return 201

    result = webpush.send_push(
        {
            "title": "待批：删除旧备份目录",
            "body": "bot-mia 提交",
            "url": "/?approval=ap_123",
            "tag": "jarvis-approval-ap_123",
        },
        account="root",
        poster=poster,
    )
    assert result["sent"] == 1
    plain = webpush.decrypt_payload(seen["body"], key, _last_auth(webpush, "root"))
    wire = json.loads(plain.decode())
    assert wire["url"] == "/?approval=ap_123"
    assert wire["tag"] == "jarvis-approval-ap_123"


def _last_auth(webpush_module, account):
    return webpush_module.list_subscriptions(account)[0]["keys"]["auth"]


def test_overlay_consumes_approval_deep_link():
    from pathlib import Path

    # ci-cj: 旧 overlay 深链已随 console 整删；ui2 等价面是宿主
    # pushApplyDeepLink（URL approval 参数 -> JARVIS_APPROVAL_LINK
    # + 切聊天面渲染），口径不变：深链真消费、不假装已处理。
    theme = (
        Path(__file__).resolve().parents[2] / "ui2-clean" / "index.html"
    ).read_text(encoding="utf-8")
    assert "function pushApplyDeepLink(approvalId)" in theme
    assert "window.JARVIS_APPROVAL_LINK=id" in theme
    assert "function pushApplyDeepLinkFromUrl()" in theme
    assert 'new URLSearchParams(location.search).get("ap' in theme
