"""charset-normalizer 唯一文本解码权威等价/负测（全球扩展第十批分片 B）。

旧面：三处手写 ``utf-8-sig -> gb18030`` 回退链（knowledge/extractors HTML、
ai/knowledge/text CSV、ai/world_interface 文件读取），纯文本 txt/md 只认
UTF-8。GB18030 几乎能解任何字节序列，Big5/Shift_JIS/EUC-KR 文件被静默解成
乱码入库，报错面永远触发不了。

新契约（src/common/text_decode.decode_text_bytes 单出口）：
- BOM（UTF-16/UTF-8）与严格 UTF-8 优先，逐字等价旧链；
- 非 UTF-8 且样本 >= 32 字节时以 charset-normalizer 检测为准（chaos 门），
  Big5/Shift_JIS/EUC-KR/CP1252 由乱码/报错转正确解码；
- 短样本（<32 字节）检测不可靠（短 GBK 会被误检 Big5），维持旧 GB18030；
- 二进制/随机字节检测无结果且 GB18030 严格解码失败 -> fail-closed 抛错，
  绝不 errors="replace" 喂乱码。
"""

from __future__ import annotations

import os

import pytest

from src.ai.world_interface import _decode_text_bytes
from src.common.text_decode import TextDecodeError, decode_text_bytes
from src.knowledge.extractors import (
    DEFAULT_LIMITS,
    EmptyDocument,
    _extract_csv,
    extract_document,
)

_CN = "这份文档介绍了系统的安装与配置方法，包括环境准备、参数设置和常见问题处理。"
_TW = "這份文件介紹了系統的安裝與配置方法，包括環境準備、參數設定和常見問題處理。"
_JA = "日本語のテストテキストです。知識ベースの取り込みを確認します。"
_KO = "한국어 테스트 텍스트입니다. 지식 베이스 가져오기를 확인합니다."
_FR = (
    "Le renard brun rapide saute par-dessus le chien paresseux. "
    "Où sont les élèves? Voilà le café, le résumé et la façade de l'hôtel. "
)


# ---------------------------------------------------------------------------
# 等价面：旧链已正确的输入逐字不变
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        (_CN.encode("utf-8"), _CN),
        (b"\xef\xbb\xbf" + _CN.encode("utf-8"), _CN),
        (_CN.encode("utf-16"), _CN),
        (_CN.encode("gbk"), _CN),
        ("中文".encode("gbk"), "中文"),  # 短样本维持 GB18030，不被误检 Big5
        (b"plain ascii text", "plain ascii text"),
        (b"", ""),
    ],
)
def test_equivalence_old_chain_inputs_unchanged(raw, expected):
    assert decode_text_bytes(raw) == expected


# ---------------------------------------------------------------------------
# 新钉：旧链乱码/报错，检测权威正确解码
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,encoding",
    [(_TW, "big5"), (_JA, "shift_jis"), (_KO, "euc_kr"), (_FR, "cp1252")],
)
def test_legacy_encodings_decode_correctly_not_mojibake(text, encoding):
    raw = text.encode(encoding)
    assert len(raw) >= 32
    assert decode_text_bytes(raw) == text


# ---------------------------------------------------------------------------
# 负测：二进制/随机字节 fail-closed
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("raw", [bytes(range(256)) * 4, os.urandom(512)])
def test_binary_bytes_fail_closed(raw):
    with pytest.raises(TextDecodeError):
        decode_text_bytes(raw)


# ---------------------------------------------------------------------------
# 生产接线面：三处旧手写链 + 纯文本统一走单出口，错误契约不变
# ---------------------------------------------------------------------------


def test_html_big5_body_not_mojibake():
    html = f"<html><head><title>指南</title></head><body><p>{_TW}</p></body></html>"
    document = extract_document(html.encode("big5"), "guide.html")
    assert _TW in document.text


def test_html_binary_still_empty_document():
    with pytest.raises(EmptyDocument):
        extract_document(bytes(range(256)) * 4, "guide.html")


def test_plain_text_gbk_now_accepted_like_html_csv():
    document = extract_document(_CN.encode("gbk"), "notes.txt")
    assert document.text == _CN


def test_plain_text_binary_still_rejected():
    with pytest.raises(EmptyDocument):
        extract_document(bytes(range(256)) * 4, "notes.txt")


def test_csv_shift_jis_not_mojibake(tmp_path):
    path = tmp_path / "data.csv"
    path.write_bytes(f"名前,説明\n{_JA},x\n".encode("shift_jis"))
    assert _JA in _extract_csv(path, DEFAULT_LIMITS).text


def test_csv_binary_still_rejected(tmp_path):
    path = tmp_path / "data.csv"
    path.write_bytes(bytes(range(256)) * 4)
    with pytest.raises(EmptyDocument):
        _extract_csv(path, DEFAULT_LIMITS)


def test_world_interface_big5_and_binary_contract():
    assert _decode_text_bytes(_TW.encode("big5"), "a.txt") == _TW
    assert _decode_text_bytes(_CN.encode("utf-16"), "a.txt") == _CN
    with pytest.raises(ValueError, match="不是文本文件"):
        _decode_text_bytes(b"abc\x00def", "a.bin")
    with pytest.raises(ValueError, match="编码无法识别"):
        # 无 NUL 的不可解码字节走编码错误面（带 NUL 的走上面二进制面）。
        _decode_text_bytes(bytes(range(128, 256)) * 4, "a.bin")
