"""simulation-check-h guards: namespace/leet message name, params
shadow keys, evidence count keys, bare-email error text, separator
error key, global_legacy sentinel."""
from src.common.simulation_value import (
    chaos_error_text, chaos_evidence_or_none,
    chaos_passed_evidence_or_none, judged_simulation_params,
    judged_simulation_space, last_content_or_none,
    simulation_error_parts)


def test_namespace_leet_message_name_refused():
    for name in ["account:alice", "worker:alice", "person:alice",
                 "human密alice", "nu11", "gl0bal_legacy"]:
        assert last_content_or_none(
            [{"role": "user", "name": name,
              "content": "hi"}]) is None, name
    for name in ["alice", "read:docs", "llama3:8b", "key1",
                 "alice@example.com", "café"]:
        assert last_content_or_none(
            [{"role": "user", "name": name,
              "content": "hi"}]) == "hi", name


def test_params_shadow_keys_first_spelling_wins():
    assert judged_simulation_params(
        {"author": 1, "4uthor": 2, "rows": 2}) == {
            "author": 1, "rows": 2}
    assert judged_simulation_params(
        {"author": 1, "【author】": 2}) == {"author": 1}
    assert judged_simulation_params(
        {"nested": {"author": 1, "author#": 2}}) == {
            "nested": {"author": 1}}
    assert judged_simulation_params(
        {"token_count": 3, "country_code": "HK"}) == {
            "token_count": 3, "country_code": "HK"}
    parts = simulation_error_parts({
        "name": "ChaosDrillCoreError", "reason": "space_mismatch",
        "params": {"author": 1, "4uthor": 2, "rows": 2}})
    assert parts["params"] == {"author": 1, "rows": 2}


def test_evidence_count_keys_kept():
    assert chaos_evidence_or_none(
        {"token_count": 3}) == {"token_count": 3}
    assert chaos_evidence_or_none(
        {"pin_count": 3}) == {"pin_count": 3}
    for key in ["api_key", "api key", "bank_account", "pin_code",
                "magic_link"]:
        assert chaos_evidence_or_none({key: 1}) is None, key


def test_bare_email_error_text_kept():
    assert chaos_error_text(
        "alice@example.com") == "alice@example.com"
    assert chaos_error_text(
        "email alice@example.com") == "Error: [redacted]"


def test_separator_error_key_not_passed():
    for key in ["e.rror", "e/rror", "err-or", "e_r_r_o_r"]:
        assert chaos_passed_evidence_or_none(
            {key: "x", "rows": 2}) is None, key
    assert chaos_passed_evidence_or_none(
        {"error_count": 0, "rows": 2}) == {
            "error_count": 0, "rows": 2}


def test_global_legacy_sentinel_kept():
    assert judged_simulation_space("global_legacy") == "global_legacy"
    assert judged_simulation_space(None) == "global_legacy"
    assert judged_simulation_space("team-a") == "team-a"
