"""pii-check-e guards: residual labelled PII shapes (fake values only)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common.redaction import redact_pii_text, pii_violations, redact_pii_obj

LEAKS = [
    ("身份证号码：A1234567", "A1234567"),
    ("澳门身份证 1234567(8)", "1234567(8)"),
    ("居住证号：110101199001011234", "110101199001011234"),
    ("统一社会信用代码：91110000123456789A", "91110000123456789A"),
    ("纳税人识别号 91350100M000100Y43", "91350100M000100Y43"),
    ("残疾证号：11010119900101123421", "11010119900101123421"),
    ("教师资格证号：20261101012345678", "20261101012345678"),
    ("律师执业证号：11101202610123456", "11101202610123456"),
    ("不动产权证号：京(2026)海淀区不动产权第0012345号", "0012345"),
    ("保单号：P20261228001234", "P20261228001234"),
    ("贷款合同号：DK20261228001", "DK20261228001"),
    ("病历号：MR20261228001", "MR20261228001"),
    ("设备序列号：C02XL0ABJ1H0", "C02XL0ABJ1H0"),
    ("SIM卡号：89860012345678901234", "89860012345678901234"),
    ("指纹编号：FP20261228001", "FP20261228001"),
    ("QQ号码：123456789", "123456789"),
    ("抖音号：zhangsan_2026", "zhangsan_2026"),
    ("小红书号：zhangsan2026", "zhangsan2026"),
    ("微信支付账号：wx_zhangsan", "wx_zhangsan"),
    ("钱包：zhangsan.eth", "zhangsan.eth"),
    ("位置：8FW4V75V+8F", "8FW4V75V+8F"),
    ("车牌号 京 A12345", "A12345"),
    ("电话：(010)12345678", "12345678"),
    ("联系电话：一三八零零一三八零零零", "一三八零零一三八零零零"),
    ("身份证：一一零一零一一九九零零一零一一二三四",
     "一一零一零一一九九零零一零一一二三四"),
    ("生日：一九九零年一月一日", "一九九零年一月一日"),
    ("姓名拼音：ZHANG SAN", "ZHANG SAN"),
    ("英文名：Zhang San", "Zhang San"),
    ("邮箱：zhangsan @ example . com", "zhangsan"),
    ("月工资：28500元", "28500"),
    ("年薪：360000元", "360000"),
    ("诊断：2型糖尿病", "糖尿病"),
    ("血型：AB型", "AB型"),
    ("身高175cm 体重70kg", "175cm"),
    ("婚姻状况：已婚", "已婚"),
    ("民族：汉族", "汉族"),
    ("宗教信仰：佛教", "佛教"),
    ("政治面貌：中共党员", "中共党员"),
    ("开户行：中国工商银行北京海淀支行", "海淀支行"),
    ("卡片有效期：12/28", "12/28"),
]
BENIGN = [
    "民族团结进步", "宗教场所开放时间", "工资条模板已更新",
    "诊断工具已启动", "血型知识科普", "婚姻登记处地址公示",
    "抖音号规则说明", "保单号规则说明", "设备序列号查询入口",
    "version 1.2.3", "order 123456789012", "客服电话 400-123-4567",
    "食品有效期 12/28", "身高体重指数计算公式",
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
    out = redact_pii_obj({"月工资": "28500", "抖音号": "zhangsan_2026",
                          "salary": "28500", "model_name": "gpt-x"})
    assert out["月工资"] != "28500"
    assert out["抖音号"] != "zhangsan_2026"
    assert out["salary"] != "28500"
    assert out["model_name"] == "gpt-x"
