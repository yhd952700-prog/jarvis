"""policy-check 20261226 guards: policy shape judgement."""
import json

import pytest


def test_selfupgrade_policy_strict(tmp_path):
    from src.selfupgrade.policy import PolicyError, load_policy
    (tmp_path / "policy.json").write_text(json.dumps({
        "auto_upgrade_enabled": "false",
        "package_refusal": {"lock_files": ["a"]}}))
    with pytest.raises(PolicyError):
        load_policy(tmp_path)
    (tmp_path / "policy.json").write_text(json.dumps({
        "max_consecutive_failures": True,
        "package_refusal": {"lock_files": ["a"]}}))
    with pytest.raises(PolicyError):
        load_policy(tmp_path)
    (tmp_path / "policy.json").write_text(json.dumps({
        "package_refusal": {"lock_files": "x"}}))
    with pytest.raises(PolicyError):
        load_policy(tmp_path)
    (tmp_path / "policy.json").write_text(json.dumps(["x"]))
    with pytest.raises(PolicyError):
        load_policy(tmp_path)


def test_env_policy_string_not_chars():
    from src.computer.terminal.env_policy import (
        child_env, clear_env_passthrough, register_env_passthrough,
        scrub_secret_values)
    clear_env_passthrough()
    assert register_env_passthrough("FOO_BAR") == []
    from src.computer.terminal import env_policy
    assert env_policy._passthrough == {"FOO_BAR"}
    clear_env_passthrough()
    assert child_env(base={}, injected={"X": None}) == {}
    assert scrub_secret_values("a secret1 b", "secret1") == "a [redacted] b"


def test_claim_set_shape():
    from src.gateway.policy import _claim_set
    assert _claim_set({"admin": 1}) == set()
    assert _claim_set("admin") == set()
    assert _claim_set(["Admin", 1, None]) == {"admin"}


def test_member_policy_exists_strict(monkeypatch):
    import src.company_space.member_policy as mp
    seen = {}

    class Fake:
        def call(self, method, space, params):
            seen.update(params)
            return {"allowed": True}
    monkeypatch.setattr(mp, "_core_client", lambda: Fake())
    mp.validate_member_grant("owner", ["alice"], "member",
                             space_id="s1", target_exists="false")
    assert seen["target_exists"] is False
    assert seen["target_principal"] == ""


def test_sandbox_binds_string_single(monkeypatch):
    import src.computer.sandbox_policy as sp
    seen = {}

    def fake_call(method, params, *, space_id=None, client=None):
        seen.update(params)
        return {"mounts": [{"host_path": "/a", "container_path": "/b",
                            "read_only": "false"}]}
    monkeypatch.setattr(sp, "_call", fake_call)
    mounts = sp.plan_mounts("/a:/b:ro", allowed_roots="/a", space_id="s1")
    assert seen["binds"] == ["/a:/b:ro"]
    assert seen["allowed_roots"] == ["/a"]
    assert mounts[0].read_only is True  # only true False is rw


def test_email_domains_string_single():
    from src.company_space.email_policy import validate_allowed_domains
    out = validate_allowed_domains("example.com", space_id="s1")
    assert out["invalid_domains"] in (["example.com"], [])
    assert out["exceeds_max"] is False


def test_budget_bool_fields_strict():
    from src.integrations.paperclip.budget_policy import BudgetPolicy
    with pytest.raises(ValueError):
        BudgetPolicy(scope_type="space", space_id="s1", scope_id="s1", amount=100, is_active="false")
