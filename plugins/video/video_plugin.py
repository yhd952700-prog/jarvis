"""
Video Processing Plugin for Jarvis AI OS

Provides video info extraction, frame extraction, thumbnail generation,
format conversion interface, and subtitle extraction.

Capabilities:
- get_info: Get video file information
- extract_frame: Extract a single frame at a specific time
- extract_frames: Extract multiple frames
- generate_thumbnail: Generate a thumbnail image
- extract_subtitles: Extract subtitles from video
- get_thumbnail: Get thumbnail from video
"""

import os
import struct
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from pathlib import Path

from ..plugin_base import (
    BasePlugin,
    PluginMetadata,
    PluginStatus,
    PluginExecutionError,
)
from src.common.media_value import (
    media_number,
    media_path,
    video_dimension,
    video_extract_max,
    video_flag,
    video_frame_format,
    video_frame_ok,
    video_interval,
    video_out_file,
    video_source_path,
    video_timestamp,
    video_track_index,
)

_MAX_SUBTITLE_BYTES = 16 * 1024 * 1024


def _capture_dims_ok(cap, cv2) -> bool:
    """帧尺寸解码前封顶：cap 报告的宽高超像素上限（media_value
    MAX_PIXELS 16MP）就不 read，巨帧不整帧展开进内存；尺寸
    未知（0）放行，read 后形状检查兜底。"""
    width = int(media_number(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 0)
    height = int(media_number(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 0)
    if width <= 0 or height <= 0:
        return True
    return video_frame_ok(width, height)


@dataclass
class VideoInfo:
    """Information about a video file."""
    file_path: str
    file_size: int
    duration_seconds: float
    width: int
    height: int
    resolution: str
    codec: str
    fps: float
    bitrate: int
    audio_codec: str = ""
    audio_channels: int = 0
    audio_sample_rate: int = 0
    format: str = ""
    frame_count: int = 0


@dataclass
class FrameExtractionResult:
    """Result of frame extraction."""
    video_path: str
    output_dir: str
    frames_extracted: int
    frame_files: List[str]
    timestamps: List[float]


class VideoPlugin(BasePlugin):
    """Video processing plugin with analysis and manipulation capabilities.

    Supports info extraction, frame extraction, thumbnail generation,
    format conversion, and subtitle extraction.

    Example:
        plugin = VideoPlugin()
        plugin.initialize()
        plugin.activate()

        info = plugin.get_info("video.mp4")
        print(info.duration_seconds)
    """

    SUPPORTED_FORMATS = [
        "mp4", "avi", "mkv", "mov", "wmv", "flv", "webm", "m4v",
        "mpg", "mpeg", "3gp", "ts", "ogv",
    ]

    def __init__(self) -> None:
        """Initialize the video plugin."""
        metadata = PluginMetadata(
            name="video",
            version="1.0.0",
            description="Video processing and analysis plugin",
            author="Jarvis AI OS Team",
            categories=["media", "video", "utility"],
            keywords=["video", "frame", "thumbnail", "extract", "subtitle"],
            requires_internet=False,
            dependencies=[],
        )
        super().__init__(metadata)

        self._has_opencv: bool = False
        self._has_ffmpeg: bool = False

    # ==================== Lifecycle Methods ====================

    def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Initialize the video plugin."""
        if config is not None and type(config) is not dict:
            self._set_error("Initialization failed: invalid config")
            return False
        try:
            try:
                import cv2  # noqa: F401  (availability probe)
                self._has_opencv = True
            except ImportError:
                self._has_opencv = False

            # Check for ffmpeg
            self._has_ffmpeg = self._check_ffmpeg()

            self._set_status(PluginStatus.INITIALIZED)
            return True
        except Exception as e:
            self._set_error(f"Initialization failed: {type(e).__name__}")
            return False

    def activate(self) -> bool:
        """Activate the video plugin."""
        try:
            self._set_status(PluginStatus.ACTIVE)
            return True
        except Exception as e:
            self._set_error(f"Activation failed: {type(e).__name__}")
            return False

    def deactivate(self) -> bool:
        """Deactivate the video plugin."""
        try:
            self._set_status(PluginStatus.INACTIVE)
            return True
        except Exception as e:
            self._set_error(type(e).__name__)
            return False

    def shutdown(self) -> bool:
        """Shut down the video plugin."""
        try:
            self._set_status(PluginStatus.SHUTDOWN)
            return True
        except Exception as e:
            self._set_error(type(e).__name__)
            return False

    def get_capabilities(self) -> List[str]:
        """Return the list of capabilities."""
        return [
            "get_info",
            "extract_frame",
            "extract_frames",
            "generate_thumbnail",
            "extract_subtitles",
            "get_supported_formats",
            "is_available",
        ]

    # ==================== Video Processing Methods ====================

    def is_available(self) -> bool:
        """Check if video processing is available."""
        return video_flag(self._has_opencv) or video_flag(self._has_ffmpeg)

    def get_info(self, video_path: str) -> VideoInfo:
        """Get information about a video file.

        Args:
            video_path: Path to the video file.

        Returns:
            VideoInfo with video metadata.
        """
        self._ensure_active()
        self._increment_call_count()

        path = video_source_path(video_path)
        if path is None:
            if media_path(video_path) is not None and not Path(
                    str(video_path)).exists():
                raise FileNotFoundError("Video file not found")
            raise PluginExecutionError("Invalid video path")
        ext = path.suffix.lower().lstrip(".")
        if ext not in self.SUPPORTED_FORMATS:
            raise PluginExecutionError("Unsupported video format")
        file_size = path.stat().st_size

        if video_flag(self._has_opencv):
            return self._get_info_opencv(path, ext, file_size)
        elif video_flag(self._has_ffmpeg):
            return self._get_info_ffmpeg(path, ext, file_size)
        else:
            # Basic info from file header
            return self._get_info_basic(path, ext, file_size)

    def extract_frame(
        self,
        video_path: str,
        output_path: str,
        timestamp_seconds: float,
    ) -> bool:
        """Extract a single frame at a specific timestamp.

        Args:
            video_path: Path to the video file.
            output_path: Path to save the frame image.
            timestamp_seconds: Time in seconds to extract frame.

        Returns:
            True if frame extraction succeeded.
        """
        self._ensure_active()
        self._increment_call_count()
        src = video_source_path(video_path)
        out = video_out_file(output_path, src)
        ts = video_timestamp(timestamp_seconds)
        if src is None or out is None or ts is None:
            raise PluginExecutionError("Invalid frame extraction request")
        if not video_flag(self._has_opencv):
            raise PluginExecutionError(
                "OpenCV is required for frame extraction"
            )
        import cv2

        cap = cv2.VideoCapture(str(src))
        if not cap.isOpened():
            raise PluginExecutionError("Could not open video")
        if not _capture_dims_ok(cap, cv2):
            cap.release()
            raise PluginExecutionError(
                "Video frame pixels exceed limit, refusing to decode")
        try:
            fps = media_number(cap.get(cv2.CAP_PROP_FPS))
            if fps is not None and fps > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(ts * fps))
            else:
                cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000)
            ret, frame = cap.read()
            if ret is not True or frame is None:
                return False
            shape = getattr(frame, "shape", None)
            if shape is not None and len(shape) >= 2 and not video_frame_ok(
                    int(shape[1]), int(shape[0])):
                return False
            return cv2.imwrite(str(out), frame) is True
        except PluginExecutionError:
            raise
        except Exception:
            return False
        finally:
            cap.release()

    def extract_frames(
        self,
        video_path: str,
        output_dir: str,
        interval_seconds: float = 1.0,
        max_frames: Optional[int] = None,
        start_seconds: float = 0.0,
        end_seconds: Optional[float] = None,
        output_format: str = "jpg",
    ) -> FrameExtractionResult:
        """Extract multiple frames at regular intervals.

        Args:
            video_path: Path to the video file.
            output_dir: Directory to save extracted frames.
            interval_seconds: Time between frames in seconds.
            max_frames: Maximum number of frames to extract.
            start_seconds: Start time in seconds.
            end_seconds: End time in seconds.
            output_format: Output image format (jpg, png).

        Returns:
            FrameExtractionResult with extracted frame info.
        """
        self._ensure_active()
        self._increment_call_count()
        src = video_source_path(video_path)
        out_dir = media_path(output_dir)
        interval = video_interval(interval_seconds)
        cap_max = video_extract_max(max_frames)
        start_s = video_timestamp(start_seconds)
        end_s = None if end_seconds is None else video_timestamp(end_seconds)
        fmt = video_frame_format(output_format)
        if (src is None or out_dir is None or interval is None
                or cap_max is None or start_s is None or fmt is None
                or (end_seconds is not None and end_s is None)
                or (end_s is not None and end_s < start_s)):
            raise PluginExecutionError("Invalid frame extraction request")
        try:
            if out_dir.exists() and not out_dir.is_dir():
                raise PluginExecutionError("Invalid output directory")
            out_dir.mkdir(parents=True, exist_ok=True)
        except PluginExecutionError:
            raise
        except OSError:
            raise PluginExecutionError("Invalid output directory") from None
        if not video_flag(self._has_opencv):
            raise PluginExecutionError("OpenCV is required for frame extraction")
        import cv2

        cap = cv2.VideoCapture(str(src))
        if not cap.isOpened():
            raise PluginExecutionError("Could not open video")
        if not _capture_dims_ok(cap, cv2):
            cap.release()
            raise PluginExecutionError(
                "Video frame pixels exceed limit, refusing to decode")
        try:
            fps = media_number(cap.get(cv2.CAP_PROP_FPS))
            total = media_number(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = (total / fps if fps and fps > 0 and total
                        and total > 0 else 0)
            if end_s is None:
                end_s = duration
            frame_files: List[str] = []
            timestamps: List[float] = []
            current = start_s
            while current <= end_s and len(frame_files) < cap_max:
                if fps and fps > 0:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, int(current * fps))
                else:
                    cap.set(cv2.CAP_PROP_POS_MSEC, current * 1000)
                ret, frame = cap.read()
                if ret is not True or frame is None:
                    break
                target = out_dir / f"frame_{len(frame_files):06d}.{fmt}"
                if cv2.imwrite(str(target), frame) is not True:
                    break
                frame_files.append(str(target))
                timestamps.append(round(current, 3))
                current += interval
            return FrameExtractionResult(
                video_path=str(src),
                output_dir=str(out_dir),
                frames_extracted=len(frame_files),
                frame_files=frame_files,
                timestamps=timestamps,
            )
        finally:
            cap.release()

    def generate_thumbnail(
        self,
        video_path: str,
        output_path: str,
        timestamp_seconds: Optional[float] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> bool:
        """Generate a thumbnail image from a video.

        Args:
            video_path: Path to the video file.
            output_path: Path to save the thumbnail.
            timestamp_seconds: Frame time to use. Default: 10% of duration.
            width: Thumbnail width. Maintains aspect if only one is set.
            height: Thumbnail height.

        Returns:
            True if thumbnail generation succeeded.
        """
        self._ensure_active()
        self._increment_call_count()
        src = video_source_path(video_path)
        out = video_out_file(output_path, src)
        ts = (None if timestamp_seconds is None
              else video_timestamp(timestamp_seconds))
        width_j = None if width is None else video_dimension(width)
        height_j = None if height is None else video_dimension(height)
        if (src is None or out is None
                or (timestamp_seconds is not None and ts is None)
                or (width is not None and width_j is None)
                or (height is not None and height_j is None)):
            raise PluginExecutionError("Invalid thumbnail request")
        if not video_flag(self._has_opencv):
            raise PluginExecutionError("OpenCV is required for thumbnail generation")
        import cv2

        cap = cv2.VideoCapture(str(src))
        if not cap.isOpened():
            raise PluginExecutionError("Could not open video")
        if not _capture_dims_ok(cap, cv2):
            cap.release()
            raise PluginExecutionError(
                "Video frame pixels exceed limit, refusing to decode")
        try:
            fps = media_number(cap.get(cv2.CAP_PROP_FPS))
            total = media_number(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = (total / fps if fps and fps > 0 and total
                        and total > 0 else 0)
            if ts is None:
                ts = duration * 0.1
            if fps and fps > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(ts * fps))
            else:
                cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000)
            ret, frame = cap.read()
            if ret is not True or frame is None:
                if total and total > 0:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, int(total) // 2)
                    ret, frame = cap.read()
            if ret is not True or frame is None:
                return False
            if width_j or height_j:
                h, w = int(frame.shape[0]), int(frame.shape[1])
                if width_j and height_j:
                    new_size = (width_j, height_j)
                elif width_j:
                    new_size = (width_j, max(1, int(h * width_j / w)))
                else:
                    new_size = (max(1, int(w * height_j / h)), height_j)
                if not video_frame_ok(new_size[0], new_size[1]):
                    return False
                frame = cv2.resize(frame, new_size,
                                   interpolation=cv2.INTER_AREA)
            return cv2.imwrite(str(out), frame) is True
        except PluginExecutionError:
            raise
        except Exception:
            return False
        finally:
            cap.release()

    def extract_subtitles(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        track_index: int = 0,
    ) -> Dict[str, Any]:
        """Extract subtitles from a video file.

        Args:
            video_path: Path to the video file.
            output_path: Path to save subtitle file. Optional.
            track_index: Subtitle track index.

        Returns:
            Dict with subtitle info and content.
        """
        self._ensure_active()
        self._increment_call_count()
        result = {
            "success": False,
            "track_count": 0,
            "subtitle_text": "",
            "output_file": None,
            "format": "",
            "error": None,
        }
        path = video_source_path(video_path)
        track = video_track_index(track_index)
        if path is None or track is None:
            result["error"] = "Invalid subtitle request"
            return result
        if output_path is None:
            out = path.with_suffix(".srt")
            if video_out_file(out, path) is None:
                result["error"] = "Invalid subtitle request"
                return result
        else:
            out = video_out_file(output_path, path)
            if out is None:
                result["error"] = "Invalid subtitle request"
                return result
        if out.exists() or out.is_symlink():
            result["error"] = "Subtitle output already exists"
            return result
        if not video_flag(self._has_ffmpeg):
            result["error"] = "ffmpeg is required for subtitle extraction"
            return result
        tmp = None
        try:
            import json
            import subprocess

            probe = subprocess.run(
                ["ffprobe", "-v", "quiet", "-print_format", "json",
                 "-show_streams", "-select_streams", "s", str(path)],
                capture_output=True, text=True, timeout=60)
            if probe.returncode != 0:
                result["error"] = "Subtitle probe failed"
                return result
            info = json.loads(probe.stdout or "{}")
            streams = info.get("streams") if type(info) is dict else None
            if type(streams) is not list:
                result["error"] = "Subtitle probe failed"
                return result
            result["track_count"] = len(streams)
            if track >= len(streams):
                result["error"] = "Subtitle track not found"
                return result
            tmp = out.with_name(f".{out.stem}.tmp-{os.getpid()}.srt")
            if tmp.exists():
                result["error"] = "Subtitle extraction failed"
                return result
            extract = subprocess.run(
                ["ffmpeg", "-y", "-i", str(path), "-map",
                 f"0:s:{track}", str(tmp)],
                capture_output=True, timeout=120)
            if (extract.returncode != 0 or not tmp.is_file()
                    or tmp.stat().st_size > _MAX_SUBTITLE_BYTES):
                result["error"] = "Subtitle extraction failed"
                return result
            from src.common.atomic_write import read_bounded_bytes

            text = read_bounded_bytes(tmp, _MAX_SUBTITLE_BYTES).decode(
                "utf-8", errors="replace")
            try:
                os.link(tmp, out)
            except FileExistsError:
                result["error"] = "Subtitle output already exists"
                return result
            tmp.unlink()
            tmp = None
            result["success"] = True
            result["subtitle_text"] = text
            result["output_file"] = str(out)
            result["format"] = "srt"
        except Exception as exc:
            result["error"] = type(exc).__name__
        finally:
            if tmp is not None:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
        return result

    def get_supported_formats(self) -> List[str]:
        """Get list of supported video formats."""
        return list(self.SUPPORTED_FORMATS)

    # ==================== Internal Helpers ====================

    def _check_ffmpeg(self) -> bool:
        """Check if ffmpeg is available on the system."""
        try:
            import subprocess
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                timeout=5,
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def _get_info_opencv(self, path: Path, ext: str, file_size: int) -> VideoInfo:
        """Get video info using OpenCV."""
        import cv2

        cap = cv2.VideoCapture(str(path))

        try:
            if not cap.isOpened():
                return self._get_info_basic(path, ext, file_size)
            fps = media_number(cap.get(cv2.CAP_PROP_FPS)) or 0.0
            frame_count = int(media_number(
                cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0)
            width = int(media_number(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 0)
            height = int(media_number(
                cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 0)
            if width <= 0 or height <= 0 or frame_count < 0 or fps < 0:
                return self._get_info_basic(path, ext, file_size)
            duration = frame_count / fps if fps > 0 else 0
            bitrate = int((file_size * 8) / max(duration, 1))

            codec_int = int(media_number(cap.get(cv2.CAP_PROP_FOURCC)) or 0)
            codec = "".join([
                chr((codec_int >> 8 * i) & 0xFF)
                for i in range(4)
            ]).strip("\x00")

            resolution = f"{width}x{height}"

            return VideoInfo(
                file_path=str(path),
                file_size=file_size,
                duration_seconds=round(duration, 3),
                width=width,
                height=height,
                resolution=resolution,
                codec=codec or "unknown",
                fps=round(fps, 2),
                bitrate=bitrate,
                format=ext,
                frame_count=frame_count,
            )
        finally:
            cap.release()

    def _get_info_ffmpeg(self, path: Path, ext: str, file_size: int) -> VideoInfo:
        """Get video info using ffprobe."""
        try:
            import subprocess
            import json

            cmd = [
                "ffprobe", "-v", "quiet",
                "-print_format", "json",
                "-show_format", "-show_streams",
                str(path),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True,
                                    timeout=60)
            if result.returncode != 0:
                return self._get_info_basic(path, ext, file_size)
            info = json.loads(result.stdout or "{}")
            if type(info) is not dict:
                return self._get_info_basic(path, ext, file_size)

            video_stream = None
            audio_stream = None

            streams = info.get("streams")
            for stream in streams if type(streams) is list else []:
                if type(stream) is not dict:
                    continue
                if stream.get("codec_type") == "video" and video_stream is None:
                    video_stream = stream
                elif stream.get("codec_type") == "audio" and audio_stream is None:
                    audio_stream = stream

            fmt = info.get("format")
            fmt = fmt if type(fmt) is dict else {}
            duration = max(0.0, media_number(fmt.get("duration")) or 0.0)
            bitrate = max(0, int(media_number(fmt.get("bit_rate")) or 0))

            width = 0
            height = 0
            fps = 0.0
            codec = ""
            frame_count = 0

            if video_stream:
                width = max(0, int(media_number(
                    video_stream.get("width")) or 0))
                height = max(0, int(media_number(
                    video_stream.get("height")) or 0))
                raw_codec = video_stream.get("codec_name")
                codec = (raw_codec[:64] if isinstance(raw_codec, str)
                         and raw_codec.isprintable() else "")
                fps_str = video_stream.get("r_frame_rate")
                if isinstance(fps_str, str) and "/" in fps_str:
                    num_s, _, den_s = fps_str.partition("/")
                    num = media_number(num_s)
                    den = media_number(den_s)
                    if num is not None and den and den > 0 and num >= 0:
                        fps = num / den
                frame_count = max(0, int(media_number(
                    video_stream.get("nb_frames")) or 0))
                if frame_count == 0 and fps > 0:
                    frame_count = int(duration * fps)

            audio_codec = ""
            audio_channels = 0
            audio_sample_rate = 0
            if audio_stream:
                raw_audio = audio_stream.get("codec_name")
                audio_codec = (raw_audio[:64] if isinstance(raw_audio, str)
                               and raw_audio.isprintable() else "")
                audio_channels = max(0, int(media_number(
                    audio_stream.get("channels")) or 0))
                audio_sample_rate = max(0, int(media_number(
                    audio_stream.get("sample_rate")) or 0))

            return VideoInfo(
                file_path=str(path),
                file_size=file_size,
                duration_seconds=round(duration, 3),
                width=width,
                height=height,
                resolution=f"{width}x{height}",
                codec=codec,
                fps=round(fps, 2),
                bitrate=bitrate,
                audio_codec=audio_codec,
                audio_channels=audio_channels,
                audio_sample_rate=audio_sample_rate,
                format=ext,
                frame_count=frame_count,
            )
        except Exception:
            return self._get_info_basic(path, ext, file_size)

    def _get_info_basic(self, path: Path, ext: str, file_size: int) -> VideoInfo:
        """Get basic video info from file header (limited)."""
        width = 0
        height = 0
        duration = 0.0

        try:
            # Try to parse MP4 header
            if ext == "mp4" or ext == "m4v":
                width, height, duration = self._parse_mp4_header(path)
        except Exception:
            pass

        if type(width) is not int or width < 0:
            width = 0
        if type(height) is not int or height < 0:
            height = 0
        duration = max(0.0, media_number(duration) or 0.0)
        return VideoInfo(
            file_path=str(path),
            file_size=file_size,
            duration_seconds=round(duration, 3),
            width=width,
            height=height,
            resolution=f"{width}x{height}" if width and height else "unknown",
            codec="unknown",
            fps=0.0,
            bitrate=int((file_size * 8) / max(duration, 1)),
            format=ext,
        )

    def _parse_mp4_header(self, path: Path) -> Tuple[int, int, float]:
        """Parse basic info from MP4 file header."""
        width = 0
        height = 0
        duration = 0.0

        try:
            with open(path, "rb") as f:
                # Read enough of the file to find moov atom
                data = f.read(1024 * 1024)  # Read 1MB

            # Find mvhd atom (movie header) for duration
            mvhd_pos = data.find(b"mvhd")
            if mvhd_pos > 0 and mvhd_pos + 32 < len(data):
                # mvhd atom: version(1) + flags(3) + ctime(4) + mtime(4)
                # + timescale(4) + duration(4)
                timescale_pos = mvhd_pos + 20
                if timescale_pos + 8 < len(data):
                    timescale = struct.unpack(">I", data[timescale_pos:timescale_pos+4])[0]
                    duration_val = struct.unpack(">I", data[timescale_pos+4:timescale_pos+8])[0]
                    if timescale > 0:
                        duration = duration_val / timescale

            # Find tkhd for video dimensions
            tkhd_pos = data.find(b"tkhd")
            if tkhd_pos > 0 and tkhd_pos + 84 < len(data):
                # tkhd has width and height at the end (fixed-point 16.16)
                width_pos = tkhd_pos + 80
                height_pos = tkhd_pos + 84
                if height_pos + 4 < len(data):
                    width_raw = struct.unpack(">I", data[width_pos:width_pos+4])[0]
                    height_raw = struct.unpack(">I", data[height_pos:height_pos+4])[0]
                    width = width_raw >> 16
                    height = height_raw >> 16

        except Exception:
            pass

        return width, height, duration
