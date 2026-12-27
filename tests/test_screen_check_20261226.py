"""screen-check guards: docs/SCREEN-CHECK-20261226.md"""
import io

import pytest

from src.common.screen_privacy import (
    PrivacyReport,
    contains_sensitive,
    mask_image_regions,
    mask_sensitive_text,
    screen_privacy_status,
)


def test_pii_authority_categories_masked_on_screen():
    cases = [
        ("身份证 110101199003077758", "110101199003077758"),
        ("护照号 E12345678", "E12345678"),
        ("地址：广东省深圳市科技路123号", "科技路123"),
        ("卡 4111.1111.1111.1111", "4111"),
        ("手机 138 0013 8000", "138"),
    ]
    for raw, secret in cases:
        masked, report = mask_sensitive_text(raw)
        assert secret not in masked, raw
        assert report.total >= 1, raw
        assert contains_sensitive(raw), raw


def test_labelled_values_masked_without_checksum_or_colon():
    cases = [
        ("密码 hunter2", "hunter2"),
        ("密码是 hunter2", "hunter2"),
        ("Password hunter2", "hunter2"),
        ("【密码】hunter2", "hunter2"),
        ("密 码：hunter2", "hunter2"),
        ("验证码 123456", "123456"),
        ("验证码：123 456", "456"),
        ("PIN 1234", "1234"),
        ("银行卡号 6222021234567890123", "6222021234567890123"),
        ("银行账号：1234567890123456", "1234567890123456"),
        ("电话：9871 8421", "9871"),
    ]
    for raw, secret in cases:
        masked, _ = mask_sensitive_text(raw)
        assert secret not in masked, raw
    # pin 子串不误伤普通词
    masked, report = mask_sensitive_text("spin: abcdef")
    assert masked == "spin: abcdef" and report.password_field == 0


def test_card_separators_and_contains_fail_closed():
    for raw in ("卡 4111\t1111\t1111\t1111", "卡 4111\n1111 1111 1111"):
        masked, report = mask_sensitive_text(raw)
        assert "4111" not in masked and report.card == 1, raw
    assert contains_sensitive(b"password: hunter2") is True
    assert contains_sensitive(["password: hunter2"]) is True
    assert contains_sensitive(None) is False
    assert contains_sensitive("") is False


def test_report_shape_judged():
    with pytest.raises(ValueError):
        PrivacyReport(phone=-1)
    with pytest.raises(ValueError):
        PrivacyReport(card=True)
    with pytest.raises(ValueError):
        PrivacyReport(phone_available="false")
    assert PrivacyReport(phone=1).total == 1


def _png(size=(20, 20), color=(255, 255, 255)):
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def test_image_regions_judged_fail_closed():
    png = _png()
    for regions in (None, "abcd", [(0, 0, 10)], [("a", 0, 10, 10)],
                    [(float("nan"), 0, 10, 10)], [(0, 0, float("inf"), 10)],
                    [(True, 0, 10, 10)]):
        with pytest.raises(ValueError):
            mask_image_regions(png, regions)
    with pytest.raises(ValueError):
        mask_image_regions("notbytes", [(0, 0, 1, 1)])
    with pytest.raises(ValueError):
        mask_image_regions(png, [(0, 0, 10, 10)], fill=(999, 0, 0))
    # 小数坐标向外扩整像素，不留边缘一列
    from PIL import Image

    out = mask_image_regions(png, [(10.9, 0, 20, 20)])
    with Image.open(io.BytesIO(out)) as im:
        assert im.getpixel((10, 10)) == (0, 0, 0)


def test_image_exif_display_coords_and_status_categories():
    from PIL import Image

    im = Image.new("RGB", (20, 10), (255, 255, 255))
    for x in range(10):
        for y in range(10):
            im.putpixel((x, y), (255, 0, 0))
    ex = Image.Exif()
    ex[274] = 6  # 显示时顺时针转 90 度：存储左半红 -> 显示上半红
    buf = io.BytesIO()
    im.save(buf, format="JPEG", exif=ex)
    out = mask_image_regions(buf.getvalue(), [(0, 0, 10, 10)])
    with Image.open(io.BytesIO(out)) as masked:
        assert masked.size == (10, 20)
        assert masked.getpixel((5, 5)) == (0, 0, 0)
        assert masked.getpixel((5, 15)) != (0, 0, 0)
    cats = screen_privacy_status()["categories"]
    for cat in ("id_card", "passport", "address"):
        assert cat in cats
