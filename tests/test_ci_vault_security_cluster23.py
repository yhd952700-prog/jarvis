"""cluster23: debt/medical/legal/digital/identity labels three mirrors + CN."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['auto loan balance', 'bank balance', 'paypal balance', 'venmo balance', 'card expiry date', 'backup email', 'alternate email', 'xray results', 'ct scan results', 'ultrasound results', 'chronic illness', 'prescription list', 'tax file number', 'private photos', 'intimate photos', 'dating messages', 'resignation reason', 'conviction record', 'court case details', 'attorney name', 'legal advice', 'kids school', 'school name', 'bankruptcy record', 'eviction record', 'total debt', 'credit card debt', 'rent amount', 'travel itinerary', 'flight itinerary', 'hotel booking', 'whatsapp chat', 'telegram chat', 'signal messages', 'email contents', 'inbox contents', 'deleted messages', 'photo library', 'camera roll', 'voice memos', 'password hint', 'backup phone', 'trusted contact', 'family photos', 'medical photos', 'sexual history', 'porn history', 'health data', 'fitness data', 'menstrual data', 'abortion history', 'contraception use', 'infertility treatment', 'hiv treatment', 'cancer treatment', 'chemotherapy record', 'dialysis record', 'transplant record', 'blood donation', 'sperm donation', 'egg donation', 'refugee status', 'asylum status', 'deportation order', 'criminal charges', 'pending charges', 'probation officer', 'parole officer', 'domestic violence', 'abuse history', 'trauma history', 'eating disorder', 'self harm history', 'suicidal thoughts', 'suicide attempt', 'overdose history', 'rehab admission', 'gambling debts', 'betting account', 'casino account', 'stock trades', 'crypto trades', 'exchange account', 'trading account', 'pension account', 'joint account', 'trust account', 'client funds', 'payroll amount', 'commission amount', 'severance amount', 'compensation amount', 'damages amount', 'child support amount', 'tax documents', 'w2 form', 'salary slip', 'credit card statement', 'mortgage statement', 'loan statement', 'utility account', 'phone account', 'subscription list', 'delivery address', 'residential address', 'permanent address', 'previous address', 'employer address', 'school address', 'doctor name', 'dentist name', 'therapist name', 'psychiatrist name', 'counselor name', 'surgeon name', 'hospital name', 'clinic name', 'pharmacy name', 'insurance provider', 'life insurance', 'auto insurance', 'home insurance', 'policy details', 'claim details', 'accident report', 'police report', 'incident report', 'complaint details', 'grievance details', 'whistleblower report', 'internal investigation', 'audit findings', 'security audit', 'penetration test', 'vulnerability report']
CN = ['车贷余额', '银行余额', '贝宝余额', '卡到期日', '备用邮箱', 'X光结果', 'CT结果', '超声结果', '慢性病', '处方清单', '税号档案', '私人照片', '亲密照片', '约会消息', '定罪记录', '法院案件', '律师姓名', '法律咨询', '孩子学校', '学校名称', '破产记录', '驱逐记录', '总债务', '信用卡债务', '租金金额', '旅行行程', '航班行程', '酒店预订', '微信聊天', '电报聊天', '信号消息', '邮件内容', '收件箱内容', '已删消息', '照片库', '相机胶卷', '语音备忘录', '密码提示', '备用电话', '可信联系人', '家庭照片', '医疗照片', '性史', '色情历史', '健康数据', '健身数据', '月经数据', '流产史', '避孕使用', '不孕治疗', '艾滋治疗', '癌症治疗', '化疗记录', '透析记录', '移植记录', '捐精记录', '捐卵记录', '难民状态', '庇护状态', '遣返令', '刑事指控', '待决指控', '缓刑官', '假释官', '家庭暴力', '虐待史', '创伤史', '饮食失调', '自残史', '自杀念头', '自杀企图', '过量史', '康复入院', '赌债', '博彩账户', '赌场账户', '股票交易', '加密交易', '交易所账户', '交易账户', '养老金账户', '联名账户', '信托账户', '客户资金', '工资总额', '佣金金额', '遣散金额', '损害赔偿', '子女抚养费', '税务文件', '信用卡账单', '房贷账单', '贷款账单', '水电账户', '电话账户', '订阅清单', '送货地址', '居住地址', '永久地址', '以前地址', '雇主地址', '学校地址', '医生姓名', '牙医姓名', '治疗师姓名', '精神科医生', '咨询师姓名', '外科医生', '医院名称', '诊所名称', '药房名称', '保险公司', '人寿保险', '车险信息', '房屋保险', '保单详情', '理赔详情', '事故报告', '警方报告', '事件报告', '投诉详情', '申诉详情', '举报报告', '内部调查', '审计结果', '安全审计', '渗透测试', '漏洞报告']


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
    for s in ['bank balance account guide', 'health data settings page',
              'travel itinerary template', 'public key fingerprint',
              '银行余额 查询入口', '健康数据 设置页面', '旅行行程 模板']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "53"
    out = redact_text(f"bank balance {V} 银行余额 {V} health data {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
