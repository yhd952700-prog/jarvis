"""Dual-engine 237A: text decode judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.text_decode import TextDecodeError, decode_text_bytes
from src.dual_engine.text_decode_judgement import build_request


def test_contract_shape():
    request = build_request("text_decode", "global_legacy",
                            {"phase": "empty"})
    assert request["method"] == "text_decode"
    assert request["space_id"] == "global_legacy"


def test_empty_and_utf8_paths():
    assert decode_text_bytes(b"") == ""
    assert decode_text_bytes("hello 世界".encode()) == "hello 世界"
    # UTF-8 BOM stripped by utf-8-sig.
    assert decode_text_bytes(b"\xef\xbb\xbfabc") == "abc"
    assert decode_text_bytes(bytearray(b"abc")) == "abc"


def test_utf16_bom_paths():
    assert decode_text_bytes("中文abc".encode("utf-16")) == "中文abc"
    assert decode_text_bytes(
        b"\xfe\xff" + "ab".encode("utf-16-be")) == "ab"
    # Lone surrogate payload after BOM: strict decode fails closed.
    with pytest.raises(TextDecodeError, match="UTF-16 BOM"):
        decode_text_bytes(b"\xff\xfe\x00\xd8")


def test_legacy_fallback_paths():
    # Short GBK sample (<32 bytes): no detection, GB18030 fallback.
    assert decode_text_bytes("中文".encode("gbk")) == "中文"
    # Long Big5 sample: detection trusted (chaos <= 0.1).
    text = "繁體中文測試文件內容繁體中文測試文件內容"
    assert decode_text_bytes(text.encode("big5")) == text
    # Long GBK sample round-trips whichever branch wins.
    text2 = "简体中文测试文件内容简体中文测试文件内容"
    assert decode_text_bytes(text2.encode("gbk")) == text2


def test_fail_closed_paths():
    with pytest.raises(TextDecodeError, match="编码无法识别"):
        decode_text_bytes(b"\xff\xff\xff\xff")
    assert decode_text_bytes(None) == ""  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        decode_text_bytes("already text")  # type: ignore[arg-type]
    with pytest.raises(AttributeError):
        decode_text_bytes(123)  # type: ignore[arg-type]
