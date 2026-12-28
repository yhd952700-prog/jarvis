"""privacy-check 20261226 guards: data_protection20 residual shapes.

Probe-proven: NaN/inf/bool epsilon made the DP budget spendable
forever, min_cell=0/negative bypassed small-cell suppression,
garbage epsilon/min_cell/seed/budget/space crashed dp_count,
NaN/inf rotation metadata read as not-due (fail-open), container
key_id/space_id rode into plans/chains, audit chain append/verify
crashed on garbage tails and non-JSON values and hashed NaN, and
non-ASCII digest/signature strings crashed compare_digest.
"""
import hashlib
import hmac as hmac_mod

import pytest

from src.security.data_protection20 import (
    PrivacyBudget, audit_chain_append, audit_chain_verify, dp_count,
    key_rotation_plan, verify_digest, verify_hmac_signature,
)

NOW = 1_800_000_000.0


def test_budget_total_and_spend_judged():
    for bad in (True, float("nan"), float("inf"), 0, -1, "1", None, [1]):
        with pytest.raises(ValueError):
            PrivacyBudget(bad)
    budget = PrivacyBudget(1.0)
    assert budget.spend("sp-a", float("nan")) is False
    assert budget.spend("sp-a", True) is False
    assert budget.spend({"token": "x"}, 0.1) is False
    assert budget.spend("sp-a", 0.4) is True
    assert budget.remaining(["sp-a"]) == 0.0
    status = budget.status({"token": "x"})
    assert status["space_id"] == "" and status["remaining_epsilon"] == 0.0
    assert "token" not in repr(status)


def test_budget_restore_tampered_spent_fail_closed():
    restored = PrivacyBudget.restore(
        {"total_epsilon": float("nan"),
         "spent": {"sp-a": float("nan"), "sp-b": -5, "sp-c": 0.25,
                   5: 0.5, "sp-d": float("inf")}})
    snap = restored.snapshot()
    assert snap["total_epsilon"] == 1.0
    # Tampered spent for a real space reads fully spent, never refunded.
    assert snap["spent"]["sp-a"] == 1.0
    assert snap["spent"]["sp-b"] == 1.0
    assert snap["spent"]["sp-d"] == 1.0
    assert snap["spent"]["sp-c"] == 0.25
    assert 5 not in snap["spent"] and "5" not in snap["spent"]


def test_dp_count_garbage_never_releases_or_crashes():
    budget = PrivacyBudget(1.0)
    for kwargs in (
        dict(epsilon=float("nan")), dict(epsilon=True),
        dict(epsilon=0.5, min_cell=0), dict(epsilon=0.5, min_cell=-3),
        dict(epsilon=0.5, min_cell="5"), dict(epsilon=0.5, min_cell=True),
        dict(epsilon=0.5, seed={"a": 1}), dict(epsilon=0.5, seed=True),
    ):
        out = dp_count(1, budget=budget, space_id="sp-a", **kwargs)
        assert out["released"] is False and out["reason"] == "bad_input", kwargs
    assert dp_count(100, epsilon=0.5, budget=None,
                    space_id="sp-a")["reason"] == "bad_input"
    assert dp_count(100, epsilon=0.5, budget=budget,
                    space_id=["sp-a"])["reason"] == "bad_input"
    assert budget.remaining("sp-a") == 1.0  # nothing spent on garbage
    ok = dp_count(100, epsilon=0.5, budget=budget, space_id="sp-a", seed=7)
    assert ok["released"] is True


def test_key_rotation_garbage_metadata_is_due_not_silent():
    keys = [
        {"key_id": "k-nan", "space_id": "sp-a",
         "created_at": float("nan"), "ttl_days": 90},
        {"key_id": "k-inf", "space_id": "sp-a",
         "created_at": 0, "ttl_days": float("inf")},
        {"key_id": "k-ok", "space_id": "sp-a",
         "created_at": NOW - 10 * 86400, "ttl_days": 90},
    ]
    plan = key_rotation_plan(keys, space_id="sp-a", now=NOW)
    assert [p["key_id"] for p in plan["due"]] == ["k-nan", "k-inf"]
    # Plaintext nested under an identity field is refused outright
    # (privacy-check-d: identity exemption is scalar-only).
    with pytest.raises(ValueError):
        key_rotation_plan(
            [{"key_id": {"token": "x"}, "space_id": "sp-a"}],
            space_id="sp-a", now=NOW)
    for bad_now in ("x", float("nan"), True, None, [NOW]):
        with pytest.raises(ValueError):
            key_rotation_plan(keys, space_id="sp-a", now=bad_now)
    with pytest.raises(ValueError):
        key_rotation_plan(keys, space_id={"a": 1}, now=NOW)
    for field in ("token", "password", "private_key", "Value"):
        with pytest.raises(ValueError):
            key_rotation_plan(
                [{"key_id": "k", "space_id": "sp-a", field: "SECRET"}],
                space_id="sp-a", now=NOW)


def test_audit_chain_garbage_fail_closed_no_crash():
    chain = audit_chain_append([], {"space_id": "sp-a", "action": "approve"})
    assert audit_chain_verify(chain)["ok"] is True
    for bad_chain, record in (
        ([{"nohash": 1}], {"space_id": "sp-a"}),
        ([], {"space_id": {"token": "x"}}),
        ([], {"space_id": "sp-a", "v": {1, 2}}),
        ([], {"space_id": "sp-a", "v": float("nan")}),
        ([], {"space_id": "sp-a", 5: "int-key"}),
    ):
        with pytest.raises(ValueError):
            audit_chain_append(bad_chain, record)
    for bad in (
        [{"prev_hash": "0" * 64, "hash": "x", "v": {1}}],
        [{"prev_hash": "0" * 64, "hash": "é" * 64}],
        "not-a-chain", [None], [{"prev_hash": None, "hash": None}],
    ):
        assert audit_chain_verify(bad)["ok"] is False


def test_digest_and_hmac_non_ascii_fail_closed():
    data = b"release-manifest"
    digest = hashlib.sha256(data).hexdigest()
    assert verify_digest(data, digest) is True
    assert verify_digest(data, "é" * 64) is False
    assert verify_digest(data, "z" * 64) is False
    sig = hmac_mod.new(b"test-key-0123456789", data, hashlib.sha256).hexdigest()
    assert verify_hmac_signature(data, sig, b"test-key-0123456789") is True
    assert verify_hmac_signature(data, "é" * 64, b"test-key-0123456789") is False
    assert verify_hmac_signature(data, "zz", b"test-key-0123456789") is False
