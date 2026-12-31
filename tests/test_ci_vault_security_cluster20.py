"""cluster20: benefits/medical/digital/HR/education/legal/immigration/
identity/health-data/habits labels three mirrors + CN counterparts."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['escrow account', 'trust fund', 'annuity amount', '401k balance', 'ira balance', 'stock holdings', 'portfolio value', 'tax refund', 'unemployment benefits', 'social security benefits', 'disability benefits', 'veterans benefits', 'medicare number', 'medicaid number', 'health plan id', 'beneficiary name', 'next of kin', 'emergency contact', 'spouse name', 'lab results', 'biopsy results', 'allergy list', 'immunization record', 'dental record', 'therapy notes', 'counseling notes', 'substance abuse', 'addiction history', 'sexual health', 'reproductive health', 'fertility treatment', 'abortion record', 'current location', 'live location', 'workplace address', 'private messages', 'direct messages', 'chat logs', 'call logs', 'text messages', 'voicemail transcript', 'contacts list', 'diary entries', 'journal entries', 'search queries', 'performance review', 'disciplinary record', 'termination reason', 'salary history', 'compensation package', 'stock options', 'equity grant', 'personnel file', 'employee record', 'grade point average', 'test scores', 'student record', 'report card', 'lawsuit details', 'settlement agreement', 'plea bargain', 'probation record', 'parole record', 'restraining order', 'protective order', 'immigration status', 'visa status', 'citizenship status', 'deportation record', 'asylum application', 'foster care record', 'adoption record', 'surrogacy agreement', 'prenuptial agreement', 'estate plan', 'power of attorney', 'living will', 'advance directive', 'organ donor status', 'blood donation record', 'vaccination status', 'covid test result', 'std test result', 'fertility status', 'menstrual history', 'sleep data', 'heart rate data', 'step count data', 'weight history', 'dietary restrictions', 'religious beliefs', 'sexual orientation', 'gender identity', 'ethnic origin', 'racial background', 'tribal affiliation', 'veteran status', 'marital status', 'family status', 'household income', 'monthly expenses', 'spending habits', 'shopping habits', 'political views', 'voting history', 'donation history', 'charitable donations', 'campaign contributions']
CN = ['托管账户', '信托基金', '年金金额', '股票持仓', '投资组合', '退税金额', '失业救济', '社保待遇', '伤残待遇', '退伍军人待遇', '医保编号', '医疗补助编号', '健康计划编号', '受益人姓名', '最近亲属', '化验结果', '检查结果', '活检结果', '过敏清单', '免疫记录', '牙科记录', '治疗笔记', '咨询笔记', '物质滥用', '成瘾史', '性健康', '生殖健康', '生育治疗', '流产记录', '当前位置', '工作地址', '私人消息', '私信内容', '聊天日志', '通话日志', '短信记录', '语音信箱', '联系人列表', '日记条目', '搜索查询', '绩效评估', '处分记录', '离职原因', '薪酬记录', '薪酬包', '股票期权', '股权授予', '人事档案', '员工记录', '成绩单', '平均绩点', '考试成绩', '学生档案', '成绩报告', '诉讼详情', '和解协议', '认罪协议', '缓刑记录', '假释记录', '限制令', '保护令', '移民状态', '签证状态', '公民身份', '遣返记录', '庇护申请', '寄养记录', '收养记录', '代孕协议', '婚前协议', '遗嘱文件', '遗产计划', '授权委托书', '生前遗嘱', '预先指示', '器官捐献状态', '献血记录', '疫苗接种状态', '性病检测结果', '生育状况', '月经史', '睡眠数据', '心率数据', '步数数据', '体重历史', '饮食限制', '性取向', '性别认同', '种族背景', '部落归属', '退伍军人身份', '婚姻状况', '家庭状况', '月度开支', '消费习惯', '购物习惯', '阅读习惯', '媒体消费', '政治观点', '投票历史', '捐赠历史', '慈善捐款', '竞选捐款']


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
    for s in ['escrow account setup guide', 'trust fund overview page',
              'medicare number lookup help', 'lab results portal login',
              'private messages settings page', 'performance review template form',
              'immigration status check policy', 'sexual orientation survey design',
              'household income calculator tool', 'public key fingerprint',
              '托管账户 开户指南', '医保编号 查询说明', '化验结果 查看入口',
              '私人消息 设置页面', '绩效评估 模板表格', '移民状态 核查政策',
              '性取向 调查设计', '家庭收入 计算工具']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "53"
    out = redact_text(f"escrow account {V} 托管账户 {V} medicare number {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
