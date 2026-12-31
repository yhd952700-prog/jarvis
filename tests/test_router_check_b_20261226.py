"""Router-check 续批 b guards (20261226). docs/ROUTER-CHECK-20261226.md"""
import pytest

from src.integrations.openclaw.channel_envelope import (
    ChannelRouter, LockMismatchError, NormalizedInbound, OutboundEnvelope,
    check_reply_lock,
)


def _bound():
    r = ChannelRouter()
    r.bind_route(channel_id=" tg ", channel_account_id="a",
                 external_sender_key="u", employee_id="e", session_id="s",
                 conversation_id=" g ", space_id=" sp ")
    return r


def test_route_identity_not_repr():
    r = ChannelRouter()
    for bad in (["g"], {"x": 1}, 42, "a\nb"):
        with pytest.raises(ValueError):
            r.bind_route(channel_id="tg", channel_account_id="a",
                         external_sender_key="u", employee_id="e",
                         session_id="s", conversation_id=bad)
        with pytest.raises(ValueError):
            r.bind_route(channel_id="tg", channel_account_id="a",
                         external_sender_key="u", employee_id="e",
                         session_id="s", space_id=bad)
    n = _bound().normalize_inbound(
        channel_id="tg", channel_account_id="a", external_message_id="m",
        external_sender_key="u", text="hi", conversation_id="g")
    assert n.space_id == "sp" and n.conversation_id == "g"


def test_dedupe_keys_judged_same_surface():
    r = _bound()
    r.normalize_inbound(channel_id="tg", channel_account_id="a",
                        external_message_id=" m1 ", external_sender_key="u",
                        text="hi", conversation_id="g")
    assert r.complete_inbound(" tg ", " a ", "m1") is True
    assert r.release_inbound(["tg"], "a", "m1") is False
    assert r.complete_inbound(None, "a", "m1") is False
    # seed warmup: whitespace key aligns, garbage identity refused
    r.seed_completed(" tg ", "a", " m2 ", employee_id="e", session_id="s")
    dup = r.normalize_inbound(channel_id="tg", channel_account_id="a",
                              external_message_id="m2",
                              external_sender_key="u", text="hi",
                              conversation_id="g")
    assert dup.duplicate is True
    with pytest.raises(ValueError):
        r.seed_completed("tg", "a", "m3", employee_id=["e"], session_id="s")
    with pytest.raises(ValueError):
        r.seed_completed("tg", "a", "m3", employee_id="e", session_id="s",
                         completed_at="banana")
    with pytest.raises(ValueError):
        r.seed_completed("tg", "a", "m3", employee_id="e", session_id="s",
                         ttl_seconds=float("inf"))


def test_attachments_metadata_ttl_shapes():
    r = _bound()
    n = r.normalize_inbound(channel_id="tg", channel_account_id="a",
                            external_message_id="m1", external_sender_key="u",
                            text="hi", conversation_id="g",
                            attachment_refs="file1")
    assert n.attachment_refs == ("file1",)
    for bad in ([123], [["x"]], {"f": 1}, 42):
        with pytest.raises(ValueError):
            r.normalize_inbound(channel_id="tg", channel_account_id="a",
                                external_message_id="m2",
                                external_sender_key="u", text="hi",
                                conversation_id="g", attachment_refs=bad)
    with pytest.raises(ValueError):
        r.normalize_inbound(channel_id="tg", channel_account_id="a",
                            external_message_id="m2", external_sender_key="u",
                            text="hi", conversation_id="g",
                            metadata="api_key=1")
    with pytest.raises(ValueError):
        r.normalize_inbound(channel_id="tg", channel_account_id="a",
                            external_message_id="m2", external_sender_key="u",
                            text="hi", conversation_id="g",
                            metadata={("api_key",): "x"})
    for bad_ttl in (float("nan"), float("inf"), -1, "60", True):
        with pytest.raises(ValueError):
            r.normalize_inbound(channel_id="tg", channel_account_id="a",
                                external_message_id="m2",
                                external_sender_key="u", text="hi",
                                conversation_id="g", ttl_seconds=bad_ttl)
    with pytest.raises(ValueError):
        r.normalize_inbound(channel_id="tg", channel_account_id="a",
                            external_message_id="m2", external_sender_key="u",
                            text="hi", conversation_id="g", now="banana")
    out = r.build_outbound(employee_id="e", session_id="s", request_id="r",
                           channel_id="tg", text="", attachment_refs="f1")
    assert out.attachment_refs == ("f1",)


def test_max_seen_and_direct_construction():
    for bad in ("banana", 1.5, True, float("nan"), None):
        with pytest.raises(ValueError):
            ChannelRouter(max_seen=bad)
    assert ChannelRouter(max_seen=0).max_seen == 0
    with pytest.raises(ValueError):
        NormalizedInbound(employee_id=["e"], session_id="s", request_id="r",
                          channel_id="tg", external_message_id="m", text="hi")
    with pytest.raises(ValueError):
        NormalizedInbound(employee_id="e", session_id="s", request_id="r",
                          channel_id="tg", external_message_id="m", text="hi",
                          attachment_refs="ab", duplicate="false")
    n = NormalizedInbound(employee_id=" e ", session_id="s", request_id="r",
                          channel_id="tg", external_message_id="m", text=" hi ",
                          attachment_refs="ab")
    assert n.employee_id == "e" and n.text == "hi"
    assert n.attachment_refs == ("ab",)
    with pytest.raises(ValueError):
        OutboundEnvelope(employee_id="e", session_id="s", request_id="r",
                         channel_id="tg", text=123)


def test_delivery_and_reply_lock_shapes():
    r = ChannelRouter()
    assert r.record_delivery(" r1 ", "submitted") == "submitted"
    assert r.delivery_status("r1") == "submitted"
    assert r.delivery_status(["r1"]) == "unknown"
    with pytest.raises(ValueError):
        r.record_delivery("r2", ["submitted"])
    with pytest.raises(ValueError):
        r.record_delivery(["r2"], "submitted")
    check_reply_lock(("e", "s", "r"), (" e ", "s", "r"))
    with pytest.raises(LockMismatchError):
        check_reply_lock("esr", ("e", "s", "r"))
    with pytest.raises(LockMismatchError):
        check_reply_lock(None, ("e", "s", "r"))
    with pytest.raises(LockMismatchError) as exc:
        check_reply_lock((["e"], "s", "r"), ("e", "s", "r"))
    assert "['e']" not in str(exc.value)
