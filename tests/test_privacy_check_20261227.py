"""privacy-check 20261227: residual tamper/subclass/future/secret-ride."""
import pytest

from src.security.data_protection20 import (
    PrivacyBudget, audit_chain_append, dp_count, key_rotation_plan,
    sign_hmac, verify_hmac_signature,
)

NOW = 1_700_000_000.0


def test_tampered_budget_state_fail_closed():
    budget = PrivacyBudget(1.0)
    budget._total = float("nan")
    assert budget.remaining("s") == 0.0
    assert budget.spend("s", 0.5) is False
    assert budget.status("s")["remaining_epsilon"] == 0.0
    budget = PrivacyBudget(1.0)
    budget._spent = {"s": float("nan")}
    assert budget.remaining("s") == 0.0
    assert budget.spend("s", 0.5) is False
    budget = PrivacyBudget(1.0)
    budget._spent = "garbage"
    assert budget.remaining("s") == 0.0
    assert budget.snapshot()["spent"] == {}


def test_fake_subclass_budget_never_releases():
    class Fake(PrivacyBudget):
        def spend(self, space_id, epsilon):
            return True

    out = dp_count(100, epsilon=0.1, budget=Fake(0.01),
                   space_id="s", seed=1)
    assert out["released"] is False


def test_future_or_nested_plaintext_key_due_or_rejected():
    plan = key_rotation_plan(
        [{"key_id": "k", "space_id": "s", "created_at": NOW + 10**9,
          "ttl_days": 30}], space_id="s", now=NOW)
    assert plan["due"] and plan["due"][0]["reason"] == "metadata_missing"
    with pytest.raises(ValueError):
        key_rotation_plan(
            [{"key_id": "k", "space_id": "s", "created_at": 1,
              "ttl_days": 30, "meta": {"secret": "x"}}],
            space_id="s", now=NOW)


def test_audit_record_secret_keys_rejected():
    with pytest.raises(ValueError):
        audit_chain_append([], {"space_id": "s", "api_key": "SECRET123"})
    with pytest.raises(ValueError):
        audit_chain_append([], {"space_id": "s",
                                "detail": {"token": "SECRET123"}})


def test_restore_evil_shapes_never_crash():
    class Evil(dict):
        def items(self):
            raise RuntimeError("boom SECRET")

    # 垃圾 spent/快照读耗尽，绝不退款成新预算（privacy-check-b）。
    restored = PrivacyBudget.restore(
        {"total_epsilon": 1.0, "spent": Evil()})
    assert restored.remaining("s") == 0.0
    restored = PrivacyBudget.restore(Evil())
    assert restored.remaining("s") == 0.0


def test_weak_hmac_key_rejected():
    assert sign_hmac(b"data", b"x") is None
    sig = sign_hmac(b"data", b"0123456789abcdef")
    assert sig and verify_hmac_signature(
        b"data", sig, b"0123456789abcdef") is True
    assert verify_hmac_signature(b"data", sig, b"x") is False
