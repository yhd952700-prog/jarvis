"""Bot 可调用的图片/视频工具：出图与推镜视频（能力阶段，宪章决定 ④ 第四项）。

本模块只提供**两件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

两件工具（capability ``media.*``）：
================  =================================  ======================
``image_generate`` 提示词 -> 一张图（Pollinations 免费免 Key；离线 fallback
                  为 PIL 程序化渲染，元数据诚实标注 engine）
``video_generate`` 提示词/图片 -> 一段推镜视频（本机 ffmpeg Ken Burns）
================  =================================  ======================

诚实边界（不假装）：
- 出图默认 auto：先 Pollinations，失败则 fallback 到 procedural，结果里
  标 ``fallback_from``；显式指定引擎失败即报错，不静默换引擎。
- procedural 不是扩散模型：确定性构图 + 提示词文字条，绝不冒充 AI 图。
- 视频是图片推镜，不是逐帧生成的文生视频；云端文生视频**未提供**
  （Phase 4 stubs 线已删接口位置与价目表，不留“配个 Key 就能用”的壳；
  要真文生视频等主线另行立项接通）。
- 出图/出视频只写数据目录 ``media/images/``、``media/videos/``；显式
  out_path 须在数据目录内，写到别处一律拒绝。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict

from src.common.engines import data_dir
from src.media.providers import generate_image as _gen_image
from src.media.providers import media_out_dir
from src.media.video import image_to_video as _image_to_video


def _ok(payload: Dict[str, Any]) -> Dict[str, Any]:
    out = {"success": True}
    out.update(payload)
    return out


def _fail(status: str, error: str) -> Dict[str, Any]:
    return {"success": False, "status": status, "error": error}


def _resolve_out_path(out_path: str, kind: str, suffix: str) -> Path:
    """显式 out_path 须在数据目录内；为空则落默认目录（带时间戳防重名）。"""
    base = data_dir()
    if out_path:
        target = Path(out_path)
        if not target.is_absolute():
            target = base / target
        target = target.resolve()
        if base.resolve() not in target.parents and target != base.resolve():
            raise ValueError(f"out_path 须在数据目录内：{out_path}")
        target.parent.mkdir(parents=True, exist_ok=True)
        return target
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return media_out_dir(kind) / f"{kind}-{stamp}.{suffix}"


def image_generate(
    prompt: str = "",
    engine: str = "auto",
    width: int = 1024,
    height: int = 1024,
    seed: Any = None,
    out_path: str = "",
    **kwargs: Any,
) -> Dict[str, Any]:
    """提示词 -> 一张图（默认 auto：Pollinations，失败 fallback 到 procedural）。"""
    prompt = (prompt or "").strip()
    if not prompt:
        return _fail("failed", "提示词为空，出不了图。")
    try:
        width_i, height_i = int(width), int(height)
    except (TypeError, ValueError):
        return _fail("failed", f"尺寸须是数字：width={width!r} height={height!r}。")
    explicit_out = bool((out_path or "").strip())
    try:
        target = _resolve_out_path(out_path, "images", "jpg") if explicit_out else None
    except ValueError as exc:
        return _fail("failed", str(exc))
    try:
        seed_i = None if seed is None else int(seed)
    except (TypeError, ValueError):
        return _fail("failed", f"seed 须是整数：{seed!r}。")
    try:
        result = _gen_image(
            prompt,
            engine=engine or "auto",
            width=width_i,
            height=height_i,
            seed=seed_i,
            out_dir=target.parent if target is not None else media_out_dir("images"),
        )
    except Exception as exc:  # noqa: BLE001 - 引擎失败如实报，不编图
        return _fail("failed", str(exc)[:300])
    if target is not None and result.path != target:
        # 显式 out_path 当作最终名（后缀以调用方给的为准）；未给时沿用引擎
        # 自己的命名与后缀（fallback 到 procedural 时是 .png，不谎报 .jpg）。
        try:
            target.write_bytes(result.path.read_bytes())
            result.path.unlink(missing_ok=True)
            result.path = target
        except OSError as exc:
            return _fail("failed", f"写出图文件失败：{exc}")
    payload: Dict[str, Any] = {
        "status": "ok",
        "path": str(result.path),
        "engine": result.engine,
        "width": result.width,
        "height": result.height,
        "format": result.format,
        "prompt": result.prompt,
    }
    if result.fallback_from:
        payload["fallback_from"] = result.fallback_from
        payload["note"] = result.note
    return _ok(payload)


def video_generate(
    prompt: str = "",
    image_path: str = "",
    duration: float = 5.0,
    out_path: str = "",
    **kwargs: Any,
) -> Dict[str, Any]:
    """提示词/图片 -> 一段推镜视频（本机 ffmpeg Ken Burns）。

    给 image_path 用那张图；只给 prompt 先出图（auto 引擎）再推镜；
    两者都空则报错。
    """
    try:
        duration_f = float(duration)
    except (TypeError, ValueError):
        return _fail("failed", f"时长须是数字：{duration!r}。")
    if not 1.0 <= duration_f <= 30.0:
        return _fail("failed", f"时长须在 1–30 秒内：{duration_f}。")
    try:
        target = _resolve_out_path(out_path, "videos", "mp4")
    except ValueError as exc:
        return _fail("failed", str(exc))
    src: Path | None = None
    made_image = False
    if (image_path or "").strip():
        src = Path(image_path)
        if not src.is_file():
            return _fail("failed", f"找不到源图片：{image_path}")
    elif (prompt or "").strip():
        try:
            made = _gen_image((prompt or "").strip(), engine="auto", out_dir=media_out_dir("images"))
        except Exception as exc:  # noqa: BLE001 - 先出图失败如实报
            return _fail("failed", str(exc)[:300])
        src = made.path
        made_image = True
    else:
        return _fail("failed", "prompt 与 image_path 都空了：给提示词或一张图才能做视频。")
    try:
        video = _image_to_video(src, target, duration=duration_f)
    except Exception as exc:  # noqa: BLE001 - ffmpeg/ffprobe 失败如实报
        return _fail("failed", str(exc)[:300])
    payload: Dict[str, Any] = {
        "status": "ok",
        "path": str(video.path),
        "engine": video.engine,
        "width": video.width,
        "height": video.height,
        "duration": round(video.duration, 2),
        "fps": video.fps,
        "source_image": str(video.source_image),
    }
    if made_image:
        payload["generated_image"] = str(src)
    return _ok(payload)
