"""context-check-f guards: entity identity, encoded vocabulary,
garbage prefix, sensitive synonyms, encoded secret."""
from src.ai.personal_context import UserProfile
from src.common import context_value as cv


def test_identity_entity_encoded_injection_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&#97;",
                "%61lice", "alice&sol;bob", "alice;bob",
                "alice|bob", "alice?bob", "alice#bob",
                "alice,bob", "alice<bob", "alice>bob"):
        assert cv.judged_principal_id(bad) == "", bad
        assert cv.judged_identity_or_none(bad, 256) is None, bad
        assert cv.bounded_id(bad) == "", bad
        assert cv.judged_device_id(bad) == "", bad
    for good in ("alice", "caf\u00e9", "o'brien", "alice-bob",
                 "fish & chips", "AT&T", "100% coverage",
                 "llama3:8b", "\u2605"):
        assert cv.judged_identity_or_none(good, 256) == good, good


def test_identity_edge_traversal_ads_refused():
    for bad in (".alice", "-alice", "_alice", "alice-",
                "alice..bob", "alice::bob", "(alice)",
                "alice:ads.txt", "alice/../bob", "conin$"):
        assert cv.judged_principal_id(bad) == "", bad
        assert cv.judged_identity_or_none(bad, 256) is None, bad
        assert cv.bounded_id(bad) == "", bad
    assert cv.judged_principal_id("alice smith") == "alice smith"


def test_channel_source_encoded_shadow_reads_true():
    assert cv.judged_channel("l&#97;n") == "lan"
    assert cv.judged_channel("l%61n") == "lan"
    assert cv.judged_channel("banana") == "local"
    assert cv.judged_source("confirm%65d") == "confirmed"
    assert cv.judged_source("inferred") == "inferred"
    assert cv.judged_source("banana") == "explicit"


def test_profile_garbage_prefix_does_not_hide_real():
    garbage = {f"garbage{i}!!": 1 for i in range(1000)}
    garbage["ok"] = "yes"
    assert cv.judged_profile_value(garbage) == {"ok": "yes"}
    profile = UserProfile(
        principal_id="alice",
        interests=["!!!"] * 1000 + ["music"])
    assert profile.to_dict()["interests"] == ["music"]


def test_profile_sensitive_synonyms_drop():
    judged = cv.judged_profile_value({
        "backup_code": "x", "access_key": "x",
        "master_key": "x", "recovery_key": "x",
        "auth_code": "x", "verification_code": "x",
        "one_time_code": "x", "apikey2": "x",
        "country_code": "CN", "ok": "y"})
    assert judged == {"country_code": "CN", "ok": "y"}


def test_encoded_secret_value_refused():
    assert cv.judged_profile_value(
        {"note": "%73k-" + "A" * 32}) == {"note": ""}
    assert cv.judged_profile_value(
        {"note": "sk&#45;" + "A" * 32}) == {"note": ""}
    assert cv.judged_profile_value(
        {"note": "100% coverage"}) == {"note": "100% coverage"}
