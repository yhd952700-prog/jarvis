"""avatar-check 2026-12-27 guard: dual-engine avatar adapters.

Residual surfaces: avatar_id_judgement + avatar_presentation
envelope/build/unwrap/client/sidecar/judge. First avatar-check
(avatar_url/avatar_id/a3m), persistence and export-f judged
faces are not redone. Garbage must fail closed, never echo.
"""
import pytest

from src.dual_engine import avatar_id_judgement as A
from src.dual_engine import avatar_presentation as P

SECRET = "SECRET123"
S = {"api_key": SECRET}
CASES = [
    (A, "avatar_id_judgement", A.AvatarIdContractError,
     A.AvatarIdClient, "AvatarIdCoreError"),
    (P, "present", P.AvatarPresentationContractError,
     P.AvatarPresentationClient, "AvatarPresentationCoreError"),
]


@pytest.mark.parametrize("mod,meth,err,client,core", CASES)
def test_build_judged(mod, meth, err, client, core):
    with pytest.raises(Exception) as e:
        mod.build_request(meth, {"x": S})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception):
        mod.build_request(meth, "x" * 100000)
    with pytest.raises(err) as e:
        mod.build_request(["x"], "global_legacy")
    assert SECRET not in str(e.value)
    with pytest.raises(err) as e:
        mod.build_request("evil" + str(S), "global_legacy")
    assert SECRET not in str(e.value)
    with pytest.raises(err):
        mod.build_request(meth, "global_legacy", "abc")
    req = mod.build_request(meth, "global_legacy",
                            {"api_key": SECRET, "items": [1]})
    assert SECRET not in repr(req)
    assert req["params"].get("items") == [1]


@pytest.mark.parametrize("mod,meth,err,client,core", CASES)
def test_unwrap_judged(mod, meth, err, client, core):
    with pytest.raises(err):
        mod.unwrap_response("x")
    with pytest.raises(err) as e:
        mod.unwrap_response({"ok": False,
                             "error": {"name": S, "message": S}})
    assert SECRET not in str(e.value)
    with pytest.raises(err):
        mod.unwrap_response({"ok": False, "error": "x"})
    # True TS refusal stays typed with reason.
    with pytest.raises(err) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_avatar",
            "message": "refused", "params": S}})
    assert getattr(e.value, "reason", None) == "bad_avatar"
    assert SECRET not in repr(getattr(e.value, "params", {}))


@pytest.mark.parametrize("mod,meth,err,client,core", CASES)
def test_transport_sidecar_judged(mod, meth, err, client, core):
    def boom(req):
        raise RuntimeError("boom " + SECRET)
    with pytest.raises(Exception) as e:
        client(boom).call(meth, "global_legacy", {})
    assert SECRET not in str(e.value)

    seen = []

    class SC:
        def call(self, *a, **k):
            seen.append((a, k))
            return "notmap"

    with pytest.raises(Exception) as e:
        mod.sidecar_transport(SC())(
            {"space_id": {"x": S}, "method": meth, "params": S})
    assert SECRET not in str(e.value)
    assert seen == []  # garbage envelope: zero sidecar touch

    class SC2:
        def call(self, *a, **k):
            raise RuntimeError("down " + SECRET)

    with pytest.raises(Exception) as e:
        mod.sidecar_transport(SC2())(
            {"space_id": "global_legacy", "method": meth,
             "params": {}})
    assert SECRET not in str(e.value)

    class SC3:
        def call(self, *a, **k):
            return "notmap"

    with pytest.raises(Exception):
        mod.sidecar_transport(SC3())(
            {"space_id": "global_legacy", "method": meth,
             "params": {}})


def test_envelope_and_judge_judged():
    assert P.envelope_space_id({"x": S}) == "global_legacy"
    assert P.envelope_space_id("x" * 100000) == "global_legacy"
    assert P.envelope_space_id("space-1") == "space-1"
    with pytest.raises(Exception) as e:
        A.judge("avatar_id_judgement", "abc")
    assert SECRET not in str(e.value)
