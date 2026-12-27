"""Memory-check-b 20261227 guards: dual-engine memory contract shapes.

Residual faces: memory tool/cli/sleep + working-memory contracts
echoed container reprs (secrets included), crashed on unhashable
method / bare params / non-mapping response, error or sidecar
outcome, and echoed transport/sidecar exception raw text.
"""
import pytest

from src.dual_engine import (
    memory_cli_judgement as cli,
    memory_sleep as sleep,
    memory_tool_judgement as tool,
    working_memory as working,
)

MODULES = [tool, cli, sleep, working]
SECRET = "SECRET-token-xyz"


def _method(mod):
    return next(iter(mod.METHODS))


def _client(mod, transport):
    cls = [v for k, v in vars(mod).items() if k.endswith("Client")][0]
    return cls(transport)


@pytest.mark.parametrize("mod", MODULES)
def test_envelope_container_space_reads_global(mod):
    assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert mod.envelope_space_id("x" * 500) == "global_legacy"
    assert mod.envelope_space_id("space-1") == "space-1"


@pytest.mark.parametrize("mod", MODULES)
def test_build_request_garbage_fails_closed_no_echo(mod):
    with pytest.raises(Exception) as exc:
        mod.build_request(["x"], "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception):
        mod.build_request(_method(mod), "global_legacy", "abc")
    req = mod.build_request(
        _method(mod), "global_legacy", {"api_key": SECRET, "x": 1})
    assert req["params"] == {"x": 1}


@pytest.mark.parametrize("mod", MODULES)
def test_unwrap_garbage_neutral_no_echo(mod):
    for response in (
        ["x"],
        {"ok": False, "error": "boom"},
        {"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"api_key": SECRET}}},
    ):
        with pytest.raises(Exception) as exc:
            mod.unwrap_response(response)
        assert SECRET not in str(exc.value)
    assert mod.unwrap_response({"ok": True, "result": 7}) == 7


@pytest.mark.parametrize("mod", MODULES)
def test_transport_and_sidecar_no_echo_no_crash(mod):
    def bad(request):
        raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        _client(mod, bad).call(_method(mod), "global_legacy", {})
    assert SECRET not in str(exc.value)

    class Sidecar:
        def call(self, *args, **kwargs):
            return ["x"]

    with pytest.raises(Exception) as exc:
        mod.sidecar_transport(Sidecar())({
            "space_id": "global_legacy",
            "method": _method(mod), "params": {}})
    assert SECRET not in str(exc.value)

    class Exploding:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        mod.sidecar_transport(Exploding())({
            "space_id": {"api_key": SECRET},
            "method": _method(mod), "params": {}})
    assert SECRET not in str(exc.value)
