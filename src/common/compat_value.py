"""兼容判定唯一权威（compat-check 20261227）。

管兼容残留面的形状判定：启动门禁版本、回滚评估入口、兼容
finding/report 直构、改名兼容（env/config/目录）入口、兼容矩阵
行与 markdown 渲染。版本/schema 判定委托 version_value，文本
委托 sanitize_value，敏感映射清洗委托 upgrade_value.clean_mapping，
不另立副本。垃圾绝不强转、绝不 repr 回吐、绝不 fail-open：
门禁读不懂版本即拒绝，入口垃圾人话 ValueError 不回吐原值。
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS, CONCRETE_PATH_TYPE_NAMES
from src.common.policy_value import FORMAT_SURROGATE_SEPARATOR_CATEGORIES

import os
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from src.common.upgrade_value import clean_mapping, judged_count
from src.common.version_value import judged_version_text

_NAME_CAP = 256
_TEXT_CAP = 4096


def _exact_text(value: Any) -> Optional[str]:
    """Exact str only: evil subclass hooks never run (compat-b)."""
    return value if type(value) is str else None


def _text_unsafe(text: str) -> bool:
    """Secret-shaped or bidi/control dressing in compat text."""
    from src.common.distill_value import secret_shaped
    if secret_shaped(text):
        return True
    return any(
        unicodedata.category(ch) in FORMAT_SURROGATE_SEPARATOR_CATEGORIES
        or (unicodedata.category(ch) == "Cc" and ch not in "\n\t")
        for ch in text)


def _safe_text(value: Any) -> Optional[str]:
    text = _exact_text(value)
    if text is None or _text_unsafe(text):
        return None
    return text


def _clean_name(value: Any) -> Optional[str]:
    text = _exact_text(value)
    if text is None:
        return None
    text = text.strip(" \t")
    if not text or len(text) > _NAME_CAP:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F or ch == "=" for ch in text):
        return None
    if text[0] in ".-" or text[-1] in ".-" or ".." in text:
        return None
    return text


def canonical_rename_name(
        value: Any, new_prefix: str, legacy_prefix: str) -> Optional[str]:
    """Rename-pair name with shadow prefix folded to canonical.

    ``Jarvis.foo`` / fullwidth / ``jarvis_foo`` spellings are the
    same rename identity as the canonical prefix, never a second
    invisible identity beside it (compat-b).  The suffix keeps
    its exact spelling; a bare prefix (empty suffix) is invalid.
    Non-prefixed names return their cleaned form unchanged.
    """
    if type(new_prefix) is not str or not new_prefix \
            or type(legacy_prefix) is not str or not legacy_prefix:
        return None
    text = _exact_text(value)
    if text is None:
        return None
    folded = unicodedata.normalize("NFKC", text).strip(" \t")
    low = folded.casefold()
    for prefix in (new_prefix, legacy_prefix):
        if low.startswith(prefix.casefold()):
            suffix = folded[len(prefix):]
            if not suffix:
                return None
            canonical = prefix + suffix
            return _clean_name(canonical)
    return _clean_name(folded)


def rename_counterpart(
        canonical: str, new_prefix: str, legacy_prefix: str) -> str:
    # Exact copies: evil str subclass hooks crashed startswith
    # (guard-value cluster20).
    if not all(isinstance(v, str) for v in
               (canonical, new_prefix, legacy_prefix)):
        return canonical if type(canonical) is str else ""
    canonical, new_prefix, legacy_prefix = (
        str.__str__(canonical), str.__str__(new_prefix),
        str.__str__(legacy_prefix))
    if canonical.startswith(new_prefix):
        return legacy_prefix + canonical[len(new_prefix):]
    if canonical.startswith(legacy_prefix):
        return new_prefix + canonical[len(legacy_prefix):]
    return canonical


def judged_env_name(value: Any) -> Optional[str]:
    """环境变量名：exact 形状唯一权威 env_value（env-check：
    填充/全角/边缘拼写是第二身份，不再剥空白认领）。"""
    from src.common.env_value import judged_env_name as _judged
    return _judged(value)


def judged_config_key(value: Any) -> Optional[str]:
    """配置键：影子前缀折规范形，边缘/空段/控制字符读 None。"""
    return canonical_rename_name(value, "jarvis.", "liuhao.")


def judged_dir_path(value: Any) -> Optional[Path]:
    """目录路径：真文本或 PathLike 文本，容器/控制字符读 None。"""
    if type(value) is str or (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        try:
            raw = os.fspath(value)
        except TypeError:
            return None
        if type(raw) is not str:
            return None
        text = _safe_text(raw)
        if text is None or not text.strip() or len(text) > _TEXT_CAP:
            return None
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
            return None
        return Path(text)
    return None


def judged_home_parts(parts: Any) -> Optional[tuple]:
    """旧主目录子段：每段单段名，``..``/分隔符/绝对段读 None。"""
    if type(parts) not in (list, tuple):
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    from src.common.sanitize_value import windows_reserved
    out = []
    for part in parts:
        text = _exact_text(part)
        if text is None:
            return None
        if text != text.strip(" \t"):
            return None
        if (not text or text in DOT_SEGMENTS or "/" in text
                or "\\" in text or "\x00" in text or ":" in text
                or text[-1] in ". " or windows_reserved(text)
                or identity_shape_refused(text)
                or identity_edge_refused(text)):
            return None
        out.append(text)
    return tuple(out)


def judged_target_schema(value: Any) -> Optional[int]:
    """回滚目标 schema：真 int >=0 有界，bool/float/字符串读 None。"""
    return judged_count(value)


def judged_target_version(value: Any) -> Optional[str]:
    """回滚目标版本：空串读空（未知），真 PEP 440 文本原样，
    容器/垃圾读 None（绝不 str() repr 骑行进报告）。"""
    if isinstance(value, str) and not value.strip():
        return ""
    return judged_version_text(value)


def judged_app_version(value: Any) -> Optional[str]:
    """启动门禁程序版本：只认真 PEP 440 文本，垃圾读 None，
    调用方 fail-closed 拒绝（绝不因读不懂而放行）。"""
    return judged_version_text(value)


def judged_required_field(value: Any) -> Optional[str]:
    text = _safe_text(value)
    if text is None or not text.strip() or len(text) > _TEXT_CAP:
        return None
    return text


def judged_optional_field(value: Any) -> Optional[str]:
    """可选文本：None/空读空串，真文本原样，容器读 None。"""
    if value is None:
        return ""
    text = _safe_text(value)
    if text is None or len(text) > _TEXT_CAP:
        return None
    return text


def judged_files(value: Any) -> Optional[tuple]:
    """finding 文件表：裸串是一个文件（绝不逐字拆），
    list/tuple 只认真文本条目，容器条目读 None。"""
    if value is None:
        return ()
    if type(value) is str:
        text = _safe_text(value)
        return (text,) if text is not None and text.strip() else None
    if type(value) in (list, tuple):
        if len(value) > 1000:
            return None
        out = []
        for item in value:
            text = _safe_text(item)
            if text is None or not text.strip():
                return None
            out.append(text)
        return tuple(out)
    return None


def clean_finding_data(value: Any) -> dict:
    """finding data：敏感键剥离、容器/非有限值不骑行进 to_dict。"""
    return clean_mapping(value)


def markdown_cell(value: Any) -> str:
    """markdown 表格单元：管道/换行转义，绝不伪造额外行列。"""
    text = _safe_text(value)
    if text is None:
        return ""
    out = text.replace("\\", "\\\\")
    for ch in "|`[]<>":
        out = out.replace(ch, "\\" + ch)
    return out.replace("\r", " ").replace("\n", " ")


def judged_action(value: Any, allowed: Any) -> Optional[str]:
    """Downgrade action: exact whitelist member or None (empty)."""
    text = judged_optional_field(value)
    if text is None:
        return None
    if not text:
        return ""
    from src.common.policy_value import exact_str_member
    return text if exact_str_member(text, allowed) else None


def judged_embedding_dim(value: Any) -> Optional[int]:
    """Vector dimension: canonical positive decimal, bounded."""
    if type(value) is int:
        return value if 1 <= value <= 100000 else None
    if type(value) is not str or not value.isascii() \
            or not value.isdigit() or len(value) > 6:
        return None
    if len(value) > 1 and value[0] == "0":
        return None
    number = int(value)
    return number if 1 <= number <= 100000 else None


def judged_marker_timestamp(value: Any) -> Optional[str]:
    """Marker updated_at: empty (legacy) or real ISO time, not future."""
    if value is None:
        return ""
    text = _exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    if len(text) > 64 or _text_unsafe(text):
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    if not 2000 <= moment.year <= 2100:
        return None
    if moment > datetime.now(timezone.utc) + timedelta(days=1):
        return None
    return text
