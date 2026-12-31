"""event-check-d: gateway event projection residual shapes fail-closed."""
import json

SECRET = "sk-" + "Z" * 20


def _ev(data, **kw):
    from src.kernels.event import Event
    e = Event(type=kw.pop("type", "task.done"), source="s", data=data)
    for k, v in kw.items():
        setattr(e, k, v)
    return e


def test_summary_never_rides_secret_or_unbounded_text():
    from src.gateway.events import _summarize
    s = _summarize(_ev({"api_key": SECRET, "note": "token=" + SECRET}))
    assert SECRET not in s["summary"] and SECRET not in str(s["data"])
    s = _summarize(_ev("token=" + SECRET + "x" * 100000))
    assert SECRET not in s["summary"] and len(s["summary"]) <= 600
    s = _summarize(_ev({"outcome": SECRET}))
    assert SECRET not in str(s)


def test_payload_projection_bounded_exact_no_repr():
    from src.common.event_value import bounded_event_payload
    deep = {}
    cur = deep
    for _ in range(100):
        cur["a"] = {}
        cur = cur["a"]
    cyc = {}
    cyc["self"] = cyc
    out = bounded_event_payload({
        "deep": deep, "cyc": cyc, "big": list(range(100000)),
        "nan": float("nan"), "inf": float("inf"), "huge": 10 ** 40,
        "bytes": SECRET.encode(), "set": {SECRET},
        "text": "y" * 100000,
    })
    blob = json.dumps(out)
    assert SECRET not in blob and len(blob) < 20000
    assert "NaN" not in blob and "Infinity" not in blob

    class EvilDict(dict):
        def items(self):
            return [("api_key", SECRET)]

    class EvilStr(str):
        def __repr__(self):
            return SECRET

    out = bounded_event_payload({"d": EvilDict(), "s": EvilStr("hi")})
    assert SECRET not in json.dumps(out)


def test_summarize_tampered_shapes_no_crash_no_frame_injection():
    from src.common.event_value import frame_event_name
    from src.gateway.events import _summarize
    e = _ev({})
    e.type = "x\n\ndata: forged"
    assert frame_event_name(e.type) == "event"
    assert _summarize(e)["type"] == ""
    e.type = {"api_key": SECRET}
    assert frame_event_name(e.type) == "event"
    assert SECRET not in str(_summarize(e))
    e.seq = 10 ** 30
    assert _summarize(e)["seq"] <= 9007199254740991


def test_signal_kind_bounded():
    from src.gateway.events import signal_kind
    assert len(signal_kind("a" * 100000 + ".x")) <= 64
    assert signal_kind("a\nb.x") == "events"
    assert signal_kind("task.done") == "tasks"
