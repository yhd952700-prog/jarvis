"""Settings residual-shape guards (settings-check 2026-12-27)."""
import json

import pytest

from src.gateway import chat_tool_settings as cts
from src.gateway import system_settings as ss
from src.voice import settings as vs
from src.dual_engine import voice_settings as dv


def _tid():
    return next(t for t in cts.known_tool_ids()
                if t != cts.WEB_SEARCH_TOOL_ID)


def test_chat_tool_switch_judged(tmp_path):
    p = str(tmp_path / "tools.json")
    tid = _tid()
    with pytest.raises(ValueError):
        cts.set_chat_tool_enabled(tid, "false", path=p)
    with pytest.raises(ValueError) as exc:
        cts.set_chat_tool_enabled({"api_key": "SECRET"}, True, path=p)
    assert "SECRET" not in str(exc.value)
    assert cts.grade_for({"api_key": "SECRET"})["grade"] == "C"
    assert cts.is_chat_tool_enabled({"x": 1}, path=p) is False
    with pytest.raises(ValueError):
        cts.is_chat_tool_enabled(tid, path={"x": 1})
    # stored unknown / unbounded keys are dropped, not rewritten
    (tmp_path / "tools.json").write_text(json.dumps(
        {"tools": {"unknown.tool": True, "x" * 100000: True,
                   tid: "false"}}))
    assert cts.is_chat_tool_enabled(tid, path=p) == \
        cts.CHAT_TOOL_GRADES[tid]["default_enabled"]
    cts.set_chat_tool_enabled(tid, True, path=p)
    kept = json.loads((tmp_path / "tools.json").read_text())["tools"]
    assert list(kept) == [tid]


class _Fake:
    def __init__(self, verdict):
        self.verdict = verdict

    def call(self, method, space, params):
        return self.verdict


def test_voice_adapter_verdict_judged():
    assert vs.validate_voice_settings(
        min_silence_duration_ms=800,
        client=_Fake({"ok": True, "field": None})) is None
    # "false" is not a pass; garbage verdict fails closed
    with pytest.raises(ValueError):
        vs.validate_voice_settings(
            min_silence_duration_ms=999,
            client=_Fake({"ok": "false", "field": "silence"}))
    with pytest.raises(ValueError):
        vs.validate_voice_settings(
            min_silence_duration_ms=800, client=_Fake("garbage"))
    with pytest.raises(ValueError):
        vs.load_voice_settings(client=_Fake({"ok": True}))
    with pytest.raises(ValueError) as exc:
        vs.save_voice_settings(
            min_silence_duration_ms={"api_key": "SECRET"},
            client=_Fake({"ok": False, "field": "silence"}))
    assert "SECRET" not in str(exc.value)


def test_voice_load_env_override_judged():
    out = vs.load_voice_settings(client=_Fake({
        "silence_source": "default", "silence_value": 800,
        "interrupt_source": "default", "interrupt_value": 300,
        "cooldown_source": "default", "cooldown_value": 500,
        "env_override": "false"}))
    assert out["env_override"]["min_silence_duration_ms"] is False
    assert out["min_silence_duration_ms"] == 800


def test_dual_voice_contract_judged():
    assert dv.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    with pytest.raises(dv.VoiceSettingsContractError):
        dv.build_request({"x": 1}, "global_legacy", {})
    with pytest.raises(dv.VoiceSettingsContractError) as exc:
        dv.unwrap_response({"ok": False, "error": {
            "name": {"api_key": "SECRET"},
            "message": {"k": "SECRET2"}}})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(dv.VoiceSettingsContractError):
        dv.unwrap_response("garbage")
    with pytest.raises(dv.VoiceSettingsContractError):
        dv.unwrap_response({"ok": False, "error": "garbage"})

    class Side:
        def call(self, *a, **k):
            return {"nope": 1}

    with pytest.raises(dv.SidecarUnavailableError):
        dv.sidecar_transport(Side())(
            {"method": "validate_save", "space_id": "global_legacy",
             "params": {}})

    def boom(request):
        raise RuntimeError("SECRET-XYZ")

    with pytest.raises(dv.SidecarUnavailableError) as exc:
        dv.VoiceSettingsClient(boom).call(
            "validate_save", "global_legacy", {})
    assert "SECRET" not in str(exc.value)


def test_system_settings_aggregate_judged(monkeypatch):
    import src.ai.key_limits as kl
    import src.ai.model_config as mc

    class Store:
        def list_models(self, **k):
            return [{"id": {"api_key": "SECRET"}, "provider": ["x"]},
                    "garbage", {"id": "m1", "provider": "p"}]

        def default_id(self, **k):
            return {"api_key": "SECRET"}

    monkeypatch.setattr(mc, "get_model_config_store", lambda: Store())
    monkeypatch.setattr(
        kl, "key_status_payload",
        lambda r: {"key_present": "false"} if isinstance(r, dict)
        else "garbage")
    out = ss._models_section("alice")
    assert "SECRET" not in json.dumps(out)
    assert out["count"] == 1 and out["models"][0]["id"] == "m1"
    assert out["models"][0]["configured"] is False
    assert out["default_id"] is None

    ctx = type("C", (), {"principal": {"api_key": "SECRET"},
                         "is_root": "false", "standalone": 1,
                         "subtree": "alice"})()
    acct = ss._account_section(ctx)
    assert acct == {"principal": "", "is_root": False,
                    "standalone": False, "subtree_size": 0}

    monkeypatch.setattr(ss, "_logs_section", lambda: (_ for _ in ()).throw(
        RuntimeError("SECRET-XYZ")))
    monkeypatch.setattr(ss, "_models_section",
                        lambda p: {"models": [], "count": 0,
                                   "default_id": None})
    monkeypatch.setattr(ss, "_usage_section", lambda c: {})
    ctx2 = type("C", (), {"principal": "alice", "is_root": False,
                          "standalone": True, "subtree": []})()
    agg = ss.get_system_settings(ctx2)
    assert "SECRET" not in json.dumps(agg)
    assert agg["ok"] is False and "error" in agg["logs"]
