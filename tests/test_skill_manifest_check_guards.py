"""skill-manifest-check guards: dual wrapper shapes fail closed.

manifest a/b/c covered list files, install/startup shapes and the
gateway permission-manifest adapter; this batch covers the residual
dual-engine wrapper face. Container repr (sensitive fields) must
never ride space identity or error text, garbage must raise typed
contract errors, never raw Attribute/Type/KeyError.
"""
import pytest

from src.dual_engine.skill_manifest import (
    GLOBAL_SPACE,
    SkillManifestClient,
    SkillManifestContractError,
    SkillManifestRefusalError,
    build_request,
    envelope_space_id,
    sidecar_transport,
    unwrap_response,
)

SECRET = "SECRET-TOKEN-VALUE"


def test_envelope_space_garbage_refuses_not_repr_or_global():
    assert envelope_space_id(None) == GLOBAL_SPACE
    assert envelope_space_id("  ") == GLOBAL_SPACE
    assert envelope_space_id(" space-a ") == "space-a"
    for bad in ({"token": SECRET}, ["space-a"], 123, True, "a\r\nb"):
        with pytest.raises(SkillManifestContractError) as err:
            envelope_space_id(bad)
        assert SECRET not in str(err.value)


def test_build_request_method_params_space_judged():
    ok = build_request("normalize", "space-a", {"a": 1})
    assert ok == {"method": "normalize", "space_id": "space-a",
                  "params": {"a": 1}}
    for method, space, params in (
            ({"x": SECRET}, "s", None), (["normalize"], "s", None),
            ("bogus", "s", None), ("normalize", {"t": SECRET}, None),
            ("normalize", "s", [("a", 1)]), ("normalize", "s", "abc")):
        with pytest.raises(SkillManifestContractError) as err:
            build_request(method, space, params)
        assert SECRET not in str(err.value)


def test_unwrap_response_garbage_typed_no_repr():
    assert unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}
    for resp in ([], "x", None, {"ok": False, "error": "boom"},
                 {"ok": "true", "result": 1}):
        with pytest.raises(SkillManifestContractError):
            unwrap_response(resp)
    with pytest.raises(SkillManifestContractError) as err:
        unwrap_response({"ok": False, "error": {
            "name": {"token": SECRET}, "message": {"k": SECRET}}})
    assert SECRET not in str(err.value)
    with pytest.raises(SkillManifestRefusalError) as refusal:
        unwrap_response({"ok": False, "error": {
            "name": "SkillManifestCoreError", "reason": "bad_host",
            "message": "host refused"}})
    assert refusal.value.reason == "bad_host"


def test_refusal_error_container_fields_cleaned():
    err = SkillManifestRefusalError({"t": SECRET}, {"m": SECRET})
    assert SECRET not in str(err)
    assert SECRET not in str(err.reason)


def test_client_garbage_response_and_exc_no_repr():
    client = SkillManifestClient(lambda req: ["x"])
    with pytest.raises(SkillManifestContractError):
        client.call("normalize", "s")

    def boom(req):
        raise RuntimeError({"token": SECRET})
    with pytest.raises(Exception) as err:
        SkillManifestClient(boom).call("normalize", "s")
    assert SECRET not in str(err.value)


def test_sidecar_transport_garbage_faces():
    class Missing:
        def call(self, *a, **k):
            return {"nope": 1}
    class Listed:
        def call(self, *a, **k):
            return ["x"]
    class Good:
        def call(self, *a, **k):
            return {"outcome": {"verdict": 1}}
    req = {"space_id": "s", "method": "normalize", "params": {}}
    assert sidecar_transport(Good())(req) == {
        "ok": True, "result": {"verdict": 1}}
    for sidecar, request in ((Missing(), req), (Listed(), req),
                             (Good(), "abc"), (Good(), {}),
                             (Good(), {"space_id": {"t": SECRET},
                                       "method": "normalize"}),
                             (Good(), {"space_id": "s",
                                       "method": "normalize",
                                       "params": [("a", 1)]})):
        with pytest.raises(Exception) as err:
            sidecar_transport(sidecar)(request)
        assert SECRET not in str(err.value)
        assert not isinstance(err.value, (KeyError, AttributeError,
                                          TypeError))

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError({"token": SECRET})
    with pytest.raises(Exception) as err:
        sidecar_transport(Boom())(req)
    assert SECRET not in str(err.value)
