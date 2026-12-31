"""chunk-check 2026-12-27: dual-engine batch chunking adapter
envelope/build/unwrap/client/sidecar/judge judgement."""
import pytest

from src.dual_engine.chunking_judgement import (
    ChunkingClient,
    ChunkingContractError,
    ChunkingRefusalError,
    build_request,
    envelope_space_id,
    judge,
    sidecar_transport,
    unwrap_response,
)
from src.dual_engine.computer import (
    MissingSpaceError,
    SidecarUnavailableError,
)

SECRET = "sk-secret123"


def test_envelope_space_judged():
    assert envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert envelope_space_id("x" * 100000) == "global_legacy"
    assert envelope_space_id("s1") == "s1"
    assert envelope_space_id(None) == "global_legacy"


def test_build_request_judged():
    with pytest.raises(ChunkingContractError) as exc:
        build_request(["chunking"], "s1", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(ChunkingContractError) as exc:
        build_request("evil-" + SECRET, "s1", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(ChunkingContractError):
        build_request("chunking", "s1", "abc")
    req = build_request("chunking", "s1",
                        {"api_key": SECRET, "size": "2"})
    assert req["params"] == {"size": "2"}
    with pytest.raises(MissingSpaceError):
        build_request("chunking", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        build_request("chunking", {"api_key": SECRET}, {})


def test_unwrap_judged():
    with pytest.raises(ChunkingContractError):
        unwrap_response("nope")
    with pytest.raises(ChunkingContractError) as exc:
        unwrap_response({"ok": False, "error": "boom " + SECRET})
    assert SECRET not in str(exc.value)
    with pytest.raises(ChunkingContractError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"token": SECRET}}})
    assert SECRET not in str(exc.value)
    with pytest.raises(ChunkingRefusalError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": "ChunkingCoreError", "reason": "bad_size",
            "message": "m", "params": {"api_key": SECRET}}})
    assert exc.value.reason == "bad_size"
    assert SECRET not in repr(exc.value.params)
    assert unwrap_response({"ok": True, "result": 1}) == 1


def test_client_transport_no_echo():
    def bad(req):
        raise RuntimeError("down " + SECRET)
    with pytest.raises(SidecarUnavailableError) as exc:
        ChunkingClient(bad).call("chunking", "s1", {})
    assert SECRET not in str(exc.value)


def test_sidecar_judged_zero_touch():
    touched = []

    class Side:
        def call(self, *a, **k):
            touched.append(a)
            return {"outcome": {"ok": 1}}

    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(Side())(
            {"space_id": {"api_key": SECRET},
             "method": "chunking", "params": {}})
    assert touched == []

    class Side2:
        def call(self, *a, **k):
            raise RuntimeError("boom " + SECRET)

    with pytest.raises(SidecarUnavailableError) as exc:
        sidecar_transport(Side2())(
            {"space_id": "s1", "method": "chunking", "params": {}})
    assert SECRET not in str(exc.value)

    class Side3:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(Side3())(
            {"space_id": "s1", "method": "chunking", "params": {}})

    class Side4:
        def call(self, *a, **k):
            raise RuntimeError(
                "ChunkingCoreError[bad_size]: size bad")

    out = sidecar_transport(Side4())(
        {"space_id": "s1", "method": "chunking", "params": {}})
    assert out["error"]["reason"] == "bad_size"


def test_judge_params_judged():
    with pytest.raises(ChunkingContractError):
        judge("chunking", "s1", "abc")
