"""cluster21: balance/medical/birthplace/digital-id/income/expiry/contact/
family-name labels three mirrors + CN counterparts."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['account holder name', 'beneficiary account', 'student loan balance', 'mortgage balance', 'credit card balance', 'outstanding balance', 'available balance', 'current balance', 'total balance', 'closing balance', 'opening balance', 'blood pressure', 'cholesterol level', 'allergy information', 'medical condition', 'chronic condition', 'mental illness', 'country of birth', 'city of birth', 'birthplace', 'citizenship number', 'browsing data', 'location data', 'gps location', 'advertising id', 'idfa', 'gaid', 'android id', 'gross income', 'net income', 'taxable income', 'passport expiry', 'visa expiry', 'card holder name', 'employer name', 'work email', 'personal email', 'home phone', 'cell phone', 'whatsapp number', 'wechat id', 'qq number', 'ip history', 'recovery email', 'father name', 'mother name', 'child name', 'children names', 'family members', 'emergency contact name', 'next of kin name', 'nominee name', 'guardian name', 'witness name', 'referee name', 'supervisor name', 'manager name', 'colleague name', 'roommate name', 'landlord name', 'tenant name', 'neighbor name', 'friend name', 'partner name', 'boyfriend name', 'girlfriend name', 'husband name', 'wife name', 'son name', 'daughter name', 'brother name', 'sister name', 'grandmother name', 'grandfather name', 'uncle name', 'aunt name', 'cousin name', 'nephew name', 'niece name']
CN = ['账户持有人', '持卡人姓名', '出生地', '血压', '胆固醇', '贷款余额', '信用卡余额', '可用余额', '当前余额', '总余额', '期初余额', '期末余额', '未还余额', '广告标识', '浏览数据', '位置数据', '应纳税所得额', '雇主名称', '工作邮箱', '个人邮箱', '家庭电话', '微信号', 'QQ号', '恢复邮箱', '安全答案', '父亲姓名', '监护人姓名', '证人姓名', '主管姓名', '经理姓名', '同事姓名', '房东姓名', '租客姓名', '邻居姓名', '朋友姓名', '伴侣姓名', '丈夫姓名', '妻子姓名', '儿子姓名', '女儿姓名', '兄弟姓名', '姐妹姓名', '祖母姓名', '祖父姓名', '叔叔姓名', '阿姨姓名', '表哥姓名', '侄子姓名', '侄女姓名']


def test_en_labels_masked_and_scanned():
    for label in EN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_cn_labels_masked_and_scanned():
    for label in CN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_prose_kept_and_rescan_clean():
    for s in ['account holder name field label', 'blood pressure monitor guide',
              'advertising id settings page', 'passport expiry reminder policy',
              'father name form section', 'public key fingerprint',
              '账户持有人 填写说明', '血压 测量指南', '广告标识 设置页面',
              '父亲姓名 表格栏目', '贷款余额 查询入口']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "45"
    out = redact_text(f"account holder name {V} 账户持有人 {V} blood pressure {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
