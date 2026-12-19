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
"""

from __future__ import annotations

import codecs

from charset_normalizer import from_bytes

#: 检测采信的最小样本：短于此 charset-normalizer 会把短 GBK 误检 Big5。
_MIN_DETECT_BYTES = 32
#: 检测采信的 chaos 上限（实测 Big5 长文 0.015-0.057，二进制无结果）。
_MAX_CHAOS = 0.1


class TextDecodeError(ValueError):
    """字节无法按任何已知文本编码严格解码（fail-closed）。"""


def decode_text_bytes(raw: bytes) -> str:
    """把未知编码的文本字节严格解码为 str，失败抛 TextDecodeError。"""
    if not raw:
        return ""
    if raw.startswith(codecs.BOM_UTF16_LE) or raw.startswith(codecs.BOM_UTF16_BE):
        # BOM 已声明编码：解码失败即损坏，fail-closed，不落检测猜测。
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise TextDecodeError(f"UTF-16 BOM 文件损坏：{exc}") from exc
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    if len(raw) >= _MIN_DETECT_BYTES:
        best = from_bytes(raw).best()
        if best is not None and best.chaos <= _MAX_CHAOS:
            try:
                return raw.decode(best.encoding)
            except (UnicodeDecodeError, LookupError):
                pass
    try:
        return raw.decode("gb18030")
    except UnicodeDecodeError as exc:
        raise TextDecodeError(
            f"编码无法识别（UTF-8/GB18030/检测均失败）：{exc}"
        ) from exc
