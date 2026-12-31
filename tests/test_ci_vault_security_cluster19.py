"""cluster19: financial/medical/legal/biometric/history identifier labels
three mirrors - credit limit/loan amount/annual income/retirement account/
wallet balance/medical bill/patient name/mental health/criminal record/
credit report/login history/background check/garage code/bluetooth address
+ CN 信用额度/贷款金额/年收入/退休账户/钱包余额/医疗账单/患者姓名/
心理健康/犯罪记录/信用报告/登录历史/背景调查/车库密码/蓝牙地址族."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = [
    'credit limit', 'available credit', 'loan amount', 'mortgage amount',
    'annual income', 'net worth', 'pension amount', 'retirement account',
    'investment account', 'brokerage account', 'savings account', 'checking account',
    'deposit amount', 'withdrawal amount', 'transfer amount', 'wire transfer',
    'payment amount', 'refund amount', 'wallet balance', 'cash balance',
    'points balance', 'claim amount', 'settlement amount', 'severance pay',
    'bonus amount', 'hourly wage', 'monthly rent', 'security deposit',
    'medical bill', 'hospital bill', 'insurance premium', 'deductible amount',
    'prescription number', 'patient name', 'medical record number', 'health record',
    'vaccination record', 'medication list', 'treatment plan', 'mental health',
    'psychiatric history', 'disability status', 'pregnancy status', 'hiv status',
    'drug test', 'genetic test', 'biometric data', 'facial recognition',
    'voice print', 'retina scan', 'iris scan', 'political affiliation',
    'religious affiliation', 'union membership', 'voting record', 'criminal record',
    'arrest record', 'court record', 'divorce decree', 'custody agreement',
    'child support', 'alimony amount', 'bankruptcy filing', 'debt amount',
    'credit report', 'credit history', 'payment history', 'purchase history',
    'order history', 'transaction history', 'login history', 'access history',
    'activity history', 'usage history', 'viewing history', 'download history',
    'background check', 'security clearance', 'clearance level', 'garage code',
    'employee badge', 'id badge', 'access badge', 'bluetooth address',
]
CN = [
    '信用额度', '可用额度', '贷款金额', '房贷金额',
    '年收入', '净资产', '养老金', '退休账户',
    '投资账户', '证券账户', '存款金额', '取款金额',
    '转账金额', '汇款金额', '付款金额', '退款金额',
    '钱包余额', '现金余额', '积分余额', '理赔金额',
    '赔偿金额', '遣散费', '奖金金额', '时薪',
    '月租', '押金金额', '医疗账单', '住院账单',
    '保险费', '免赔额', '处方编号', '患者姓名',
    '患者编号', '病历编号', '健康记录', '疫苗记录',
    '用药清单', '治疗方案', '心理健康', '精神病史',
    '残疾状况', '怀孕状况', '艾滋病状况', '药检结果',
    '基因检测', '面部识别', '虹膜扫描', '政治倾向',
    '宗教信仰', '工会会员', '投票记录', '犯罪记录',
    '逮捕记录', '法院记录', '离婚判决', '抚养协议',
    '赡养费', '破产申请', '债务金额', '信用报告',
    '信用历史', '付款历史', '购买历史', '订单历史',
    '交易历史', '登录历史', '访问历史', '活动历史',
    '使用历史', '观看历史', '下载历史', '背景调查',
    '安全许可', '车库密码', '员工工牌', '门禁卡',
    '蓝牙地址',
]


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
    for s in ['credit limit increase guide', 'loan amount calculator page', 'annual income survey form', 'retirement account options overview', 'wallet balance display widget', 'medical bill payment portal', 'patient name field label', 'mental health awareness campaign', 'criminal record check policy', 'credit report education article', 'login history settings page', 'background check process overview', 'garage code entry instructions', 'bluetooth address pairing guide', 'public key fingerprint', 'order number tracking page', '信用额度 提升指南', '贷款金额 计算器', '年收入 调查表', '退休账户 开户流程', '钱包余额 显示组件', '医疗账单 支付入口', '患者姓名 填写栏', '心理健康 宣传活动', '犯罪记录 查询政策', '信用报告 解读文章', '登录历史 设置页面', '背景调查 流程说明', '车库密码 输入说明', '蓝牙地址 配对指南', '订单号 查询页面']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "45"
    out = redact_text(f"credit limit {V} 信用额度 {V} garage code {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
