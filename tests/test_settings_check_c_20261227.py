"""Settings residual guards c (settings-check-c 2026-12-27)."""
import json
import pytest
from src.gateway import chat_tool_settings as cts
from src.voice import settings as vs

def _tid():
    return next(t for t in cts.known_tool_ids() if t != cts.WEB_SEARCH_TOOL_ID)

def test_grade_copy_not_poisonable():
    g = cts.grade_for(_tid()); g["permissions"].append("PWNED")
    assert "PWNED" not in cts.grade_for(_tid())["permissions"]
    u = cts.grade_for("nope"); u["permissions"].append("PWNED")
    assert "PWNED" not in cts.grade_for("nope2")["permissions"]

def test_overrides_bounded_no_dup_no_deep(tmp_path):
    p = tmp_path / "t.json"; tid = _tid()
    p.write_text('{"tools":{"%s":true,"%s":false}}' % (tid, tid))
    assert cts._read_overrides(str(p)) == {}
    p.write_text('{"tools":{},"pad":"' + "x" * 2_000_000 + '"}')
    assert cts._read_overrides(str(p)) == {}
    p.write_text("[" * 100000 + "]" * 100000)
    assert cts._read_overrides(str(p)) == {}
    # legit still reads
    p.write_text(json.dumps({"tools": {tid: False}}))
    assert cts._read_overrides(str(p)) == {tid: False}

def test_write_overrides_judged(tmp_path):
    p = str(tmp_path / "t.json"); tid = _tid()
    cts._write_overrides({"evil": {"api_key": "SECRET"}, tid: "false"}, p)
    text = open(p).read()
    assert "SECRET" not in text and "evil" not in text
    assert cts._read_overrides(p) == {}
    cts._write_overrides({tid: False}, p)
    assert cts._read_overrides(p) == {tid: False}

class _Fake:
    def call(self, m, s, p):
        if m == "validate_save":
            return {"ok": True}
        return {"silence_source": "default", "silence_value": 800,
                "interrupt_source": "default", "interrupt_value": 300,
                "cooldown_source": "default", "cooldown_value": 500,
                "env_override": False}

def test_voice_save_judged_before_write(tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "settings_path", lambda: tmp_path / "s.json")
    with pytest.raises(ValueError):
        vs.save_voice_settings(min_silence_duration_ms={"api_key": "SECRET"},
                               interrupt_min_ms="false",
                               interrupt_cooldown_ms=-5, client=_Fake())
    assert not (tmp_path / "s.json").exists()
    vs.save_voice_settings(min_silence_duration_ms=800, interrupt_min_ms=300,
                           interrupt_cooldown_ms=500, client=_Fake())
    assert json.loads((tmp_path / "s.json").read_text())[
        "min_silence_duration_ms"] == 800

def test_voice_load_deep_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "settings_path", lambda: tmp_path / "s.json")
    (tmp_path / "s.json").write_text("[" * 100000 + "]" * 100000)
    assert vs.load_voice_settings(client=_Fake())[
        "min_silence_duration_ms"] == 800
    (tmp_path / "s.json").write_text(
        '{"min_silence_duration_ms":400,"min_silence_duration_ms":1200}')
    # duplicate keys rejected -> defaults via verdict, no crash
    assert vs.load_voice_settings(client=_Fake())[
        "min_silence_duration_ms"] == 800
