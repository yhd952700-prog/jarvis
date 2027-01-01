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
import math as _math
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse
import urllib.parse as _urlparse
import urllib.request as _urlrequest

from src.ai.tools.base import tool_fail as _fail, tool_ok as _ok
from src.common.download_value import judged_media_url, redacted_url_for_log
from src.common.sqlite_connection import connect_sqlite_readonly
from src.common.locale_value import ocr_language_or_none
from src.common.zip_value import (
    backup_label_or_none, exact_text_or_none, open_fresh_file)
from src.common.engines import data_dir
from src.media.providers import media_out_dir
from src.common.policy_value import HTTP_SCHEMES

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
    # OCR language delegates locale_value sole authority
    # (locale-check-b): local regex read shadow spellings as
    # garbage and passed duplicates/reserved codes.
    lang = ocr_language_or_none(lang)
    if lang is None:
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
               "url": redacted_url_for_log(url),
               "kind": kind if type(kind) is str else "",
               "status": status, "path": path}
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
    url = judged_media_url(url)
    if url is None:
        return _fail("failed", "给一个 http/https 下载链接。")
    if type(kind) is not str or kind not in ("video", "audio"):
        return _fail("failed", "kind 只支持 video 或 audio。")
    exe = shutil.which("yt-dlp")
    if not exe:
        _download_record(url, kind, "unavailable")
        return _fail("unavailable", "本机未装 yt-dlp，装好后可用。")
    out_dir = data_dir() / "downloads"
    out_dir.mkdir(parents=True, exist_ok=True)
    before = {f.name for f in out_dir.iterdir()
              if f.is_file() and not f.is_symlink()}
    args = [exe, "--no-playlist", "--no-warnings",
            "-o", str(out_dir / "%(title).80s-%(id)s.%(ext)s")]
    if kind == "audio":
        args += ["-x", "--audio-format", "mp3"]
    args += ["--", url]
    import tempfile as _tempfile
    err_path = None
    try:
        with _tempfile.NamedTemporaryFile(
                dir=out_dir, prefix=".ytdlp-err-", delete=False) as err_fh:
            err_path = Path(err_fh.name)
            proc = subprocess.run(
                args, stdout=subprocess.DEVNULL, stderr=err_fh,
                timeout=_DOWNLOAD_TIMEOUT)
    except subprocess.TimeoutExpired:
        _download_record(url, kind, "timeout")
        return _fail("failed", "下载超时。")
    except OSError:
        _download_record(url, kind, "failed")
        return _fail("failed", "yt-dlp 启动失败。")
    finally:
        if err_path is not None:
            try:
                err_path.unlink(missing_ok=True)
            except OSError:
                pass
    new = [f for f in out_dir.iterdir()
           if f.is_file() and not f.is_symlink() and f.name not in before
           and f.name != "download-log.jsonl"]
    if proc.returncode != 0 or not new:
        _download_record(url, kind, "failed")
        return _fail("failed", "yt-dlp 下载失败。")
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
            raw = resp.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError("geocode response exceeds 2 MiB")
            rows = json.loads(raw.decode("utf-8", "replace"))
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
    """文字 -> wav（本机 Piper 外部进程 GPL-3.0 不进包，第二语音引擎）。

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
    """数据 -> 真图表 SVG（Apache ECharts 6.1.0 整套官方包 SSR）。

    Face 6 (2026-12-31): echarts chosen over chart.js by true run --
    chart.js needs a canvas context (headless node: "can't acquire
    context"), echarts official SSR renders SVG with no DOM. The
    whole official package renders via
    frontend/scripts/echarts-render.mjs; the old spec-only hand-built
    option return is deleted. ECharts not installed -> honest
    unavailable, never a spec dressed as a chart. Usage island
    uPlot stays the settings-chart authority (different face).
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
    node = shutil.which("node")
    script = (Path(__file__).resolve().parents[3]
              / "frontend" / "scripts" / "echarts-render.mjs")
    if not node or not script.is_file():
        return _fail("unavailable",
                     "ECharts 渲染需要 node 与渲染脚本，本机未就绪。")
    payload = json.dumps({
        "title": title, "chart_type": chart_type,
        "labels": clean_labels, "values": clean_values})
    try:
        proc = subprocess.run(
            [node, str(script)], input=payload, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=60)
    except subprocess.TimeoutExpired:
        return _fail("failed", "ECharts 渲染超时。")
    svg = proc.stdout or ""
    if proc.returncode != 0 or not svg.startswith("<svg"):
        return _fail("unavailable",
                     "ECharts 包未安装或渲染失败："
                     + (proc.stderr or "")[-200:])
    out_dir = data_dir() / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / (
        time.strftime("chart-%Y%m%d-%H%M%S")
        + f"-{time.time_ns() % 1_000_000_000:09d}.svg")
    target.write_text(svg, encoding="utf-8")
    return _ok({"status": "ok", "engine": "echarts-6.1.0-ssr",
                "path": str(target), "bytes": len(svg.encode())})


def caldav_calendar_sync(url: str = "", username: str = "",
                         password: str = "",
                         **kwargs: Any) -> Dict[str, Any]:
    """CalDAV 外部日历同步进本机库（委托既有 sync_caldav 唯一权威）。

    caldav 双许可按 Apache-2.0 使用；密码只用于本次连接，不存储、
    不进返回值/日志。只收 https（本机 localhost http 除外）。
    """
    # caldav-check-b: one judgement authority (calendar_value);
    # the old isinstance/urlparse gate ran evil subclass hooks
    # and knew only three loopback spellings.
    from src.common.calendar_value import caldav_url_or_none

    judged_url = caldav_url_or_none(url)
    if judged_url is None \
            or type(username) is not str or not username.strip() \
            or type(password) is not str or not password:
        return _fail("failed", "给 CalDAV 地址、账号和密码才能同步，"
                               "地址须为 https（本机除外）。")
    from src.calendar_ledger.calendar_store import sync_caldav
    from src.common.engines import EngineUnavailableError
    try:
        imported = sync_caldav(judged_url, username.strip(), password)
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
        same_translate_language,
        supported_translate_language_or_none,
        translated_text_or_none,
        translate_target_or_none,
        translate_text_or_none,
    )

    # Judged plain text only (translate-check-e): evil str
    # strip hooks crashed before the try, and the raw subclass
    # rode into the provider.
    judged_text = translate_text_or_none(text)
    if judged_text is None or not judged_text.strip():
        return _fail("failed", "给一段文字（5000 字内）才能翻译。")
    from_tag = translate_target_or_none(from_code)
    to_tag = translate_target_or_none(to_code)
    if from_tag is None or to_tag is None:
        return _fail("failed", "语言代码不合法（如 zh、en）。")
    # Same-language judged by translate_value sole authority
    # (translate-check-e): the local zh-script copy was a
    # second judgement and read sr-Latn -> sr-Cyrl identity.
    if same_translate_language(from_tag, to_tag):
        return _fail("failed", "源语言和目标语言相同，不用翻译。")
    try:
        import argostranslate.translate as _argos
    except Exception:
        return _fail("unavailable",
                     "本机未装 Argos Translate，装好后可离线翻译。")
    try:
        installed = _argos.get_installed_languages()
        # Installed codes normalized by the tag authority,
        # first declaration wins (translate-check-e):
        # "ZH-CN"/"en_US" packs read uninstalled, shadow
        # duplicates silently overwrote.
        from src.common.locale_value import language_tag_or_none

        by_code = {}
        for lang in installed or []:
            code = language_tag_or_none(getattr(lang, "code", None))
            if code is not None and code not in by_code:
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
        out = translated_text_or_none(
            translation.translate(judged_text))
    except Exception:
        return _fail("failed", "Argos 翻译失败。")
    if out is None:
        return _fail("failed", "Argos 翻译失败。")
    return _ok({"status": "ok", "engine": "argos-translate",
                "from_code": from_resolved, "to_code": to_resolved,
                "text": out})


# ---------------------------------------------------------------------------
# tools-ax（Hughes 2026-12-27 补工具并真试能不能用）：
# 图片 Pillow（HPND）/ 音视频探针 ffprobe（FFmpeg LGPL 外部进程）/
# 文档 python-docx（MIT）/ 表格 openpyxl（MIT）/ 数据 SQLite（公有
# 领域，只读）/ 备份 zipfile（PSF 标准库）/ 网络 http 探针（标准库）/
# 通知 notify-send（libnotify LGPL 外部进程，未装如实 unavailable）。
# 语音已有 voice_speak/voice_transcribe/tts_piper 不重复补。
# 全部 B 档默认关；写只进数据目录；失败人话不回吐垃圾。
# ---------------------------------------------------------------------------
_IMAGE_FORMATS = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG",
                  "webp": "WEBP"}
_BACKUP_MAX_FILES = 5000
_BACKUP_MAX_BYTES = 512 * 1024 * 1024


def image_pillow_process(image_path: str = "", out_format: str = "jpg",
                         max_width: int = 0, quality: int = 85,
                         **kwargs: Any) -> Dict[str, Any]:
    """图片缩放/转格式/压缩（Pillow，HPND 宽松许可）。

    只写数据目录 images/；max_width=0 不缩放。未装 Pillow 如实
    unavailable，不假装处理成功。
    """
    if not isinstance(image_path, str) or not image_path.strip():
        return _fail("failed", "给一张图片路径才能处理。")
    fmt = out_format.strip().lower().lstrip(".") \
        if isinstance(out_format, str) else ""
    if fmt not in _IMAGE_FORMATS:
        return _fail("failed", "只支持 jpg、png、webp。")
    if isinstance(max_width, bool) or not isinstance(max_width, int) \
            or not 0 <= max_width <= 20000:
        return _fail("failed", "max_width 只支持 0 到 20000。")
    if isinstance(quality, bool) or not isinstance(quality, int) \
            or not 1 <= quality <= 100:
        return _fail("failed", "quality 只支持 1 到 100。")
    src = Path(image_path)
    if not src.is_file():
        return _fail("failed", "找不到源图片。")
    try:
        from PIL import Image
    except Exception:
        return _fail("unavailable", "本机未装 Pillow，装好后可用。")
    try:
        with Image.open(src) as img:
            # 解码前像素封顶（40MP，与 image_batch/screen_privacy
            # 同口径）：小文件声明巨尺寸时 load() 先展开整图。
            if img.width * img.height > 40_000_000:
                return _fail(
                    "failed",
                    f"图片像素超上限（{img.width}x{img.height}），"
                    "请缩小后再处理。")
            img.load()
            if max_width and img.width > max_width:
                height = max(1, round(img.height * max_width / img.width))
                img = img.resize((max_width, height))
            if _IMAGE_FORMATS[fmt] == "JPEG" and img.mode not in (
                    "RGB", "L"):
                img = img.convert("RGB")
            out_dir = data_dir() / "images"
            out_dir.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            target = out_dir / f"image-{stamp}.{fmt}"
            save_kw: Dict[str, Any] = {}
            if _IMAGE_FORMATS[fmt] in ("JPEG", "WEBP"):
                save_kw["quality"] = quality
            img.save(target, _IMAGE_FORMATS[fmt], **save_kw)
            width, height = img.width, img.height
    except Exception:
        return _fail("failed", "图片处理失败（文件损坏或格式不支持）。")
    return _ok({"status": "ok", "engine": "pillow", "format": fmt,
                "path": str(target), "bytes": target.stat().st_size,
                "width": width, "height": height})


def media_probe_ffprobe(input_path: str = "",
                        **kwargs: Any) -> Dict[str, Any]:
    """音视频信息探针（本机 ffprobe 外部进程，FFmpeg LGPL 构建）。"""
    if not isinstance(input_path, str) or not input_path.strip():
        return _fail("failed", "给一个音视频文件路径才能探针。")
    exe = shutil.which("ffprobe")
    if not exe:
        return _fail("unavailable", "本机未装 ffprobe，装好后可用。")
    src = Path(input_path)
    if not src.is_file():
        return _fail("failed", "找不到源文件。")
    try:
        proc = subprocess.run(
            [exe, "-v", "error", "-show_format", "-show_streams",
             "-of", "json", str(src)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        return _fail("failed", "ffprobe 探针超时。")
    if proc.returncode != 0:
        return _fail("failed", "ffprobe 探针失败（不是音视频文件？）。")
    try:
        info = json.loads(proc.stdout)
    except ValueError:
        return _fail("failed", "ffprobe 返回不合法。")
    streams = []
    for row in info.get("streams") or []:
        if not isinstance(row, dict):
            continue
        streams.append({
            "codec_type": str(row.get("codec_type") or "")[:20],
            "codec_name": str(row.get("codec_name") or "")[:40],
            "width": row.get("width") if isinstance(
                row.get("width"), int) else None,
            "height": row.get("height") if isinstance(
                row.get("height"), int) else None,
        })
    fmt_info = info.get("format") if isinstance(
        info.get("format"), dict) else {}
    try:
        duration = float(fmt_info.get("duration"))
        if not _math.isfinite(duration) or duration < 0:
            duration = 0.0
    except (TypeError, ValueError):
        duration = 0.0
    return _ok({"status": "ok", "engine": "ffprobe",
                "format": str(fmt_info.get("format_name") or "")[:60],
                "duration_seconds": duration, "streams": streams})


def document_docx_text(path: str = "", **kwargs: Any) -> Dict[str, Any]:
    """Word 文档 -> 文字（python-docx，MIT；只读不改原文件）。"""
    if not isinstance(path, str) or not path.strip():
        return _fail("failed", "给一个 .docx 路径才能读。")
    src = Path(path)
    if not src.is_file() or src.suffix.lower() != ".docx":
        return _fail("failed", "找不到 .docx 文件。")
    try:
        import docx
    except Exception:
        return _fail("unavailable", "本机未装 python-docx，装好后可用。")
    try:
        doc = docx.Document(str(src))
        lines = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    lines.append(" | ".join(cells))
    except Exception:
        return _fail("failed", "Word 文档读失败（文件损坏？）。")
    return _ok({"status": "ok", "engine": "python-docx",
                "text": "\n".join(lines)[:200_000],
                "paragraphs": len(lines)})


def data_openpyxl_read(path: str = "", sheet: str = "",
                       max_rows: int = 50,
                       **kwargs: Any) -> Dict[str, Any]:
    """Excel 表格 -> 行数据（openpyxl，MIT；只读）。"""
    # exact types only: an evil str subclass must not ride its
    # hooks into path/sheet handling (spreadsheet-check).
    if type(path) is not str or not path.strip() or len(path) > 4096:
        return _fail("failed", "给一个 .xlsx 路径才能读。")
    if type(max_rows) is not int or not 1 <= max_rows <= 1000:
        return _fail("failed", "max_rows 只支持 1 到 1000。")
    if type(sheet) is not str or len(sheet) > 100:
        return _fail("failed", "sheet 名不合法。")
    src = Path(path)
    if not src.is_file() or src.suffix.lower() not in (".xlsx", ".xlsm"):
        return _fail("failed", "找不到 .xlsx 文件。")
    # openpyxl 单出口在 knowledge/extractors（解析面唯一权威）。
    from src.knowledge.extractors import (
        XlsxReadUnavailable, read_xlsx_rows)
    try:
        out = read_xlsx_rows(src, sheet=sheet, max_rows=max_rows)
    except XlsxReadUnavailable:
        return _fail("unavailable", "本机未装 openpyxl，装好后可用。")
    except KeyError:
        return _fail("failed", "没有这个 sheet。")
    except Exception:
        return _fail("failed", "Excel 表格读失败（文件损坏？）。")
    return _ok({"status": "ok", "engine": "openpyxl", **out})


def data_sqlite_readonly(db_path: str = "", query: str = "",
                         limit: int = 100,
                         **kwargs: Any) -> Dict[str, Any]:
    """SQLite 只读查询（公有领域；只收 SELECT/WITH，连接只读）。"""
    if not isinstance(db_path, str) or not db_path.strip():
        return _fail("failed", "给一个数据库路径才能查。")
    if not isinstance(query, str) or not query.strip() \
            or len(query) > 4000:
        return _fail("failed", "给一句查询（4000 字内）。")
    if isinstance(limit, bool) or not isinstance(limit, int) \
            or not 1 <= limit <= 1000:
        return _fail("failed", "limit 只支持 1 到 1000。")
    sql = query.strip().rstrip(";").strip()
    head = sql.split(None, 1)[0].upper() if sql else ""
    if head not in ("SELECT", "WITH") or ";" in sql:
        return _fail("failed", "只支持单句 SELECT 查询（只读）。")
    src = Path(db_path)
    if not src.is_file():
        return _fail("failed", "找不到数据库文件。")
    try:
        conn = connect_sqlite_readonly(src.resolve(), timeout=10)
        try:
            cur = conn.execute(sql)
            cols = [d[0] for d in cur.description or []]
            rows = [[
                v if isinstance(v, (str, int, float, bool)) or v is None
                else str(v)[:200] for v in row]
                for row in cur.fetchmany(limit)]
        finally:
            conn.close()
    except Exception:
        return _fail("failed", "查询失败（表名/字段对不对？）。")
    return _ok({"status": "ok", "engine": "sqlite-readonly",
                "columns": cols, "rows": rows})


def backup_zip_create(source_dir: str = "", name: str = "",
                      **kwargs: Any) -> Dict[str, Any]:
    """文件夹 -> zip 备份（标准库 zipfile，PSF；只写数据目录）。

    只打包不删除源文件；恢复不在本工具（防误删，恢复走备份面）。
    """
    source_text = exact_text_or_none(source_dir, 4096)
    if source_text is None or not source_text.strip():
        return _fail("failed", "给一个文件夹路径才能备份。")
    name_text = exact_text_or_none(name, 60)
    if name_text is None or (name_text.strip()
                             and backup_label_or_none(name_text) is None):
        return _fail("failed", "备份名不合法。")
    src = Path(source_text.strip())
    if not src.is_dir():
        return _fail("failed", "找不到源文件夹。")
    files = [p for p in sorted(src.rglob("*")) if p.is_file()
             and not p.is_symlink()]
    if not files:
        return _fail("failed", "源文件夹是空的，没东西可备份。")
    if len(files) > _BACKUP_MAX_FILES:
        return _fail("failed", f"文件太多（上限 {_BACKUP_MAX_FILES}）。")
    total = sum(p.stat().st_size for p in files)
    if total > _BACKUP_MAX_BYTES:
        return _fail("failed", "文件夹太大（上限 512MB）。")
    import os as _os
    import zipfile
    out_dir = data_dir() / "backups"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    label = backup_label_or_none(name_text) \
        or backup_label_or_none(src.name) or "backup"
    # 独占创建、绝不跟随预置符号链接、同秒已有备份编号顺延不覆写。
    target = None
    handle = None
    for suffix in [""] + [f"-{i}" for i in range(2, 1000)]:
        candidate = out_dir / f"{label}-{stamp}{suffix}.zip"
        try:
            handle = open_fresh_file(candidate)
            target = candidate
            break
        except FileExistsError:
            continue
        except OSError:
            return _fail("failed", "备份打包失败。")
    if target is None or handle is None:
        return _fail("failed", "备份打包失败。")
    try:
        written = 0
        with handle, zipfile.ZipFile(
                handle, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in files:
                # 写时复查：扫描后被换成符号链接的文件不跟随。
                fd = _os.open(p, _os.O_RDONLY
                              | getattr(_os, "O_NOFOLLOW", 0)
                              | getattr(_os, "O_BINARY", 0))
                with _os.fdopen(fd, "rb") as source, zf.open(
                        p.relative_to(src).as_posix(), "w",
                        force_zip64=True) as dest:
                    while True:
                        chunk = source.read(1024 * 256)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > _BACKUP_MAX_BYTES:
                            raise OSError("backup too large")
                        dest.write(chunk)
    except OSError:
        try:
            target.unlink()
        except OSError:
            pass
        return _fail("failed", "备份打包失败。")
    return _ok({"status": "ok", "engine": "zipfile",
                "path": str(target), "files": len(files),
                "bytes": target.stat().st_size})


def network_http_probe(url: str = "", **kwargs: Any) -> Dict[str, Any]:
    """网址探活（标准库；只探状态不下载正文）。"""
    if not isinstance(url, str) or not url.strip() or len(url) > 2000 \
            or any(c.isspace() or ord(c) < 32 for c in url):
        return _fail("failed", "给一个网址才能探活。")
    parsed = urlparse(url.strip())
    if parsed.scheme not in HTTP_SCHEMES or not parsed.netloc:
        return _fail("failed", "只支持 http/https 网址。")
    req = _urlrequest.Request(
        url.strip(), method="HEAD",
        headers={"User-Agent": "Jarvis/2.0 (local personal workbench)"})
    started = time.monotonic()
    try:
        with _urlrequest.urlopen(req, timeout=15) as resp:
            status = int(resp.status)
            content_type = str(
                resp.headers.get("Content-Type") or "")[:100]
    except _urlrequest.HTTPError as exc:
        status = int(exc.code)
        content_type = str(
            exc.headers.get("Content-Type") or "")[:100] \
            if exc.headers else ""
    except Exception:
        return _fail("unavailable", "网址连不上（网络/地址）。")
    return _ok({"status": "ok", "engine": "http-probe",
                "status_code": status, "content_type": content_type,
                "elapsed_ms": int((time.monotonic() - started) * 1000)})


def notify_desktop(title: str = "", body: str = "",
                   **kwargs: Any) -> Dict[str, Any]:
    """桌面通知（libnotify notify-send 外部进程，LGPL；未装如实报）。"""
    if not isinstance(title, str) or not title.strip() \
            or len(title) > 120:
        return _fail("failed", "给通知标题（120 字内）。")
    if not isinstance(body, str) or len(body) > 500:
        return _fail("failed", "通知正文不合法（500 字内）。")
    exe = shutil.which("notify-send")
    if not exe:
        return _fail("unavailable",
                     "本机未装 notify-send，装好后可发桌面通知。")
    try:
        proc = subprocess.run(
            [exe, "--app-name=Jarvis", title.strip(), body.strip()],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=15)
    except subprocess.TimeoutExpired:
        return _fail("failed", "桌面通知超时。")
    if proc.returncode != 0:
        return _fail("failed", "桌面通知发送失败。")
    return _ok({"status": "ok", "engine": "notify-send"})


def qrcode_generate(text: str = "", **kwargs: Any) -> Dict[str, Any]:
    """生成真二维码 PNG（qrcode 库 BSD-3-Clause；写数据目录 qrcode/）。

    tools-install-clear 2026-12-27 接线：此前目录标未接线（无库回退是
    假图案）；现依赖已声明（pyproject 运行期依赖，ci21 升格随包），无库诚实
    unavailable，绝不回退假图案。
    """
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        return _fail("failed", "给一段文字或网址（2000 字内）才能生成二维码。")
    try:
        import qrcode
    except Exception:
        return _fail("unavailable", "本机未装 qrcode 库，装好后可生成二维码。")
    out_dir = data_dir() / "qrcode"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / time.strftime("qrcode-%Y%m%d-%H%M%S.png")
        img = qrcode.make(text.strip())
        img.save(str(target))
    except Exception as exc:  # noqa: BLE001 - 诚实失败
        return _fail("failed", f"二维码生成失败（{type(exc).__name__}）。")
    return _ok({"status": "ok", "engine": "qrcode", "path": str(target),
                "bytes": target.stat().st_size})
