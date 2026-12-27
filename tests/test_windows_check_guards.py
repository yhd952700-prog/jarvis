"""windows-check 2026-12-26 guards: observer backend shape,
locator/payload shape, BGRA shape, allowed-apps + input shape."""
import pytest

from src.automation.contracts import AutomationError, TargetScope
from src.automation.windows_observer import WindowsObserver
from src.computer.backends.windows import (
    WindowsComputerBackend, _bgra_to_png, _bounds_dict, element_locator,
    foreground_elements_payload, locate_element,
)


class Fake:
    available = True
    unavailable_reason = ""

    def __init__(self, **kw):
        self.kw = kw

    def enum_windows(self):
        return self.kw.get("handles", [1, 2])

    def foreground_window(self):
        return self.kw.get("fg", 1)

    def window_title(self, h):
        return self.kw.get("title", "T")

    def window_pid(self, h):
        return self.kw.get("pid", 10)

    def window_rect(self, h):
        return self.kw.get("rect", (0, 0, 100, 100))

    def monitor_rect(self, h):
        return self.kw.get("mon", (0, 0, 100, 100))

    def is_visible(self, h):
        return self.kw.get("vis", True)

    def is_minimized(self, h):
        return self.kw.get("min", False)

    def enum_children(self, h):
        return self.kw.get("children", [11])

    def class_name(self, h):
        return self.kw.get("cls", "Button")

    def control_id(self, h):
        return self.kw.get("cid", 5)

    def is_enabled(self, h):
        return self.kw.get("en", True)

    def process_info(self, pid):
        return self.kw.get("proc", ("app.exe", "C:/app.exe", ""))


def test_observer_availability_and_scope_judged():
    fake = Fake()
    fake.available = "false"
    fake.unavailable_reason = {"token": "SECRET"}
    with pytest.raises(AutomationError) as exc:
        WindowsObserver(backend=fake).observe()
    assert "SECRET" not in str(exc.value)
    with pytest.raises(AutomationError):
        WindowsObserver(backend=Fake()).observe("banana")
    obs = WindowsObserver(backend=Fake()).observe(
        TargetScope.SCREEN, include_elements="false")
    assert obs.elements == ()
    assert WindowsObserver(backend=Fake(fg=-5)).observe().foreground is None
    assert WindowsObserver(backend=Fake(fg=True)).observe().foreground is None


def test_observer_handle_lists_judged():
    with pytest.raises(AutomationError):
        WindowsObserver(backend=Fake(handles="123")).observe(
            TargetScope.SCREEN)
    obs = WindowsObserver(
        backend=Fake(handles=[1, ["x"], 2.9, True, 2, 2])).observe(
            TargetScope.SCREEN)
    assert [w.handle for w in obs.windows] == [1, 2]
    assert obs.summary["window_read_errors"] >= 3
    obs = WindowsObserver(backend=Fake(children="11")).observe()
    assert obs.elements == () and obs.elements_supported is False
    obs = WindowsObserver(
        backend=Fake(children=[["x"], 11.5, True, 11])).observe()
    assert [e.handle for e in obs.elements] == [11]


def test_observer_fields_never_repr_ride():
    obs = WindowsObserver(backend=Fake(
        title={"token": "SECRET"}, pid=True,
        proc=({"t": "S"}, ["x"], {"e": 1}), vis="false")).observe()
    fg = obs.foreground
    assert fg.title == "" and "SECRET" not in repr(obs.to_dict())
    assert fg.pid is None and fg.process_name == ""
    assert fg.executable_path == "" and fg.visible is False
    obs = WindowsObserver(backend=Fake(
        cls={"t": "S"}, cid=True, en="false")).observe()
    el = obs.elements[0]
    assert el.class_name == "" and el.control_id is None
    assert el.enabled is False


def test_observer_rect_arity_and_shape_judged():
    for rect in ((0, 0), (0, 0, 100), (0.9, 0, 100, 100),
                 (True, 0, 100, 100), "rect", None):
        fg = WindowsObserver(backend=Fake(rect=rect)).observe().foreground
        assert fg.bounds is None and fg.fullscreen is False
        assert fg.fullscreen_error == "bounds_unavailable"
    fg = WindowsObserver(backend=Fake(mon=(0, 0))).observe().foreground
    assert fg.fullscreen is False
    assert fg.fullscreen_error == "monitor_rect_unavailable"


def test_locator_and_payload_shape_judged():
    class Rect:
        left, top, right, bottom = 0.9, 0, 100, 50

    assert _bounds_dict(Rect()) is None

    class Exploding:
        @property
        def left(self):
            raise RuntimeError("boom SECRET")

    assert _bounds_dict(Exploding()) is None

    class Child:
        BoundingRectangle = type("R", (), {
            "left": 0, "top": 0, "right": 100, "bottom": 50})()
        ControlTypeName = {"t": "SECRET"}
        AutomationId = ["x"]
        IsOffscreen = "false"

    loc = element_locator(Child(), True)
    assert loc["control_type"] == "" and loc["automation_id"] == ""
    assert loc["offscreen"] is True and loc["index"] == -1
    assert "SECRET" not in repr(loc)

    class Ctrl:
        def GetChildren(self):
            return "abc"

    payload = foreground_elements_payload(Ctrl())
    assert payload["supported"] is False and payload["count"] == 0
    assert locate_element(
        [{"center": {"x": 1, "y": 1}, "offscreen": "false",
          "automation_id": "a"}], automation_id="a") is None
    assert locate_element(
        [{"center": {"x": True, "y": 1}, "offscreen": False,
          "index": True}], index=1) is None
    assert locate_element("abc") is None
    assert locate_element(
        [{"center": {"x": 1, "y": 2}, "offscreen": False,
          "automation_id": "a", "index": 0}],
        automation_id="a", index=0) is not None


def test_bgra_and_input_shape_judged_before_platform():
    assert _bgra_to_png(b"\x00" * 4, 1, 1)[:8] == b"\x89PNG\r\n\x1a\n"
    for raw, w, h in ((b"\x00" * 4, True, 1), (b"\x00" * 16, 2.0, 2),
                      ("xxxx", 1, 1), (b"\x00" * 4, 0, 1),
                      (b"\x00" * 4, 100000, 100000)):
        with pytest.raises(ValueError):
            _bgra_to_png(raw, w, h)
    backend = WindowsComputerBackend()
    for call in (lambda: backend.mouse_click(1.5, 2),
                 lambda: backend.mouse_click(1, 2, button="middle"),
                 lambda: backend.mouse_click(1, 2, button=["left"]),
                 lambda: backend.mouse_move(True, 2),
                 lambda: backend.mouse_scroll(0, "5"),
                 lambda: backend.key_press("ab"),
                 lambda: backend.key_press(["ctrl", "toolongkey"]),
                 lambda: backend.key_press([{"k": 1}]),
                 lambda: backend.key_text(["a"]),
                 lambda: backend.key_text("a\ud800b")):
        with pytest.raises(ValueError):
            call()


def test_allowed_apps_shape_judged():
    backend = WindowsComputerBackend(allowed_apps={
        "calc": {"exe": "calc.exe", "label": "计算器"}})
    assert backend._allowed_apps["calc"]["exe"] == "calc.exe"
    for bad in ({"x": "evil"}, {"x": {"exe": "C:/evil.exe", "label": "x"}},
                {"x": {"exe": "../evil.exe", "label": "x"}},
                {"x": {"exe": "evil.bat", "label": "x"}},
                {"x": {"exe": "ok.exe", "label": {"t": 1}}},
                {"": {"exe": "ok.exe", "label": "x"}}, "notepad"):
        with pytest.raises(ValueError):
            WindowsComputerBackend(allowed_apps=bad)
