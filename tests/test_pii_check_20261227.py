"""pii-check residual guards: docs/PII-CHECK-20261227.md"""
from src.common.redaction import pii_violations, redact_pii_obj, redact_pii_text
from src.knowledge import pii as kp


def test_phone_landline_bracket_intl_and_ssn_label():
    for raw, secret in [
        ("(138)00138000", "00138000"),
        ("座机：0755-12345678", "12345678"),
        ("010-12345678", "12345678"),
        ("075512345678", "075512345678"),
        ("call +1 415-555-0132", "415-555-0132"),
        ("call +44 20 7946 0958", "7946 0958"),
        ("SSN 123-45-6789", "123-45-6789"),
        ("social security 123 45 6789", "123 45 6789"),
    ]:
        out = redact_pii_text(raw)
        assert secret not in out, raw
        assert pii_violations(raw), raw
        assert pii_violations(out) == [], raw
    # unlabelled nine-digit shape is not an SSN; benign shapes survive
    assert redact_pii_text("order 123-45-6789 shipped") == \
        "order 123-45-6789 shipped"
    assert redact_pii_text("count 0755 room 502") == "count 0755 room 502"


def test_labelled_documents_accounts_and_contacts():
    for raw, secret in [
        ("车牌号：粤B12345", "粤B12345"),
        ("车牌：粤BD12345", "粤BD12345"),
        ("港澳通行证：C12345678", "C12345678"),
        ("台湾通行证：12345678", "12345678"),
        ("回乡证：H12345678", "H12345678"),
        ("香港身份证：A123456(7)", "A123456"),
        ("医保卡号：123456789012345678", "123456789012345678"),
        ("社保号：123456789", "123456789"),
        ("公积金账号：12345678901", "12345678901"),
        ("出生日期：1990-01-01", "1990-01-01"),
        ("生日：1990年1月1日", "1990年1月1日"),
        ("date of birth: 1990-01-01", "1990-01-01"),
        ("微信号：wxid_abc12345", "wxid_abc12345"),
        ("wechat: abc12345", "abc12345"),
        ("QQ号：123456789", "123456789"),
        ("GPS：22.543096,114.057865", "22.543096"),
        ("VIN：1HGCM82633A123456", "1HGCM82633A123456"),
        ("车架号：LSVAA2180N2123456", "LSVAA2180N2123456"),
        ("姓名：欧阳娜娜娜", "欧阳娜娜娜"),
        ("联系人：李四光", "李四光"),
    ]:
        out = redact_pii_text(raw)
        assert secret not in out, raw
        assert pii_violations(raw), raw
        assert pii_violations(out) == [], raw
        assert secret not in kp.redact_text(raw), raw
    # benign prose with the same words is not masked
    assert redact_pii_text("plate tectonics") == "plate tectonics"
    assert redact_pii_text("wechat is popular") == "wechat is popular"
    assert redact_pii_text("qq music") == "qq music"
    assert redact_pii_text("date 1990-01-01") == "date 1990-01-01"


def test_strong_address_and_obfuscated_email():
    for raw, secret in [
        ("广东省深圳市南山区科技路123号", "科技路123号"),
        ("深圳市南山区科技路123号3栋502室", "科技路123号"),
        ("fred [at] example.com", "fred"),
        ("fred(at)example(dot)com", "fred"),
    ]:
        out = redact_pii_text(raw)
        assert secret not in out, raw
        assert pii_violations(raw), raw
        assert pii_violations(out) == [], raw
    # a bare district mention is not an address
    assert "南山区" in redact_pii_text("广东省深圳市南山区")


def test_obj_pii_keys():
    out = redact_pii_obj({
        "plate_no": "粤B12345", "wechat_id": "wxid_abc", "qq": "123456789",
        "dob": "1990-01-01", "birth_date": "1990-01-01",
        "vin": "1HGCM82633A123456", "gps": "22.5,114.0",
        "landline": "0755-12345678", "hkid": "A1234567",
        "driver_license": "4403011990", "车牌号": "粤B12345",
        "微信号": "wxid_abc", "count": 3,
    })
    blob = repr(out)
    for secret in ("粤B12345", "wxid_abc", "123456789", "1990-01-01",
                   "1HGCM82633A123456", "22.5", "0755-12345678",
                   "A1234567", "4403011990"):
        assert secret not in blob
    assert out["count"] == 3
