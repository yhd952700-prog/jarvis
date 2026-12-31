"""pii-check-i: residual labelled PII shapes (fake values only)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.redaction import (  # noqa: E402
    REDACTION_VERSION,
    pii_violations,
    redact_pii_obj,
    redact_pii_text,
)

VAL = "ZX88412026"


def _masked(text, val=VAL):
    assert val not in redact_pii_text(text), text
    assert pii_violations(text), text


def test_cn_cert_permit_meter_flow_labels_masked():
    for lab in (
        "报名号", "献血证号", "出生医学证明编号", "户口本户号",
        "无犯罪记录证明编号", "征信报告编号", "电表号", "水表号",
        "燃气表号", "物业户号", "停车月卡号", "无人机实名登记号",
        "烟草专卖许可证号", "医疗器械注册证号", "药品批准文号",
        "食品生产许可证号", "排污许可证号", "取水许可证号",
        "探矿权证号", "建筑施工许可证号", "预售许可证号", "网签备案号",
        "银行流水号", "交易流水号", "转账单号", "退款单号",
        "提现单号", "充值单号",
    ):
        _masked(f"{lab}: {VAL}")


def test_cn_family_health_credit_labels_masked():
    for lab in ("配偶姓名", "子女姓名", "父母姓名", "监护人姓名",
                "紧急联系人姓名", "担保人姓名", "曾用名"):
        _masked(f"{lab}: 张小明", "张小明")
    _masked("担保人电话: 13800138000", "13800138000")
    for lab, val in (("籍贯", "陕西西安"), ("鞋码", "42码"),
                     ("三围", "88-66-90"), ("近视度数", "450度"),
                     ("手术史", "阑尾切除"), ("疫苗接种记录", "新冠三针"),
                     ("掌纹特征", VAL), ("笔迹特征", VAL)):
        _masked(f"{lab}: {val}", val)
    for lab in ("花呗额度", "借呗额度", "信用卡账单", "征信评分",
                "信用分", "芝麻信用分"):
        _masked(f"{lab}: 73500", "73500")
    # masked already, violations were silent
    for lab in ("门锁密码", "保险柜密码"):
        _masked(f"{lab}: {VAL}")


def test_en_account_certificate_labels_masked():
    for lab in (
        "birth certificate number", "marriage certificate number",
        "death certificate number", "naturalization certificate number",
        "alien registration number", "safe deposit box number",
        "alarm code", "gate code", "garage code", "locker combination",
        "frequent flyer number", "hotel rewards number",
        "library card number", "gym membership number",
        "union membership number", "tax lien number", "VA file number",
        "military service number", "background check report number",
        "401k account number", "IRA account number",
        "health savings account number", "pharmacy account number",
        "loyalty number", "draft registration number",
        "adoption record number", "trust account number",
        "driver license number", "drivers license number",
        "vehicle registration number", "license plate number",
        "social insurance number", "health card number",
        "student loan number", "mortgage account number",
        "checking account number", "savings account number",
        "brokerage account number", "retirement account number",
    ):
        _masked(f"{lab}: {VAL}")


def test_en_sensitive_attribute_labels_masked():
    for lab in (
        "sexual orientation", "gender identity", "pregnancy status",
        "mental health diagnosis", "HIV status", "genetic test result",
        "biometric template", "face recognition id", "voiceprint id",
        "DNA profile", "security clearance level",
    ):
        _masked(f"{lab}: {VAL}")
    _masked("credit score: 735", "735")


def test_obj_keys_and_benign_prose():
    for key in (
        "marriage_certificate", "alarm_code", "gate_code",
        "frequent_flyer_number", "credit_score", "sexual_orientation",
        "gender_identity", "hiv_status", "dna_profile", "va_file_number",
        "电表号", "信用分", "交易流水号", "曾用名", "担保人",
    ):
        assert VAL not in str(redact_pii_obj({key: VAL})), key
    for text in (
        "准考证号查询入口", "信用分提升方法", "电表号怎么看",
        "marriage certificate application guide",
        "credit score explained", "alarm code setup instructions",
        "password manager setup", "token count: 42",
    ):
        assert redact_pii_text(text) == text, text
        assert pii_violations(text) == [], text
    assert REDACTION_VERSION == "45"
