"""批量修图薄切片一期（创作组候选审计 2026-12-21）。

复用树内 Pillow 13.0.0（MIT-CMU/HPND，oss-registry 已登记为图片
唯一权威）做批量尺寸/格式转换，不引入第二图片引擎。逐项
fail-closed：坏图只记该项 error，不拖垮整批；像素上限防解压炸弹；
不放大（只缩小到上限内）。字节进字节出，不碰文件系统路径，
落盘与 Space 文件归属由调用面负责。

成熟开源裁定：Pillow A 保留唯一权威；ImageMagick（Apache 式许可）
F 参考、libvips（LGPL-2.1+）/sharp（Apache-2.0，Node）H 暂缓——
高吞吐批量实测成瓶颈才触发评估；Thumbor（MIT）G 第二服务拒绝。
"""
from __future__ import annotations

import io
from typing import Any, Dict, List, Optional

_FORMATS = {"PNG", "JPEG", "WEBP", "GIF", "BMP"}
_MAX_PIXELS = 40_000_000
_MAX_BATCH = 100


class ImageBatchError(ValueError):
    """批量修图输入非法（fail-closed）。"""


def convert_batch(*, space_id: str, images: List[Dict[str, Any]],
                  target_format: str,
                  max_width: Optional[int] = None,
                  max_height: Optional[int] = None,
                  quality: int = 85) -> Dict[str, Any]:
    if not str(space_id or "").strip():
        raise ImageBatchError("必须带 space_id（Space 隔离，fail-closed）")
    fmt = str(target_format or "").strip().upper()
    if fmt == "JPG":
        fmt = "JPEG"
    if fmt not in _FORMATS:
        raise ImageBatchError(f"不支持的目标格式：{target_format!r}")
    items = list(images or [])
    if len(items) > _MAX_BATCH:
        raise ImageBatchError(f"单批上限 {_MAX_BATCH} 张")
    for bound in (max_width, max_height):
        if bound is not None and int(bound) <= 0:
            raise ImageBatchError("尺寸上限必须为正")

    from PIL import Image

    results: List[Dict[str, Any]] = []
    ok = 0
    for item in items:
        name = str((item or {}).get("name") or "image")
        try:
            data = (item or {}).get("data") or b""
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                if im.width * im.height > _MAX_PIXELS:
                    raise ImageBatchError("图片像素超上限，拒绝处理")
                img = im.copy()
            if max_width or max_height:
                img.thumbnail((int(max_width or img.width),
                               int(max_height or img.height)),
                              Image.LANCZOS)
            if fmt == "JPEG" and img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            buf = io.BytesIO()
            save_kw: Dict[str, Any] = {}
            if fmt in ("JPEG", "WEBP"):
                save_kw["quality"] = max(1, min(100, int(quality)))
            img.save(buf, format=fmt, **save_kw)
            results.append({"name": name, "format": fmt,
                            "width": img.width, "height": img.height,
                            "data": buf.getvalue(), "error": None})
            ok += 1
        except Exception as exc:  # 逐项 fail-closed，不拖垮整批
            results.append({"name": name, "format": None, "width": None,
                            "height": None, "data": None,
                            "error": f"{type(exc).__name__}: {exc}"[:200]})
    return {"results": results, "ok": ok, "failed": len(items) - ok}
