"""pii-check-c 20261227 guards: residual PII shapes (probe-proven leaks)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.common.redaction import redact_pii_text, pii_violations, redact_pii_obj

def _gone(text, *secrets):
    out = redact_pii_text(text)
    for s in secrets:
        assert s not in out, (text, out)
    assert pii_violations(text), text
    assert not pii_violations(out), out

def test_evasion_digits_and_invisible():
    _gone("phone ١٣٨٠٠١٣٨٠٠٠ end", "١٣٨٠٠١٣٨٠٠٠", "13800138000")
    _gone("phone १३८००१३८००० end", "13800138000")
    _gone("phone 138\u200b0013\u200b8000 end", "13800138000")
    _gone("id 110101\u200b19900101\u200b1237 end", "110101199001011237")
    _gone("email john＠example．com end", "john", "example")

def test_separators():
    _gone("phone 138_0013_8000 end", "138_0013_8000")
    _gone("phone 138/0013/8000 end", "138/0013/8000")
    _gone("id 110101_19900101_1237 end", "110101_19900101_1237")
    _gone("card 4111_1111_1111_1111 end", "4111_1111")
    _gone("card 4111/1111/1111/1111 end", "4111/1111")

def test_labelled_typo_and_new_labels():
    _gone("银行卡号：4111111111111112 end", "4111111111111112")
    _gone("bank account: 6222021234567890123 end", "6222021234567890123")
    _gone("身份证号：110101199001011235 end", "110101199001011235")
    _gone("身份证 110101900101123 end", "110101900101123")
    _gone("手机号是 1380013800 end", "1380013800")
    _gone("social security 123456789 end", "123456789")
    _gone("微信号是 wxid_abc12345 end", "wxid_abc12345")
    _gone("latitude: 22.543100 longitude: 114.057900 end", "22.543100", "114.057900")
    _gone("纬度：22.543100 经度：114.057900 end", "22.543100")
    _gone("邮编：518000 end", "518000")
    _gone("postcode: 518000 end", "518000")
    _gone("IMEI: 356938035643808 end", "356938035643808")
    _gone("license plate: ABC-1234 end", "ABC-1234")
    _gone("MAC: AA:BB:CC:DD:EE:FF end", "AA:BB:CC")
    _gone("账号：6222021234567890123 end", "6222021234567890123")
    _gone("plate: ABC-1234 end", "ABC-1234")
    _gone("email john at example dot com end", "john at example")

def test_name_dob_address_en():
    _gone("Name: John Smith end", "John Smith")
    _gone("Full name: Jane Doe end", "Jane Doe")
    _gone("姓名：John Smith end", "John Smith")
    _gone("DOB: Jan 2, 1990 end", "Jan 2, 1990")
    _gone("DOB: 2 January 1990 end", "2 January 1990")
    _gone("123 Main Street, Springfield, IL 62701 end", "Main Street", "62701")

def test_obj_keys_and_numeric():
    for key in ("phoneNumber","emailAddress","homeAddress","passportNo","fullName",
                "customerName","firstName","cellphone","contact","联系方式","收件人","邮编"):
        out = redact_pii_obj({key: "sensitive-value-x"})
        assert out[key] != "sensitive-value-x", (key, out)
    assert redact_pii_obj({"n": 8613800138000})["n"] != 8613800138000
    # benign camel keys stay
    assert redact_pii_obj({"fileName": "report.pdf"})["fileName"] == "report.pdf"
    assert redact_pii_obj({"modelName": "gpt-x"})["modelName"] == "gpt-x"
    assert redact_pii_text("plate tectonics and qq music") == "plate tectonics and qq music"
