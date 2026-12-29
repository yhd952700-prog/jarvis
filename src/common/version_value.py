"""版本判定唯一权威（version-check 20261226 续批 + 续批 b）。

前批管产品版一致性/运行时钉版，registry-check-b 管版本/迁移
注册表；本模块管版本形状与比较判定：schema 版本只认真整数
>=1（bool/float/字符串/容器绝不强转），降级确认只有真 True，
文本字段容器绝不 repr 骑行；版本比较只认真文本 PEP 440
（垃圾绝不字符串回落放行），技能严格版本只认数字点分真文本
（float 1.20 绝不强转成 1.2），版本目录名只认 ASCII 数字段
（Unicode 数字/天文段/非文本不崩不参与）。解析与排序委托
packaging.version（成熟核心），本模块只收紧接受面。旗标/必填
文本判定委托 upgrade_value，不另立副本。
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional

from packaging.version import InvalidVersion, Version

from src.common.session_value import secret_shaped_text
from src.common.upgrade_value import (
    judged_flag, judged_marker_field, judged_required_text)

_SCHEMA_CAP = 10**9
_VERSION_TEXT_CAP = 128
_STRICT_VERSION_RE = re.compile(r"^[0-9]+(?:\.[0-9]+)*$")
_SEGMENT_CAP = 10
_SEGMENTS_CAP = 8
_COUNTER_CAP = 2**63 - 1
_COUNTER_TEXT_RE = re.compile(r"(0|[1-9][0-9]*)")


def _plain_text(value: Any) -> Optional[str]:
    """真文本底层拷贝：str 子类钩子（strip 等）绝不跑。"""
    if not isinstance(value, str):
        return None
    return str.__getitem__(value, slice(None))


def judged_schema_version(value: Any) -> Optional[int]:
    """数据 schema 版本：真 int 且 1..cap，其余读 None。"""
    if type(value) is not int:
        return None
    if value < 1 or value > _SCHEMA_CAP:
        return None
    return value


def judged_marker_text(value: Any) -> Optional[str]:
    """标记文本字段：None 读空串；有界单行真文本，垃圾读 None（损坏）。

    判定委托 upgrade_value.judged_marker_field 唯一权威，十万字/
    换行伪造标记绝不骑行进启动诊断。"""
    return judged_marker_field(value)


def judged_version_text(value: Any) -> Optional[str]:
    """PEP 440 版本：只认真文本（strip 后），垃圾读 None 不强转。"""
    plain = _plain_text(value)
    if plain is None:
        return None
    text = plain.strip()
    if not text or len(text) > _VERSION_TEXT_CAP:
        return None
    # version-check d: secret-shaped local segments rode into
    # records/logs, Cf/Cs text and hundred-digit segments were
    # accepted; digit runs are capped like every other segment.
    if secret_shaped_text(text):
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
           for ch in text):
        return None
    if any(len(run) > _SEGMENT_CAP
           for run in re.findall(r"[0-9]+", text)):
        return None
    try:
        Version(text)
    except InvalidVersion:
        return None
    # version-check e: dotted local segments posed as a second
    # identity / labelled value (``1.0+bank.account.<digits>``,
    # ``1.0+teacher.account.alice``, ``1.0+team.nu11``,
    # ``1.0+null``) beside the spaced/colon spellings already
    # refused; judgement delegates to the mascot/principal
    # authorities, plain build tags (build.42/ubuntu.1) keep.
    if "+" in text:
        local = text.split("+", 1)[1]
        tokens = [t for t in re.split(r"[._-]+", local) if t]
        if tokens:
            from src.common.mascot_value import (
                _labelled_bad_text, _leet_reserved,
                _space_token_identity_refused,
                _synonym_namespace_refused)
            from src.common.principal_names import (
                reserved_principal_identity)
            spaced = " ".join(tokens)
            if _labelled_bad_text(spaced) \
                    or _space_token_identity_refused(spaced):
                return None
            joined = "_".join(tokens)
            if reserved_principal_identity(joined) or (
                    len(tokens) == 1
                    and _leet_reserved(tokens[0])):
                return None
            for head, rest in zip(tokens, tokens[1:]):
                pair = f"{head}:{rest}"
                if _synonym_namespace_refused(pair) \
                        or reserved_principal_identity(pair):
                    return None
    return text


def version_ge(a: Any, b: Any) -> bool:
    """a >= b（PEP 440）；任一侧垃圾读 False，绝不字符串回落。"""
    left = judged_version_text(a)
    right = judged_version_text(b)
    if left is None or right is None:
        return False
    return Version(left) >= Version(right)


def version_eq(a: Any, b: Any) -> bool:
    """语义等值（1.0 == 1.0.0）；任一侧垃圾读 False。"""
    left = judged_version_text(a)
    right = judged_version_text(b)
    if left is None or right is None:
        return False
    return Version(left) == Version(right)


def judged_strict_version_text(value: Any) -> Optional[str]:
    """技能严格版本：数字点分真文本，float/int/容器读 None。"""
    plain = _plain_text(value)
    if plain is None:
        return None
    text = plain.strip()
    if not text or len(text) > _VERSION_TEXT_CAP:
        return None
    if not _STRICT_VERSION_RE.match(text):
        return None
    parts = text.split(".")
    if len(parts) > _SEGMENTS_CAP:
        return None
    if any(len(part) > _SEGMENT_CAP for part in parts):
        return None
    return text


def judged_dotted_name(value: Any) -> Optional[tuple]:
    """版本目录名：ASCII 数字段元组，垃圾/天文段读 None。"""
    plain = _plain_text(value)
    if plain is None or not plain or len(plain) > 64:
        return None
    parts = plain.split(".")
    if len(parts) > _SEGMENTS_CAP:
        return None
    out = []
    for part in parts:
        if not part or len(part) > _SEGMENT_CAP:
            return None
        if not all("0" <= ch <= "9" for ch in part):
            return None
        out.append(int(part))
    return tuple(out)


def latest_version_name(names: Any) -> Optional[str]:
    """版本目录名按数值段取最大；非 exact list/tuple 读 None，垃圾行跳过。"""
    # version-check d: list subclasses fabricated entries via
    # __iter__ and unbounded lists were scanned whole.
    if type(names) not in (list, tuple) or len(names) > 10000:
        return None
    best: Optional[str] = None
    best_key: Optional[tuple] = None
    for name in names:
        key = judged_dotted_name(name)
        if key is None:
            continue
        padded = key + (0,) * (_SEGMENTS_CAP - len(key))
        if best_key is None or padded > best_key:
            best, best_key = _plain_text(name), padded
    return best


def judged_counter_version(value: Any, *,
                           allow_text: bool = False) -> Optional[int]:
    """整数版本计数（乐观锁/KV version）：真 int 或规范十进制文本。

    bool/float 截断、字符串空格/符号/前导零、负数、天文值、
    容器一律读 None，绝不 int() 强转放行（0.9 截断成 0 曾
    绕过乐观锁）。上限 int64（etcd version 语义）。"""
    if type(value) is int:
        return value if 0 <= value <= _COUNTER_CAP else None
    if allow_text is not True:
        return None
    plain = _plain_text(value)
    if plain is None or len(plain) > 19:
        return None
    if not _COUNTER_TEXT_RE.fullmatch(plain):
        return None
    number = int(plain)
    return number if number <= _COUNTER_CAP else None


def judged_schema_version_text(value: Any,
                               maximum: int) -> Optional[int]:
    """落盘 schema_version 文本：规范十进制且不超已知最高版。

    未来版/垃圾读 None（调用方 fail-closed，绝不静默跳过
    迁移、也不 int() 解析空格/符号形跳过中间迁移）。"""
    if type(maximum) is not int or not 0 <= maximum <= _SCHEMA_CAP:
        return None
    number = judged_counter_version(value, allow_text=True)
    if number is None or number > maximum:
        return None
    return number


__all__ = [
    "judged_counter_version", "judged_dotted_name",
    "judged_flag", "judged_marker_text",
    "judged_required_text", "judged_schema_version", "judged_schema_version_text",
    "judged_strict_version_text", "judged_version_text",
    "latest_version_name", "version_eq", "version_ge",
]
