"""watch-check-b guard: dual watch/monitor contracts fail-closed."""
import pytest

from src.dual_engine import competitor_watch_judgement as cw
from src.dual_engine import opinion_monitor_judgement as om

MODULES = [
    (cw, cw.CompetitorWatchClient, cw.CompetitorWatchContractError,
     cw.CompetitorWatchRefusalError, "CompetitorWatchCoreError"),
    (om, om.OpinionMonitorClient, om.OpinionMonitorContractError,
     om.OpinionMonitorRefusalError, "OpinionMonitorCoreError"),
]
SECRET = {"token": "SECRET123"}


@pytest.mark.parametrize("m,Client,Contract,Refusal,core", MODULES)
def test_envelope_garbage_reads_global(m, Client, Contract, Refusal, core):
    assert m.envelope_space_id(SECRET) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    assert m.envelope_space_id("") == "global_legacy"


@pytest.mark.parametrize("m,Client,Contract,Refusal,core", MODULES)
def test_build_garbage_fail_closed_no_echo(m, Client, Contract, Refusal, core):
    method = next(iter(m.METHODS))
    with pytest.raises(Contract):
        m.build_request(["x"], "s1", {})
    with pytest.raises(Contract) as exc:
        m.build_request("evilSECRET", "s1", {})
    assert "evilSECRET" not in str(exc.value)
    with pytest.raises(Contract):
        m.build_request(method, "s1", "abc")
    req = m.build_request(method, "s1", {
        "api_key": "SECRET123", "phase": "url",
        "has_password": True, "refuse_credentials": False})
    assert "SECRET123" not in str(req)
    assert "api_key" not in req["params"]
    # boolean fact flags survive cleaning (not secrets)
    assert req["params"]["has_password"] is True
    assert req["params"]["refuse_credentials"] is False
    assert req["params"]["phase"] == "url"


@pytest.mark.parametrize("m,Client,Contract,Refusal,core", MODULES)
def test_unwrap_garbage_neutral(m, Client, Contract, Refusal, core):
    with pytest.raises(Contract):
        m.unwrap_response("junk")
    with pytest.raises(Contract) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(Refusal) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "nope", "message": "refused",
            "params": {"api_key": "SECRET123", "limit": 3}}})
    assert exc.value.reason == "nope"
    assert "SECRET123" not in str(exc.value.params)
    assert m.unwrap_response({"ok": True, "result": 7}) == 7


@pytest.mark.parametrize("m,Client,Contract,Refusal,core", MODULES)
def test_client_transport_garbage_no_echo(m, Client, Contract, Refusal, core):
    method = next(iter(m.METHODS))

    def boom(request):
        raise RuntimeError("SECRET123 boom")

    with pytest.raises(Exception) as exc:
        Client(boom).call(method, "s1", {})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(Exception) as exc:
        Client("not-callable").call(method, "s1", {})
    assert "not-callable" not in str(exc.value)


@pytest.mark.parametrize("m,Client,Contract,Refusal,core", MODULES)
def test_sidecar_garbage_zero_touch_and_malformed(m, Client, Contract,
                                                  Refusal, core):
    method = next(iter(m.METHODS))
    seen = []

    class Fake:
        def call(self, *args, **kwargs):
            seen.append((args, kwargs))
            return {"outcome": {"verdict": 1}}

    transport = m.sidecar_transport(Fake())
    with pytest.raises(Exception):
        transport({"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert seen == []
    out = transport({"space_id": "s1", "method": method,
                     "params": {"api_key": "SECRET123", "phase": "x"}})
    assert out == {"ok": True, "result": {"verdict": 1}}
    assert "SECRET123" not in str(seen)

    class Junk:
        def call(self, *args, **kwargs):
            return "junk"

    with pytest.raises(Exception):
        m.sidecar_transport(Junk())(
            {"space_id": "s1", "method": method, "params": {}})

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError("SECRET123 side")

    with pytest.raises(Exception) as exc:
        m.sidecar_transport(Boom())(
            {"space_id": "s1", "method": method, "params": {}})
    assert "SECRET123" not in str(exc.value)
