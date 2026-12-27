"""下载形状判定唯一权威（download-check 20261226）。

filename/http/url-check 已覆盖文件名清洗与 URL 判定；本模块管升级
下载面共用判定：超时/大小上限/清单 size/sha256/签名/公钥/位置/
目标目录。容器/bool/NaN 绝不真值读或 repr 骑行，坏形状读 None
由调用方按各自错误口径拒绝。文件名封顶委托 filename_value。
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Optional

from src.common.filename_value import cap_filename
from src.common.sanitize_value import judged_text

_SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_MAX_BYTES_CAP = 16 * 1024 * 1024 * 1024
_TIMEOUT_CAP = 3600.0


def judged_timeout(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out <= 0 or out > _TIMEOUT_CAP:
        return None
    return out


def judged_max_bytes(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value <= 0 or value > _MAX_BYTES_CAP:
        return None
    return value


def judged_release_size(value: Any) -> Optional[int]:
    """None（清单未声明）原样；其余须非负 int，bool/串/负数读 -1 哨兵。"""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return -1
    return value


def judged_sha256(value: Any) -> Optional[str]:
    text = judged_text(value)
    if not text or not _SHA_RE.match(text.strip()):
        return None
    return text.strip().lower()


def judged_signature(value: Any) -> Optional[str]:
    """None/空串读 None（无签名）；非空文本原样；容器/数字读 '' 哨兵。"""
    if value is None:
        return None
    text = judged_text(value)
    if text is None:
        return ""
    return text.strip() or None


def judged_public_key(value: Any) -> Any:
    """None/空读 None；非空 str/bytes 原样；其余读 False 哨兵。"""
    if value is None:
        return None
    if isinstance(value, bytes):
        return value if value.strip() else None
    text = judged_text(value)
    if text is None:
        return False
    return text.strip() or None


def judged_location(value: Any) -> Optional[str]:
    text = judged_text(value)
    if not text or not text.strip():
        return None
    return text


def judged_target_dir(value: Any) -> Optional[Path]:
    if isinstance(value, Path):
        return value
    text = judged_text(value)
    if not text or not text.strip():
        return None
    return Path(text)


def artifact_filename(version: Any, location: str) -> str:
    """发布包落盘名：basename 清洗 + 255 字节封顶；坏 version 不骑行。"""
    name = Path(location.split("?", 1)[0]).name
    if not name or name in (".", ".."):
        ver = judged_text(version) or "release"
        name = f"jarvis-{ver}.zip"
    name = "".join(ch for ch in name if ch.isalnum() or ch in "._-")
    name = name.strip(". ") or "jarvis-release.zip"
    return cap_filename(name)
