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
import os
import random
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from PIL import Image, ImageDraw, ImageFont

from src.common.engines import data_dir

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
POLLINATIONS_TIMEOUT = 120.0
MIN_SIDE = 256
MAX_SIDE = 1024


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


def list_providers() -> List[Dict[str, Any]]:
    """注册表快照：每条引擎的名称、种类、是否免费、是否需 Key、当前状态。

    只列真实可用的三条（出图两条 + 推镜视频一条）；云端文生视频未提供，
    不在此表里占位（Phase 4 stubs 线已删 cloud:runway / cloud:luma 行）。
    """
    return [
        {
            "name": "pollinations",
            "kind": "image",
            "free": True,
            "needs_key": False,
            "status": "available",
            "note": "云端免费免 Key 文生图；提示词发往第三方",
        },
        {
            "name": "procedural",
            "kind": "image",
            "free": True,
            "needs_key": False,
            "status": "available",
            "note": "本机 PIL 程序化渲染，离线可用；不是扩散模型出图",
        },
        {
            "name": "kenburns",
            "kind": "video",
            "free": True,
            "needs_key": False,
            "status": "available",
            "note": "本机 ffmpeg 图片转视频（Ken Burns 推镜）",
        },
    ]


def media_out_dir(kind: str) -> Path:
    """出图/出视频的落盘目录（数据目录下，不在代码仓里）。"""
    out = data_dir() / "media" / kind
    out.mkdir(parents=True, exist_ok=True)
    return out


def _clamp_side(value: int) -> int:
    try:
        side = int(value)
    except (TypeError, ValueError):
        side = 1024
    return max(MIN_SIDE, min(MAX_SIDE, side))


def _out_name(prompt: str, width: int, height: int, suffix: str) -> str:
    digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"img-{digest}-{width}x{height}-{stamp}.{suffix}"


def _sanitize_no_proxy() -> None:
    """删掉 NO_PROXY 里带方括号的 IPv6 条目（如 [fd8b:...::1]）。

    与语音阶段同一沙箱毛病（见 ``src/voice/stt.py``）：本机 NO_PROXY 含
    这类条目，Python 的代理旁路解析会把它当 host:port 读，报
    ``ValueError: Invalid port: ':1]'``，httpx 连 Pollinations 即炸。
    只删含 '[' 的条目，其余原样保留；只在出图请求前做，不动别的路。
    """
    for name in ("NO_PROXY", "no_proxy"):
        raw = os.environ.get(name)
        if not raw:
            continue
        parts = raw.split(",")
        kept = [part for part in parts if "[" not in part]
        if len(kept) != len(parts):
            os.environ[name] = ",".join(kept)


def _pollinations_image(
    prompt: str, width: int, height: int, seed: Optional[int], out_path: Path
) -> MediaImage:
    """Pollinations 免费文生图：GET 拿回图片字节，PIL 验过才落盘。"""
    _sanitize_no_proxy()
    params: Dict[str, Any] = {
        "width": width,
        "height": height,
        "nologo": "true",
        "model": "flux",
    }
    if seed is not None:
        params["seed"] = int(seed)
    try:
        resp = httpx.get(
            POLLINATIONS_URL.format(prompt=urllib.parse.quote(prompt, safe="")),
            params=params,
            timeout=POLLINATIONS_TIMEOUT,
            follow_redirects=True,
        )
        resp.raise_for_status()
    except Exception as exc:  # noqa: BLE001 - 网络失败如实向上报，由调用方决定 fallback
        raise RuntimeError(f"Pollinations 请求失败：{exc}") from exc
    content_type = resp.headers.get("content-type", "")
    if "image" not in content_type:
        raise RuntimeError(f"Pollinations 未返回图片（content-type={content_type!r}）。")
    data = resp.content
    if len(data) < 1024:
        raise RuntimeError(f"Pollinations 返回内容过小（{len(data)} 字节），疑似错误页。")
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            real_w, real_h, fmt = im.size[0], im.size[1], (im.format or "JPEG")
    except Exception as exc:  # noqa: BLE001 - 坏图不落盘
        raise RuntimeError(f"Pollinations 返回内容不是有效图片：{exc}") from exc
    out_path.write_bytes(data)
    return MediaImage(
        path=out_path,
        engine="pollinations",
        width=real_w,
        height=real_h,
        format=fmt,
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
    lowered = prompt.lower()
    for words, name in _KEYWORDS:
        if any(w in lowered for w in words):
            return _PALETTES[name]
    return list(_PALETTES.values())[rng.randrange(len(_PALETTES))]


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
    night = "night" in prompt.lower() or any(w in prompt for w in ("夜", "星"))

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

def generate_image(
    prompt: str,
    engine: str = "auto",
    width: int = 1024,
    height: int = 1024,
    seed: Optional[int] = None,
    out_dir: Optional[Path] = None,
) -> MediaImage:
    """出图。

    engine：``auto``（默认：先 Pollinations，失败则诚实 fallback 到 procedural，
    结果里标 ``fallback_from``）、``pollinations``（失败即报错，不静默换引擎）、
    ``procedural``（本机离线渲染）。
    """
    prompt = (prompt or "").strip()
    if not prompt:
        raise ValueError("提示词为空，出不了图。")
    width, height = _clamp_side(width), _clamp_side(height)
    out = Path(out_dir) if out_dir is not None else media_out_dir("images")
    out.mkdir(parents=True, exist_ok=True)
    want = (engine or "auto").strip().lower()
    if want not in ("auto", "pollinations", "procedural"):
        raise ValueError(f"未知引擎：{engine!r}（可用 auto / pollinations / procedural）。")
    if want == "procedural":
        return _procedural_image(prompt, width, height, out / _out_name(prompt, width, height, "png"))
    if want == "pollinations":
        return _pollinations_image(
            prompt, width, height, seed, out / _out_name(prompt, width, height, "jpg")
        )
    try:
        return _pollinations_image(
            prompt, width, height, seed, out / _out_name(prompt, width, height, "jpg")
        )
    except Exception as exc:  # noqa: BLE001 - auto 档：云端失败即 fallback，不丢单
        result = _procedural_image(prompt, width, height, out / _out_name(prompt, width, height, "png"))
        result.fallback_from = "pollinations"
        result.note = f"Pollinations 失败已 fallback：{exc}"[:300]
        return result


__all__ = [
    "MediaImage",
    "generate_image",
    "list_providers",
    "media_out_dir",
]
