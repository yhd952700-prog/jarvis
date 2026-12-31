"""Cost-check-k residual shapes (2026-12-28)."""
from enum import Enum

from src.common.cost_value import (
    cost_anomaly_verdict_or_none, cost_label_or_none,
    cost_metadata_or_empty, cost_optimizer_period_or_none,
    cost_period_or_none, cost_provider_or_none)


class _P(Enum):
    OPENAI = "openai"


def test_variant_labelled_leet_identity_refused_bare_email_kept():
    for bad in ("alice•bob", "alice⁄bob", "alice·bob",
                "身份证号-110101199001011234",
                "magic_link-abc123xyz", "invite_code-abc123",
                "credit-score-750", "passw0rd", "s3cret",
                "t0ken"):
        assert cost_label_or_none(bad, 128) is None, bad
    assert cost_label_or_none(
        "alice@example.com", 128) == "alice@example.com"
    for good in ("alice", "café", "llama3:8b", "AT&T",
                 "token_count", "author", "password-manager",
                 "magic_link", "my policy"):
        assert cost_label_or_none(good, 128) == good, good
    # Free-text title face refuses labelled values too.
    assert cost_label_or_none(
        "magic_link-abc123xyz", 200, identity=False) is None


def test_wrapped_leet_vocabulary_reads_true_word():
    assert cost_period_or_none("[daily]") == "daily"
    assert cost_period_or_none("d41ly") == "daily"
    assert cost_period_or_none("«monthly»") == "monthly"
    assert cost_period_or_none("m0nthly") == "monthly"
    assert cost_period_or_none("garbage") is None
    assert cost_optimizer_period_or_none("[yearly]") == "yearly"
    assert cost_optimizer_period_or_none("y34rly") == "yearly"
    assert cost_provider_or_none("[openai]", _P) is _P.OPENAI
    assert cost_provider_or_none("0penai", _P) is _P.OPENAI
    verdict = cost_anomaly_verdict_or_none(
        {"tier": "[ready]", "bots": [
            {"index": 0, "tier": "[anomaly]",
             "median_daily_cost": 10, "mean_daily_cost": 10,
             "judgement_basis": "[full_series]"}]})
    assert verdict["tier"] == "ready"
    assert verdict["bots"][0]["tier"] == "anomaly"
    assert verdict["bots"][0]["judgement_basis"] == "full_series"


def test_metadata_shadow_keys_and_labelled_values():
    out = cost_metadata_or_empty(
        {"author": "alice", "4uthor": "eve",
         "[author]": "mallory",
         "note": "身份证号-110101199001011234",
         "note2": "magic_link-abc123xyz", "ok": "hello"})
    assert out["author"] == "alice"
    assert "4uthor" not in out and "[author]" not in out
    assert "note" not in out and "note2" not in out
    assert out["ok"] == "hello"


def test_record_description_labelled_refused():
    from src.common.cost_value import _cost_text_or_none
    assert _cost_text_or_none(
        "身份证号-110101199001011234", 2000) is None
    assert _cost_text_or_none("magic_link-abc123", 2000) is None
    assert _cost_text_or_none("Weekly report", 2000) == "Weekly report"
    assert _cost_text_or_none(
        "password manager", 2000) == "password manager"
