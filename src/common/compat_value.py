"""兼容判定唯一权威（compat-check 20261227）。

管兼容残留面的形状判定：启动门禁版本、回滚评估入口、兼容
finding/report 直构、改名兼容（env/config/目录）入口、兼容矩阵
行与 markdown 渲染。版本/schema 判定委托 version_value，文本
委托 sanitize_value，敏感映射清洗委托 upgrade_value.clean_mapping，
不另立副本。垃圾绝不强转、绝不 repr 回吐、绝不 fail-open：
门禁读不懂版本即拒绝，入口垃圾人话 ValueError 不回吐原值。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

from src.common.sanitize_value import judged_text
from src.common.upgrade_value import clean_mapping, judged_count
from src.common.version_value import judged_version_text

_NAME_CAP = 256
_TEXT_CAP = 4096


def _clean_name(value: Any) -> Optional[str]:
    text = judged_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > _NAME_CAP:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F or ch == "=" for ch in text):
        return None
    return text


def judged_env_name(value: Any) -> Optional[str]:
    """环境变量名：exact 形状唯一权威 env_value（env-check：
    填充/全角/边缘拼写是第二身份，不再剥空白认领）。"""
    from src.common.env_value import judged_env_name as _judged
    return _judged(value)


def judged_config_key(value: Any) -> Optional[str]:
    """配置键：真文本、无控制字符/等号，其余读 None。"""
    return _clean_name(value)


def judged_dir_path(value: Any) -> Optional[Path]:
    """目录路径：真文本或 PathLike 文本，容器/控制字符读 None。"""
    if isinstance(value, (str, os.PathLike)):
        try:
            raw = os.fspath(value)
        except TypeError:
            return None
        if isinstance(raw, bytes):
            return None
        text = judged_text(raw)
        if text is None or not text.strip() or len(text) > _TEXT_CAP:
            return None
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
            return None
        return Path(text)
    return None


def judged_home_parts(parts: Any) -> Optional[tuple]:
    """旧主目录子段：每段单段名，``..``/分隔符/绝对段读 None。"""
    if not isinstance(parts, (list, tuple)):
        return None
    out = []
    for part in parts:
        text = judged_text(part)
        if text is None:
            return None
        text = text.strip()
        if (not text or text in (".", "..") or "/" in text
                or "\\" in text or "\x00" in text):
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
    text = judged_text(value)
    if text is None or not text.strip() or len(text) > _TEXT_CAP:
        return None
    return text


def judged_optional_field(value: Any) -> Optional[str]:
    """可选文本：None/空读空串，真文本原样，容器读 None。"""
    if value is None:
        return ""
    text = judged_text(value)
    if text is None or len(text) > _TEXT_CAP:
        return None
    return text


def judged_files(value: Any) -> Optional[tuple]:
    """finding 文件表：裸串是一个文件（绝不逐字拆），
    list/tuple 只认真文本条目，容器条目读 None。"""
    if value is None:
        return ()
    if isinstance(value, str):
        text = judged_text(value)
        return (text,) if text is not None and text.strip() else None
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            text = judged_text(item)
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
    text = judged_text(value)
    if text is None:
        return ""
    return (text.replace("\\", "\\\\").replace("|", "\\|")
            .replace("\r", " ").replace("\n", " "))
