"""Broker check residual b guards (2026-12-28).

Probe-proven before fix: executor results carried shadow/synonym
credential keys (apiKey / padded access_token / authorization /
cookie / fullwidth token) verbatim into audit, split/encoded
secrets rode stdout/stderr, giant ints and -0.0 rode, 50k keys
rode unbounded, evil dict/str hooks crashed the cleaner, shadow
granted ids (../abc, %61bc, (abc), secret-shaped) passed, an
evil approval_id property crashed, and a policy decision with a
secret/bidi reason or secret correlation id (or an evil subclass)
was acted on.
"""
import pytest

from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.broker import HostCommandBroker
from src.ai.host_command.capability import (
    CapabilityCatalog, HostCommandCapability)
from src.ai.host_command.enablement import ENV_VAR, reload
from src.ai.host_command.harness import FakeExecutor
from src.ai.host_command.models import (
    DecisionOutcome, HostCommandDecision, HostCommandRequest)
from src.ai.host_command.policy import CapabilityBasedPolicy
from src.common.broker_value import (
    approval_request_id_or_none, executor_result_or_none,
    exit_code_or_none, granted_id_or_none, policy_decision_or_none)

SECRET = "sk-" + "1234567890abcdefghij"


@pytest.fixture(autouse=True)
def _gate(monkeypatch):
    monkeypatch.setenv(ENV_VAR, "true")
    reload()
    yield
    reload()


def test_executor_result_credential_keys_and_secret_text_never_ride():
    cleaned = executor_result_or_none({
        "api_key": "AKIAIOSFODNN7EXAMPLE",
        "apiKey": "x",
        " access_token ": "y",
        "authorization": "Bearer abc",
        "cookie": "s=1",
        "csrf_token": "z",
        "ＡＰＩ＿ＫＥＹ": "fw",
        "ｔｏｋｅｎ": "fw2",
        "approval_id": "a1",
        "stdout": f"key is {SECRET} done",
        "stderr": "s,k-1234567890abcdefghij",
        "note": "%73k-1234567890abcdefghij",
        "monkey": "banana",
        "exit_code": 0,
    })
    for key in ("api_key", "apiKey", " access_token ", "authorization",
                "cookie", "csrf_token", "ＡＰＩ＿ＫＥＹ", "ｔｏｋｅｎ",
                "approval_id"):
        assert key not in cleaned
    assert SECRET not in cleaned["stdout"]
    assert "1234567890abcdefghij" not in cleaned["stderr"]
    assert "1234567890abcdefghij" not in cleaned["note"]
    assert cleaned["monkey"] == "banana"
    assert cleaned["exit_code"] == 0


def test_executor_result_exact_types_bounds_and_consistency():
    class EvilDict(dict):
        def items(self):
            raise RuntimeError("boom")

    class EvilStr(str):
        def casefold(self):
            raise RuntimeError("boom")

    class EvilInt(int):
        pass

    assert executor_result_or_none(EvilDict(a=1)) is None
    cleaned = executor_result_or_none({
        EvilStr("stdout"): "hi",
        "big": 10 ** 400,
        "neg": -0.0,
        "n": EvilInt(5),
        "ok": True,
        "exit_code": 1,
        "EXIT_CODE": 7,
    })
    assert "stdout" not in cleaned
    assert cleaned["big"] is None
    assert cleaned["neg"] == 0.0
    assert str(cleaned["neg"]) != "-0.0"
    assert "n" not in cleaned
    # Shadow exit spelling never rides beside the judged one, and a
    # nonzero exit never reads ok.
    assert "EXIT_CODE" not in cleaned
    assert cleaned["exit_code"] == 1
    assert cleaned["ok"] is False
    assert exit_code_or_none(EvilInt(3)) is None
    many = executor_result_or_none(
        {f"k{i}": i for i in range(50000)})
    assert len(many) <= 257


def test_granted_and_request_ids_judged():
    class EvilEq:
        def __eq__(self, other):
            raise RuntimeError("boom")

    assert granted_id_or_none(EvilEq()) is None
    for bad in ("../abc", "%61bc", "(abc)", SECRET, "alice:ads.txt",
                "ＡＢＣ", " abc123 ", ""):
        assert granted_id_or_none(bad) is None, bad
    assert granted_id_or_none("approval-0123456789ab") == \
        "approval-0123456789ab"
    assert granted_id_or_none("abc123") == "abc123"

    class Boom:
        @property
        def approval_id(self):
            raise RuntimeError("boom")

    class SecretId:
        approval_id = SECRET

    class Good:
        approval_id = "new123"

    assert approval_request_id_or_none(Boom()) is None
    assert approval_request_id_or_none(SecretId()) is None
    assert approval_request_id_or_none(Good()) == "new123"


def test_policy_decision_secret_bidi_and_subclass_refused():
    req = HostCommandRequest(command="git status")
    good = HostCommandDecision(DecisionOutcome.ALLOW, "ok", req)
    assert policy_decision_or_none(good, req) is good
    for decision in (
            HostCommandDecision(
                DecisionOutcome.ALLOW, f"ok {SECRET}", req),
            HostCommandDecision(
                DecisionOutcome.ALLOW, "ok\u202egnp", req),
            HostCommandDecision(
                DecisionOutcome.ALLOW, "ok", req,
                correlation_id=SECRET),
            HostCommandDecision(
                DecisionOutcome.ALLOW, "ok", req,
                approval_id="../abc"),
    ):
        assert policy_decision_or_none(decision, req) is None

    class EvilDecision(HostCommandDecision):
        pass

    assert policy_decision_or_none(
        EvilDecision(DecisionOutcome.ALLOW, "ok", req), req) is None


def test_shadow_granted_id_never_executes():
    class Defer:
        def evaluate(self, req, cat):
            return HostCommandDecision(DecisionOutcome.DEFER, "defer", req)

    class Appr:
        def granted_id_for(self, req):
            return "../abc"

        def consume(self, gid):  # pragma: no cover - must not run
            raise AssertionError

        def request(self, req, reason):
            class R:
                approval_id = "new123"
            return R()

    cat = CapabilityCatalog()
    cat.register(HostCommandCapability(
        "git", program="git", arg_patterns=["*"]))
    ex = FakeExecutor()
    broker = HostCommandBroker(
        catalog=cat, policy=Defer(), approvals=Appr(), executor=ex,
        event_sink=lambda e, x: None)
    dec = broker.submit(HostCommandRequest(command="git status"))
    assert dec.outcome is DecisionOutcome.DEFER
    assert ex.calls == []
    # CapabilityBasedPolicy import kept for parity with first batch.
    assert CapabilityBasedPolicy is not None
    assert ApprovalInterface is not None
