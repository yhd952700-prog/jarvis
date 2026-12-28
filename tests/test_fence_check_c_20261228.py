"""Fence-check-c guards (20261228): residual fence shapes.

Fence a/b judged identity/token/stored rows and presentation/cache.
Residual: namespace/reserved/Windows/PUA executor identities beside
the bare identity, shadow-duplicate capabilities, correlation
split-secret/bidi riding (evil subclass crashing the pure judge),
install-status secret riding (evil dict crashing), failure-label
split-secret echo, evil-int last-token bypass, and fence_untrusted
role-impersonating labels / lone-surrogate text.
"""
import pytest

from src.common.fence_value import (
    capabilities_or_none,
    correlation_or_none,
    failure_label,
    identity_or_none,
    install_status_clean,
    last_token_or_sentinel,
    stored_capabilities,
)
from src.dual_engine.review_debate import fence_untrusted

SECRET = "sk-" + "A" * 40
SPLIT = "s.k-" + "A" * 40


def test_identity_namespace_reserved_alias_shadow_refused():
    for bad in ("agent:alice", "human/alice", "agent.alice", "null",
                "global_legacy", "__unassigned__", "CON", "con.txt",
                "alice.", "../alice", "alice\\bob", "alice:$DATA",
                "alice%3aads", "alice%5fbob", "\ue000alice",
                "alice\ue000", "\u0378alice", "\u0301alice",
                "\u0430lice", SPLIT):
        assert identity_or_none(bad) is None, bad
    # Fullwidth spelling is the one identity, never a second row.
    assert identity_or_none("ａｌｉｃｅ") == "alice"
    for good in ("alice", "exec-1", "w:1", "café", "中文执行器",
                 "console", "llama3:8b", "100% coverage"):
        assert identity_or_none(good) is not None, good


def test_capabilities_shadow_duplicates_one_grant():
    assert capabilities_or_none(
        ["admin", "ADMIN", "ａｄｍｉｎ", "read"]) == ("admin", "read")
    assert capabilities_or_none(["agent:admin"]) is None
    assert capabilities_or_none(["null"]) is None
    assert stored_capabilities(
        '["admin","ADMIN","ａｄｍｉｎ","read"]') == ("admin", "read")
    assert stored_capabilities('["agent:admin"]') == ()
    assert stored_capabilities("x" * 200000) == ()
    assert stored_capabilities('["shell"]') == ("shell",)


def test_correlation_secret_shadow_evil_refused():
    for bad in (SECRET, SPLIT, "corr\u202eabc", "\ue000corr",
                "corr\u2028x", "\u0301corr", "corr\ud800x"):
        assert correlation_or_none(bad) is None, repr(bad)

    class EvilStr(str):
        def strip(self, *a, **k):
            raise RuntimeError("hook")

    assert correlation_or_none(EvilStr("abc")) is None
    assert correlation_or_none("host_command.submit") == \
        "host_command.submit"
    assert correlation_or_none("corr-1") == "corr-1"


def test_install_status_and_failure_label_no_secret_shadow():
    status = install_status_clean({
        "attached": True, "error": SECRET + " \u202e\ue000",
        "failed_at": 99999999999, "attached_at": -0.0})
    assert status["error"] is None
    assert status["failed_at"] is None
    assert status["attached_at"] == 0.0
    assert str(status["attached_at"]) == "0.0"

    class EvilDict(dict):
        def get(self, *a, **k):
            raise RuntimeError("get hook")

    assert install_status_clean(EvilDict(attached=True))["attached"] \
        is False
    label = failure_label(ValueError(SPLIT + " \u202e\ue000 tail"))
    assert SPLIT not in label and "\u202e" not in label
    assert failure_label(ValueError("plain reason")) == \
        "ValueError: plain reason"


def test_last_token_evil_int_and_fence_role_labels():
    class EvilInt(int):
        def __le__(self, other):
            return True

        def __ge__(self, other):
            return True

    assert last_token_or_sentinel(EvilInt(10 ** 30)) == -2
    assert last_token_or_sentinel(-1) == -1
    assert last_token_or_sentinel(5) == 5
    for label in ("system", "user", "assistant", "tool",
                  "developer", "instructions"):
        with pytest.raises(ValueError):
            fence_untrusted("hi", label=label)
    with pytest.raises(ValueError):
        fence_untrusted("bad\ud800surrogate")
    assert "candidate-1" in fence_untrusted("hi", label="candidate-1")
