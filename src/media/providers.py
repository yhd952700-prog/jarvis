"""图片/视频生成 provider 注册表（能力阶段，宪章决定 ④ 第四项）。

出图两条真引擎：
- ``pollinations``：云端免费免 Key 的文生图（Pollinations.ai，Flux 系），
  本机实测 200 / 约 36KB / 约 1.2 秒；提示词会发往第三方，工具默认关、
  用户打开才用。
- ``procedural``：本机 PIL 程序化渲染（提示词哈希定调色 + 构图），离线
  可用；元数据诚实标 ``engine=procedural``，绝不冒充 AI 图。

视频：
- 图片转视频走 ``src/media/video.py`` 的 ffmpeg Ken Burns，本机实跑。
- 文生视频（云端逐帧生成，Runway / Luma）：**未提供**。本项只有过
  接口位置 + 价目表（Phase 4 stubs 线已删：无接通、无成本上限、
  Hughes 未裁定开户/充值，不留“配个 Key 就能用”的壳）。
  要真文生视频等主线另行立项接通；当前可用本机 Ken Burns 图片转视频。
"""

from __future__ import annotations

import hashlib
import io
import math
import random
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

from src.common.atomic_write import atomic_write_bytes
from src.common.engines import data_dir
from src.common.env_parse import sanitize_no_proxy_env as _sanitize_no_proxy
from src.common.image_value import (
    MAX_PIXELS,
    MAX_RESPONSE_BYTES,
    image_int,
    image_kind,
    image_out_dir as _judged_out_dir,
    image_path,
    image_prompt,
    image_token,
)
from src.dual_engine import media_image_judgement as _contract

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
POLLINATIONS_TIMEOUT = 120.0
MIN_SIDE = 256
MAX_SIDE = 1024


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(method, params)


@dataclass
class MediaImage:
    """一张出图的落盘结果。``engine`` 是诚实标注，不可谎报。"""

    path: Path
    engine: str
    width: int
    height: int
    format: str
    prompt: str
    fallback_from: Optional[str] = None
    note: str = ""

    def __post_init__(self) -> None:
        path = image_path(self.path)
        engine = image_token(self.engine)
        width, height = image_int(self.width), image_int(self.height)
        fmt = image_token(self.format)
        prompt = image_prompt(self.prompt)
        if (path is None or engine is None or width is None or height is None
                or width <= 0 or height <= 0 or fmt is None
                or prompt is None or not prompt
                or (self.fallback_from is not None
                    and image_token(self.fallback_from) is None)
                or not isinstance(self.note, str)):
            raise ValueError("MediaImage 形状不合法。")
        self.path, self.engine = path, engine
        self.width, self.height = width, height
        self.format = fmt.upper()
        self.prompt = prompt


_PROVIDER_NOTES = {
    "pollinations": "云端免费免 Key 文生图；提示词发往第三方",
    "procedural": "本机 PIL 程序化渲染，离线可用；不是扩散模型出图",
    "kenburns": "本机 ffmpeg 图片转视频（Ken Burns 推镜）",
}


def list_providers() -> List[Dict[str, Any]]:
    """注册表快照：判定（行/字段）在 TS 核，note 原文本地回填。"""
    verdict = _judge("providers", {})
    return [
        {
            "name": row["name"],
            "kind": row["kind"],
            "free": row["free"],
            "needs_key": row["needs_key"],
            "status": row["status"],
            "note": _PROVIDER_NOTES[row["note_token"]],
        }
        for row in verdict["rows"]
    ]


def media_out_dir(kind: str) -> Path:
    """出图/出视频的落盘目录（数据目录下，不在代码仓里）。"""
    judged = image_kind(kind)
    if judged is None:
        raise ValueError(f"媒体目录类别不合法：{kind!r}。")
    out = data_dir() / "media" / judged
    out.mkdir(parents=True, exist_ok=True)
    return out


def _out_name(prompt: str, width: int, height: int, suffix: str) -> str:
    encoded = None
    encode_exc = None
    try:
        encoded = prompt.encode("utf-8")
    except Exception as exc:  # probe outcome; TS selects re-raise
        encode_exc = exc
    verdict = _judge("out_name", {
        "encode_error": type(encode_exc).__name__ if encode_exc else None,
    })
    if verdict["action"] == "raise":
        raise encode_exc
    digest = hashlib.sha256(encoded).hexdigest()[:verdict["digest_chars"]]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"img-{digest}-{width}x{height}-{stamp}.{suffix}"


def _pollinations_image(
    prompt: str, width: int, height: int, seed: Optional[int], out_path: Path
) -> MediaImage:
    """Pollinations 免费文生图：GET 拿回图片字节，PIL 验过才落盘。

    seed 纳入/params 形状与响应三门判定在 TS 核；httpx/PIL 探针与
    原文（content-type/错误）留本地回填。
    """
    _sanitize_no_proxy()
    seed_value = None
    seed_exc = None
    if seed is not None:
        try:
            seed_value = int(seed)
        except Exception as exc:  # probe outcome; TS selects re-raise
            seed_exc = exc
    plan = _judge("pollinations_plan", {
        "seed_present": seed is not None,
        "seed_error": type(seed_exc).__name__ if seed_exc else None,
        "seed_value": seed_value if seed_value is None
        or abs(seed_value) <= 9007199254740991 else str(seed_value),
    })
    if plan["action"] == "raise":
        raise seed_exc
    params: Dict[str, Any] = {
        "width": width,
        "height": height,
        "nologo": plan["nologo"],
        "model": plan["model"],
    }
    if plan["include_seed"]:
        params["seed"] = seed_value
    resp = None
    request_exc = None
    try:
        from src.common.http_client import http_request

        resp = http_request(
            "GET",
            POLLINATIONS_URL.format(prompt=urllib.parse.quote(prompt, safe="")),
            params=params,
            timeout=POLLINATIONS_TIMEOUT,
            follow_redirects=True,
        )
        resp.raise_for_status()
    except Exception as exc:  # probe outcome; TS selects the gate
        request_exc = exc
    content_type = ""
    ct_image = False
    ct_exc = None
    data = b""
    size = 0
    size_exc = None
    real_w = real_h = 0
    fmt = None
    format_truthy = False
    image_exc = None
    if request_exc is None:
        try:
            content_type = resp.headers.get("content-type", "")
            ct_image = "image" in content_type.lower()
        except Exception as exc:  # probe outcome; TS selects re-raise
            ct_exc = exc
    if request_exc is None and ct_exc is None and ct_image:
        try:
            data = resp.content
            size = len(data)
        except Exception as exc:  # probe outcome; TS selects re-raise
            size_exc = exc
    if (request_exc is None and ct_exc is None and ct_image
            and size_exc is None and size >= 1024):
        try:
            if size > MAX_RESPONSE_BYTES:
                raise ValueError("response too large")
            with Image.open(io.BytesIO(data)) as im:
                real_w, real_h, fmt = im.size[0], im.size[1], im.format
                if real_w <= 0 or real_h <= 0 or real_w * real_h > MAX_PIXELS:
                    raise ValueError("image dimensions too large")
                im.load()
            format_truthy = bool(fmt)
        except Exception as exc:  # probe outcome; TS selects the gate
            image_exc = exc
    verdict = _judge("pollinations_response", {
        "request_error": request_exc is not None,
        "ct_error": type(ct_exc).__name__ if ct_exc else None,
        "ct_image": ct_image,
        "size": size,
        "size_error": type(size_exc).__name__ if size_exc else None,
        "image_error": image_exc is not None,
        "format_truthy": format_truthy,
    })
    action = verdict["action"]
    if action == "raise_request":
        raise RuntimeError(f"Pollinations 请求失败：{request_exc}") from request_exc
    if action == "raise" and verdict.get("source") == "ct":
        raise ct_exc
    if action == "raise" and verdict.get("source") == "size":
        raise size_exc
    if action == "raise_content_type":
        raise RuntimeError(
            f"Pollinations 未返回图片（content-type={content_type!r}）。")
    if action == "raise_size":
        raise RuntimeError(
            f"Pollinations 返回内容过小（{len(data)} 字节），疑似错误页。")
    if action == "raise_image":
        raise RuntimeError(
            f"Pollinations 返回内容不是有效图片：{image_exc}") from image_exc
    suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp",
              "GIF": ".gif"}.get((fmt or "").upper())
    if suffix and out_path.suffix.lower() != suffix:
        out_path = out_path.with_suffix(suffix)
    atomic_write_bytes(out_path, data)
    return MediaImage(
        path=out_path,
        engine="pollinations",
        width=real_w,
        height=real_h,
        format=fmt if verdict["format_source"] == "image" else "JPEG",
        prompt=prompt,
    )


# --- 程序化渲染（离线 fallback）------------------------------------------- #

_PALETTES = {
    "sea": ((135, 206, 235), (25, 90, 130), (10, 40, 70)),
    "sunset": ((255, 170, 120), (220, 90, 90), (70, 30, 70)),
    "forest": ((150, 210, 150), (40, 110, 60), (15, 50, 30)),
    "night": ((20, 25, 60), (10, 12, 35), (5, 5, 18)),
    "desert": ((245, 215, 160), (200, 150, 90), (120, 80, 45)),
    "mountain": ((180, 200, 220), (90, 110, 140), (45, 60, 85)),
    "default": ((200, 220, 240), (120, 150, 190), (60, 80, 120)),
}

_KEYWORDS = (
    (("sea", "ocean", "海", "湖", "水"), "sea"),
    (("sunset", "dusk", "夕阳", "黄昏", "日落"), "sunset"),
    (("forest", "tree", "森林", "树", "草原"), "forest"),
    (("night", "star", "夜", "星", "月"), "night"),
    (("desert", "sand", "沙漠", "沙"), "desert"),
    (("mountain", "peak", "山", "雪"), "mountain"),
)


def _pick_palette(prompt: str, rng: random.Random) -> tuple:
    probe_exc = None
    matches = []
    try:
        lowered = prompt.lower()
        for words, _name in _KEYWORDS:
            matches.append(any(w in lowered for w in words))
    except Exception as exc:  # probe outcome; TS selects re-raise
        probe_exc = exc
    verdict = _judge("palette_plan", {
        "lower_error": type(probe_exc).__name__ if probe_exc else None,
        "matches": matches,
    })
    if verdict["action"] == "raise":
        raise probe_exc
    values = list(_PALETTES.values())
    if verdict["action"] == "keyword":
        return values[verdict["palette_index"]]
    return values[rng.randrange(verdict["rng_bound"])]


def _night_judged(prompt: str) -> bool:
    probe_exc = None
    contains_night = contains_ye = contains_xing = False
    try:
        contains_night = "night" in prompt.lower()
        if not contains_night:
            contains_ye = "夜" in prompt
            if not contains_ye:
                contains_xing = "星" in prompt
    except Exception as exc:  # probe outcome; TS selects re-raise
        probe_exc = exc
    verdict = _judge("night", {
        "lower_error": type(probe_exc).__name__ if probe_exc else None,
        "contains_night": contains_night,
        "contains_ye": contains_ye,
        "contains_xing": contains_xing,
    })
    if verdict.get("action") == "raise":
        raise probe_exc
    return bool(verdict["night"])


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    lines: List[str] = []
    for raw in text.splitlines() or [""]:
        line = ""
        for ch in raw:
            trial = line + ch
            if draw.textlength(trial, font=font) <= max_w or not line:
                line = trial
            else:
                lines.append(line)
                line = ch
        if line:
            lines.append(line)
    return lines[:4]


def _procedural_image(prompt: str, width: int, height: int, out_path: Path) -> MediaImage:
    """PIL 程序化渲染：提示词哈希定调色 + 渐变天空 + 远山 + 文字条。

    不是扩散模型；确定性——同一提示词 + 尺寸出同一张图（便于测试）。
    """
    digest = hashlib.sha256(prompt.encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))
    sky_top, sky_mid, ground = _pick_palette(prompt, rng)
    night = _night_judged(prompt)

    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(height - 1, 1)
        r = int(sky_top[0] + (sky_mid[0] - sky_top[0]) * t)
        g = int(sky_top[1] + (sky_mid[1] - sky_top[1]) * t)
        b = int(sky_top[2] + (sky_mid[2] - sky_top[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    if night:
        for _ in range(60):
            x, y = rng.randrange(width), rng.randrange(int(height * 0.55))
            draw.ellipse([x, y, x + 2, y + 2], fill=(255, 255, 220))
    else:
        sun_x, sun_y = int(width * (0.2 + 0.6 * rng.random())), int(height * 0.22)
        sun_r = max(18, width // 16)
        sun_color = (255, 240, 180) if not night else (230, 230, 240)
        draw.ellipse(
            [sun_x - sun_r, sun_y - sun_r, sun_x + sun_r, sun_y + sun_r],
            fill=sun_color,
        )

    horizon = int(height * 0.62)
    for layer in range(3):
        base = horizon - layer * int(height * 0.07)
        amp = int(height * 0.05) + layer * 6
        phase = rng.random() * math.tau
        shade = tuple(max(0, c - layer * 25) for c in ground)
        pts = [(0, height)]
        for x in range(0, width + 20, 20):
            y = base + int(amp * math.sin(x / width * math.tau + phase))
            pts.append((x, y))
        pts.append((width, height))
        draw.polygon(pts, fill=shade)
    draw.rectangle([0, int(height * 0.86), width, height], fill=ground)

    font = _load_font(max(14, width // 32))
    margin = max(12, width // 24)
    lines = _wrap_text(draw, prompt, font, width - margin * 2)
    if lines:
        line_h = font.size + 4
        band_h = line_h * len(lines) + 16
        band_y = height - band_h - 10
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).rectangle(
            [0, band_y, width, band_y + band_h], fill=(0, 0, 0, 110)
        )
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)
        for i, line in enumerate(lines):
            draw.text((margin, band_y + 8 + i * line_h), line, font=font, fill=(255, 255, 255))
    img.save(out_path, format="PNG")
    return MediaImage(
        path=out_path,
        engine="procedural",
        width=width,
        height=height,
        format="PNG",
        prompt=prompt,
    )


# --- 对外入口 -------------------------------------------------------------- #


def _side_fact(value):
    """int() conversion probe outcome for one side."""
    try:
        return {"error": None, "caught": False, "value": int(value)}, None
    except (TypeError, ValueError):
        return {"error": None, "caught": True, "value": None}, None
    except Exception as exc:  # probe outcome; TS selects re-raise
        return {"error": type(exc).__name__, "caught": False,
                "value": None}, exc


def generate_image(
    prompt: str,
    engine: str = "auto",
    width: int = 1024,
    height: int = 1024,
    seed: Optional[int] = None,
    out_dir: Optional[Path] = None,
) -> MediaImage:
    """出图。判定（空 prompt/clamp/engine 分发/auto fallback）在 TS 核。

    engine：``auto``（默认：先 Pollinations，失败则诚实 fallback 到 procedural，
    结果里标 ``fallback_from``）、``pollinations``（失败即报错，不静默换引擎）、
    ``procedural``（本机离线渲染）。
    """
    prompt_exc = None
    judged_prompt = image_prompt(prompt)
    if judged_prompt is None:
        raise ValueError("提示词形状不合法（须是文本且不超长）。")
    stripped = judged_prompt
    width_fact = {"error": None, "caught": False, "value": None}
    height_fact = {"error": None, "caught": False, "value": None}
    width_exc = height_exc = None
    if stripped:
        for _name, _value in (("width", width), ("height", height)):
            if image_int(_value) is None:
                raise ValueError(f"尺寸须是整数：{_name}={_value!r}。")
        if seed is not None and image_int(seed) is None:
            raise ValueError(f"seed 须是整数：{seed!r}。")
        seed = image_int(seed) if seed is not None else None
        width_fact, width_exc = _side_fact(image_int(width))
        if width_exc is None:
            height_fact, height_exc = _side_fact(image_int(height))
    gate = _judge("generate_gate", {
        "prompt_error": type(prompt_exc).__name__ if prompt_exc else None,
        "prompt_empty": not stripped,
        "width": width_fact,
        "height": height_fact,
    })
    if gate["action"] == "raise":
        raise {"prompt": prompt_exc, "width": width_exc,
               "height": height_exc}[gate["source"]]
    if gate["action"] == "raise_prompt":
        raise ValueError("提示词为空，出不了图。")
    prompt = stripped
    width, height = gate["width"], gate["height"]
    out = _judged_out_dir(out_dir) if out_dir is not None else media_out_dir("images")
    if out is None:
        raise ValueError(f"输出目录不合法：{out_dir!r}。")
    out.mkdir(parents=True, exist_ok=True)
    engine_exc = None
    token = "other"
    if engine is not None and not isinstance(engine, str):
        raise ValueError(f"未知引擎：{engine!r}（可用 auto / pollinations / procedural）。")
    try:
        want = (engine or "auto").strip().lower()
        for candidate in ("auto", "pollinations", "procedural"):
            if want == candidate:
                token = candidate
                break
    except Exception as exc:  # probe outcome; TS selects re-raise
        engine_exc = exc
    verdict = _judge("engine_gate", {
        "engine_error": type(engine_exc).__name__ if engine_exc else None,
        "engine_token": token,
    })
    if verdict["action"] == "raise":
        raise engine_exc
    if verdict["action"] == "raise_unknown":
        raise ValueError(
            f"未知引擎：{engine!r}（可用 auto / pollinations / procedural）。")
    suffix = verdict["suffix"]
    if verdict["action"] == "procedural":
        return _procedural_image(
            prompt, width, height, out / _out_name(prompt, width, height, suffix))
    if verdict["action"] == "pollinations":
        return _pollinations_image(
            prompt, width, height, seed,
            out / _out_name(prompt, width, height, suffix))
    try:
        return _pollinations_image(
            prompt, width, height, seed,
            out / _out_name(prompt, width, height, suffix))
    except Exception as exc:  # noqa: BLE001 - auto 档：云端失败即 fallback，不丢单
        outcome = _judge("auto_outcome", {"pollinations_error": True})
        result = _procedural_image(
            prompt, width, height, out / _out_name(prompt, width, height, "png"))
        result.fallback_from = outcome["fallback_from"]
        result.note = f"Pollinations 失败已 fallback：{exc}"[:outcome["note_max"]]
        return result


__all__ = [
    "MediaImage",
    "generate_image",
    "list_providers",
    "media_out_dir",
]
