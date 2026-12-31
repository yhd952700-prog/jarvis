"""屏幕隐私区 + 全双工打断消费面负测（2026-12-19 下一档 B）。"""
from __future__ import annotations

import io

import pytest

from src.common.screen_privacy import (
    contains_sensitive,
    mask_image_regions,
    mask_sensitive_text,
    screen_privacy_status,
)

pytest.importorskip("phonenumbers")


def test_masks_password_card_phone():
    masked, report = mask_sensitive_text(
        "密码：hunter2 银行卡 4111 1111 1111 1111 电话 +852 9871 8421"
    )
    assert "hunter2" not in masked
    assert "4111" not in masked
    assert "9871" not in masked
    assert report.password_field == 1
    assert report.card == 1
    assert report.phone == 1


def test_masks_iban_and_cn_mobile():
    masked, report = mask_sensitive_text(
        "IBAN GB29 NWBK 6016 1331 9268 19 手机 13800138000"
    )
    assert "GB29" not in masked
    assert "13800138000" not in masked
    assert report.iban == 1
    assert report.phone == 1


def test_no_false_positive_on_order_amount_date():
    text = "订单 4111111111111112 金额 88.50 日期 2026-12-19 数量 123456"
    masked, report = mask_sensitive_text(text)
    assert masked == text
    assert report.total == 0
    assert not contains_sensitive(text)


def test_secret_and_email_reuse_redaction_authority():
    masked, _ = mask_sensitive_text("api_key=sk-abcdefgh12345678 邮箱 a@b.com")
    assert "sk-abcdefgh" not in masked
    assert "a@b.com" not in masked


def test_mask_image_regions_blacks_box():
    from PIL import Image

    image = Image.new("RGB", (100, 60), (255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    out = mask_image_regions(buffer.getvalue(), [(10, 10, 50, 30)])
    with Image.open(io.BytesIO(out)) as masked:
        assert masked.getpixel((30, 20)) == (0, 0, 0)
        assert masked.getpixel((90, 50)) == (255, 255, 255)


def test_mask_image_regions_rejects_garbage():
    with pytest.raises(ValueError):
        mask_image_regions(b"not an image", [(0, 0, 10, 10)])


def test_status_honest_categories():
    status = screen_privacy_status()
    assert status["available"] is True
    assert status["phone_detection"] is True
    assert "card" in status["categories"]


def test_ocr_result_masked_before_return(monkeypatch):
    """OCR 识别文字返回前遮蔽：敏感原文不进结果。"""
    from PIL import Image

    from src import ocr

    image = Image.new("RGB", (200, 80), (255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    class FakeEngine:
        def __call__(self, _array):
            return (
                [
                    (
                        [[0, 0], [100, 0], [100, 20], [0, 20]],
                        "密码：hunter2 卡 4111 1111 1111 1111",
                        0.99,
                    )
                ],
                0.01,
            )

    monkeypatch.setattr(ocr, "ocr_available", lambda: True)
    monkeypatch.setattr(ocr, "_get_engine", lambda: FakeEngine())
    result = ocr.ocr_image_bytes(buffer.getvalue(), "screen.png")
    assert "hunter2" not in result.text
    assert "4111" not in result.text
    assert result.privacy["password_field"] == 1
    assert result.privacy["card"] == 1
    assert result.lines[0].box == (0.0, 0.0, 100.0, 20.0)


def test_voice_status_carries_interrupt():
    from src.gateway.voice import voice_status

    class Ctx:
        principal = "owner"
        viewed_as_by = None

    status = voice_status(context=Ctx())
    assert status["interrupt"]["interrupt_min_ms"] >= 100
    assert status["interrupt"]["interrupt_cooldown_ms"] >= 0
