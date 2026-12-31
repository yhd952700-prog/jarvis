"""异常文案出站唯一权威（CodeQL stack-trace 试点，2026-12-26）。

业务异常 message 只在整串形状安全时透传：1-200 码点、每字符
属安全类（CJK/ASCII 字母数字/允许标点空格），无换行、无路径
分隔符、无 Traceback/File 标记；否则按 code 换常量兜底文案。
异常原文（堆栈/路径/SQL）永不进 HTTP detail。

判定唯一权威是 TS 核心 ``error.detail``
（sidecar/src/error-detail-judgement.ts，双引擎 321 批 A）：
长度门、字符类组成门、按 code 兜底选取全归 TS；本模块只
提取 typed facts（逐字符类别码、code），异常原文不进 IPC、
本地回填透传。核心不可用回通用兜底 fail-closed，绝不
本地编造透传判定。此前 Python 判定（安全正则 + 兜底表）
已删。

标注/空格 token/secret 文本（detail-check）委托 errorcode
error_text 判定，不透传、按 code 兜底；干净散文保留。
生产调用方：gateway/knowledge_enterprise。
"""
from __future__ import annotations

# 逐字符类别（事实提取，非判定）：0 其他 / 1 CJK /
# 2 ASCII 字母数字 / 3 允许标点或空格。
_ALLOWED_PUNCT = frozenset("，。；：、（）《》「」·-_% ")
_GENERIC_FALLBACK = "服务内部错误"


def _classes(message: str) -> list[int]:
    classes: list[int] = []
    for ch in message:
        if "一" <= ch <= "鿿":
            classes.append(1)
        elif ch.isascii() and ch.isalnum():
            classes.append(2)
        elif ch in _ALLOWED_PUNCT:
            classes.append(3)
        else:
            classes.append(0)
    return classes


def safe_error_message(exc: BaseException, code: str = "") -> str:
    """返回可出站的异常文案；不安全原文一律换常量兜底。"""
    # 垃圾入参 fail-closed（error-check）：非异常、str() 崩、
    # 容器 code 一律兜底；超长原文不建无界 classes 列表，
    # 只送超长事实（201 个安全类）给 TS 核心按 code 选兜底。
    if not isinstance(exc, BaseException):
        return _GENERIC_FALLBACK
    try:
        message = str(exc)
    except Exception:
        return _GENERIC_FALLBACK
    if type(message) is not str:
        # Evil str subclass: exact str only (detail-check).
        message = ""
    from src.common.registry_value import error_code_or_none

    judged_code = error_code_or_none(code) or ""
    # Labelled/space-token/secret text in the safe charset rode
    # the passthrough verbatim (my pin is …/teacher account：alice/
    # 信用分750) while the errorcode face already fell back.
    # Delegate to its error_text authority: only text it returns
    # unchanged may pass; anything it redacts or refuses is sent
    # to the TS core as an unsafe fact so fallback selection by
    # code stays with the one TS authority. Clean prose
    # (token count 5 / bank account explained) is retained.
    from src.common.errorcode_value import error_text

    clean = bool(message) and len(message) <= 200 \
        and error_text(message, _GENERIC_FALLBACK) == message
    if clean:
        classes = _classes(message)
    elif len(message) > 200:
        classes = [1] * 201
    else:
        classes = [0]
    try:
        from src.dual_engine.error_detail_judgement import judge

        verdict = judge(
            "select", "global_legacy",
            {"classes": classes, "code": judged_code})
    except Exception:
        return _GENERIC_FALLBACK
    if verdict.get("action") == "passthrough":
        return message
    fallback = verdict.get("fallback")
    return fallback if type(fallback) is str and fallback \
        else _GENERIC_FALLBACK
