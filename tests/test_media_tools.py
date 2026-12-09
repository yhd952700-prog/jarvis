"""媒体工具烟测（能力阶段，宪章决定 ④ 第四项）。

覆盖：程序化渲染确定性、出图 auto fallback、显式 out_path 越界拒绝、
Pollinations 实测（不可达则 skip）、ffmpeg 推镜成片验时长、注册表只含
三条真实引擎（云端文生视频已删，无此入口）、工具注册与分档。conftest
把 JARVIS_DATA_DIR 指到 tmp_path/data（测试隔离），出图/出视频都落临时数据目录。
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest
from PIL import Image

from src.ai.tools.media_tools import image_generate, video_generate
from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES
from src.media import providers as media_providers
from src.media.providers import generate_image, list_providers
from src.media.video import image_to_video


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def test_procedural_image_is_deterministic(tmp_path):
    out = tmp_path / "imgs"
    a = generate_image("sunset over the sea", engine="procedural", width=512, height=512, out_dir=out)
    b = generate_image("sunset over the sea", engine="procedural", width=512, height=512, out_dir=out)
    assert a.engine == "procedural"
    assert a.format == "PNG" and (a.width, a.height) == (512, 512)
    assert _md5(a.path) == _md5(b.path)
    with Image.open(a.path) as im:
        assert im.size == (512, 512)


def test_image_generate_procedural_tool():
    result = image_generate("forest in the morning", engine="procedural", width=512, height=512)
    assert result["success"] is True
    assert result["engine"] == "procedural"
    path = Path(result["path"])
    assert path.is_file() and path.stat().st_size > 1000
    with Image.open(path) as im:
        assert im.size == (512, 512)


def test_image_generate_auto_falls_back_when_cloud_fails(monkeypatch):
    def _boom(*args, **kwargs):
        raise RuntimeError("simulated network down")

    monkeypatch.setattr("src.media.providers._pollinations_image", _boom)
    result = image_generate("a red apple", engine="auto", width=512, height=512)
    assert result["success"] is True
    assert result["engine"] == "procedural"
    assert result.get("fallback_from") == "pollinations"
    assert "simulated network down" in result.get("note", "")


def test_image_generate_rejects_empty_prompt():
    result = image_generate("", engine="procedural")
    assert result["success"] is False


def test_image_generate_rejects_outside_data_dir():
    result = image_generate("a cat", engine="procedural", out_path="/tmp/evil.jpg")
    assert result["success"] is False
    assert "数据目录" in result.get("error", "")


def test_image_generate_pollinations_live():
    result = image_generate(
        "a red apple on a wooden table", engine="pollinations", width=512, height=512
    )
    if not result["success"]:
        pytest.skip(f"Pollinations unreachable in this run: {result.get('error')}")
    assert result["engine"] == "pollinations"
    path = Path(result["path"])
    assert path.is_file() and path.stat().st_size > 1000
    with Image.open(path) as im:
        assert im.size[0] >= 256 and im.size[1] >= 256


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="no ffmpeg on this machine")
def test_video_from_image(tmp_path):
    img = generate_image("night stars", engine="procedural", width=512, height=512, out_dir=tmp_path)
    video = image_to_video(img.path, tmp_path / "clip.mp4", duration=3.0, fps=24)
    assert video.engine == "kenburns"
    assert abs(video.duration - 3.0) < 0.6
    assert video.path.is_file() and video.path.stat().st_size > 1000


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="no ffmpeg on this machine")
def test_video_generate_from_prompt(monkeypatch):
    def _boom(*args, **kwargs):
        raise RuntimeError("simulated network down")

    monkeypatch.setattr("src.media.providers._pollinations_image", _boom)
    result = video_generate(prompt="desert dunes", duration=3.0)
    assert result["success"] is True
    assert result["engine"] == "kenburns"
    assert abs(result["duration"] - 3.0) < 0.6
    assert Path(result["path"]).is_file()
    assert Path(result["generated_image"]).is_file()


def test_video_generate_needs_prompt_or_image():
    result = video_generate()
    assert result["success"] is False


def test_cloud_video_entry_is_gone():
    """云端文生视频已删（Phase 4 stubs 线）：入口不存在，注册表无云端行。

    不留“配个 Key 就能用”的壳：函数、价目表、注册表行三处全无；要真文生
    视频等主线另行立项接通 + 成本上限。
    """
    assert not hasattr(media_providers, "generate_video_cloud")
    assert not hasattr(media_providers, "CLOUD_VIDEO_OPTIONS")
    assert not hasattr(media_providers, "CloudVideoOption")
    with pytest.raises(ImportError):
        from src.media.providers import generate_video_cloud  # noqa: F401


def test_providers_registry_lists_only_real_engines():
    rows = list_providers()
    names = {row["name"] for row in rows}
    assert names == {"pollinations", "procedural", "kenburns"}
    assert not any(name.startswith("cloud:") for name in names)
    assert all(row["status"] == "available" for row in rows)


def test_media_tools_wired():
    catalog = {entry["id"]: entry for entry in PLUGIN_TOOL_CATALOG}
    assert catalog["jarvis.media.image"]["name"] == "image_generate"
    assert catalog["jarvis.media.video"]["name"] == "video_generate"
    built = {tool.name for tool in build_plugin_tools()}
    assert {"image_generate", "video_generate"} <= built
    for tool_id in ("jarvis.media.image", "jarvis.media.video"):
        grade = CHAT_TOOL_GRADES[tool_id]
        assert grade["grade"] == "B"
        assert grade["default_enabled"] is False
