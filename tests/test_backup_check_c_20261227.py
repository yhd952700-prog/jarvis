"""backup-check-c: dual backup adapters judged envelope/verdict."""
import pytest

from src.dual_engine import dr_readiness_judgement as dr
from src.dual_engine import path_rewrite_judgement as pr

SECRET = {"api_key": "SECRETX"}
ADAPTERS = [
    (dr, "dr_readiness_judgement", dr.DrReadinessClient,
     dr.DrReadinessContractError, "DrReadinessCoreError"),
    (pr, "path_rewrite", pr.PathRewriteClient,
     pr.PathRewriteContractError, "PathRewriteCoreError"),
]


def test_envelope_build_unwrap_judged():
    assert dr.envelope_space_id(SECRET) == "global_legacy"
    assert dr.envelope_space_id("x" * 100000) == "global_legacy"
    for mod, method, _client, err, _core in ADAPTERS:
        with pytest.raises(err):
            mod.build_request(["x"], "global_legacy", {})
        with pytest.raises(err):
            mod.build_request(method, "global_legacy", "abc")
        req = mod.build_request(method, "global_legacy",
                                {"phase": "gate", **SECRET})
        assert "SECRETX" not in repr(req)
        with pytest.raises(err) as caught:
            mod.unwrap_response("garbage")
        assert "SECRETX" not in str(caught.value)
        with pytest.raises(err) as caught:
            mod.unwrap_response({"ok": False, "error": {
                "name": SECRET, "message": SECRET,
                "reason": SECRET, "params": SECRET}})
        assert "SECRETX" not in str(caught.value)
        with pytest.raises(err):
            mod.unwrap_response({"ok": False, "error": "garbage"})


def test_client_sidecar_no_echo_no_garbage_reach():
    for mod, method, client, _err, core in ADAPTERS:
        def boom(request):
            raise RuntimeError("SECRETX boom")
        with pytest.raises(Exception) as caught:
            client(boom).call(method, "global_legacy", {})
        assert "SECRETX" not in str(caught.value)
        seen = []

        class Sidecar:
            def call(self, *args, **kwargs):
                seen.append((args, kwargs))
                return {"outcome": {"action": "proceed"}}

        transport = mod.sidecar_transport(Sidecar())
        with pytest.raises(Exception):
            transport({"space_id": SECRET, "method": ["x"],
                       "params": "abc"})
        assert seen == []

        class Garbage:
            def call(self, *args, **kwargs):
                return "garbage"

        with pytest.raises(Exception) as caught:
            mod.sidecar_transport(Garbage())(
                {"space_id": "global_legacy", "method": method,
                 "params": {}})
        assert "SECRETX" not in str(caught.value)
        # typed refusal still typed, params cleaned
        with pytest.raises(Exception) as caught:
            mod.unwrap_response({"ok": False, "error": {
                "name": core, "reason": "bad_facts",
                "message": "bad facts", "params": SECRET}})
        assert getattr(caught.value, "reason", None) == "bad_facts"
        assert "SECRETX" not in repr(
            getattr(caught.value, "params", {}))


def test_dr_verdict_backfill_judged(monkeypatch):
    import src.backup.dr_readiness as drr

    seq = [
        {"action": "proceed"}, {"action": "proceed"},
        {"action": "no_backup"},
        {"action": "local", "local_ready": "false"},
        {"action": "verdict", "local_ready": "false",
         "ready": "false",
         "findings": [{"kind": SECRET, "severity": "high",
                       "detail": SECRET}],
         "offsite": {"configured": "false", "uploaded": False,
                     "action": SECRET, "trigger": SECRET}},
    ]
    monkeypatch.setattr(dr, "judge", lambda m, p: seq.pop(0))
    with pytest.raises(Exception) as caught:
        drr.assess_dr_readiness({"latest": None}, now=1000.0)
    assert "SECRETX" not in str(caught.value)


def test_path_rewrite_verdict_backfill_judged(monkeypatch):
    import src.backup.path_rewrite as prw

    monkeypatch.setattr(
        pr, "judge",
        lambda m, sp, p: {"action": "rewrite", "count": "999",
                          "tree": True})
    with pytest.raises(Exception):
        prw.rewrite_json_text('{"p": "/old/x"}', "/old", "/new")
    monkeypatch.setattr(
        pr, "judge",
        lambda m, sp, p: {"action": "rewrite", "count": 1,
                          "tree": [True, True]})
    with pytest.raises(Exception):
        prw.rewrite_json_text('{"p": "/old/x"}', "/old", "/new")
    # count must equal true leaves
    monkeypatch.setattr(
        pr, "judge",
        lambda m, sp, p: {"action": "rewrite", "count": 5,
                          "tree": [True]})
    with pytest.raises(Exception):
        prw.rewrite_json_text('{"p": "/old/x"}', "/old", "/new")


def test_retention_verdict_judged():
    from src.common.backup_value import (
        backup_retention_verdict_or_none)

    assert backup_retention_verdict_or_none(
        {"remove_indices": [0, 2], "remove_count": 2}, 3) == [0, 2]
    for bad in [
            {"remove_indices": [-1], "remove_count": 1},
            {"remove_indices": [True], "remove_count": 1},
            {"remove_indices": [0, 0], "remove_count": 2},
            {"remove_indices": [2, 0], "remove_count": 2},
            {"remove_indices": "0", "remove_count": 1},
            {"remove_indices": [99], "remove_count": 1},
            {"remove_indices": [0], "remove_count": 2},
            {"remove_indices": [0], "remove_count": 1, "x": SECRET},
            "garbage", None]:
        assert backup_retention_verdict_or_none(bad, 3) is None
