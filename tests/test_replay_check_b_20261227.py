"""replay-check-b: exact/secret/unbounded residual shapes."""
from src.automation.replay import ReplayStep, SessionReplay
from src.common import replay_value as r

SECRET = "sk-" + "A" * 40


class EqStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


class EvilDict(dict):
    def get(self, key, default=None):
        return "a" * 64


class EvilList(list):
    def __iter__(self):
        return iter(["x"] * 5000)


class EvilFloat(float):
    def __float__(self):
        return 1.0


class EvilInt(int):
    def __lt__(self, other):
        return True

    def __le__(self, other):
        return True


def _step(**kw):
    base = dict(step_no=1, action="a", target="t",
                target_ref_sha256=None, expected_focus_sha256=None,
                action_fingerprint="fp", reversibility=None,
                params={}, stages=(), outcomes=(), errors=(),
                result="pending", first_seen_at=0, last_seen_at=0)
    base.update(kw)
    return ReplayStep(**base)


def test_evil_eq_result_and_reversibility_never_count():
    assert r.judged_result(EqStr("banana")) == "pending"
    assert r.judged_result("executed") == "executed"
    assert r.judged_reversibility(EqStr("banana")) is None
    step = _step(result=EqStr("banana"),
                 reversibility=EqStr("banana"))
    assert step.result == "pending" and step.reversibility is None
    sess = SessionReplay("p", "sid", "c" * 64, True, 1, False,
                         steps=[step])
    state = sess.derive_state()
    assert state["executed"] == 0 and state["failed"] == 0
    assert state["pending"] == 1 and state["frozen"] is False


def test_evil_containers_and_hooks_never_judge():
    assert r.judged_sha256(EvilDict()) is None
    assert r.judged_sha256({"sha256": "a" * 64}) == "a" * 64
    assert r.judged_sha256(EqStr("a" * 64)) is None
    assert r.judged_str_tuple(EvilList()) == ()
    assert r.judged_history(EvilList()) == []
    assert r.clean_replay_params(EvilDict()) == {}
    assert r.judged_verdict_steps([EvilDict()], 5) == []
    assert r.judged_verdict_steps(
        [{"step": EvilInt(1), "index": EvilInt(99)}], 5) == []
    assert r.judged_verdict_steps(
        [{"step": 1, "index": 2}], 5) == [(1, 2)]
    assert r.judged_limit_or_none(EvilInt(5)) is None
    assert r.judged_limit_or_none(5) == 5


def test_metric_exact_and_giant_never_crashes():
    assert r.judged_metric_or_none(EvilFloat(float("inf"))) is None
    assert r.judged_metric_or_none(10 ** 400) is None
    assert r.judged_metric_or_none(1.5) == 1.5
    assert r.judged_metric_or_none(float("nan")) is None


def test_unbounded_history_errors_steps_capped():
    assert len(r.judged_history(list(range(100000)))) == 10000
    step = _step(errors=tuple(["b" * 64] * 5000))
    assert len(step.errors) == 256
    assert len(step.to_dict()["errors"]) == 256
    sess = SessionReplay("p", "sid", "c" * 64, True, 1, False,
                         steps=[_step()] * 20000)
    assert len(sess.steps) == 10000


def test_tampered_step_subclass_never_crashes_or_echoes():
    class EvilStep(ReplayStep):
        @property
        def result(self):
            raise RuntimeError(SECRET)

    evil = object.__new__(EvilStep)
    sess = SessionReplay("p", "sid", "c" * 64, True, 1, False,
                         steps=[evil, _step(result="executed")])
    assert len(sess.steps) == 1
    assert sess.derive_state()["executed"] == 1
    assert SECRET not in str(sess.to_dict())
