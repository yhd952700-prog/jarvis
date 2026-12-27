"""ocr-check guards: docs/OCR-CHECK-20261226.md"""
import io
import math

import pytest
from PIL import Image

from src import ocr
from src.common.screen_privacy import mask_sensitive_lines, mask_sensitive_text

BOX = [[0, 0], [10, 5]]


def _png():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def fake_ocr(monkeypatch):
    # TS 判定核心注入（与 conftest 同口径，--noconftest 亦可跑）
    from src.dual_engine import ocr_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    monkeypatch.setattr(ocr, "ocr_available", lambda: True)
    monkeypatch.setattr(ocr, "_decode_probe", lambda data: object())

    def run(items):
        monkeypatch.setattr(ocr, "_engine_probe", lambda image: items)
        return ocr.ocr_image_bytes(_png(), "a.png")

    return run


def _lines(*texts):
    return [(BOX, text, 0.9) for text in texts]


def test_cross_line_sensitive_masked_and_counted(fake_ocr):
    cases = [
        (("密码：", "hunter2"), "hunter2", "password_field"),
        (("622202123456", "7894"), "622202123456", "card"),
        (("电话：138", "0013 8000"), "0013", "phone"),
        (("1380013", "8000"), "1380013", "phone"),
        (("DE89 3704 0044", "0532 0130 00"), "0532", "iban"),
        (("护照号：", "E12345678"), "E12345678", "passport"),
        (("身份证 11010119900307", "7758"), "11010119900307", "id_card"),
        (("地址：广东省深圳市南山区", "科技路123号"), "科技路123", "address"),
        (("邮箱：alice@", "example.com"), "alice", "email"),
    ]
    for texts, secret, key in cases:
        result = fake_ocr(_lines(*texts, "hello"))
        assert secret not in result.text, texts
        assert result.privacy[key] >= 1, (texts, result.privacy)
        assert result.privacy["total"] >= 1, texts
        # 未受影响的后续行仍是自己一行（box 不串位）
        assert result.lines[-1].text == "hello", texts


def test_privacy_counts_new_categories(fake_ocr):
    result = fake_ocr(_lines(
        "身份证 110101199003077758 护照号：E12345678 "
        "地址：广东省深圳市科技路123号 邮箱 alice@example.com"))
    for key in ("id_card", "passport", "address", "email"):
        assert result.privacy[key] == 1, result.privacy
    assert result.privacy["total"] == 4


def test_mask_lines_alignment_and_placeholder_idempotent():
    masked, report = mask_sensitive_lines(
        ["622202123456", "7894", "hello", "world"])
    assert masked[0] == "<银行卡>"
    assert masked[1] == ""
    assert masked[2:] == ["hello", "world"]
    assert report.card == 1
    # 占位符再遮不重复计数、不变形
    once, first = mask_sensitive_text("密码：hunter2")
    twice, second = mask_sensitive_text(once)
    assert twice == once
    assert first.password_field == 1 and second.password_field == 0
    masked, report = mask_sensitive_lines([])
    assert masked == [] and report.total == 0
    masked, _ = mask_sensitive_lines(["hello", 123, None])
    assert masked == ["hello", "", ""]


def test_confidence_and_box_sanitised(fake_ocr):
    for score in (math.nan, math.inf, -0.5, True, "0.9", "bad", [0.9]):
        result = fake_ocr([(BOX, "hello", score)])
        assert result.lines[0].confidence == 0.0, score
    result = fake_ocr([(BOX, "hello", 1.5)])
    assert result.lines[0].confidence == 1.0
    for box in ([[math.nan, 0], [10, 5]], [[math.inf, 0], [10, 5]],
                [[True, 0], [10, 5]], [["1", 0], [10, 5]],
                [[0, 0], [10**12, 5]]):
        result = fake_ocr([(box, "hello", 0.9)])
        assert result.lines[0].box is None, box
    result = fake_ocr([([[-5, -5], [10, 5]], "hello", 0.9)])
    assert result.lines[0].box == (-5.0, -5.0, 10.0, 5.0)


def test_engine_shape_garbage_judged(fake_ocr, monkeypatch):
    # 坏行跳过、好行保留；bytes 文本解码后照常遮蔽
    result = fake_ocr([
        (BOX, 123, 0.9),
        (BOX, ["hello"], 0.9),
        (BOX, "hello"),
        "junk",
        (BOX, b"password: hunter2", 0.9),
        (BOX, "world", 0.9, "extra"),
    ])
    assert "hunter2" not in result.text
    assert result.text.splitlines()[-1] == "world"
    assert all(line.text for line in result.lines)
    # 结果本体形状垃圾：明确 ValueError，不崩 TypeError/解包错
    for bad in ("hello", 123, {"a": 1}):
        monkeypatch.setattr(ocr, "_engine_probe", lambda image, b=bad: b)
        with pytest.raises(ValueError):
            ocr.ocr_image_bytes(_png(), "a.png")


def test_data_shape_judged(fake_ocr, monkeypatch):
    monkeypatch.setattr(
        ocr, "_engine_probe", lambda image: [(BOX, "hi", 0.9)])
    for data in (bytearray(_png()), memoryview(_png())):
        assert ocr.ocr_image_bytes(data, "a.png").text == "hi"
    for data in ("str", 123, None):
        with pytest.raises(ValueError):
            ocr.ocr_image_bytes(data, "a.png")


def test_transparent_background_composited_white():
    image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    image.putpixel((0, 0), (0, 0, 0, 255))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    out = ocr._decode_probe(buf.getvalue())
    assert out.getpixel((1, 1)) == (255, 255, 255)
    assert out.getpixel((0, 0)) == (0, 0, 0)
