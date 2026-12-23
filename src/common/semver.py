"""严格 semver + 回滚旧版判定单出口（TS 双引擎核心判定）。

判定唯一权威是 TS 核心 ``sidecar/src/semver-judgement.ts``
（双引擎 209A 真移植，判定形态 Paperclip MIT validators，
IPC ``semver.judgement``，global_legacy 信封）：严格
``MAJOR.MINOR.PATCH`` 规范形等值门（无前导零、无
epoch/pre/post/dev/local，packaging 裸用会放行的
``01.2.3``/``v1.2.3``/``1.2``/``1.2.3rc1`` 一律拒绝）、
``target_is_legacy`` 的 PEP 440 全序比较（未知/不可解析
保守判旧，宁可多降级一次）。此前 Python 判定（委托
packaging）已删，本模块只做分阶段探针适配保旧序短路：
isinstance/strip 先行，非 str 不探 strip；真值探针先行，
假值不探 ``str()``。typed facts 进 IPC（种类、探针结果、
字符类 token 骨架：数字段精确、字母段小写、标点单字、
空白/异类标记、解释器 int 转换上限），原文不进 IPC。
核心不可用上抛 fail-closed，绝不本地编造判定、绝不回落
packaging（回落即第二权威）。冷升级面
（release_record/compat/keyformat），非热路径。

怪癖保：首尾空白 strip 后判定；错误文案
``not MAJOR.MINOR.PATCH semver: {text!r}`` 逐字不变，
不可解析时 ``__cause__`` 仍为 packaging
``InvalidVersion``（适配器本地构造、文案逐字）；
数字段超 int 转换上限抛该上限 ``ValueError``；
``min_build`` 非 str 按锁版 packaging 不可解析保守判旧。收窄登记：骨架读底层字符串
存储，str 子类谎报 strip()/lower() 不复现。
"""

from __future__ import annotations

import sys
from typing import Any

__all__ = ["SemverError", "parse_semver", "target_is_legacy"]


class SemverError(ValueError):
    """严格 semver 非法（fail-closed）。"""


def _tokens(text: str) -> list[dict[str, str]]:
    """字符类 token 骨架（typed facts，原文不进 IPC）。

    数字段精确、字母段小写（PEP 440 标签与 local 段
    大小写不敏感）、标点单字、空白/异类只记标记——
    判定等价由差分验证。读底层存储，与旧正则读的
    同一缓冲。
    """
    plain = str.__getitem__(text, slice(None))
    tokens: list[dict[str, str]] = []
    index = 0
    while index < len(plain):
        char = plain[index]
        if "0" <= char <= "9":
            end = index
            while end < len(plain) and "0" <= plain[end] <= "9":
                end += 1
            tokens.append({"k": "d", "v": plain[index:end]})
            index = end
        elif char.isascii() and char.isalpha():
            end = index
            while (
                end < len(plain)
                and plain[end].isascii()
                and plain[end].isalpha()
            ):
                end += 1
            tokens.append(
                {"k": "a", "v": plain[index:end].lower()})
            index = end
        elif char in ".-_+!":
            tokens.append({"k": "p", "v": char})
            index += 1
        elif char.isspace():
            tokens.append({"k": "w", "v": ""})
            index += 1
        else:
            tokens.append({"k": "x", "v": ""})
            index += 1
    return tokens


def _is_bytes_like(value: Any) -> bool:
    """Buffer-protocol probe (fact extraction): the
    legacy regex raised its bytes-like TypeError for
    any buffer exporter, not only bytes."""
    try:
        memoryview(value)
    except (TypeError, ValueError):
        return False
    return True


def _judge(params: dict[str, Any], errors: dict[str, BaseException]):
    from src.dual_engine.semver_judgement import judge

    verdict = judge("semver_judgement", params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"semver probe {source} failed "
            "without a captured error")
    return verdict


def _raise_int_limit(verdict: dict[str, Any]) -> None:
    limit = sys.get_int_max_str_digits()
    digits = int(verdict["digits"])
    raise ValueError(
        f"Exceeds the limit ({limit} digits) for integer "
        f"string conversion: value has {digits} digits; "
        "use sys.set_int_max_str_digits() to increase "
        "the limit")


def parse_semver(text: str) -> tuple[int, int, int]:
    """解析严格 ``MAJOR.MINOR.PATCH`` 为三元组；非法抛 SemverError。

    判定唯一权威是 TS 核心；本函数只提取事实与适配
    结果。核心不可用上抛（fail-closed）。
    """
    if not isinstance(text, str):
        params: dict[str, Any] = {
            "op": "parse",
            "kind": "other",
            "tokens": None,
            "int_limit": sys.get_int_max_str_digits(),
        }
        stripped = ""
    else:
        plain = str.__getitem__(text, slice(None))
        stripped = plain.strip()
        params = {
            "op": "parse",
            "kind": "str",
            "tokens": _tokens(stripped),
            "int_limit": sys.get_int_max_str_digits(),
        }
    verdict = _judge(params, {})
    action = verdict.get("action")
    if action == "verdict":
        return (
            int(verdict["major"]),
            int(verdict["minor"]),
            int(verdict["patch"]),
        )
    if action == "raise_int_limit":
        _raise_int_limit(verdict)
    if verdict.get("reason") == "invalid":
        from packaging.version import InvalidVersion

        raise SemverError(
            f"not MAJOR.MINOR.PATCH semver: {text!r}"
        ) from InvalidVersion(f"Invalid version: {stripped!r}")
    raise SemverError(f"not MAJOR.MINOR.PATCH semver: {text!r}")


def target_is_legacy(target_version, min_build: str) -> bool:
    """回滚目标版本是否早于 min_build 唯一判定。

    版本未知或无法解析一律按「可能读不懂旧数据」
    保守判 True，宁可多降级一次。判定唯一权威是
    TS 核心；核心不可用上抛（fail-closed）。
    """
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "op": "legacy",
        "error_source": None,
        "truthy": None,
        "target_tokens": None,
        "min_kind": None,
        "min_type_name": None,
        "min_tokens": None,
        "int_limit": sys.get_int_max_str_digits(),
    }
    try:
        truthy = bool(target_version)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["bool_probe"] = exc
        params["error_source"] = "bool_probe"
        return bool(_judge(params, errors).get("value"))
    params["truthy"] = truthy
    if truthy:
        try:
            target_text = str(target_version)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["str_probe"] = exc
            params["error_source"] = "str_probe"
            return bool(_judge(params, errors).get("value"))
        params["target_tokens"] = _tokens(target_text)
        if isinstance(min_build, str):
            params["min_kind"] = "str"
            params["min_tokens"] = _tokens(min_build)
        elif _is_bytes_like(min_build):
            params["min_kind"] = "bytes_like"
        else:
            params["min_kind"] = "other"
            params["min_type_name"] = type(min_build).__name__
    verdict = _judge(params, errors)
    action = verdict.get("action")
    if action == "raise_int_limit":
        _raise_int_limit(verdict)
    return bool(verdict.get("value"))
