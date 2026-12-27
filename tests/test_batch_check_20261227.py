"""batch-check 20261227: image batch adapter envelope judgement."""
from __future__ import annotations

import pytest

from src.dual_engine.image_batch_judgement import (
    GLOBAL_SPACE,
    ImageBatchClient,
    ImageBatchContractError,
    ImageBatchRefusalError,
    build_request,
    envelope_space_id,
    sidecar_transport,
    unwrap_response,
)

SECRET = {"api_key": "SECRET123"}


def test_envelope_garbage_reads_global():
    assert envelope_space_id(SECRET) == GLOBAL_SPACE
    assert envelope_space_id("x" * 100000) == GLOBAL_SPACE
    assert envelope_space_id(" space-a ") == "space-a"
    assert envelope_space_id("") == GLOBAL_SPACE


def test_build_request_judged():
    req = build_request("image_batch", "space-a",
                        {"phase": "preflight", **SECRET})
    assert req == {"method": "image_batch", "space_id": "space-a",
                   "params": {"phase": "preflight"}}
    with pytest.raises(ImageBatchContractError) as exc:
        build_request(["image_batch"], "space-a", {})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ImageBatchContractError) as exc:
        build_request(f"evil{SECRET}", "space-a", {})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ImageBatchContractError):
        build_request("image_batch", "space-a", "abc")
    with pytest.raises(Exception):
        build_request("image_batch", SECRET, {})


def test_unwrap_judged():
    assert unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}
    with pytest.raises(ImageBatchContractError):
        unwrap_response("nope")
    with pytest.raises(ImageBatchContractError) as exc:
        unwrap_response({"ok": False, "error": f"boom {SECRET}"})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ImageBatchContractError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET}})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ImageBatchRefusalError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": "ImageBatchCoreError", "reason": "bad_format",
            "message": "refused", "params": dict(SECRET)}})
    assert exc.value.reason == "bad_format"
    assert exc.value.params == {}


def test_client_transport_neutral():
    def boom(request):
        raise RuntimeError(f"down {SECRET}")

    with pytest.raises(Exception) as exc:
        ImageBatchClient(boom).call("image_batch", "space-a", {})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ImageBatchContractError):
        ImageBatchClient(lambda r: "x").call(
            "image_batch", "space-a", {})


def test_sidecar_judged_zero_touch_on_garbage():
    touched = []

    class Side:
        def call(self, *args, **kwargs):
            touched.append(args)
            return {"outcome": {"ok": 1}}

    transport = sidecar_transport(Side())
    out = transport({"method": "image_batch", "space_id": "space-a",
                     "params": {"phase": "preflight", **SECRET}})
    assert out == {"ok": True, "result": {"ok": 1}}
    assert "SECRET" not in repr(touched)
    touched.clear()
    with pytest.raises(Exception):
        transport({"method": ["x"], "space_id": SECRET,
                   "params": "abc"})
    assert touched == []


def test_sidecar_malformed_and_exception_neutral():
    class BadOutcome:
        def call(self, *args, **kwargs):
            return "notdict"

    with pytest.raises(Exception):
        sidecar_transport(BadOutcome())(
            {"method": "image_batch", "space_id": "space-a",
             "params": {}})

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError(f"x {SECRET}")

    with pytest.raises(Exception) as exc:
        sidecar_transport(Boom())(
            {"method": "image_batch", "space_id": "space-a",
             "params": {}})
    assert "SECRET" not in str(exc.value)
