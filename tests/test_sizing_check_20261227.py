"""sizing-check guards: sizing-estimate contract residual fail-closed."""
import pytest

from src.dual_engine import sizing_estimate as c
from src.dual_engine.computer import MissingSpaceError

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    assert c.envelope_space_id(SECRET) == "global_legacy"
    assert c.envelope_space_id("x" * 100000) == "global_legacy"
    assert c.envelope_space_id(" space-a ") == "space-a"
    with pytest.raises(c.SizingEstimateContractError):
        c.build_request(["estimate"], "global_legacy", {})
    with pytest.raises(c.SizingEstimateContractError) as ei:
        c.build_request("evil" + str(SECRET), "global_legacy", {})
    assert "SECRET123" not in str(ei.value)
    with pytest.raises(c.SizingEstimateContractError):
        c.build_request("estimate", "global_legacy", "abc")
    req = c.build_request("estimate", "global_legacy", dict(SECRET))
    assert "api_key" not in req["params"]
    with pytest.raises(MissingSpaceError):
        c.build_request("estimate", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        c.build_request("estimate", "", {})


def test_unwrap_judged():
    with pytest.raises(c.SizingEstimateContractError):
        c.unwrap_response(["x"])
    with pytest.raises(c.SizingEstimateContractError) as ei:
        c.unwrap_response({"ok": False,
                           "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(ei.value)
    with pytest.raises(c.SizingEstimateContractError):
        c.unwrap_response({"ok": False, "error": "x"})
    with pytest.raises(c.SizingEstimateRefusalError) as ei:
        c.unwrap_response({"ok": False, "error": {
            "name": "SizingEstimateCoreError", "reason": "bad_input",
            "message": "events_per_day must be positive"}})
    assert ei.value.reason == "bad_input"
    assert c.unwrap_response({"ok": True, "result": 1}) == 1


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError("down SECRET123")

    with pytest.raises(Exception) as ei:
        c.SizingEstimateClient(boom).call("estimate", "global_legacy", {})
    assert "SECRET123" not in str(ei.value)

    class Fake:
        def __init__(self, out=None, exc=None):
            self.out, self.exc, self.seen = out, exc, None

        def call(self, *a, **k):
            self.seen = (a, k)
            if self.exc:
                raise self.exc
            return self.out

    fake = Fake(out={"outcome": 1})
    with pytest.raises(Exception):
        c.sidecar_transport(fake)({"space_id": str(SECRET),
                                   "method": "estimate", "params": {}})
    assert fake.seen is None  # garbage zero sidecar touch
    fake = Fake(out=["x"])
    with pytest.raises(Exception):
        c.sidecar_transport(fake)({"space_id": "global_legacy",
                                   "method": "estimate", "params": {}})
    fake = Fake(exc=RuntimeError("down SECRET123"))
    with pytest.raises(Exception) as ei:
        c.sidecar_transport(fake)({"space_id": "global_legacy",
                                   "method": "estimate", "params": {}})
    assert "SECRET123" not in str(ei.value)


def test_estimate_outcome_judged(monkeypatch):
    import src.benchmarks.sizing as sz
    import src.dual_engine.sizing_estimate as contract

    class FakeClient:
        def __init__(self, r):
            self.r = r

        def call(self, *a):
            return self.r

    good = {"total_events": 10, "storage_bytes": 20,
            "storage_bytes_with_overhead": 30,
            "sustained_events_per_sec": 1.5,
            "usable_ceiling_events_per_sec": 2.5,
            "single_writer_bottleneck": True}
    monkeypatch.setattr(contract, "default_client",
                        lambda: FakeClient(good))
    out = sz.estimate_sizing(1000, 30, 512, 5000)
    assert out["total_events"] == 10.0
    assert out["single_writer_bottleneck"] is True
    for bad in (["x"], {}, {**good, "total_events": -5},
                {**good, "storage_bytes": True},
                {**good, "sustained_events_per_sec": float("inf")},
                {**good, "single_writer_bottleneck": "false"}):
        monkeypatch.setattr(contract, "default_client",
                            lambda bad=bad: FakeClient(bad))
        with pytest.raises(ValueError):
            sz.estimate_sizing(1000, 30, 512, 5000)
