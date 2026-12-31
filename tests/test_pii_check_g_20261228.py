"""pii-check-g: residual labelled PII (certs/accounts/EN ids/sensitive)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common.redaction import redact_pii_text, pii_violations, redact_pii_obj, REDACTION_VERSION

LEAKS = [
 "学生证号：S2023123456","毕业证号：12345678901234567","学位证号：1234567890123456",
 "退役军人优待证号：YT123456789","优待证号：1234567890","老年证号：LN12345678",
 "残疾人证号：11010119900101123421","土地证号：TD123456789","林权证号：LQ123456789",
 "船员证号：CY123456789","飞行员执照号：PL123456789","发动机号：ENG123456789",
 "支付宝账号：zhangsan_123","收款账号：zhangsan_123","付款账号：lisi_456",
 "paypal account: zhangsan123","Google账号：zhangsan123","Steam账号：zhangsan123",
 "钉钉账号：ding123456","飞书账号：feishu123","企业微信账号：qywx123456",
 "豆瓣账号：douban123","百度账号：baidu123456","游戏账号：gamer123456",
 "外国人永久居留身份证号：USA123456789012","永居证号：YJ123456789","绿卡号：A123456789",
 "门诊号：MZ123456789","体检报告编号：TJ2024123456","挂号单号：GH123456789",
 "虹膜特征：IRIS123456789","声纹特征：VOICE123456","步态特征：GAIT123456",
 "户籍地：广东省深圳市南山区","户口所在地：广东省深圳市南山区",
 "现居住地：深圳市南山区科技园","户名：张小明","开户名：张小明","收款人：张小明",
 "产品序列号：SN1234567890","设备号：DEV123456789","终端号：TERM123456",
 "航空会员号：CA123456789","里程账号：MU123456789","酒店会员号：HH123456789",
 "理赔号：CLM123456789","借款合同编号：JK2024123456","合同编号：HT2024123456",
 "快递单号：SF1234567890123","运单号：YT1234567890123",
 "证券账号：A123456789","股票账户：A123456789","基金账号：F123456789","期货账号：QH123456789",
 "欠款金额：50000元","逾期记录：3次逾期","失信记录：已被执行",
 "资产总额：500万元","净资产：300万元","奖金：50000元",
 "吸毒史：曾吸毒","服刑记录：曾服刑2年","前科：盗窃前科","案底：有案底",
 "生育状况：已育一子","哺乳期：正在哺乳","性别：女","年龄：35岁",
 "就读学校：深圳市实验学校","班级：三年级二班","工作单位：深圳市某某科技有限公司",
 "党派：民盟","入党时间：2015年6月","婚姻状态：离异",
 "national insurance number: AB123456C","tax id: 12-3456789",
 "routing number: 021000021","sort code: 20-45-77","visa number: V123456789",
 "green card number: A123456789","student id: S12345678","employee id: E123456",
 "medical record number: MR123456789","policy number: POL123456789",
 "claim number: CLM123456789","mother's maiden name: Smith",
 "place of birth: Shenzhen","card expiry: 12/28",
 "邮箱：zhangsan艾特example点com","邮箱：zhangsan@example。com","股权：10000股","联系电话：一三八幺二三四五六七八",
]
BENIGN = ["学生证办理流程说明","合同编号规则说明","快递单号查询方法",
 "性别平等是基本国策","年龄限制为18岁以上","工作单位类型为企业",
 "班级活动安排在周五","routing number format explained",
 "student id card design","policy number format guide","婚姻自由受法律保护"]

def test_labelled_residual_masked_and_violations():
    for text in LEAKS:
        out = redact_pii_text(text)
        value = text.split("：")[-1].split(":")[-1].strip()
        assert value not in out, (text, out)
        assert pii_violations(text), text

def test_benign_prose_kept():
    for text in BENIGN:
        assert redact_pii_text(text) == text, text
        assert pii_violations(text) == [], text

def test_obj_keys_masked():
    out = redact_pii_obj({"student_id":"S123","routing_number":"021000021",
        "户籍地":"深圳市南山区","快递单号":"SF123456","securities_account":"A123456",
        "gender":"女","age":35,"school":"深圳市实验学校","file_name":"report.pdf"})
    for k in ("student_id","routing_number","户籍地","快递单号","securities_account","gender","age","school"):
        assert out[k] == "***REDACTED***", (k, out)
    assert out["file_name"] == "report.pdf"

def test_version_bumped():
    assert REDACTION_VERSION == "58"
