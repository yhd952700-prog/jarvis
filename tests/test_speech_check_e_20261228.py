"""speech-check-e guards: GLOBAL second bucket, namespace/alias
voice+engine identities, sensitive status keys riding."""
import pytest

from src.common.voice_shape_value import (
    gateway_space_or_none, providers_or_empty, space_id_or_raise,
    spend_ledger_or_empty, status_section_or_empty,
    synth_fields_or_raise, voice_name_input_or_raise,
    voice_names_or_empty,
)


def test_global_case_spellings_are_unbound_not_second_bucket():
    for spelling in ("GLOBAL", "Global", "gLoBaL"):
        assert gateway_space_or_none(spelling) == ""
        assert space_id_or_raise(spelling) == ""
    ledger = spend_ledger_or_empty({"spaces": {
        "GLOBAL": {"days": {"2026-12-28": 1.5}}}})
    assert ledger["spaces"] == {}
    assert gateway_space_or_none("global-team") == "global-team"


def test_voice_name_namespace_alias_path_refused():
    for bad in ("agent:alice", "human/alice", "CON", "a/b",
                "alice.", "alice:ads"):
        with pytest.raises(ValueError):
            voice_name_input_or_raise(bad)
    assert voice_name_input_or_raise("zf_001") == "zf_001"
    assert voice_name_input_or_raise("café") == "café"
    assert voice_name_input_or_raise("中文音色") == "中文音色"


def test_synth_voice_engine_identity_judged():
    for voice, engine in (("null", "openai-audio"),
                          ("agent:x", "kokoro-onnx"),
                          ("alloy", "CON"), ("alloy", "a/b")):
        with pytest.raises(ValueError):
            synth_fields_or_raise(b"RIFFx", 24000, voice, engine, 0.0, 3)
    out = synth_fields_or_raise(
        b"RIFFx", 24000, "zf_001", "kokoro-onnx", 0.0, 3)
    assert out[2:] == ("zf_001", "kokoro-onnx", 0.0, 3)


def test_voice_names_and_providers_drop_shadow_identities():
    assert voice_names_or_empty(
        ["zf_001", "null", "agent:x", "CON", "a/b"]) == ["zf_001"]
    assert providers_or_empty(
        {"tts": "null", "stt": "agent:x"}) == {}
    assert providers_or_empty({"tts": "openai"}) == {"tts": "openai"}


def test_status_section_sensitive_keys_dropped():
    out = status_section_or_empty({
        "api_key": "plainvalue", "password": "hunter2",
        "ready": True, "nested": {"token": "y", "ok": 1},
        "rows": [{"secret": "z", "name": "a"}]})
    assert out == {"ready": True, "nested": {"ok": 1},
                   "rows": [{"name": "a"}]}
