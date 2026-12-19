"""OpenClaw channel-envelope design-port contract tests (default on)."""

import pytest

from src.integrations.openclaw import (
    DELIVERY_CONFIRMED,
    DELIVERY_FAILED,
    DELIVERY_SUBMITTED,
    DELIVERY_UNKNOWN,
    ChannelRouter,
    LockMismatchError,
    OpenClawChannelDisabled,
    UnboundRouteError,
    channel_enabled,
    check_reply_lock,
)

ENV = "JARVIS_OPENCLAW_CHANNEL_ENABLED"


@pytest.fixture()
def router(monkeypatch):
    monkeypatch.setenv(ENV, "1")
    router = ChannelRouter()
    router.bind_route(
        channel_id="telegram",
        channel_account_id="acct-1",
        external_sender_key="user-99",
        employee_id="emp-0001",
        session_id="sess-0001",
    )
    return router


def inbound(router, message_id="m-1", sender="user-99", text="你好"):
    return router.normalize_inbound(
        channel_id="telegram",
        channel_account_id="acct-1",
        external_message_id=message_id,
        external_sender_key=sender,
        text=text,
    )


def test_flag_defaults_on_explicit_off_rolls_back(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert channel_enabled() is True  # default ON 2026-12-19
    monkeypatch.setenv(ENV, "0")
    assert channel_enabled() is False
    with pytest.raises(OpenClawChannelDisabled):
        ChannelRouter().bind_route(
            channel_id="telegram",
            channel_account_id="acct-1",
            external_sender_key="user-99",
            employee_id="emp-0001",
            session_id="sess-0001",
        )


def test_inbound_normalizes_to_triple_lock(router):
    message = inbound(router)
    assert message.employee_id == "emp-0001"
    assert message.session_id == "sess-0001"
    assert message.request_id.startswith("req-")
    assert message.duplicate is False


def test_duplicate_external_message_idempotent(router):
    first = inbound(router)
    again = inbound(router, text="重复投递的同一条")
    assert again.duplicate is True
    assert again.request_id == first.request_id
    assert again.text == first.text


def test_unbound_sender_never_auto_created(router):
    with pytest.raises(UnboundRouteError):
        inbound(router, message_id="m-2", sender="stranger")


def test_secret_metadata_rejected(router):
    with pytest.raises(ValueError):
        router.normalize_inbound(
            channel_id="telegram",
            channel_account_id="acct-1",
            external_message_id="m-3",
            external_sender_key="user-99",
            text="hi",
            metadata={"bot_token": "nope"},
        )


def test_empty_inbound_rejected(router):
    with pytest.raises(ValueError):
        inbound(router, message_id="m-4", text="  ")


def test_outbound_envelope_and_delivery_receipts(router):
    envelope = router.build_outbound(
        employee_id="emp-0001",
        session_id="sess-0001",
        request_id="req-out-1",
        channel_id="telegram",
        text="回复内容",
    )
    assert envelope.text == "回复内容"
    # No receipt means unknown, never delivered.
    assert router.delivery_status("req-out-1") == DELIVERY_UNKNOWN
    with pytest.raises(ValueError):
        router.record_delivery("req-out-1", DELIVERY_CONFIRMED)
    assert router.record_delivery("req-out-1", DELIVERY_SUBMITTED) == "submitted"
    assert router.delivery_status("req-out-1") == DELIVERY_SUBMITTED
    router.record_delivery("req-out-1", DELIVERY_CONFIRMED)
    assert router.delivery_status("req-out-1") == DELIVERY_CONFIRMED
    with pytest.raises(ValueError):
        router.record_delivery("req-out-1", DELIVERY_FAILED)


def test_reply_lock_mismatch_dropped(router):
    check_reply_lock(
        ("emp-0001", "sess-0001", "req-1"), ("emp-0001", "sess-0001", "req-1")
    )
    with pytest.raises(LockMismatchError):
        check_reply_lock(
            ("emp-0001", "sess-0001", "req-1"),
            ("emp-0002", "sess-0001", "req-1"),
        )


def test_multi_employee_isolation(router):
    router.bind_route(
        channel_id="slack",
        channel_account_id="acct-2",
        external_sender_key="user-7",
        employee_id="emp-0002",
        session_id="sess-0002",
    )
    other = router.normalize_inbound(
        channel_id="slack",
        channel_account_id="acct-2",
        external_message_id="m-1",
        external_sender_key="user-7",
        text="另一位员工的消息",
    )
    # Same external_message_id on another channel/account is not a dup.
    assert other.duplicate is False
    assert other.employee_id == "emp-0002"
    assert other.session_id == "sess-0002"
