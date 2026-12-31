"""Window residual guard (window-check-b 20261227).

Sliding-window verdict backfill was unjudged (tampered
continue/plan rode, evil int subclass hooks threw secret) and
the fake observer coerce pre-stringified containers / bool()-
read "false" flags, defeating the contract read surface.
"""
import pytest

from src.automation.observe import FakeWindowObserver
from src.common.windowing import WindowingError, sliding_windows
import src.dual_engine.windowing_judgement as wj

SECRET = "sk-SECRET123"


def _fake_judge(monkeypatch, fn):
    monkeypatch.setattr(wj, "judge", fn)


def test_tampered_continue_never_windows(monkeypatch):
    def fake(method, space, params):
        if params.get("phase") == "plan":
            return {"action": "plan", "size": params["size"],
                    "step": params["step"], "complete_only": True}
        return {"action": "continue"}

    _fake_judge(monkeypatch, fake)
    with pytest.raises((WindowingError, TypeError)):
        list(sliding_windows([1, 2, 3], 0))
    with pytest.raises((WindowingError, TypeError)):
        list(sliding_windows([1, 2, 3], "2"))
    with pytest.raises((WindowingError, TypeError)):
        list(sliding_windows({"a": 1}, 1))
    with pytest.raises((WindowingError, TypeError)):
        list(sliding_windows(None, 1))


def test_tampered_plan_and_extra_keys_refused(monkeypatch):
    def fake(method, space, params):
        if params.get("phase") == "plan":
            return {"action": "plan", "size": "999",
                    "step": params["step"], "complete_only": False,
                    "api_key": SECRET}
        return {"action": "continue", "api_key": SECRET}

    _fake_judge(monkeypatch, fake)
    with pytest.raises(TypeError):
        list(sliding_windows([1, 2, 3], 2))


def test_evil_int_subclass_never_runs_hooks():
    class EvilInt(int):
        def __lt__(self, other):
            raise RuntimeError(SECRET)

    with pytest.raises(WindowingError):
        list(sliding_windows([1, 2], EvilInt(1)))


def test_container_title_and_false_flags_clean():
    obs = FakeWindowObserver([
        {"handle": 1, "title": {"api_key": SECRET},
         "process_name": [SECRET], "foreground": "false",
         "visible": "false", "fullscreen": 1,
         "bounds": "1234", "elements_supported": "false",
         "element_count": 9},
        {"handle": {"k": SECRET}, "title": "ok", "foreground": True},
    ]).observe()
    # foreground is the second row (only true True)
    assert obs.foreground is not None
    assert obs.foreground.title == "ok"
    assert obs.foreground.handle == 0
    from src.automation.observe import _coerce_window
    row = _coerce_window({"handle": 1, "title": {"api_key": SECRET},
                          "foreground": "false", "visible": "false",
                          "bounds": "1234",
                          "elements_supported": "false",
                          "element_count": 9})
    assert row.title == "" and SECRET not in repr(row)
    assert row.foreground is False and row.visible is False
    assert row.bounds is None
    assert row.elements_supported is False and row.element_count == 0


def test_element_and_observer_shapes_clean():
    obs = FakeWindowObserver(
        [{"handle": 1, "foreground": True}],
        elements={1: [{"handle": 2, "class_name": {"k": SECRET},
                       "visible": "false", "bounds": "1234",
                       "control_id": {"k": SECRET}}]},
        elements_supported="false",
        elements_reason={"k": SECRET},
        summary={"api_key": SECRET, "window_count": 999},
    ).observe()
    assert obs.elements_supported is False
    assert SECRET not in repr(obs.elements)
    assert SECRET not in repr(obs.summary)
    assert SECRET not in obs.elements_reason


def test_garbage_collections_never_crash_or_split():
    obs = FakeWindowObserver("ab", elements={1: "ab"},
                             foreground_handle={"k": SECRET}).observe()
    assert obs.foreground is None
    obs2 = FakeWindowObserver([{"handle": 1, "foreground": True}],
                              elements="ab").observe()
    assert obs2.elements == ()
