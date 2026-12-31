"""Bot 可调用的图片/视频工具：出图与推镜视频（能力阶段，宪章决定 ④ 第四项）。

本模块只提供**两件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

两件工具（capability ``media.*``）：
================  ==============================================
``image_generate`` 提示词 -> 一张图（Pollinations 免费免 Key；离线 fallback
                  为 PIL 程序化渲染，元数据诚实标注 engine）
``video_generate`` 提示词/图片 -> 一段推镜视频（本机 ffmpeg Ken Burns）
================  ==============================================

诚实边界（不假装）：
- 出图默认 auto：先 Pollinations，失败则 fallback 到 procedural，结果里
  标 ``fallback_from``；显式指定引擎失败即报错，不静默换引擎。
- procedural 不是扩散模型：确定性构图 + 提示词文字条，绝不冒充 AI 图。
- 视频是图片推镜，不是逐帧生成的文生视频；云端文生视频**未提供**
  （Phase 4 stubs 线已删接口位置与价目表，不留“配个 Key 就能用”的壳；
  要真文生视频等主线另行立项接通）。
- 出图/出视频只写数据目录 ``media/images/``、``media/videos/``；显式
  out_path 须在数据目录内，写到别处一律拒绝。

判定唯一权威在 TS 核心 ``sidecar/src/media-tool-judgement.ts``
（双引擎 197A，IPC ``media.tool``，global_legacy 信封）：提示词空门、
尺寸/seed/duration 强制转换门与错误形、explicit_out 门、engine auto
回落形、fallback 包含门、时长 1–30 范围门、image>prompt>空源选取
形。Python 旧判定已删，本模块只按旧序分阶段探针（失败门不探后项）
提取 typed facts（布尔/数值十进制串/探针错误源）并按回码本地回填；
提示词/路径/引擎名原文不进 IPC。路径包含与生成执行留 Python 数据
面。核心不可用抛错 fail-closed，绝不本地编造判定。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict

from src.common.engines import data_dir
from src.common.atomic_write import atomic_write_bytes, read_bounded_bytes
from src.common.image_value import image_int, image_kind, image_prompt
from src.common.image_value import image_path as _path_shape
from src.common.media_value import media_number
from src.media.providers import generate_image as _gen_image
from src.media.providers import media_out_dir
from src.media.video import image_to_video as _image_to_video
from src.ai.tools.base import tool_fail as _fail, tool_ok as _ok


def _judge(phase: str, facts: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    """One staged judgement call; a probe exception the
    core selects is re-raised locally in the old order.
    Core unavailable raises (fail-closed)."""
    from src.dual_engine.media_tool_judgement import judge

    verdict = judge("media_tool_judgement", {"phase": phase, **facts})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return verdict


def _resolve_out_path(out_path: str, kind: str, suffix: str) -> Path:
    """显式 out_path 须在数据目录内；为空则落默认目录（带时间戳防重名）。"""
    if image_kind(kind) is None or image_kind(suffix) is None:
        raise ValueError("媒体类别不合法。")
    base = data_dir()
    if out_path:
        judged = _path_shape(out_path)
        if judged is None:
            raise ValueError(f"out_path 不合法：{out_path!r}。")
        target = judged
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
    if image_prompt(prompt) is None:
        return _fail("failed", "提示词形状不合法（须是文本且不超长）。")
    if image_int(width) is None or image_int(height) is None:
        return _fail("failed", f"尺寸须是数字：width={width!r} height={height!r}。")
    width, height = image_int(width), image_int(height)
    if seed is not None and image_int(seed) is None:
        return _fail("failed", f"seed 须是整数：{seed!r}。")
    if seed is not None:
        seed = image_int(seed)
    if engine is not None and not isinstance(engine, str):
        return _fail("failed", f"未知引擎：{engine!r}。")
    if out_path and _path_shape(out_path) is None:
        return _fail("failed", f"out_path 不合法：{out_path!r}。")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    stripped = ""
    try:
        stripped = (prompt or "").strip()
        facts["prompt_nonempty"] = bool(stripped)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["prompt_probe"] = exc
        facts["error_source"] = "prompt_probe"
    verdict = _judge("image_prompt", facts, errors)
    if verdict["action"] == "fail_prompt":
        return _fail("failed", "提示词为空，出不了图。")
    prompt = stripped

    errors, facts = {}, {}
    try:
        width_i = int(width)
        height_i = int(height)
        facts = {"width_text": str(width_i), "height_text": str(height_i)}
    except (TypeError, ValueError):
        facts = {"error_kind": "fail"}
    except Exception as exc:
        errors["size_probe"] = exc
        facts = {"error_kind": "raise", "error_probe": "size_probe"}
    verdict = _judge("image_size", facts, errors)
    if verdict["action"] == "fail_size":
        return _fail(
            "failed", f"尺寸须是数字：width={width!r} height={height!r}。")
    width_i = int(verdict["width"])
    height_i = int(verdict["height"])

    errors, facts = {}, {}
    try:
        facts["explicit_out"] = bool((out_path or "").strip())
    except Exception as exc:
        errors["out_probe"] = exc
        facts["error_source"] = "out_probe"
    verdict = _judge("image_out", facts, errors)
    explicit_out = verdict["explicit_out"]
    try:
        target = _resolve_out_path(out_path, "images", "jpg") if explicit_out else None
    except ValueError as exc:
        return _fail("failed", str(exc))

    errors, facts = {}, {"seed_is_none": seed is None}
    if seed is not None:
        try:
            facts["seed_text"] = str(int(seed))
        except (TypeError, ValueError):
            facts = {"error_kind": "fail"}
        except Exception as exc:
            errors["seed_probe"] = exc
            facts = {"error_kind": "raise", "error_probe": "seed_probe"}
    verdict = _judge("image_seed", facts, errors)
    if verdict["action"] == "fail_seed":
        return _fail("failed", f"seed 须是整数：{seed!r}。")
    seed_i = None if verdict["seed"] is None else int(verdict["seed"])

    errors, facts = {}, {}
    try:
        facts["engine_truthy"] = bool(engine)
    except Exception as exc:
        # Old probe sat inside the generation try:
        # failure is the tool-fail form.
        errors["engine_probe"] = exc
        facts = {"error_kind": "fail"}
    verdict = _judge("image_engine", facts, errors)
    if verdict["action"] == "fail_engine":
        return _fail("failed", str(errors["engine_probe"])[:300])
    engine_value = engine if verdict["engine_form"] == "given" else "auto"
    try:
        result = _gen_image(
            prompt,
            engine=engine_value,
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
            atomic_write_bytes(target, read_bounded_bytes(result.path))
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
    errors, facts = {}, {}
    fallback_from = None
    try:
        fallback_from = result.fallback_from
        facts["fallback_truthy"] = bool(fallback_from)
    except Exception as exc:
        errors["fallback_probe"] = exc
        facts["error_source"] = "fallback_probe"
    verdict = _judge("image_result", facts, errors)
    if verdict["include_fallback"]:
        payload["fallback_from"] = fallback_from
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
    if prompt and image_prompt(prompt) is None:
        return _fail("failed", "提示词形状不合法（须是文本且不超长）。")
    if image_path and _path_shape(image_path) is None:
        return _fail("failed", f"源图片路径不合法：{image_path!r}。")
    if out_path and _path_shape(out_path) is None:
        return _fail("failed", f"out_path 不合法：{out_path!r}。")
    # NaN/inf keep the TS range-gate verdict; bool/container/non-numeric
    # shapes fail here (float(True) would silently become 1s).
    if media_number(duration) is None and not (
            isinstance(duration, float) and duration != duration
            or isinstance(duration, float) and abs(duration) == float("inf")):
        return _fail("failed", f"时长须是数字：{duration!r}。")
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    duration_f = 0.0
    try:
        duration_f = float(duration)
        facts["duration_text"] = repr(duration_f)
    except (TypeError, ValueError):
        facts = {"error_kind": "fail"}
    except Exception as exc:
        errors["duration_probe"] = exc
        facts = {"error_kind": "raise", "error_probe": "duration_probe"}
    verdict = _judge("video_duration", facts, errors)
    if verdict["action"] == "fail_duration":
        return _fail("failed", f"时长须是数字：{duration!r}。")
    if verdict["action"] == "fail_range":
        return _fail("failed", f"时长须在 1–30 秒内：{duration_f}。")
    duration_f = float(verdict["duration"])
    try:
        target = _resolve_out_path(out_path, "videos", "mp4")
    except ValueError as exc:
        return _fail("failed", str(exc))
    src: Path | None = None
    made_image = False
    errors, facts = {}, {}
    try:
        facts["image_nonempty"] = bool((image_path or "").strip())
    except Exception as exc:
        errors["image_probe"] = exc
        facts["error_source"] = "image_probe"
    verdict = _judge("video_image", facts, errors)
    if verdict["action"] == "source_image":
        src = Path(image_path)
        if not src.is_file():
            return _fail("failed", f"找不到源图片：{image_path}")
    else:
        errors, facts = {}, {}
        try:
            facts["prompt_nonempty"] = bool((prompt or "").strip())
        except Exception as exc:
            errors["prompt_probe"] = exc
            facts["error_source"] = "prompt_probe"
        verdict = _judge("video_prompt", facts, errors)
        if verdict["action"] == "source_prompt":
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
