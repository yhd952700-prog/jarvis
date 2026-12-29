"""Freefall audit: consent before first frame, named recipients.

Learned (MIT, walidboulanouar/freefall): before any screen/voice
frame leaves, consent names every hosted recipient; a run naming
a service not yet accepted asks again.  Garbage consent or a new
recipient must never read as permission to send.
"""
from src.common.automation_value import judged_egress_consent


def test_accepted_recipients_may_send():
    assert judged_egress_consent(["openai"], ["openai"]) == "send"
    assert judged_egress_consent(
        ["openai", "google"], ["google"]) == "send"
    assert judged_egress_consent([], []) == "send"


def test_new_recipient_asks_again():
    assert judged_egress_consent(["openai"], ["anthropic"]) == "ask"
    assert judged_egress_consent(
        ["openai"], ["openai", "google"]) == "ask"
    assert judged_egress_consent([], ["openai"]) == "ask"


def test_garbage_never_sends():
    for bad in (None, True, 1, "openai", {}, [None], [1], [""],
                [" openai"], ["openai "], ["OPENAI"], ["openai\x00"],
                ["ｏｐｅｎａｉ"], [["openai"]]):
        assert judged_egress_consent(bad, ["openai"]) == "ask", bad
        assert judged_egress_consent(["openai"], bad) == "ask", bad


def test_duplicate_recipients_judged_once():
    assert judged_egress_consent(
        ["openai", "openai"], ["openai", "openai"]) == "send"
