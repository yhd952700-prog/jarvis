"""图片转视频：本机 ffmpeg Ken Burns 推镜（能力阶段，宪章决定 ④ 第四项）。

一条真实可跑的路：静态图 + 缓慢推镜 → mp4（H.264，yuv420p），ffprobe
验过时长/编码才算成片。文生视频（逐帧生成）本机跑不动，只做云端接口
位置，见 ``src/media/providers.py::generate_video_cloud``。
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PIL import Image

from src.common.engines import EngineUnavailableError


@dataclass
class MediaVideo:
    """一段图片转视频的落盘结果。"""

    path: Path
    engine: str
    width: int
    height: int
    duration: float
    fps: int
    source_image: Path


def _require_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise EngineUnavailableError(
            detail="本机没装 ffmpeg，做不了图片转视频。",
            install_hint="装 ffmpeg（apt install ffmpeg）后再试。",
        )
    if not shutil.which("ffprobe"):
        raise EngineUnavailableError(
            detail="本机没装 ffprobe，验不了成片。",
            install_hint="装 ffmpeg（自带 ffprobe）后再试。",
        )
    return ffmpeg


def _probe_video(path: Path) -> dict:
    """ffprobe 读成片：时长、宽高、编码；读不到即不成片。"""
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-show_entries", "stream=codec_name,width,height",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True, timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe 验片失败：{proc.stderr.strip()[:200]}")
    info = json.loads(proc.stdout or "{}")
    streams = [s for s in info.get("streams", []) if s.get("codec_name")]
    if not streams:
        raise RuntimeError("ffprobe 未读到视频流，成片无效。")
    video = streams[0]
    return {
        "duration": float(info.get("format", {}).get("duration") or 0.0),
        "width": int(video.get("width") or 0),
        "height": int(video.get("height") or 0),
        "codec": str(video.get("codec_name") or ""),
    }


def image_to_video(
    image_path: str | Path,
    out_path: str | Path,
    duration: float = 5.0,
    fps: int = 24,
    zoom: float = 1.15,
) -> MediaVideo:
    """一张图 → 一段推镜视频（Ken Burns）。

    duration 限 1–30 秒；fps 限 12–30；zoom 为终点放大倍数（1.0–1.5）。
    """
    src = Path(image_path)
    if not src.is_file():
        raise ValueError(f"找不到源图片：{image_path}")
    duration = max(1.0, min(30.0, float(duration)))
    fps = max(12, min(30, int(fps)))
    zoom = max(1.0, min(1.5, float(zoom)))
    _require_ffmpeg()
    with Image.open(src) as im:
        width, height = im.size
    if width < 64 or height < 64:
        raise ValueError(f"源图片太小（{width}x{height}），推镜做不了。")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(duration * fps))
    step = (zoom - 1.0) / max(frames, 1)
    vf = (
        f"zoompan=z='min(zoom+{step:.6f},{zoom})':"
        f"d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"s={width}x{height}:fps={fps},format=yuv420p"
    )
    proc = subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", str(src),
            "-vf", vf,
            "-t", str(duration),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(out),
        ],
        capture_output=True, text=True, timeout=300,
    )
    if proc.returncode != 0 or not out.is_file():
        raise RuntimeError(f"ffmpeg 转视频失败：{proc.stderr.strip()[:300]}")
    info = _probe_video(out)
    if abs(info["duration"] - duration) > 0.6:
        raise RuntimeError(
            f"成片时长 {info['duration']:.2f}s 与要求 {duration}s 差太多，验片不通过。"
        )
    return MediaVideo(
        path=out,
        engine="kenburns",
        width=info["width"],
        height=info["height"],
        duration=info["duration"],
        fps=fps,
        source_image=src,
    )


__all__ = ["MediaVideo", "image_to_video"]
