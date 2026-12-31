"""标准流编码安全降级：中文输出在任何 Windows 控制台都不崩。

背景（A5）
----------
产品文案大量中文。旧 ``ensure_utf8_streams`` 只在 stdout/stderr 被重定向
（``not isatty()``）时切 UTF-8，交互式非 UTF-8 控制台（英文 Windows 的
cp1252、或被 ``PYTHONIOENCODING=cp1252`` 钉死的流）原样保留，
``print("中文")`` 直接 ``UnicodeEncodeError`` 崩掉入口。

修法：安全降级，绝不抛错
------------------------
对每个流按序尝试，任一步成功即停：

1. 重定向（文件/管道）：切 UTF-8 + ``backslashreplace``，供日志跨工具按
   UTF-8 读取（旧行为保留）。
2. 交互控制台且当前编码能编码中文（utf-8 / cp936 / gbk / big5 等）：
   原样保留——中文 Windows 的 cp936 控制台显示中文本来就正常，强切
   UTF-8 反而可能与控制台代码页打架。
3. 交互控制台但编码编不了中文（cp1252 / ascii 等）：切 UTF-8 +
   ``backslashreplace``。
4. 切 UTF-8 失败（流不支持 reconfigure 等）：退到只设
   ``errors="backslashreplace"``，中文变成 ``\\uXXXX`` 转义但进程不崩。
5. 连 errors 都设不了：静默放弃。编码问题绝不许拖垮产品入口。
"""
from __future__ import annotations

import contextlib
import sys
from typing import TextIO

_PROBE = "中文"


def _can_encode_chinese(stream: TextIO) -> bool:
    encoding = getattr(stream, "encoding", None) or ""
    if not encoding:
        return False
    try:
        _PROBE.encode(encoding)
    except (LookupError, UnicodeEncodeError):
        return False
    return True


def _fix_stream(stream: TextIO | None) -> None:
    if stream is None:
        return
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return
    try:
        redirected = not stream.isatty()
    except (AttributeError, ValueError, OSError):
        redirected = True
    if not redirected and _can_encode_chinese(stream):
        return
    try:
        reconfigure(encoding="utf-8", errors="backslashreplace")
        return
    except (AttributeError, ValueError, OSError, LookupError):
        pass
    with contextlib.suppress(AttributeError, ValueError, OSError, LookupError):
        reconfigure(errors="backslashreplace")


def ensure_utf8_streams() -> None:
    """让 stdout/stderr 能安全写中文；任何失败都静默降级，绝不抛错。"""
    for stream in (sys.stdout, sys.stderr):
        _fix_stream(stream)
