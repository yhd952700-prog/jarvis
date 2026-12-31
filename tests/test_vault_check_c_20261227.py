"""vault-check-c 20261227: claim/finalize/provider residual shapes."""
from unittest import mock

import src.ai.vault_runtime as vr
import src.gateway.vault as vm

REFS = [{"entry_id": "e1", "field": "password", "inject_as": "pw"}]
SECRET = {"s": "SECRET"}


def test_claim_ids_bare_string_not_split_and_garbage_no_crash():
    svc = mock.Mock()
    svc.release_approval_claims.return_value = ["c1"]
    with mock.patch.object(vr, "_claim_service", return_value=svc):
        assert vr.release_vault_claims("c1", agent_id="bot1") == ["c1"]
        assert svc.release_approval_claims.call_args[0][0] == ["c1"]
        assert vr.release_vault_claims(123, agent_id="bot1") == []
        assert vr.release_vault_claims([SECRET, None, "c2", "c2"],
                                       agent_id=SECRET) == ["c1"]
        assert svc.release_approval_claims.call_args[0][0] == ["c2"]
        svc.release_approval_claims.return_value = "xyz"
        assert vr.release_vault_claims(["c1"], agent_id="bot1") == []
    svc2 = mock.Mock()
    with mock.patch.object(vr, "_claim_service", return_value=svc2):
        vr.complete_vault_claims("c9", agent_id="bot1")
        assert svc2.complete_approval_claims.call_args[0][0] == ["c9"]


def test_finalize_result_judged_fail_closed():
    svc = mock.Mock()
    with mock.patch.object(vr, "_claim_service", return_value=svc):
        for bad in ({"ok": "false", "outcome": "finalized", "states": {}},
                    {"outcome": "finalized"}, ["x"], None,
                    {"ok": True, "outcome": SECRET, "states": {}}):
            svc.finalize_approval_claims_detailed.return_value = bad
            out = vr.finalize_vault_claims_detailed(["c1"], agent_id="b")
            assert out["ok"] is False
            assert "SECRET" not in repr(out)
        svc.finalize_approval_claims_detailed.return_value = {
            "ok": True, "outcome": "finalized",
            "states": {"c1": "finalized", "bad": SECRET}}
        out = vr.finalize_vault_claims_detailed(["c1"], agent_id="b")
        assert out == {"ok": True, "outcome": "finalized",
                       "states": {"c1": "finalized"}}
        assert vr.finalize_vault_claims("c1", agent_id="b") is True
        assert svc.finalize_approval_claims_detailed.call_args[0][0] == ["c1"]


def test_scrub_bare_string_secret_is_one_needle():
    assert vr.scrub_secrets("banana", "abc") == "banana"
    assert vr.scrub_secrets("xabcy", "abc") != "xabcy"
    assert "abc" not in vr.scrub_secrets("xabcy", "abc")
    assert vr.scrub_secrets("hello", 123) == "hello"


def test_inject_claimed_garbage_fail_closed_no_ride():
    with mock.patch.object(vm, "preflight_bot_use", return_value=""), \
            mock.patch.object(vm, "claim_entry_use", return_value={
                "claim_id": SECRET, "fields": {"password": SECRET}}):
        exec_args, secrets, error, claim_ids = \
            vr.inject_vault_refs_claimed({}, REFS, agent_id="bot1")
        assert exec_args is None and error is not None
        assert "SECRET" not in repr((secrets, error, claim_ids))
    with mock.patch.object(vm, "preflight_bot_use", return_value=""), \
            mock.patch.object(vm, "claim_entry_use", return_value={
                "claim_id": "c1", "fields": "password"}):
        exec_args, _, error, _ = vr.inject_vault_refs_claimed(
            {}, REFS, agent_id="bot1")
        assert exec_args is None and error is not None
    with mock.patch.object(vm, "preflight_bot_use",
                           return_value={"code": "SECRET"}):
        _, _, error, _ = vr.inject_vault_refs_claimed(
            {}, REFS, agent_id="bot1")
        assert error["code"] == "vault_unavailable"
        assert "SECRET" not in repr(error)


def test_awaiting_claimed_garbage_no_ride_no_crash():
    fake = mock.Mock()
    fake.request_entry_use_internal.return_value = {
        "approval_request_id": SECRET}
    out = vr._awaiting_approval(fake, REFS[0], "bot1", SECRET)
    assert out["approval_request_id"] is None
    assert "SECRET" not in repr(out)
    assert "SECRET" not in repr(fake.request_entry_use_internal.call_args)
    fake2 = mock.Mock()
    fake2.active_use_claim.return_value = ["x"]
    out2 = vr._claimed_approval(fake2, REFS[0], "bot1", None)
    assert out2["approval_request_id"] is None


def test_provider_error_code_judged_no_ride():
    from src.computer.terminal import vault_provider as vp
    with mock.patch.object(vm, "find_env_entry_ids",
                           return_value={"API_KEY": "e1"}), \
            mock.patch("src.ai.vault_runtime.inject_vault_refs_claimed",
                       return_value=(None, [], {"code": SECRET,
                                                "status": "forbidden"}, [])):
        try:
            vp.vault_secret_provider("sp1", ["API_KEY"], bot_key="bot1")
            raise AssertionError("should block")
        except vp.VaultSecretBlockedError as exc:
            assert "SECRET" not in str(exc)
    with mock.patch.object(vm, "find_env_entry_ids",
                           return_value={"API_KEY": SECRET}):
        try:
            vp.vault_secret_provider("sp1", ["API_KEY"], bot_key="bot1")
            raise AssertionError("should block")
        except vp.VaultSecretBlockedError as exc:
            assert "SECRET" not in str(exc)
