"""下载形状判定唯一权威（download-check 20261226）。

filename/http/url-check 已覆盖文件名清洗与 URL 判定；本模块管升级
下载面共用判定：超时/大小上限/清单 size/sha256/签名/公钥/位置/
目标目录。容器/bool/NaN 绝不真值读或 repr 骑行，坏形状读 None
由调用方按各自错误口径拒绝。文件名封顶委托 filename_value。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, DOT_SEGMENTS
from src.common.policy_value import finite_number_or_none

import os as _os
import re
from urllib.parse import (
    urlsplit as _urlsplit, urlunsplit as _urlunsplit)
from pathlib import Path
from typing import Any, Optional

from src.common.filename_value import cap_filename
from src.common.sanitize_value import judged_text

_SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_MAX_BYTES_CAP = 16 * 1024 * 1024 * 1024
_TIMEOUT_CAP = 3600.0


def judged_timeout(value: Any) -> Optional[float]:
    out = finite_number_or_none(value)
    if out is None or out <= 0 or out > _TIMEOUT_CAP:
        return None
    return out


def judged_max_bytes(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if value <= 0 or value > _MAX_BYTES_CAP:
        return None
    return value


def judged_release_size(value: Any) -> Optional[int]:
    """None（清单未声明）原样；其余须非负 int，bool/串/负数读 -1 哨兵。"""
    if value is None:
        return None
    if type(value) is not int or value < 0:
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
    if type(location) is not str:
        location = ""
    name = Path(location.split("?", 1)[0]).name
    if not name or name in DOT_SEGMENTS:
        ver = judged_text(version) or "release"
        name = f"jarvis-{ver}.zip"
    name = "".join(ch for ch in name if ch.isalnum() or ch in "._-")
    name = name.strip(". ") or "jarvis-release.zip"
    return cap_filename(name)


# --- download-check-b: ytdlp + model downloaders --------------------- #


def judged_media_url(value: Any) -> Optional[str]:
    """exact str、有界、http/https 有主机、无空白/控制符才放行。"""
    if type(value) is not str or not value or len(value) > 4096:
        return None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value):
        return None
    try:
        parts = _urlsplit(value)
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES or not parts.netloc:
        return None
    return value


def redacted_url_for_log(value: Any) -> str:
    """落日志/回吐前剥 userinfo/query/fragment，凭据不骑行。"""
    url = judged_media_url(value)
    if url is None:
        return ""
    parts = _urlsplit(url)
    host = parts.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    try:
        port = parts.port
    except ValueError:
        port = None
    netloc = host + (f":{port}" if port else "")
    # 普通查询参数保留（Hughes 可查下的是哪条），敏感键剥掉。
    from urllib.parse import parse_qsl, urlencode
    sensitive = ("token", "key", "secret", "password", "passwd",
                 "auth", "signature", "sig", "credential", "session")
    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not any(word in k.lower() for word in sensitive)]
    return _urlunsplit((parts.scheme, netloc, parts.path,
                        urlencode(kept), ""))


def judged_content_length(value: Any, fallback: int, cap: int) -> int:
    """Content-Length 只认纯数字且在 (0, cap]，垃圾/负数回 fallback。"""
    if type(value) is str and value.isdecimal() and len(value) <= 19:
        n = int(value)
        if 0 < n <= cap:
            return n
    return fallback


def open_fresh_download_file(path: Path):
    """可预测 temp 名防链接覆写：符号链接/非普通文件拒绝，
    旧普通文件先删再 O_EXCL|O_NOFOLLOW 独占创建（0600）。"""
    try:
        st = _os.lstat(path)
    except FileNotFoundError:
        st = None
    except UnicodeEncodeError:
        # ci-check-a48: lone-surrogate path reads unsafe verdict,
        # not a codec crash OSError-catching callers would miss.
        raise ValueError("下载临时文件位置不安全，请重试。") from None
    if st is not None:
        import stat as _stat
        if not _stat.S_ISREG(st.st_mode):
            raise ValueError("下载临时文件位置不安全，请重试。")
        _os.unlink(path)
    flags = _os.O_WRONLY | _os.O_CREAT | _os.O_EXCL
    flags |= getattr(_os, "O_NOFOLLOW", 0)
    fd = _os.open(path, flags, 0o600)
    return _os.fdopen(fd, "wb")


def judged_download_state(running: Any, done: Any, downloaded: Any,
                          total: Any, error: Any, file: Any = "",
                          default_total: int = 0) -> dict:
    """篡改状态读面判定：只有真 True 算运行/完成，计数 exact
    有界 int，error/file exact 有界文本，容器不骑行。"""
    def _count(v, fallback):
        if type(v) is int and 0 <= v <= _MAX_BYTES_CAP:
            return v
        return fallback
    return {
        "started": running is True or done is True,
        "done": done is True,
        "downloaded": _count(downloaded, 0),
        "total": _count(total, default_total) or default_total,
        "error": error[:500] if type(error) is str else "",
        "file": file[:200] if type(file) is str else "",
    }
