"""Budget check d: judgement adapters fail closed on garbage."""
import pytest

from src.dual_engine import budget_value_judgement as bv
from src.dual_engine import capacity_budget_judgement as cap
from src.dual_engine import context_budget_judgement as ctx
from src.dual_engine import intel_budget_judgement as ib

MODULES = [bv, cap, ctx, ib]
SECRET = "SECRET123"


@pytest.mark.parametrize("m", MODULES)
def test_envelope_container_and_huge_read_global(m):
    assert m.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id("space-1") == "space-1"


@pytest.mark.parametrize("m", MODULES)
def test_build_request_garbage_fails_closed(m):
    method = sorted(m.METHODS)[0]
    with pytest.raises(Exception) as exc:
        m.build_request(["x"], "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception) as exc:
        m.build_request(f"nope_{SECRET}", "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception):
        m.build_request(method, "global_legacy", "abc")
    req = m.build_request(
        method, "global_legacy", {"api_key": SECRET, "ok": 1})
    assert req["params"] == {"ok": 1}
    with pytest.raises(Exception):
        m.build_request(method, {"api_key": SECRET}, {})


@pytest.mark.parametrize("m", MODULES)
def test_unwrap_garbage_neutral(m):
    for resp in ["garbage", {"ok": False, "error": "garbage"},
                 {"ok": False, "error": {
                     "name": {"api_key": SECRET},
                     "message": {"api_key": SECRET}}}]:
        with pytest.raises(Exception) as exc:
            m.unwrap_response(resp)
        assert SECRET not in str(exc.value)


@pytest.mark.parametrize("m", MODULES)
def test_transport_and_sidecar_garbage(m):
    client_cls = [v for k, v in vars(m).items()
                  if k.endswith("Client")][0]

    def boom(req):
        raise RuntimeError(f"down {SECRET}")

    with pytest.raises(Exception) as exc:
        client_cls(boom).call(
            sorted(m.METHODS)[0], "global_legacy", {})
    assert SECRET not in str(exc.value)

    touched = []

    class Fake:
        def call(self, *a, **k):
            touched.append(a)
            return {"no_outcome": 1}

    transport = m.sidecar_transport(Fake())
    with pytest.raises(Exception):
        transport({"space_id": {"api_key": SECRET},
                   "method": ["x"], "params": "abc"})
    assert touched == []
    with pytest.raises(Exception):
        transport({"space_id": "global_legacy",
                   "method": sorted(m.METHODS)[0], "params": {}})


@pytest.mark.parametrize("m,args", [
    (bv, (sorted(bv.METHODS)[0], "global_legacy", "abc")),
    (cap, (sorted(cap.METHODS)[0], "abc")),
    (ctx, (sorted(ctx.METHODS)[0], "global_legacy", "abc")),
    (ib, (sorted(ib.METHODS)[0], "abc")),
])
def test_judge_bare_params_fails_closed(m, args):
    with pytest.raises(Exception) as exc:
        m.judge(*args)
    assert not isinstance(exc.value, (TypeError, ValueError)) or \
        SECRET not in str(exc.value)
