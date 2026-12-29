"""pii-check-h: residual labelled PII (certs/utility/health/finance/EN ids)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common.redaction import redact_pii_text, pii_violations, redact_pii_obj, REDACTION_VERSION

LEAKS = [
 "护士执业证号：HS123456789","药师资格证号：YS123456789","会计证号：KJ123456789",
 "建造师注册号：JZ123456789","特种作业操作证号：TZ123456789","预防接种证号：JZ2024123456",
 "健康证号：JK123456789","食品经营许可证号：JY12345678901234","卫生许可证号：WS123456789",
 "专利号：ZL2024101234567","商标注册号：12345678A","机动车登记证书编号：440300123456",
 "完税证明编号：WS2024123456","采矿许可证号：CK123456789","安全生产许可证号：AQ123456789",
 "宽带账号：kd123456789","电费户号：0101234567","燃气户号：RQ123456789","水费户号：SF123456789",
 "供暖户号：GN123456789","门禁卡号：MJ123456789","饭卡号：FK123456789","校园卡号：XY123456789",
 "借书证号：JS123456789","取件码：8-2-3456","快递柜取件码：123456","车位号：B2-123",
 "视力：左眼4.8右眼4.9","血压：120/80mmHg","血糖：6.5mmol","基因检测结果：BRCA1阳性",
 "心理咨询记录：焦虑障碍","伤残等级：七级","残疾等级：二级","低保户编号：DB123456789",
 "房贷余额：800000元","车贷余额：120000元","信用卡额度：50000元","信用卡欠款：12345元",
 "贷款余额：500000元","贷款金额：1000000元","公积金余额：123456元","医保余额：12345元",
 "养老金账户余额：234567元","退税金额：12345元","个税金额：23456元",
 "voter id: V123456789","aadhaar number: 1234 5678 9012","PAN card: ABCDE1234F",
 "medicare number: 1EG4TE5MK73","medicaid id: MD123456789","veteran id: VET123456",
 "DEA number: AB1234567","NPI number: 1234567893","EIN: 12-3456789","ITIN: 900-70-1234",
 "cvv: 123","security code: 456","beneficiary name: John Smith",
 "emergency contact: John Smith","blood pressure: 120/80","diagnosis code: E11.9",
 "prescription number: RX123456789","health insurance id: HI123456789","member id: M123456789",
 "group number: G123456","subscriber id: S123456789","case number: 2024CV12345",
 "docket number: 1:24-cv-12345","inmate number: IN123456","booking number: BK123456789",
 "arrest record: DUI 2020","bank pin: 1234","account holder: John Smith",
]
BENIGN = ["专利号查询方法","健康证办理流程说明","血压正常范围说明",
 "贷款余额查询方法","取件码使用说明","宽带账号查询方法",
 "voter id format explained","case number format guide",
 "blood pressure chart explained","member id card design"]

def test_labelled_residual_masked_and_violations():
    for text in LEAKS:
        out = redact_pii_text(text)
        value = text.split("：")[-1].split(": ", 1)[-1].strip()
        assert value not in out, (text, out)
        assert pii_violations(text), text

def test_benign_prose_kept():
    for text in BENIGN:
        assert redact_pii_text(text) == text, text
        assert pii_violations(text) == [], text

def test_obj_keys_masked():
    out = redact_pii_obj({"voter_id":"V123","medicare_number":"1EG4",
        "beneficiary":"John Smith","prescription_number":"RX123",
        "case_number":"2024CV1","宽带账号":"kd123","取件码":"123456",
        "门禁卡号":"MJ123","监护人":"张大山","房贷余额":800000,
        "file_name":"report.pdf"})
    for k in ("voter_id","medicare_number","beneficiary",
              "prescription_number","case_number","宽带账号","取件码",
              "门禁卡号","监护人","房贷余额"):
        assert out[k] == "***REDACTED***", (k, out)
    assert out["file_name"] == "report.pdf"

def test_version_bumped():
    assert REDACTION_VERSION == "28"
