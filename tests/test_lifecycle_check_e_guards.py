"""Lifecycle-check-e guards: wrapped/leet vocab, shadow checkpoint
keys, spaced second identity, shadow metadata keys."""
from src.common.lifecycle_value import (
    agent_status_value, checkpoint_fields_or_none, clean_metadata,
    clean_provider_kwargs, employment_status_value,
    judged_checkpoint_state, lifecycle_identity_or_none,
    outcome_value, task_status_value)


def test_wrapped_leet_vocab_reads_true_word():
    assert agent_status_value("【paused】") == "paused"
    assert agent_status_value("pau5ed") == "paused"
    assert agent_status_value("p.aused") == "paused"
    assert employment_status_value("【disabled】") == "disabled"
    assert employment_status_value("act1ve") == "active"
    assert task_status_value("pend1ng") == "pending"
    assert outcome_value({"outcome": "compl3ted"}) == "completed"
    assert agent_status_value("superuser") == ""
    assert agent_status_value("pau sed") == ""
    assert agent_status_value("paused member") == ""


def test_shadow_checkpoint_keys_same_field():
    assert checkpoint_fields_or_none(
        {"account:status": "paused"}) == {"status": "paused"}
    assert checkpoint_fields_or_none(
        {"【status】": "paused", "curr3nt_task": "x"}) == {
            "status": "paused", "current_task": "x"}
    assert checkpoint_fields_or_none(
        {"status": "idle", "account:status": "paused"}) is None
    judged = judged_checkpoint_state({"account:status": "paused"})
    assert judged["status"] == "paused"
    assert outcome_value({"account:outcome": "completed"}) == "completed"
    assert outcome_value({"outcome": "failed",
                          "【outcome】": "completed"}) == ""


def test_spaced_second_identity_refused():
    assert lifecycle_identity_or_none("teacher account:alice") is None
    assert lifecycle_identity_or_none("team nu11") is None
    assert lifecycle_identity_or_none("【alice】") is None
    assert lifecycle_identity_or_none("alice•bob") is None
    assert lifecycle_identity_or_none("Alice Smith") == "Alice Smith"
    assert lifecycle_identity_or_none("alice@example.com") == \
        "alice@example.com"
    assert lifecycle_identity_or_none("café ★") == "café ★"


def test_shadow_metadata_key_dropped_first_wins():
    assert clean_metadata({"author": "alice", "4uthor": "mallory",
                           "country_code": "HK"}) == {
        "author": "alice", "country_code": "HK"}
    assert clean_provider_kwargs(
        {"temperature": 0.5, "temper4ture": 9}) == {"temperature": 0.5}
