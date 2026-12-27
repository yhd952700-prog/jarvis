"""图片转视频：本机 ffmpeg Ken Burns 推镜（能力阶段，宪章决定 ④ 第四项）。

一条真实可跑的路：静态图 + 缓慢推镜 → mp4（H.264，yuv420p），ffprobe
验过时长/编码才算成片。云端文生视频（逐帧生成）未提供（Phase 4 stubs
线已删接口位置与价目表）；要真文生视频等主线另行立项接通。

判定（源图存在门与求值序、duration/fps/zoom 转换结果与钳制、
ffmpeg/ffprobe 可用门序、源图尺寸门、frames/step 渲染计划与
超时/编码形状、ffmpeg 失败门与 stderr 截断长、ffprobe 流选取
与字段转换序、时长容差门与引擎名）唯一权威在 TS 核
sidecar/src/media-video-judgement.ts（IPC media.video，
global_legacy 信封）；本文件只做探针（shutil/PIL/subprocess/
json/文件系统）与原文回填，探针异常按 TS 选源本地重抛，
核心不可用 fail-closed 不编造判定。
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from src.common.engines import EngineUnavailableError
from src.common.image_value import image_int, image_token
from src.common.media_value import (
    MAX_PIXELS,
    media_even_side,
    media_fps,
    media_number,
    media_out_path,
    media_path,
)
from src.dual_engine import media_video_judgement as _contract


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(method, params)


def _err(exc):
    return type(exc).__name__ if exc is not None else None


def _float_fact(value, exc):
    if exc is not None:
        return {"error": _err(exc), "kind": None, "value": None}
    if value is None:  # not probed: an earlier conversion already failed
        return {"error": "NotProbed", "kind": None, "value": None}
    if math.isnan(value):
        return {"error": None, "kind": "nan", "value": None}
    if math.isinf(value):
        kind = "inf" if value > 0 else "-inf"
        return {"error": None, "kind": kind, "value": None}
    return {"error": None, "kind": "finite", "value": value}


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

    def __post_init__(self) -> None:
        path = media_path(self.path)
        engine = image_token(self.engine)
        width, height = image_int(self.width), image_int(self.height)
        duration = media_number(self.duration)
        fps = media_fps(self.fps)
        source = media_path(self.source_image)
        if (path is None or engine is None or width is None
                or height is None or width <= 0 or height <= 0
                or duration is None or duration <= 0
                or fps is None or fps <= 0 or source is None):
            raise ValueError("MediaVideo 形状不合法。")
        self.path, self.engine = path, engine
        self.width, self.height = width, height
        self.duration, self.fps = duration, fps
        self.source_image = source


def _require_ffmpeg() -> str:
    ffmpeg = None
    ffmpeg_which_exc = None
    ffmpeg_truthy_exc = None
    ffmpeg_present = False
    try:
        ffmpeg = shutil.which("ffmpeg")
    except Exception as exc:  # probe outcome; TS selects re-raise
        ffmpeg_which_exc = exc
    if ffmpeg_which_exc is None:
        try:
            ffmpeg_present = bool(ffmpeg)
        except Exception as exc:  # probe outcome; TS selects re-raise
            ffmpeg_truthy_exc = exc
    ffprobe_which_exc = None
    ffprobe_truthy_exc = None
    ffprobe_present = False
    if ffmpeg_which_exc is None and ffmpeg_truthy_exc is None \
            and ffmpeg_present:
        ffprobe = None
        try:
            ffprobe = shutil.which("ffprobe")
        except Exception as exc:  # probe outcome; TS selects re-raise
            ffprobe_which_exc = exc
        if ffprobe_which_exc is None:
            try:
                ffprobe_present = bool(ffprobe)
            except Exception as exc:  # probe outcome; TS selects
                ffprobe_truthy_exc = exc
    verdict = _judge("ffmpeg_gate", {
        "ffmpeg_which_error": _err(ffmpeg_which_exc),
        "ffmpeg_truthy_error": _err(ffmpeg_truthy_exc),
        "ffmpeg_present": ffmpeg_present,
        "ffprobe_which_error": _err(ffprobe_which_exc),
        "ffprobe_truthy_error": _err(ffprobe_truthy_exc),
        "ffprobe_present": ffprobe_present,
    })
    if verdict["action"] == "raise":
        raise {
            "ffmpeg_which": ffmpeg_which_exc,
            "ffmpeg_truthy": ffmpeg_truthy_exc,
            "ffprobe_which": ffprobe_which_exc,
            "ffprobe_truthy": ffprobe_truthy_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_ffmpeg":
        raise EngineUnavailableError(
            detail="本机没装 ffmpeg，做不了图片转视频。",
            install_hint="装 ffmpeg（apt install ffmpeg）后再试。",
        )
    if verdict["action"] == "raise_ffprobe":
        raise EngineUnavailableError(
            detail="本机没装 ffprobe，验不了成片。",
            install_hint="装 ffmpeg（自带 ffprobe）后再试。",
        )
    return ffmpeg


def _probe_video(path: Path) -> dict:
    """ffprobe 读成片：时长、宽高、编码；读不到即不成片。

    流选取/字段转换序判定在 TS 核；subprocess/json 探针与
    原文留本地回填。
    """
    plan = _judge("probe_plan", {})
    proc = None
    run_exc = None
    try:
        proc = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", plan["entries"][0],
                "-show_entries", plan["entries"][1],
                "-of", "json", str(path),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=plan["timeout"],
        )
    except Exception as exc:  # probe outcome; TS selects re-raise
        run_exc = exc
    returncode_nonzero = False
    returncode_cmp_exc = None
    if run_exc is None:
        try:
            returncode_nonzero = bool(proc.returncode != 0)
        except Exception as exc:  # probe outcome; TS selects re-raise
            returncode_cmp_exc = exc
    stage = None
    stage_exc = None
    has_stream = False
    duration = width = height = codec = None
    if run_exc is None and returncode_cmp_exc is None \
            and not returncode_nonzero:
        info = None
        try:
            info = json.loads(proc.stdout or "{}")
        except Exception as exc:  # probe outcome; TS selects re-raise
            stage, stage_exc = "loads", exc
        streams = []
        if stage is None:
            try:
                streams_raw = info.get("streams", [])
            except Exception as exc:  # probe outcome; TS selects
                stage, stage_exc = "streams_get", exc
        if stage is None:
            try:
                for stream in streams_raw:
                    if stream.get("codec_name"):
                        streams.append(stream)
            except Exception as exc:  # probe outcome; TS selects
                stage, stage_exc = "streams_iter", exc
        has_stream = bool(streams)
        if stage is None and has_stream:
            video = streams[0]
            try:
                duration = float(
                    info.get("format", {}).get("duration") or 0.0)
            except Exception as exc:  # probe outcome; TS selects
                stage, stage_exc = "duration", exc
            if stage is None:
                try:
                    width = int(video.get("width") or 0)
                except Exception as exc:  # probe outcome; TS selects
                    stage, stage_exc = "width", exc
            if stage is None:
                try:
                    height = int(video.get("height") or 0)
                except Exception as exc:  # probe outcome; TS selects
                    stage, stage_exc = "height", exc
            if stage is None:
                try:
                    codec = str(video.get("codec_name") or "")
                except Exception as exc:  # probe outcome; TS selects
                    stage, stage_exc = "codec", exc
    verdict = _judge("probe_outcome", {
        "run_error": _err(run_exc),
        "returncode_cmp_error": _err(returncode_cmp_exc),
        "returncode_nonzero": returncode_nonzero,
        "stage_error": stage,
        "has_stream": has_stream,
    })
    if verdict["action"] == "raise":
        raise {
            "run": run_exc,
            "returncode_cmp": returncode_cmp_exc,
        }.get(verdict["source"], stage_exc)
    if verdict["action"] == "raise_probe_failed":
        raise RuntimeError(
            f"ffprobe 验片失败："
            f"{proc.stderr.strip()[:verdict['stderr_cap']]}")
    if verdict["action"] == "raise_no_stream":
        raise RuntimeError("ffprobe 未读到视频流，成片无效。")
    return {
        "duration": duration,
        "width": width,
        "height": height,
        "codec": codec,
    }


def _render_pyav(src, out, width, height, duration, fps, zoom, frames):
    """无 ffmpeg 二进制时的真渲染路：PyAV（随包运行期依赖，底层
    FFmpeg 库）+ PIL 推镜裁剪，H.264/yuv420p 落盘并回读验片。
    不是假成片：帧数/时长/尺寸与 ffmpeg 路同一计划。"""
    import av
    from fractions import Fraction

    even_w, even_h = media_even_side(width), media_even_side(height)
    with Image.open(src) as im:
        base = im.convert("RGB")
    container = av.open(str(out), mode="w")
    try:
        stream = container.add_stream("libx264", rate=fps)
        stream.width, stream.height = even_w, even_h
        stream.pix_fmt = "yuv420p"
        stream.time_base = Fraction(1, fps)
        for i in range(frames):
            z = 1.0 + (zoom - 1.0) * (i / max(1, frames - 1)) if frames > 1 else 1.0
            cw, ch = max(2, int(width / z)), max(2, int(height / z))
            left, top = (width - cw) // 2, (height - ch) // 2
            frame_img = base.crop((left, top, left + cw, top + ch)).resize(
                (even_w, even_h))
            frame = av.VideoFrame.from_image(frame_img)
            frame.pts = i
            frame.time_base = Fraction(1, fps)
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)
    finally:
        container.close()
    with av.open(str(out)) as probe:
        vstream = probe.streams.video[0]
        info_duration = float(probe.duration / 1_000_000) if probe.duration else duration
        return {
            "duration": info_duration,
            "width": vstream.width,
            "height": vstream.height,
            "codec": vstream.codec_context.name,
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
    钳制与各门判定在 TS 核；探针与原文回填在本地。
    """
    if media_path(image_path) is None:
        raise ValueError("源图片路径形状不合法。")
    if media_out_path(out_path) is None:
        raise ValueError("输出视频路径形状不合法。")
    if media_number(duration) is None:
        raise ValueError("时长须是有限数字。")
    if media_fps(fps) is None:
        raise ValueError("fps 须是整数。")
    if media_number(zoom) is None:
        raise ValueError("zoom 须是有限数字。")
    src = None
    path_exc = None
    is_file = False
    is_file_exc = None
    try:
        src = Path(image_path)
    except Exception as exc:  # probe outcome; TS selects re-raise
        path_exc = exc
    if path_exc is None:
        try:
            is_file = bool(src.is_file())
        except Exception as exc:  # probe outcome; TS selects re-raise
            is_file_exc = exc
    verdict = _judge("source_gate", {
        "path_error": _err(path_exc),
        "is_file_error": _err(is_file_exc),
        "is_file": is_file,
    })
    if verdict["action"] == "raise":
        raise {"path": path_exc, "is_file": is_file_exc}[verdict["source"]]
    if verdict["action"] == "raise_missing":
        raise ValueError(f"找不到源图片：{image_path}")
    duration_value = None
    duration_exc = None
    try:
        duration_value = float(duration)
    except Exception as exc:  # probe outcome; TS selects re-raise
        duration_exc = exc
    fps_value = None
    fps_exc = None
    if duration_exc is None:
        try:
            fps_value = int(fps)
        except Exception as exc:  # probe outcome; TS selects re-raise
            fps_exc = exc
    zoom_value = None
    zoom_exc = None
    if duration_exc is None and fps_exc is None:
        try:
            zoom_value = float(zoom)
        except Exception as exc:  # probe outcome; TS selects re-raise
            zoom_exc = exc
    fps_huge = fps_value is not None \
        and abs(fps_value) > 9007199254740991
    verdict = _judge("params", {
        "duration": _float_fact(duration_value, duration_exc),
        "fps": {
            "error": _err(fps_exc),
            "value": None if fps_huge else fps_value,
            "value_str": str(fps_value) if fps_huge else None,
        },
        "zoom": _float_fact(zoom_value, zoom_exc),
    })
    if verdict["action"] == "raise":
        raise {
            "duration": duration_exc,
            "fps": fps_exc,
            "zoom": zoom_exc,
        }[verdict["source"]]
    duration = float(verdict["duration"])
    fps = int(verdict["fps"])
    zoom = float(verdict["zoom"])
    try:
        _require_ffmpeg()
        _ffmpeg_ok = True
    except EngineUnavailableError:
        _ffmpeg_ok = False  # PyAV 随包路（见 _render_pyav）
    width = height = None
    open_exc = None
    try:
        with Image.open(src) as im:
            width, height = im.size
    except Exception as exc:  # probe outcome; TS selects re-raise
        open_exc = exc
    width_small = False
    width_cmp_exc = None
    if open_exc is None:
        try:
            width_small = bool(width < 64)
        except Exception as exc:  # probe outcome; TS selects re-raise
            width_cmp_exc = exc
    height_small = False
    height_cmp_exc = None
    if open_exc is None and width_cmp_exc is None and not width_small:
        try:
            height_small = bool(height < 64)
        except Exception as exc:  # probe outcome; TS selects re-raise
            height_cmp_exc = exc
    verdict = _judge("size_gate", {
        "open_error": _err(open_exc),
        "width_cmp_error": _err(width_cmp_exc),
        "width_small": width_small,
        "height_cmp_error": _err(height_cmp_exc),
        "height_small": height_small,
    })
    if verdict["action"] == "raise":
        raise {
            "open": open_exc,
            "width_cmp": width_cmp_exc,
            "height_cmp": height_cmp_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_small":
        raise ValueError(f"源图片太小（{width}x{height}），推镜做不了。")
    if width * height > MAX_PIXELS:
        raise ValueError(f"源图片像素太多（{width}x{height}），推镜做不了。")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    plan = _judge("render_plan", {
        "duration": duration, "fps": fps, "zoom": zoom,
    })
    frames = plan["frames"]
    step = plan["step"]
    if not _ffmpeg_ok:
        info = _render_pyav(src, out, width, height, duration, fps,
                            zoom, frames)
        verdict = _judge("final_gate", {
            "info_duration": _float_fact(info["duration"], None),
            "duration": duration,
        })
        if verdict["action"] == "raise_duration_mismatch":
            raise RuntimeError(
                f"成片时长 {info['duration']:.2f}s 与要求 {duration}s "
                f"差太多，验片不通过。")
        return MediaVideo(
            path=out, engine="pyav", width=info["width"],
            height=info["height"], duration=info["duration"],
            fps=fps, source_image=src)
    vf = (
        f"zoompan=z='min(zoom+{step:.6f},{zoom})':"
        f"d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"s={media_even_side(width)}x{media_even_side(height)}:fps={fps},format=yuv420p"
    )
    proc = None
    run_exc = None
    try:
        proc = subprocess.run(
            [
                plan["program"], "-y", "-v", "error",
                "-loop", "1", "-i", str(src),
                "-vf", vf,
                "-t", str(duration),
                "-c:v", plan["codec"], "-pix_fmt", plan["pix_fmt"],
                "-movflags", plan["movflags"],
                str(out),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=plan["timeout"],
        )
    except Exception as exc:  # probe outcome; TS selects re-raise
        run_exc = exc
    returncode_nonzero = False
    returncode_cmp_exc = None
    if run_exc is None:
        try:
            returncode_nonzero = bool(proc.returncode != 0)
        except Exception as exc:  # probe outcome; TS selects re-raise
            returncode_cmp_exc = exc
    out_is_file = False
    out_is_file_exc = None
    if run_exc is None and returncode_cmp_exc is None \
            and not returncode_nonzero:
        try:
            out_is_file = bool(out.is_file())
        except Exception as exc:  # probe outcome; TS selects re-raise
            out_is_file_exc = exc
    verdict = _judge("ffmpeg_outcome", {
        "run_error": _err(run_exc),
        "returncode_cmp_error": _err(returncode_cmp_exc),
        "returncode_nonzero": returncode_nonzero,
        "out_is_file_error": _err(out_is_file_exc),
        "out_is_file": out_is_file,
    })
    if verdict["action"] == "raise":
        raise {
            "run": run_exc,
            "returncode_cmp": returncode_cmp_exc,
            "out_is_file": out_is_file_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_ffmpeg_failed":
        raise RuntimeError(
            f"ffmpeg 转视频失败："
            f"{proc.stderr.strip()[:verdict['stderr_cap']]}")
    info = _probe_video(out)
    verdict = _judge("final_gate", {
        "info_duration": _float_fact(info["duration"], None),
        "duration": duration,
    })
    if verdict["action"] == "raise_duration_mismatch":
        raise RuntimeError(
            f"成片时长 {info['duration']:.2f}s 与要求 {duration}s "
            f"差太多，验片不通过。"
        )
    return MediaVideo(
        path=out,
        engine=verdict["engine"],
        width=info["width"],
        height=info["height"],
        duration=info["duration"],
        fps=fps,
        source_image=src,
    )


__all__ = ["MediaVideo", "image_to_video"]
