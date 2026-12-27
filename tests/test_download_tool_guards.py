"""download-tool guards: yt-dlp external-process tool (Hughes wider rule)."""
import json
import shutil

from src.ai.tools.oss_tools import media_download_ytdlp, oss_tool_status


def test_status_honest():
    out = oss_tool_status()
    assert out["success"] is True
    assert bool(out["yt_dlp"]) == bool(shutil.which("yt-dlp"))


def test_shape_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    assert media_download_ytdlp("")["success"] is False
    assert media_download_ytdlp(123)["success"] is False
    assert media_download_ytdlp("ftp://example.com/v")["success"] is False
    assert media_download_ytdlp("https://example.com/v", kind="exe")["success"] is False
    assert media_download_ytdlp("--exec=rm https://example.com")["success"] is False


def test_unavailable_honest_and_recorded(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    if shutil.which("yt-dlp"):
        return
    out = media_download_ytdlp("https://example.com/watch?v=1")
    assert out["success"] is False and out["status"] == "unavailable"
    log = tmp_path / "data" / "downloads" / "download-log.jsonl"
    rows = [json.loads(x) for x in log.read_text().splitlines() if x.strip()]
    assert rows and rows[-1]["url"] == "https://example.com/watch?v=1"
    assert rows[-1]["status"] == "unavailable"


def test_registered_default_off_visible():
    from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
    ids = {c["id"] for c in PLUGIN_TOOL_CATALOG}
    assert "jarvis.tools.download" in ids
    names = {t.name for t in build_plugin_tools()}
    assert "media_download_ytdlp" in names
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES
    assert CHAT_TOOL_GRADES["jarvis.tools.download"]["default_enabled"] is False
