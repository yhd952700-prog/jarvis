"""Settings residual guards g (settings-check-g 20261227).

Shadow/invisible/consistency shapes: shadow spellings of stored
keys and tool ids were ignored (an explicit ``false`` under a
ZWSP key fell back to the default-open product default),
noncharacters / no-substance text rode read faces, evil str
subclass keys crashed dict lookups, fake/future stamps rode,
-0.0 was non-canonical, negative spend rode, and ADS/reserved
paths were accepted.
"""
from src.common.settings_value import (
    judged_account_settings, judged_authority_settings,
    judged_grade, judged_key_status, judged_overrides,
    judged_path, judged_privacy_settings,
    judged_retention_report, judged_retention_settings,
    judged_tool_id, judged_wake_settings,
    judged_workspace_settings, voice_load_verdict,
    voice_validate_verdict)


class _EvilKey(str):
    def __eq__(self, other):
        raise RuntimeError("secret-eq")

    def __hash__(self):
        return 12345


def test_shadow_keys_read_true_value():
    # Explicit false under a shadow key must not fall back to
    # the default-open registration / research defaults.
    assert judged_account_settings(
        {"allow_self_registration\u200b": False}) == {
            "allow_self_registration": False}
    assert judged_privacy_settings(
        {"web_research_enabled\u200b": False}) == {
            "web_research_enabled": False}
    assert judged_wake_settings(
        {"listening_enabled\u200b": True}) == {
            "listening_enabled": True}
    assert judged_authority_settings(
        {"mode\u200b": "strict"})["mode"] == "strict"
    # Conflicting canonical duplicates: the safer false wins.
    assert judged_account_settings({
        "allow_self_registration": True,
        "allow_self_registration\u200b": False}) == {
            "allow_self_registration": False}
    # Evil keys never run their eq hook.
    assert judged_authority_settings(
        {_EvilKey("mode"): "strict", "mode": "standard"})[
            "mode"] == "standard"


def test_shadow_tool_identity_and_overrides():
    assert judged_tool_id("cafe\u0301") == judged_tool_id("caf\u00e9")
    assert judged_tool_id("\uff54ool") == "tool"
    # A stored disable under a shadow spelling still disables.
    assert judged_overrides({"cafe\u0301": False}, ["caf\u00e9"]) == {
        "caf\u00e9": False}
    assert judged_overrides(
        {"tool": True, "tool\u200b": False}, ["tool"]) == {
            "tool": False}
    grade = judged_grade({"grade": "g", "permissions": [
        "read", "read\u00a0", "\uff52ead", "write"]})
    assert grade["permissions"] == ["read", "write"]
    status = judged_key_status(
        {"allowed_models": ["m1", "m1\u00a0", "\uff4d1", "m2"]})
    assert status["allowed_models"] == ["m1", "m2"]


def test_noncharacter_and_no_substance_text_refused():
    assert judged_workspace_settings({"name_en": "abc\ufdd0"}) == {}
    assert judged_workspace_settings({"name_en": "\ufffe"}) == {}
    assert judged_workspace_settings({"name_en": "!!!"}) == {}
    assert judged_workspace_settings(
        {"name_en": "\u0301\u0301"}) == {}
    # Legal names keep working, Zs folds to a plain space.
    assert judged_workspace_settings(
        {"name_en": "Caf\u00e9\u00a0Jarvis"}) == {
            "name_en": "Caf\u00e9 Jarvis"}
    assert judged_workspace_settings(
        {"name_zh": "\u8d3e\u7ef4\u65af"}) == {
            "name_zh": "\u8d3e\u7ef4\u65af"}


def test_fake_stamps_and_negative_spend_refused():
    assert judged_retention_settings(
        {"updated_at": "banana"}) == {}
    assert judged_privacy_settings(
        {"updated_at": "9999-01-01T00:00:00+00:00"}) == {}
    assert judged_authority_settings(
        {"mode": "strict", "updated_at": "0001-01-01"}) == {
            "mode": "strict"}
    ok = judged_privacy_settings(
        {"updated_at": "2026-12-27T10:00:00+00:00"})
    assert ok["updated_at"].startswith("2026-12-27T10:00:00")
    spend = judged_key_status({"spend_30d": {
        "cost": -5, "last_used_at": "9999-01-01"}})["spend_30d"]
    assert spend["cost"] is None and spend["last_used_at"] == ""
    report = judged_retention_report({
        "total_bytes_before": 5, "total_bytes_after": 999})
    assert report["total_bytes_after"] <= report["total_bytes_before"]


def test_neg_zero_canonical_and_path_shapes():
    import math
    cap = judged_key_status({"spend_cap": -0.0})["spend_cap"]
    assert cap == 0.0 and math.copysign(1.0, cap) > 0
    row = judged_retention_report(
        {"kept": [{"name": "a", "age_days": -0.0}]})["kept"][0]
    assert math.copysign(1.0, row["age_days"]) > 0
    assert judged_path("/tmp/a.txt:stream") is None
    assert judged_path("CON.txt") is None
    assert judged_path("/tmp/ok.txt") == "/tmp/ok.txt"


def test_voice_shadow_verdict_words():
    assert voice_validate_verdict(
        {"ok": False, "field": "silence\u200b"}) == "silence"
    out = voice_load_verdict({
        "silence_source": "stored\u200b",
        "interrupt_source": "default", "interrupt_value": 10,
        "cooldown_source": "default", "cooldown_value": 20},
        {"silence": 30})
    assert out["min_silence_duration_ms"] == 30
