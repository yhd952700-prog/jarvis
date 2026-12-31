"""cluster22: balance/income/medical/repro/education/digital/legal/identity
labels three mirrors + CN counterparts."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['savings balance', 'checking balance', 'amount owed', 'minimum payment', 'credit utilization', 'stock portfolio', 'bond holdings', 'crypto holdings', 'bitcoin balance', 'ethereum balance', 'dividend income', 'rental income', 'pension income', 'social security income', 'garnishment amount', 'tax owed', 'withholding amount', 'down payment', 'escrow balance', 'utility bill', 'electric bill', 'phone bill', 'copay amount', 'out of pocket maximum', 'blood sugar', 'blood glucose', 'heart rate', 'body weight', 'hearing test', 'mri results', 'vaccination date', 'current medications', 'medication dosage', 'insulin dosage', 'depression score', 'anxiety score', 'addiction treatment', 'rehab record', 'pregnancy test', 'fertility results', 'sperm count', 'genetic test results', 'dna results', 'blood work', 'urinalysis', 'cancer stage', 'hiv test', 'std test', 'pregnancy due date', 'last menstrual period', 'birth weight', 'newborn screening', 'school grades', 'sat score', 'iq score', 'tuition amount', 'financial aid amount', 'work history', 'employment history', 'reference name', 'reference phone', 'background check results', 'drug test results', 'fingerprints', 'palm print', 'voice sample', 'face scan', 'keystroke dynamics', 'screen time', 'app usage', 'website visits', 'search terms', 'cart contents', 'wishlist items', 'saved addresses', 'payment methods', 'bank cards', 'airline miles', 'hotel points', 'cashback balance', 'store credit', 'chargeback amount', 'judgment amount', 'lien amount', 'foreclosure amount', 'wage garnishment', 'child custody terms', 'visitation schedule', 'divorce terms', 'prenup terms', 'will contents', 'trust contents', 'estate value', 'inheritance amount', 'beneficiary designation', 'healthcare directive', 'dnr order', 'sperm donor', 'egg donor', 'surrogate record', 'adoption papers', 'immigration papers', 'visa application', 'green card application', 'citizenship application', 'social security card', 'medicare card', 'insurance card', 'employee badge number', 'gym membership', 'club membership', 'union dues', 'church donations', 'political donations', 'campaign donations', 'party affiliation', 'dating profile', 'gambling history', 'betting history', 'casino winnings', 'lottery winnings', 'alcohol consumption', 'smoking history', 'drug use history', 'cannabis use', 'opioid use', 'prescription abuse']
CN = ['储蓄余额', '支票余额', '欠款金额', '最低还款', '信用利用率', '股票组合', '债券持仓', '加密货币持仓', '比特币余额', '以太坊余额', '股息收入', '租金收入', '养老金收入', '社保收入', '抚养费金额', '税款欠款', '预扣税额', '首付金额', '水电费', '电费账单', '电话费账单', '自付上限', '住院费用', '医疗费用', '血糖值', '心率值', '体重值', '听力测试', '核磁结果', '疫苗接种日期', '当前用药', '药物剂量', '胰岛素剂量', '抑郁评分', '焦虑评分', '成瘾治疗', '康复记录', '孕检结果', '生育检查', '基因检测结果', '血检结果', '尿检结果', '癌症分期', '艾滋检测', '性病检测', '预产期', '末次月经', '出生体重', '新生儿筛查', '学习成绩', '智商分数', '学费金额', '奖学金金额', '工作经历', '就业经历', '推荐人姓名', '背景调查结果', '指纹记录', '声纹样本', '面部扫描', '虹膜数据', '屏幕使用时间', '应用使用记录', '网站访问记录', '搜索词条', '购物清单', '收藏清单', '保存地址', '支付方式', '银行卡信息', '礼品卡信息', '航空里程', '酒店积分', '返现余额', '商店积分', '拒付金额', '判决金额', '留置金额', '法拍金额', '工资扣押', '抚养条款', '探视安排', '离婚条款', '婚前协议条款', '遗嘱内容', '信托内容', '遗产价值', '继承金额', '受益人指定', '医疗指令', '收养文件', '移民文件', '签证申请', '绿卡申请', '入籍申请', '社保卡信息', '医保卡信息', '保险卡信息', '员工工牌号', '健身会员', '俱乐部会员', '工会会费', '教会捐赠', '政治捐赠', '党派归属', '约会资料', '赌博记录', '博彩记录', '彩票奖金', '饮酒记录', '吸烟记录', '吸毒记录', '大麻使用', '阿片使用']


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
    for s in ['savings balance account guide', 'blood sugar monitor guide',
              'heart rate training zone', 'work history section heading',
              'public key fingerprint', '储蓄余额 查询入口', '血糖值 测量指南',
              '心率值 训练区间', '工作经历 表格栏目']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "58"
    out = redact_text(f"savings balance {V} 储蓄余额 {V} blood sugar {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
