"""pii-check-f guards: residual labelled PII shapes (fake values only)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common.redaction import redact_pii_text, pii_violations, redact_pii_obj

LEAKS = [
    ("军官证号：军字第1234567号", "1234567"),
    ("社保卡号：110101199001011234", "110101199001011234"),
    ("准考证号：202611010123456", "202611010123456"),
    ("结婚证号：J110101-2026-001234", "001234"),
    ("籍贯：山东济南", "山东济南"),
    ("B站UID：123456789", "123456789"),
    ("Telegram账号：@zhangsan2026", "zhangsan2026"),
    ("Instagram账号：zhangsan.2026", "zhangsan.2026"),
    ("设备ID：a1b2c3d4-e5f6-7890-abcd-ef1234567890", "a1b2c3d4"),
    ("性取向：异性恋", "异性恋"),
    ("健康状况：高血压", "高血压"),
    ("病史：哮喘十年", "哮喘"),
    ("过敏史：青霉素过敏", "青霉素"),
    ("用药记录：二甲双胍每日两次", "二甲双胍"),
    ("存款余额：128500元", "128500"),
    ("负债总额：500000元", "500000"),
    ("信用评分：742分", "742"),
    ("征信记录：逾期三次", "逾期三次"),
    ("犯罪记录：盗窃罪", "盗窃罪"),
    ("driver license: D123456789", "D123456789"),
    ("NHS number: 999 999 9999", "999 999 9999"),
    ("SWIFT code: ICBKCNBJ", "ICBKCNBJ"),
    ("营业执照号：91110000123456789A", "91110000123456789A"),
    ("就诊卡号：JZ123456789", "JZ123456789"),
    ("出生证明号：O110101123456", "O110101123456"),
    ("户口簿号：HK123456789", "HK123456789"),
    ("退伍证号：TW1234567", "TW1234567"),
    ("残疾状况：肢体残疾二级", "肢体残疾"),
    ("孕期：怀孕28周", "28周"),
    ("吸烟史：吸烟二十年", "吸烟二十年"),
    ("芝麻信用分：780", "780"),
    # 掩码面已遮、自检面须同报（镜像缺口）
    ("身份证：110101 19900101 1234", "110101"),
    ("passport no: E12345678", "E12345678"),
]
BENIGN = [
    "社保卡号规则说明", "准考证号查询入口", "籍贯文化介绍",
    "健康状况科普", "病史采集模板", "存款利率表", "信用评分模型说明",
    "营业执照号规则", "设备ID生成规则", "version 1.2.3",
    "客服电话 400-123-4567", "swift code 格式说明",
]


def test_residual_labelled_masked():
    for text, secret in LEAKS:
        assert secret not in redact_pii_text(text), text


def test_residual_labelled_flagged():
    for text, _secret in LEAKS:
        assert pii_violations(text), text


def test_benign_kept():
    for text in BENIGN:
        assert redact_pii_text(text) == text, text


def test_obj_keys_masked():
    out = redact_pii_obj({"籍贯": "山东济南", "准考证号": "202611010123456",
                          "telegram": "@zhangsan2026",
                          "device_id": "a1b2c3d4-e5f6",
                          "存款余额": "128500", "model_name": "gpt-x"})
    assert out["籍贯"] != "山东济南"
    assert out["准考证号"] != "202611010123456"
    assert out["telegram"] != "@zhangsan2026"
    assert out["device_id"] != "a1b2c3d4-e5f6"
    assert out["存款余额"] != "128500"
    assert out["model_name"] == "gpt-x"
