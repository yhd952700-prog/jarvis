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
        "piper": shutil.which("piper") or "",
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
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=_TIMEOUT)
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
    fmt = out_format.strip().lower().lstrip(".") if isinstance(out_format, str) else ""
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
    if target.is_dir():
        return _fail("failed", "输出路径是目录，不是文件。")
    try:
        if src.resolve() == target.resolve():
            return _fail("failed", "输出不能与源文件相同。")
    except OSError:
        return _fail("failed", "输出路径不合法。")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return _fail("failed", "输出目录建不了（父路径不是目录）。")
    try:
        proc = subprocess.run(
            [exe, "-nostdin", "-y", "-i", str(src), str(target)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        return _fail("failed", "FFmpeg 转换超时。")
    except OSError:
        return _fail("failed", "FFmpeg 启动失败。")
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
        proc = subprocess.run(
            args, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=_DOWNLOAD_TIMEOUT)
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


# ---------------------------------------------------------------------------
# tools-connect-b（Hughes 2026-12-26 待接排批，许可证干净）：
# 地图 OSM（ODbL 数据，Nominatim 政策）/ Piper（MIT，声音模型逐个核、
# 按需装不进仓）/ ECharts（Apache-2.0，只出图表规格不引 CDN）/
# CalDAV 客户端（caldav 双许可按 Apache-2.0，委托既有 sync_caldav
# 唯一权威）/ Argos Translate（MIT，离线模型按需装不自动下载）。
# 全部 B 档默认关；未装如实 unavailable，不假装。
# ---------------------------------------------------------------------------
import math as _math
import urllib.parse as _urlparse
import urllib.request as _urlrequest

_CHART_TYPES = {"bar", "line", "pie"}


def map_osm_search(query: str = "", limit: int = 5,
                   **kwargs: Any) -> Dict[str, Any]:
    """地点搜索（OpenStreetMap Nominatim，数据 ODbL，须署名）。"""
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        return _fail("failed", "给一个地点名字才能查地图。")
    if isinstance(limit, bool) or not isinstance(limit, int) \
            or not 1 <= limit <= 10:
        return _fail("failed", "limit 只支持 1 到 10。")
    qs = _urlparse.urlencode(
        {"q": query.strip(), "format": "jsonv2", "limit": limit})
    req = _urlrequest.Request(
        f"https://nominatim.openstreetmap.org/search?{qs}",
        headers={"User-Agent": "Jarvis/2.0 (local personal workbench)"})
    try:
        with _urlrequest.urlopen(req, timeout=15) as resp:
            rows = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception:
        return _fail("unavailable", "地图服务连不上，稍后再试。")
    if not isinstance(rows, list):
        return _fail("failed", "地图服务返回不合法。")
    places = []
    for row in rows[:limit]:
        if not isinstance(row, dict):
            continue
        try:
            lat, lon = float(row["lat"]), float(row["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (_math.isfinite(lat) and _math.isfinite(lon)
                and -90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        places.append({
            "name": str(row.get("display_name") or "")[:300],
            "lat": lat, "lon": lon,
            "map_url": ("https://www.openstreetmap.org/"
                        f"?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}"),
        })
    return _ok({"status": "ok", "engine": "openstreetmap",
                "attribution": "© OpenStreetMap contributors (ODbL)",
                "places": places})


def tts_piper(text: str = "", model: str = "",
              **kwargs: Any) -> Dict[str, Any]:
    """文字 -> wav（本机 Piper 外部进程 MIT，第二语音引擎）。

    声音模型（.onnx）放数据目录 piper/，逐个核许可证后按需装，
    不进仓、不自动下载。首选语音仍是 voice_speak（Kokoro）。
    """
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        return _fail("failed", "给一段文字（2000 字内）才能合成语音。")
    exe = shutil.which("piper")
    if not exe:
        return _fail("unavailable",
                     "本机未装 Piper，装好后可用；首选语音不受影响。")
    model_dir = (data_dir() / "piper").resolve()
    name = model if isinstance(model, str) and model.strip() else ""
    if name:
        if "/" in name or "\\" in name or not name.endswith(".onnx"):
            return _fail("failed", "模型名不合法（数据目录 piper/ 下的 .onnx）。")
        model_path = model_dir / name
    else:
        found = sorted(model_dir.glob("*.onnx")) if model_dir.is_dir() else []
        model_path = found[0] if found else model_dir / ""
    if not model_path.is_file():
        return _fail("unavailable",
                     "数据目录 piper/ 下还没有声音模型，装好后可用。")
    out_dir = data_dir() / "voice" / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / time.strftime("piper-%Y%m%d-%H%M%S.wav")
    try:
        proc = subprocess.run(
            [exe, "--model", str(model_path), "--output_file", str(target)],
            input=text, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        return _fail("failed", "Piper 合成超时。")
    if proc.returncode != 0 or not target.is_file():
        return _fail("failed", (proc.stderr or "Piper 失败")[-300:])
    return _ok({"status": "ok", "engine": "piper",
                "path": str(target), "bytes": target.stat().st_size})


def chart_echarts_spec(title: str = "", chart_type: str = "bar",
                       labels: Any = None, values: Any = None,
                       **kwargs: Any) -> Dict[str, Any]:
    """数据 -> ECharts 图表规格（Apache-2.0 规格，前端本地渲染）。

    只出 option JSON，不引 CDN、不假装已渲染；用量岛 uPlot 不变。
    """
    if not isinstance(title, str) or len(title) > 120:
        return _fail("failed", "标题不合法（120 字内）。")
    if chart_type not in _CHART_TYPES:
        return _fail("failed", "chart_type 只支持 bar、line、pie。")
    if not isinstance(labels, list) or not isinstance(values, list) \
            or not labels or len(labels) != len(values) or len(labels) > 200:
        return _fail("failed", "labels 与 values 须等长非空列表（200 内）。")
    clean_labels, clean_values = [], []
    for label, value in zip(labels, values):
        if not isinstance(label, str) or len(label) > 80:
            return _fail("failed", "labels 须为短文本。")
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not _math.isfinite(float(value)):
            return _fail("failed", "values 须为有限数字。")
        clean_labels.append(label)
        clean_values.append(float(value))
    if chart_type == "pie":
        option: Dict[str, Any] = {
            "title": {"text": title},
            "series": [{"type": "pie", "data": [
                {"name": n, "value": v}
                for n, v in zip(clean_labels, clean_values)]}],
        }
    else:
        option = {
            "title": {"text": title},
            "xAxis": {"type": "category", "data": clean_labels},
            "yAxis": {"type": "value"},
            "series": [{"type": chart_type, "data": clean_values}],
        }
    return _ok({"status": "ok", "engine": "echarts-spec", "option": option})


def caldav_calendar_sync(url: str = "", username: str = "",
                         password: str = "",
                         **kwargs: Any) -> Dict[str, Any]:
    """CalDAV 外部日历同步进本机库（委托既有 sync_caldav 唯一权威）。

    caldav 双许可按 Apache-2.0 使用；密码只用于本次连接，不存储、
    不进返回值/日志。只收 https（本机 localhost http 除外）。
    """
    if not isinstance(url, str) or not url.strip() \
            or not isinstance(username, str) or not username.strip() \
            or not isinstance(password, str) or not password:
        return _fail("failed", "给 CalDAV 地址、账号和密码才能同步。")
    parsed = urlparse(url.strip())
    local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
    if parsed.scheme != "https" and not (local and parsed.scheme == "http"):
        return _fail("failed", "CalDAV 地址须为 https（本机除外）。")
    if not parsed.netloc:
        return _fail("failed", "CalDAV 地址不合法。")
    from src.calendar_ledger.calendar_store import sync_caldav
    from src.common.engines import EngineUnavailableError
    try:
        imported = sync_caldav(url.strip(), username.strip(), password)
    except EngineUnavailableError:
        return _fail("unavailable", "本机未装 caldav，装好后可用。")
    except Exception:
        return _fail("failed", "CalDAV 同步失败（地址/账号/网络）。")
    return _ok({"status": "ok", "engine": "caldav", "imported": imported})


def translate_argos(text: str = "", from_code: str = "zh",
                    to_code: str = "en", **kwargs: Any) -> Dict[str, Any]:
    """离线翻译（Argos Translate MIT，模型按需装不自动下载）。

    模型网关翻译（voice/translate 唯一权威）不变；Argos 是离线
    可选档，未装库/未装语言包如实 unavailable，不编译文。
    """
    # Codes judged by translate_value (translate-check
    # 2026-12-26): the old regex refused "ZH"/"zh_cn" that every
    # other surface normalizes, passed "zh-CN"/"en-US" then
    # exact-matched installed "zh"/"en" and falsely reported the
    # pack uninstalled, and same-language identity could read
    # as a translation. Surrogate text cannot be encoded.
    from src.common.translate_value import (
        supported_translate_language_or_none,
        translated_text_or_none,
        translate_target_or_none,
        translate_text_or_none,
    )

    if translate_text_or_none(text) is None or not text.strip():
        return _fail("failed", "给一段文字（5000 字内）才能翻译。")
    from_tag = translate_target_or_none(from_code)
    to_tag = translate_target_or_none(to_code)
    if from_tag is None or to_tag is None:
        return _fail("failed", "语言代码不合法（如 zh、en）。")
    if from_tag.split("-", 1)[0] == to_tag.split("-", 1)[0]:
        return _fail("failed", "源语言和目标语言相同，不用翻译。")
    try:
        import argostranslate.translate as _argos
    except Exception:
        return _fail("unavailable",
                     "本机未装 Argos Translate，装好后可离线翻译。")
    try:
        installed = _argos.get_installed_languages()
        by_code = {}
        for lang in installed or []:
            code = getattr(lang, "code", None)
            if isinstance(code, str) and code:
                by_code[code] = lang
        from_resolved = supported_translate_language_or_none(
            from_tag, by_code)
        to_resolved = supported_translate_language_or_none(
            to_tag, by_code)
        if from_resolved is None or to_resolved is None:
            return _fail("unavailable",
                         "该语言包未装，装好后可离线翻译（不自动下载）。")
        src, dst = by_code[from_resolved], by_code[to_resolved]
        translation = src.get_translation(dst)
        if translation is None:
            return _fail("unavailable",
                         "该语言包未装，装好后可离线翻译（不自动下载）。")
        out = translated_text_or_none(translation.translate(text))
    except Exception:
        return _fail("failed", "Argos 翻译失败。")
    if out is None:
        return _fail("failed", "Argos 翻译失败。")
    return _ok({"status": "ok", "engine": "argos-translate",
                "from_code": from_resolved, "to_code": to_resolved,
                "text": out})
