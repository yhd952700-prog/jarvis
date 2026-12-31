"""pii-check-d guards: residual labelled/unlabelled PII shapes."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common.redaction import redact_pii_text, pii_violations, redact_pii_obj

LEAKS = [
    "台湾身份证号 A123456789", "plate: 粤B·12345",
    "联系人是李小龙", "收件人 王小明", "寄件人：赵六",
    "客户姓名 张三", "负责人 刘备",
    "wallet 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
    "钱包地址 0xde0B295669a9FD93d5F28D9Ec85E40f4cb697BAe",
    "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq",
    "收款地址 bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq",
    "坐标 22°32'45\"N, 114°03'12\"E",
    "lat 22.5455 lng 114.0577",
    "phone (415) 555-0132", "phone 415-555-0132",
    "tel 00442079460958", "tel 0044 20 7946 0958",
    "学号：202001010101", "工号：EMP12345",
    "员工编号 E123456", "军官证号 1234567",
]
BENIGN = [
    "联系人列表已更新", "负责人已确认", "plate 2024 report",
    "wallet balance ok", "坐标系已建立", "phone model X1",
    "学号规则说明", "工号系统上线", "version 1.2.3",
    "order 123456789012", "room 415-555", "latency 22.5455 ms",
    "commit de0b295669a9fd93d5f28d9ec85e40f4cb697bae",
]

def test_labelled_residual_masked_and_flagged():
    for c in LEAKS:
        assert redact_pii_text(c) != c, c
        assert pii_violations(c), c

def test_values_gone():
    out = redact_pii_text("联系人是李小龙 学号：202001010101")
    assert "李小龙" not in out and "202001010101" not in out

def test_benign_kept():
    for c in BENIGN:
        assert redact_pii_text(c) == c, c
        assert not pii_violations(c), c

def test_obj_keys():
    out = redact_pii_obj({"walletAddress": "0xde0B295669a9FD93d5F28D9Ec85E40f4cb697BAe",
                          "学号": "202001010101", "工号": "EMP12345"})
    assert "de0B" not in str(out) and "202001010101" not in str(out)
    assert "EMP12345" not in str(out)
