"""cluster27: travel/medical/education/housing/insurance/tax/crypto/identity labels three mirrors + CN."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['frequent flyer number', 'rental car membership', 'passport expiry date', 'visa expiry date', 'aircraft tail number', 'safe deposit box number', 'locker number', 'prior authorization number', 'referral number', 'radiology accession number', 'payroll id', 'pay stub amount', 'timesheet hours', 'puk code', 'social security statement', '401k loan balance', 'pension election form', 'threads account', 'bluesky account', 'mastodon account', 'pnc account', 'truist account', 'fifth third account', 'keybank account', 'huntington account', 'bmo account', 'rbc account', 'scotiabank account', 'anz account', 'westpac account', 'commbank account', 'icici account', 'hdfc account', 'sbi account', 'dbs account', 'ocbc account', 'uob account', 'maybank account', 'cimb account', 'tuition balance', 'scholarship amount', 'grant amount', 'financial aid award', 'transcript grades', 'suspension record', 'expulsion record', 'iep record', 'special education record', 'lease balance', 'rent ledger', 'foreclosure record', 'home appraisal value', 'hoa balance', 'workers comp claim', 'veterans disability rating', 'tricare number', 'tax return transcript', '1099 income amount', 'estimated tax payment', 'irs notice number', 'sales tax permit', 'staking rewards amount', 'crypto tax report', 'nft holdings', 'glucose monitor data', 'insulin pump data', 'cpap data', 'fertility tracker data', 'mental health app data', 'psychiatrist notes', 'psychologist notes', 'detox record', 'methadone clinic record', 'dea number', 'npi number', 'jury summons number', 'selective service number', 'census record', 'i-94 number', 'sevis number', 'ead number', 'advance parole number', 'certificate of citizenship', 'lease payoff amount', 'odometer reading', 'ezpass account', 'handicap placard number', 'hotel elite status', 'child care subsidy', 'daycare record', 'school enrollment record', 'custody schedule', 'child support arrears', 'paternity test results', '23andme results', 'foster parent record', 'clearance investigation', 'credit check results', 'employment verification', 'income verification', 'rental application number', 'mortgage application number', 'loan application number', 'benefits enrollment record', 'hsa election amount', 'fsa election amount', '401k contribution rate', 'life insurance beneficiary', 'retirement beneficiary']
CN = ['常旅客号', '酒店忠诚度号', '护照到期日', '签证到期日', '车辆登记号', '飞机尾号', '储物柜号', '牙科保险保单', '视力保险保单', '处方号', '预授权号', '转诊号', '化验单号', '放射检查号', '工资单金额', '考勤工时', 'PUK码', '解锁码', '监护令号', '赡养费金额', '社保对账单', '养老金选择表', 'Threads账户', 'Bluesky账户', 'Mastodon账户', 'Telegram账户', 'Signal账户', 'PayPal账户', 'Venmo账户', 'Cash App账户', 'PNC账户', 'Truist账户', 'KeyBank账户', '亨廷顿账户', 'ICICI账户', 'HDFC账户', '星展账户', '学费余额', '助学金金额', '经济援助金额', '成绩单成绩', '停学记录', '开除记录', '个别教育计划记录', '特殊教育记录', '租约余额', '租金台账', '止赎记录', '房贷对账单', '房屋评估值', '物业费余额', '洪水保险保单', '宠物保险保单', '旅行保险保单', '工伤理赔', '退伍军人伤残评级', '纳税申报表', '1099收入金额', '预估税款', '国税局通知号', '销售税许可证', '质押奖励金额', '加密货币税务报告', 'NFT持仓', '血糖监测数据', '胰岛素泵数据', '呼吸机数据', '生育追踪数据', '心理健康应用数据', '精神科笔记', '心理学家笔记', '戒毒记录', '美沙酮诊所记录', 'DEA号', 'NPI号', '护理执照号', '药房执照号', '牙科执照号', '选民登记号', '陪审团传票号', '兵役登记号', '人口普查记录', '移民收据号', 'I94号', 'SEVIS号', 'EAD号', '提前假释号', '庇护收据号', '租约结清金额', '里程表读数', 'EZPass账户', '酒店精英状态', '儿童保育补贴', '日托记录', '入学记录', '监护时间表', '子女抚养费欠款', '亲子鉴定结果', '23andMe结果', '寄养父母记录', '安全许可级别', '安全调查', '就业验证', '收入验证', '租房申请号', '房贷申请号', '贷款申请号', '福利登记记录', '健康储蓄选举金额', '弹性支出选举金额', '401k缴存率', '寿险受益人', '退休受益人']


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
    for s in ['frequent flyer number lookup help', 'github account settings page',
              'public key fingerprint', '常旅客号 查询说明']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "53"
    out = redact_text(f"frequent flyer number {V} 常旅客号 {V} tuition balance {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
