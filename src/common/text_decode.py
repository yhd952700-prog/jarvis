"""文本字节解码唯一权威（charset-normalizer，全球扩展第十批分片 B）。

旧面是三处手写 ``utf-8-sig -> gb18030`` 回退链（knowledge HTML 提取、
ai/knowledge CSV、ai/world_interface 文件读取）加纯文本只认 UTF-8。
GB18030 几乎能解任何字节序列：Big5 / Shift_JIS / EUC-KR 文件不报错、
静默变乱码入库，``编码无法识别`` 错误面永远触发不了。

本模块是全仓唯一的「未知编码文本字节 -> str」出口，判定顺序写死：

1. 空字节 -> 空串；UTF-16 BOM -> ``utf-16`` 严格解码；UTF-8 BOM 由
   ``utf-8-sig`` 剥离。严格 UTF-8 成功即用（与旧链逐字等价，不让
   概率检测改写已确定的 UTF-8）。
2. 非 UTF-8 且样本 >= 32 字节：charset-normalizer 检测，``chaos``
   不超过 0.1 才采信其编码并严格解码。短样本检测不可靠（4 字节
   GBK「中文」会被误检 Big5），故短样本不走检测。
3. 检测无结果 / chaos 过高 / 短样本：回落旧链 GB18030 严格解码
   （简体中文 legacy 文件的既有契约不变）。
4. 仍失败 -> :class:`TextDecodeError` fail-closed。绝不用
   ``errors="replace"`` 把二进制/随机字节喂成乱码文本。

调用方保留各自的错误契约（EmptyDocument / TextExtractionError /
ValueError 文案）与二进制 NUL 判定，只把编码判定委托到这里。

判定唯一权威是 TS 核心
``sidecar/src/text-decode-judgement.ts``
（双引擎 237A 真移植，判定形态 Paperclip MIT
validators，IPC ``text.decode``，global_legacy
信封）：空输入、UTF-16 BOM 严格支、utf-8-sig
优先、32 字节与 chaos 0.1 检测采信门、GB18030
回落与 fail-closed 拒绝。此前 Python 判定已删，
本模块只做分阶段探针适配保旧序短路：真值、BOM
（LE 命中不探 BE）、utf-16/utf-8-sig 解码、长度
门、检测与 chaos 比较、检测编码解码、GB18030
解码。typed facts 进 IPC（真值/startswith 布尔、
解码成败与错误种类、样本长度、chaos 比较布尔），
原始字节/解码文本/检测编码名不进 IPC，文本与
错误文案本地回填；charset-normalizer 检测与各
编码解码执行留 Python 探针。核心不可用上抛
fail-closed，绝不本地编造判定。冷路径（知识库
文档摄入与 world_interface 文件读取）。

怪癖保：falsy 输入（含 None）先回空串、不做类型
门；BOM 解码失败即拒绝不落检测；utf-8-sig 与
GB18030 只吞 UnicodeDecodeError、检测编码支只
吞 UnicodeDecodeError/LookupError，其余异常原位
上抛；短样本不进检测。
"""

from __future__ import annotations

import codecs
from typing import Any

from charset_normalizer import from_bytes

#: 检测采信的 chaos 上限（实测 Big5 长文 0.015-0.057，二进制无结果）。
#: 比较探针在本地执行，采信判定归 TS 核心。
_MAX_CHAOS = 0.1


class TextDecodeError(ValueError):
    """字节无法按任何已知文本编码严格解码（fail-closed）。"""


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.text_decode_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("text_decode", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"text decode probe {source} failed "
            "without a captured error")
    return verdict


def _decode_stage(raw: Any, encoding: Any, phase: str,
                  ) -> tuple[dict[str, Any], Any,
                             dict[str, BaseException]]:
    """Probe one codec decode in the old position;
    only success/error-kind facts cross IPC and the
    TS core decides return / fallthrough / refusal."""
    errors: dict[str, BaseException] = {}
    text: Any = None
    ok: Any = None
    kind: Any = None
    try:
        text = raw.decode(encoding)
        ok = True
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[phase] = exc
        ok = False
        if isinstance(exc, UnicodeDecodeError):
            kind = "unicode"
        elif isinstance(exc, LookupError):
            kind = "lookup"
        else:
            kind = "other"
    verdict = _judge(
        {"phase": phase, "ok": ok, "error_kind": kind,
         "error_source": phase if errors else None},
        errors)
    return verdict, text, errors


def decode_text_bytes(raw: bytes) -> str:
    """把未知编码的文本字节严格解码为 str，失败抛 TextDecodeError。"""
    errors: dict[str, BaseException] = {}
    empty: Any = None
    try:
        empty = not raw
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["empty_probe"] = exc
    verdict = _judge(
        {"phase": "empty", "empty": empty,
         "error_source": "empty_probe" if errors else None},
        errors)
    if verdict.get("action") == "return_empty":
        return ""

    errors = {}
    bom_le: Any = None
    bom_be: Any = None
    try:
        bom_le = bool(raw.startswith(codecs.BOM_UTF16_LE))
        if not bom_le:
            bom_be = bool(raw.startswith(codecs.BOM_UTF16_BE))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["bom_probe"] = exc
        bom_le = None
        bom_be = None
    verdict = _judge(
        {"phase": "bom", "bom_le": bom_le, "bom_be": bom_be,
         "error_source": "bom_probe" if errors else None},
        errors)
    if verdict.get("action") == "bom_decode":
        # BOM 已声明编码：解码失败即损坏，fail-closed，不落检测猜测。
        verdict, text, errors = _decode_stage(
            raw, "utf-16", "bom_decode")
        if verdict.get("action") == "refuse_utf16":
            raise TextDecodeError(
                f"UTF-16 BOM 文件损坏：{errors['bom_decode']}"
            ) from errors["bom_decode"]
        return text

    verdict, text, _ = _decode_stage(raw, "utf-8-sig", "utf8")
    if verdict.get("action") == "return_text":
        return text

    errors = {}
    length: Any = None
    try:
        length = len(raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["length_probe"] = exc
    verdict = _judge(
        {"phase": "detect_gate", "length": length,
         "error_source": "length_probe" if errors else None},
        errors)
    if verdict.get("action") == "detect":
        errors = {}
        present: Any = None
        chaos_le: Any = None
        best: Any = None
        try:
            best = from_bytes(raw).best()
            present = best is not None
            if present:
                chaos_le = bool(best.chaos <= _MAX_CHAOS)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["detect_probe"] = exc
            present = None
            chaos_le = None
        verdict = _judge(
            {"phase": "detect", "present": present,
             "chaos_le": chaos_le,
             "error_source": "detect_probe" if errors else None},
            errors)
        if verdict.get("action") == "detect_decode":
            errors = {}
            encoding: Any = None
            try:
                encoding = best.encoding
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["detect_decode"] = exc
            if errors:
                # Encoding attribute probe failed where the
                # legacy decode call would have raised it:
                # report as an "other" decode-stage error.
                verdict = _judge(
                    {"phase": "detect_decode", "ok": False,
                     "error_kind": "other",
                     "error_source": "detect_decode"},
                    errors)
            else:
                verdict, text, _ = _decode_stage(
                    raw, encoding, "detect_decode")
                if verdict.get("action") == "return_text":
                    return text

    verdict, text, errors = _decode_stage(
        raw, "gb18030", "gb18030")
    if verdict.get("action") == "refuse_unrecognized":
        raise TextDecodeError(
            "编码无法识别（UTF-8/GB18030/检测均失败）："
            f"{errors['gb18030']}") from errors["gb18030"]
    return text
