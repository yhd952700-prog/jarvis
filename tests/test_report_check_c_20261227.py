"""Report-check-c guards: render inputs + verdict refill judged."""
import pytest

import src.dual_engine.data_report_judgement as drj
from src.data_ops.report_render import ReportError, render_report

SECRET = {"api_key": "SECRET123"}


def _fake(method, envelope, params):
    phase = params.get("phase")
    if phase == "space" and params.get("space_kind") != "ok":
        return {"action": "refuse_space"}
    if phase == "fmt":
        return {"action": "proceed", "fmt_class": params.get("fmt_class")}
    if phase == "csv_cells":
        return {"action": "csv_prefixes", "prefixes": [
            c in ("eq", "plus", "minus", "at", "tab", "cr")
            for c in params["classes"]]}
    if phase == "summary_column":
        cells = params["cells"]
        if cells and all(c["kind"] in ("int", "float") for c in cells):
            vals = [float(c["value"]) for c in cells]
            agg = lambda v: {"special": None, "value": v}
            return {"action": "summary", "summary": {
                "count": len(vals), "sum": agg(sum(vals)),
                "avg": agg(sum(vals) / len(vals)),
                "min": agg(min(vals)), "max": agg(max(vals))}}
        return {"action": "no_summary"}
    if phase == "title":
        return {"action": "use_default_title" if params["empty"]
                else "use_title"}
    return {"action": "proceed"}


@pytest.fixture(autouse=True)
def _judge(monkeypatch):
    monkeypatch.setattr(drj, "judge", _fake)


def _render(**over):
    kw = dict(space_id="s1", title="t", rows=[{"a": 1}],
              columns=["a"], fmt="markdown")
    kw.update(over)
    return render_report(**kw)


def test_container_inputs_never_ride_or_crash():
    out = _render(title=SECRET)
    assert "SECRET123" not in repr(out) and out["title"] == "报表"
    for over in ({"space_id": SECRET}, {"fmt": SECRET},
                 {"columns": [SECRET]}, {"space_id": "s1\n evil"},
                 {"columns": ["a\nb"]}, {"fmt": "pdf"}):
        with pytest.raises(ReportError) as exc:
            _render(**over)
        assert "SECRET123" not in str(exc.value)


def test_title_newline_folded_and_bounded():
    out = _render(title="t\n# injected")
    assert out["title"] == "t # injected"
    assert "\n# injected" not in out["content"]
    assert len(_render(title="x" * 100000)["title"]) <= 500


def test_verdict_nondict_and_source_container_neutral(monkeypatch):
    for verdict in ("garbage", {"action": "raise", "source": SECRET},
                    {"action": SECRET}):
        monkeypatch.setattr(drj, "judge",
                            lambda *a, v=verdict: v)
        with pytest.raises((ReportError, TypeError)) as exc:
            _render()
        assert "SECRET123" not in str(exc.value)


def test_fmt_class_verdict_garbage_fails_closed(monkeypatch):
    def judge(method, envelope, params):
        if params.get("phase") == "fmt":
            return {"action": "proceed", "fmt_class": SECRET}
        return _fake(method, envelope, params)
    monkeypatch.setattr(drj, "judge", judge)
    with pytest.raises((ReportError, TypeError)) as exc:
        _render()
    assert "SECRET123" not in str(exc.value)


def test_prefixes_verdict_shape_judged(monkeypatch):
    for prefixes in ([], "falsefalse", [True], [1, 0], None):
        def judge(method, envelope, params, p=prefixes):
            if params.get("phase") == "csv_cells":
                return {"action": "csv_prefixes", "prefixes": p}
            return _fake(method, envelope, params)
        monkeypatch.setattr(drj, "judge", judge)
        with pytest.raises((ReportError, TypeError)):
            _render(rows=[{"a": "=x"}], fmt="csv")


def test_summary_verdict_garbage_fails_closed(monkeypatch):
    bad = {"action": "summary", "summary": {
        "count": SECRET,
        "sum": {"special": None, "value": 1},
        "avg": {"special": None, "value": 1},
        "min": {"special": None, "value": 1},
        "max": {"special": None, "value": 1}}}
    def judge(method, envelope, params):
        if params.get("phase") == "summary_column":
            return bad
        return _fake(method, envelope, params)
    monkeypatch.setattr(drj, "judge", judge)
    with pytest.raises((ReportError, TypeError)) as exc:
        _render()
    assert "SECRET123" not in str(exc.value)


def test_valid_render_still_works():
    out = _render(rows=[{"a": 2}, {"a": 4}])
    assert out["summary"]["a"]["sum"] == 6.0
    out = _render(rows=[{"a": "=x"}], fmt="csv")
    assert "'=x" in out["content"]
