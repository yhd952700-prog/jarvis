"""开源外部进程技能工具：Tesseract OCR + FFmpeg 媒体转换 + yt-dlp 下载。

Hughes 2026-12-26 批准技能/工具开源补上。两件都走本机外部进程
（不链接、不打包二进制）：Tesseract（Apache-2.0）与 FFmpeg
（LGPL-2.1+ 构建；GPL 构建须单独批，本模块只调用用户本机已装的
ffmpeg 外部进程并在 NOTICE 登记，绝不随包分发 GPL 构建）。

诚实边界：二进制未装如实报 unavailable 并给安装指路，不假装
识别/转换成功；OCR 首选仍是 RapidOCR（src/ocr 唯一权威），
Tesseract 是可选第二引擎工具，不取代它。Pandoc（GPL）不接。
yt-dlp（Unlicense 本体）按 Hughes 2026-12-26 18:43 PST 更宽规矩接：
Hughes 让下的就下、不拦内容；工具页可见可开关（B 档默认关），
每次下载记录落数据目录 downloads/download-log.jsonl 可查。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from src.ai.tools.base import tool_fail as _fail, tool_ok as _ok
from src.common.engines import data_dir
from src.media.providers import media_out_dir

_LANG_RE = re.compile(r"^[a-z]{3}(_[a-z]+)?(\+[a-z]{3}(_[a-z]+)?)*$")
_FORMATS = {"mp3", "wav", "m4a", "ogg", "mp4", "webm", "gif",
            "png", "jpg", "webp"}
_TIMEOUT = 120
_DOWNLOAD_TIMEOUT = 1800


def oss_tool_status() -> Dict[str, Any]:
    """本机外部工具可用性（真探 which，不假报）。"""
    return _ok({
        "tesseract": shutil.which("tesseract") or "",
        "ffmpeg": shutil.which("ffmpeg") or "",
        "ffprobe": shutil.which("ffprobe") or "",
        "yt_dlp": shutil.which("yt-dlp") or "",
    })


def ocr_tesseract(image_path: str = "", lang: str = "eng",
                  **kwargs: Any) -> Dict[str, Any]:
    """图片 -> 文字（本机 Tesseract 外部进程，Apache-2.0）。"""
    if not isinstance(image_path, str) or not image_path.strip():
        return _fail("failed", "给一张图片路径才能识别。")
    if not isinstance(lang, str) or not _LANG_RE.match(lang):
        return _fail("failed", "语言代码不合法（如 eng、chi_sim、eng+chi_sim）。")
    exe = shutil.which("tesseract")
    if not exe:
        return _fail("unavailable",
                     "本机未装 Tesseract，装好后可用；OCR 首选 RapidOCR 不受影响。")
    src = Path(image_path)
    if not src.is_file():
        return _fail("failed", "找不到源图片。")
    try:
        proc = subprocess.run(
            [exe, str(src), "stdout", "-l", lang],
            capture_output=True, text=True, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        return _fail("failed", "Tesseract 识别超时。")
    if proc.returncode != 0:
        return _fail("failed", (proc.stderr or "Tesseract 失败")[:300])
    return _ok({"status": "ok", "engine": "tesseract", "lang": lang,
                "text": proc.stdout[:200_000]})


def media_convert_ffmpeg(input_path: str = "", out_format: str = "mp3",
                         out_path: str = "",
                         **kwargs: Any) -> Dict[str, Any]:
    """音视频/图片格式转换（本机 FFmpeg 外部进程，LGPL 构建）。"""
    if not isinstance(input_path, str) or not input_path.strip():
        return _fail("failed", "给一个源文件路径才能转换。")
    fmt = out_format.lower().lstrip(".") if isinstance(out_format, str) else ""
    if fmt not in _FORMATS:
        return _fail("failed", f"只支持这些格式：{', '.join(sorted(_FORMATS))}。")
    exe = shutil.which("ffmpeg")
    if not exe:
        return _fail("unavailable", "本机未装 FFmpeg，装好后可用。")
    src = Path(input_path)
    if not src.is_file():
        return _fail("failed", "找不到源文件。")
    base = data_dir()
    if out_path:
        if not isinstance(out_path, str):
            return _fail("failed", "输出路径不合法。")
        target = Path(out_path)
        if not target.is_absolute():
            target = base / target
        target = target.resolve()
        if base.resolve() not in target.parents:
            return _fail("failed", "输出须在数据目录内。")
        if target.suffix.lower().lstrip(".") != fmt:
            return _fail("failed", "输出扩展名须与目标格式一致。")
    else:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        target = media_out_dir("converted") / f"converted-{stamp}.{fmt}"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(
            [exe, "-nostdin", "-y", "-i", str(src), str(target)],
            capture_output=True, text=True, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        return _fail("failed", "FFmpeg 转换超时。")
    if proc.returncode != 0 or not target.is_file():
        return _fail("failed", (proc.stderr or "FFmpeg 失败")[-300:])
    return _ok({"status": "ok", "engine": "ffmpeg", "format": fmt,
                "path": str(target), "bytes": target.stat().st_size})


def _download_record(url: str, kind: str, status: str,
                     path: str = "") -> str:
    """下载记录落盘（Hughes 可查）；失败不掩盖主结果。"""
    try:
        log_dir = data_dir() / "downloads"
        log_dir.mkdir(parents=True, exist_ok=True)
        log = log_dir / "download-log.jsonl"
        row = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "url": url, "kind": kind, "status": status, "path": path}
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return str(log)
    except OSError:
        return ""


def media_download_ytdlp(url: str = "", kind: str = "video",
                         **kwargs: Any) -> Dict[str, Any]:
    """下载音视频（本机 yt-dlp 外部进程，Unlicense）。

    Hughes 更宽规矩：让下的就下。只守工具边界：http/https 链接、
    参数列表传参防注入、只写数据目录 downloads/、记录可见。
    """
    if not isinstance(url, str) or not url.strip() or any(
            c.isspace() or ord(c) < 32 for c in url):
        return _fail("failed", "给一个下载链接。")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return _fail("failed", "只支持 http/https 链接。")
    if kind not in ("video", "audio"):
        return _fail("failed", "kind 只支持 video 或 audio。")
    exe = shutil.which("yt-dlp")
    if not exe:
        _download_record(url, kind, "unavailable")
        return _fail("unavailable", "本机未装 yt-dlp，装好后可用。")
    out_dir = data_dir() / "downloads"
    out_dir.mkdir(parents=True, exist_ok=True)
    before = {f.name for f in out_dir.iterdir() if f.is_file()}
    args = [exe, "--no-playlist", "--no-warnings",
            "-o", str(out_dir / "%(title).80s-%(id)s.%(ext)s")]
    if kind == "audio":
        args += ["-x", "--audio-format", "mp3"]
    args += ["--", url]
    try:
        proc = subprocess.run(args, capture_output=True, text=True,
                              timeout=_DOWNLOAD_TIMEOUT)
    except subprocess.TimeoutExpired:
        _download_record(url, kind, "timeout")
        return _fail("failed", "下载超时。")
    new = [f for f in out_dir.iterdir()
           if f.is_file() and f.name not in before
           and f.name != "download-log.jsonl"]
    if proc.returncode != 0 or not new:
        _download_record(url, kind, "failed")
        return _fail("failed", (proc.stderr or "yt-dlp 下载失败")[-300:])
    target = max(new, key=lambda f: f.stat().st_mtime)
    log = _download_record(url, kind, "ok", str(target))
    return _ok({"status": "ok", "engine": "yt-dlp", "kind": kind,
                "path": str(target), "bytes": target.stat().st_size,
                "log": log})
