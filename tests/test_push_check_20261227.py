"""Push check 20261227 residual: docs/PUSH-CHECK-20261227.md."""
from __future__ import annotations

from unittest import mock


def _shorten(monkeypatch):
    from src.tasks import approval_push

    monkeypatch.setattr(
        approval_push, "_shorten",
        lambda text, limit: str(text)[:limit] if text else "")
    return approval_push


def test_approval_payload_garbage_never_rides_or_crashes(monkeypatch):
    ap = _shorten(monkeypatch)
    for raw in (None, [], "x", {"approval_id": ["SECRET"], "title": ["SECRET"],
                                 "submitted_by": {"k": "SECRET"}}):
        payload = ap.workflow_approval_payload(raw)
        assert "SECRET" not in str(payload)
        assert payload["approval_id"] == ""
        assert len(payload["tag"]) <= 128
    payload = ap.workflow_approval_payload(
        {"approval_id": "a" * 5000, "title": "hi"})
    assert payload["approval_id"] == "" and len(payload["url"]) <= 512
    assert ap.approval_deep_link(["SECRET"]) == "/"
    assert ap.approval_deep_link("a1") == "/?approval=a1"

    class Evil:
        @property
        def id(self):
            raise RuntimeError("SECRET")

    payload = ap.ai_approval_payload(Evil())
    assert "SECRET" not in str(payload) and payload["approval_id"] == ""


def test_approval_account_container_never_broadcasts(monkeypatch, tmp_path):
    ap = _shorten(monkeypatch)
    monkeypatch.setattr(ap, "_ledger_path", lambda: tmp_path / "l.json")
    ap._ATTEMPTED.clear()
    sent = []
    result = ap.notify_workflow_approval_pending(
        {"approval_id": "a1", "title": "hi",
         "owner_account_id": ["SECRET"]},
        sender=lambda payload, account: sent.append(account) or {"sent": 1})
    assert not sent and "SECRET" not in str(result)


def test_webpush_notifier_result_judgement():
    from src.tasks import reminder_notify as rn

    for ret in ({"sent": "false"}, {"sent": True}, None, [],
                {"sent": 0, "reason": ["SECRET"]}):
        with mock.patch("src.tasks.webpush.send_push", return_value=ret):
            result = rn.WebPushNotifier(account="alice").notify("t", "b")
        assert result[0].ok is False and "SECRET" not in result[0].detail
    with mock.patch("src.tasks.webpush.send_push",
                    side_effect=RuntimeError("SECRET")):
        result = rn.WebPushNotifier(account="alice").notify("t", "b")
    assert result[0].ok is False and "SECRET" not in result[0].detail
    with mock.patch("src.tasks.webpush.send_push",
                    return_value={"sent": 1}) as send:
        result = rn.WebPushNotifier(account=["SECRET"]).notify("t", "b")
    assert send.call_args.kwargs["account"] is None


def test_multi_and_console_garbage_never_crashes_or_rides(tmp_path):
    from src.tasks import reminder_notify as rn

    class Bad:
        @property
        def channel(self):
            raise RuntimeError("SECRET")

        def notify(self, *a, **k):
            raise RuntimeError("SECRET2")

    class Weird:
        channel = "x"

        def notify(self, *a, **k):
            return "notalist"

    for notifier in (Bad(), Weird()):
        results = rn.MultiNotifier([notifier]).notify("t", "b")
        assert results and results[0].ok is False
        assert "SECRET" not in str(results)
    outbox = tmp_path / "o.jsonl"
    result = rn.ConsoleOutboxNotifier(str(outbox)).notify(
        ["SECRET"], {"k": "SECRET"}, idempotency_key=["SECRET"])
    assert result[0].ok is False and not outbox.exists()
