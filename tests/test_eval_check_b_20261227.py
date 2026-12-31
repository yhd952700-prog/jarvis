"""eval-check-b 20261227 guard: llm-eval verdict backfill
(validate/finalize/require_space/record_fields) judged exact
shape + fact consistency, fail-closed neutral, no echo."""
import os
import sqlite3

import pytest

from src.evaluation import llm_eval as E

SECRET = {"api_key": "SECRET"}
OK_V = {"error": None, "code": None, "metric_match": 0}
OK_F = {"error": None, "code": None, "use_name": True}


class _Res:
    value = 1.0
    name = "n"
    reason = "r"


class _M:
    def __init__(self, **kw):
        pass

    def score(self, **kw):
        return _Res()


@pytest.fixture(autouse=True)
def fake_metric(monkeypatch):
    monkeypatch.setattr(
        E, "_import_metric_classes",
        lambda errors: ((_M,) * 5, None, False))


def _judge(monkeypatch, verdicts):
    from src.dual_engine import llm_eval_judgement as contract
    seq = iter(verdicts)
    monkeypatch.setattr(
        contract, "judge", lambda m, s, p: next(seq))


def _score(monkeypatch, verdicts):
    _judge(monkeypatch, verdicts)
    return E.score_local("equals", "x", reference="x")


def test_baseline_and_typed_refusals(monkeypatch):
    out = _score(monkeypatch, [dict(OK_V), dict(OK_F)])
    assert out["value"] == 1.0 and out["name"] == "n"
    with pytest.raises(E.LlmEvalError):
        _score(monkeypatch, [
            {"error": None, "code": "unsupported_metric"}])
    with pytest.raises(E.LlmEvalError):
        _score(monkeypatch, [dict(OK_V),
                             {"error": None, "code": "negated_match"}])


def test_validate_verdict_judged(monkeypatch):
    bad = [
        "junk", None, [], dict(OK_V, metric_match=-1),
        dict(OK_V, metric_match=99), dict(OK_V, metric_match=True),
        dict(OK_V, metric_match="0"), dict(OK_V, metric_match=1),
        dict(OK_V, metric_match=SECRET), dict(OK_V, **SECRET),
        {"error": "nope", "code": None},
        {"error": SECRET, "code": None},
        {"error": None, "code": SECRET},
        {"error": None, "code": "weird SECRET"},
        {"error": "metric_error", "code": "unsupported_metric"},
        {"code": None, "metric_match": 0},
    ]
    for verdict in bad:
        with pytest.raises(E.LlmEvalError) as e:
            _score(monkeypatch, [verdict, dict(OK_F)])
        assert "SECRET" not in str(e.value)


def test_finalize_verdict_judged(monkeypatch):
    bad = [
        "junk", None, dict(OK_F, use_name="false"),
        dict(OK_F, use_name=1), dict(OK_F, use_name=False),
        {"error": None, "code": None},
        {"error": None, "code": "weird SECRET"},
        {"error": None, "code": "score_failed"},
        {"error": "nope", "code": None},
        dict(OK_F, **SECRET),
    ]
    for verdict in bad:
        with pytest.raises(E.LlmEvalError) as e:
            _score(monkeypatch, [dict(OK_V), verdict])
        assert "SECRET" not in str(e.value)


def test_record_verdicts_judged(monkeypatch, tmp_path):
    def conn():
        c = sqlite3.connect(os.path.join(tmp_path, "t.db"))
        c.row_factory = sqlite3.Row
        c.executescript(E._SCHEMA)
        return c

    monkeypatch.setattr(E, "_connect", conn)
    ok_r = {"error": None, "code": None}
    ok_c = {"error": None, "code": None, "cuts": [128, 0, 0]}
    _judge(monkeypatch, [dict(ok_r), dict(OK_V), dict(OK_F),
                         dict(ok_c)])
    out = E.record_score(space_id="sp", metric="equals",
                         output="x", reference="x",
                         dataset="d" * 200)
    assert out["id"] == 1
    bad_cuts = [
        [100000, 0, 0], [-5, 0, 0], "abc", [128], [128, 0, 0, 0],
        [True, 0, 0], [127, 0, 0], SECRET,
    ]
    for cuts in bad_cuts:
        _judge(monkeypatch, [dict(ok_r), dict(OK_V), dict(OK_F),
                             {"error": None, "code": None,
                              "cuts": cuts}])
        with pytest.raises(E.LlmEvalError):
            E.record_score(space_id="sp", metric="equals",
                           output="x", reference="x",
                           dataset="d" * 200)
    for verdict in ["junk", {"error": None, "code": "weird"},
                    {"error": "nope", "code": None}]:
        _judge(monkeypatch, [verdict])
        with pytest.raises(E.LlmEvalError):
            E.record_score(space_id="sp", metric="equals",
                           output="x", reference="x")
