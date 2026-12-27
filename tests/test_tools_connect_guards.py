"""tools-connect guards: Tesseract/FFmpeg external-process tools."""
import shutil

import pytest

from src.ai.tools.oss_tools import (
    media_convert_ffmpeg, ocr_tesseract, oss_tool_status)


def test_status_honest():
    out = oss_tool_status()
    assert out["success"] is True
    assert bool(out["ffmpeg"]) == bool(shutil.which("ffmpeg"))
    assert bool(out["tesseract"]) == bool(shutil.which("tesseract"))


def test_ocr_shape_and_unavailable(tmp_path):
    assert ocr_tesseract("")["success"] is False
    assert ocr_tesseract(123)["success"] is False
    img = tmp_path / "a.png"; img.write_bytes(b"x")
    assert ocr_tesseract(str(img), lang="eng;rm")["success"] is False
    if not shutil.which("tesseract"):
        out = ocr_tesseract(str(img))
        assert out["success"] is False and out["status"] == "unavailable"


def test_convert_shape(tmp_path):
    assert media_convert_ffmpeg("")["success"] is False
    assert media_convert_ffmpeg("x.wav", out_format="exe")["success"] is False
    assert media_convert_ffmpeg(str(tmp_path / "no.wav"))["success"] is False


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_convert_real_ffmpeg(tmp_path, monkeypatch):
    import subprocess
    src = tmp_path / "tone.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i",
                    "sine=frequency=440:duration=1", str(src)],
                   check=True, capture_output=True)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    out = media_convert_ffmpeg(str(src), out_format="mp3")
    assert out["success"] is True and out["bytes"] > 0


def test_registered_default_off():
    from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
    ids = {c["id"] for c in PLUGIN_TOOL_CATALOG}
    assert {"jarvis.tools.ocr", "jarvis.tools.convert"} <= ids
    names = {t.name for t in build_plugin_tools()}
    assert {"ocr_tesseract", "media_convert_ffmpeg"} <= names
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES
    for tid in ("jarvis.tools.ocr", "jarvis.tools.convert"):
        assert CHAT_TOOL_GRADES[tid]["default_enabled"] is False
