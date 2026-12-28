"""settings-check-f: settings_value exact/secret/bounded residual."""
import pytest

from src.common.settings_value import (
    judged_account_settings, judged_authority_settings,
    judged_grade, judged_key_status, judged_overrides, judged_path,
    judged_privacy_settings, judged_retention_report,
    judged_retention_settings, judged_tool_id,
    judged_voice_fact, judged_voice_save,
    judged_workspace_settings, voice_load_verdict,
    voice_validate_verdict,
)

SECRET = "sk-" + "A" * 40


def test_secret_and_unsafe_text_never_rides():
    assert judged_workspace_settings({"name_en": SECRET}) == {}
    assert judged_workspace_settings({"name_en": "a\u202eb"}) == {}
    assert judged_workspace_settings({"name_en": "a\ud800b"}) == {}
    assert judged_authority_settings(
        {"mode": "full", "updated_by": SECRET}) == {"mode": "full"}
    assert judged_privacy_settings({"updated_at": SECRET}) == {}
    assert judged_retention_settings({"updated_at": SECRET}) == {}
    status = judged_key_status({"name": SECRET, "model": "m1"})
    assert status["name"] == "" and status["model"] == "m1"
    report = judged_retention_report(
        {"notice": SECRET, "kept": [{"name": SECRET, "bytes": 1}]})
    assert report["notice"] == "" and report["kept"][0]["name"] == ""
    assert judged_tool_id(SECRET) == ""
    assert judged_tool_id("jarvis.web.search") == "jarvis.web.search"
    assert judged_grade({"grade": SECRET})["grade"] if "grade" in \
        judged_grade({"grade": SECRET}) else True
    assert "grade" not in judged_grade({"grade": SECRET})


def test_evil_hooks_never_run():
    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError(SECRET)

    assert judged_account_settings(
        EvilDict(allow_self_registration=True)) == {
            "allow_self_registration": True}

    class EvilVerdict(dict):
        def get(self, key, default=None):
            return True if key == "ok" else None

    with pytest.raises(ValueError):
        voice_validate_verdict(EvilVerdict(ok=False))

    class EvilEq:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("silence")

    with pytest.raises(ValueError):
        voice_validate_verdict({"ok": False, "field": EvilEq()})
    with pytest.raises(ValueError):
        voice_load_verdict(
            {"silence_source": EvilEq(), "interrupt_source": "default",
             "interrupt_value": 1, "cooldown_source": "default",
             "cooldown_value": 1, "env_override": False}, {})

    class EvilInt(int):
        def __le__(self, other):
            raise RuntimeError(SECRET)

        def __ge__(self, other):
            raise RuntimeError(SECRET)

    assert judged_voice_save(EvilInt(1), 1, 1) is None
    assert judged_voice_fact(EvilInt(1)) == {"kind": "other",
                                             "value": None}


def test_known_and_lists_bounded_scan():
    def evil_known():
        yield "a"
        raise RuntimeError(SECRET)

    assert judged_overrides({"a": True}, evil_known()) == {}
    assert judged_overrides({"a": True, "b": False},
                            {"a": {}, "b": {}}) == {"a": True,
                                                    "b": False}
    assert judged_overrides({"a": True}, ["a", SECRET]) == {"a": True}
    # Scan caps: valid entries past the scan window do not ride,
    # and huge lists are not walked whole.
    perms = [""] * 5000 + ["admin"]
    assert judged_grade({"permissions": perms})["permissions"] == []
    allowed = [""] * 5000 + ["model-x"]
    assert judged_key_status(
        {"allowed_models": allowed})["allowed_models"] == []
    rows = [123] * 5000 + [{"name": "x", "bytes": 1}]
    assert judged_retention_report({"kept": rows})["kept"] == []


def test_path_secret_and_unsafe_rejected():
    assert judged_path("/tmp/" + SECRET) is None
    assert judged_path("/tmp/a\u202eb") is None
    assert judged_path("/tmp/a\ud800b") is None
    assert judged_path("/tmp/settings.json") == "/tmp/settings.json"


def test_voice_verdict_exact_shapes():
    assert voice_validate_verdict(
        {"ok": False, "field": "silence"}) == "silence"
    out = voice_load_verdict(
        {"silence_source": "stored", "interrupt_source": "default",
         "interrupt_value": 5, "cooldown_source": "default",
         "cooldown_value": 6, "env_override": "false"},
        {"silence": 7})
    assert out["min_silence_duration_ms"] == 7
    assert out["env_override"] is False
    with pytest.raises(ValueError):
        voice_load_verdict(
            {"silence_source": "stored", "interrupt_source": "default",
             "interrupt_value": 5, "cooldown_source": "default",
             "cooldown_value": 6}, {"silence": SECRET})
