"""tools-install-clear 2026-12-27 guard: qrcode wired, voice piper fallback."""
import pathlib


def test_qrcode_wired_and_generates(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from src.ai.tools.oss_tools import qrcode_generate
    out = qrcode_generate("https://example.com/jarvis")
    assert out["success"] is True, out
    p = pathlib.Path(out["path"])
    assert p.is_file() and p.stat().st_size > 100
    assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
    entry = [e for e in PLUGIN_TOOL_CATALOG if e["name"] == "qrcode"][0]
    assert entry["available"] is True
    assert "qrcode" in {t.name for t in build_plugin_tools()}
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES
    assert "jarvis.plugin.qrcode" in CHAT_TOOL_GRADES


def test_voice_speak_piper_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    import src.ai.tools.voice_tools as vt
    from src.common.engines import EngineUnavailableError

    class Boom:
        def synthesize(self, *a, **k):
            raise EngineUnavailableError("no kokoro model")

    monkeypatch.setattr(vt, "get_tts_provider", lambda: Boom())
    import src.ai.tools.oss_tools as oss
    monkeypatch.setattr(oss, "tts_piper", lambda text="", **k: {
        "success": True, "status": "ok", "engine": "piper",
        "path": str(tmp_path / "p.wav"), "bytes": 10})
    out = vt.voice_speak("你好")
    assert out["success"] is True, out
    assert out["engine"] == "piper"


def test_dependency_declarations():
    root = pathlib.Path(__file__).resolve().parents[1]
    py = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert '"qrcode' in py
    assert '"yt-dlp' in py
