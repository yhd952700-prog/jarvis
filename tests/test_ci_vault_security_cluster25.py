"""cluster25: brokerage/medical/employment/legal/account labels three mirrors + CN."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['brokerage statement', 'margin balance', 'options positions', 'futures positions', 'mutual fund holdings', 'loan payoff amount', 'interest paid amount', 'principal balance', 'escrow shortage', 'property tax amount', 'coinsurance amount', 'discharge summary', 'hospital admission date', 'surgery date', 'prescription history', 'pharmacy records', 'lab values', 'vital signs', 'bmi value', 'blood oxygen level', 'respiratory rate', 'temperature reading', 'pain score', 'phq score', 'gad score', 'cognitive test results', 'wifi network name', 'router admin page', 'vpn configuration', 'cookie value', 'student id card', 'salary band', 'equity vesting schedule', 'stock vesting schedule', 'performance rating', 'promotion history', 'termination date', 'hire date', 'timesheet records', 'hours worked', 'overtime hours', 'leave balance', 'pto balance', 'sick leave balance', 'vacation days remaining', 'mortgage payment', 'hoa dues', 'landlord phone', 'tenant phone', 'deed number', 'travel dates', 'seat assignment', 'hotel reservation', 'rental car reservation', 'school transcript', 'attendance record', 'youtube account', 'snapchat account', 'reddit account', 'discord account', 'whatsapp account', 'telegram account', 'signal account', 'wechat account', 'alipay account', 'paypal account', 'venmo account', 'cash app account', 'coinbase account', 'binance account', 'robinhood account', 'fidelity account', 'schwab account', 'vanguard account', 'chase account', 'drivers license photo', 'birth certificate number', 'marriage certificate number', 'divorce decree number', 'death certificate number', 'vehicle title', 'car title number', 'boat registration', 'aircraft registration', 'teaching certificate number', 'cdl number', 'hazmat endorsement', 'background check date', 'drug test date', 'fingerprint card', 'dna sample id', 'blood sample id', 'tissue sample id', 'specimen id', 'hearing test results', 'dental records', 'orthodontic records', 'therapy records', 'counseling records', 'psychiatric records', 'mental health records', 'substance abuse records', 'rehab records', 'hospice records', 'nursing home records', 'home health records', 'caregiver name', 'caregiver phone', 'power of attorney document', 'living trust document', 'estate documents', 'guardianship case', 'conservatorship case', 'child welfare case', 'foster care case', 'small claims case', 'dui record', 'dwi record', 'arrest date', 'conviction date', 'sentencing date', 'release date', 'parole date', 'probation end date', 'inmate number', 'prisoner number', 'booking number', 'mugshot photo', 'fingerprint record', 'facial recognition template', 'iris template', 'retina template', 'palm template', 'gait profile', 'keystroke profile', 'behavioral profile', 'psychological profile', 'personality test results', 'iq test results', 'aptitude test results', 'drug screening results', 'alcohol test results', 'breathalyzer results', 'polygraph results', 'lie detector results']
CN = ['证券账户对账单', '保证金余额', '期权持仓', '期货持仓', '债券持仓明细', '基金持仓', '贷款结清金额', '已付利息', '本金余额', '托管短缺', '房产税金额', '房屋保险保费', '车险保费', '寿险保费', '健康保险保费', '免赔额金额', '共同保险金额', '出院小结', '入院日期', '手术日期', '用药清单明细', '处方历史', '药房记录', '化验数值', '生命体征', '体质指数', '血氧水平', '呼吸频率', '体温读数', '疼痛评分', '抑郁量表分数', '焦虑量表分数', '认知测试结果', '无线网络名称', '路由器管理页', 'VPN配置', 'Cookie值', '离婚判决书号', '死亡证明号', '居留证号', '绿卡号码', '学生证号', '薪资等级', '奖金金额明细', '股权归属表', '股票归属表', '绩效评级', '晋升历史', '离职日期', '入职日期', '考勤记录', '工作时长', '加班时长', '假期余额', '带薪休假余额', '病假余额', '剩余年假天数', '房贷月供', '物业费金额', '押金数额', '房东电话', '租客电话', '地块编号', '宗地号', '地契编号', '签证号码', '出行日期', '登机牌', '座位安排', '学校成绩单明细', '出勤记录', '油管账户', '色拉布账户', '红迪账户', '迪斯科账户', '瓦次艾普账户', '电报账户', '信号账户', '微信账户', '支付宝账户', '贝宝账户', '文莫账户', '现金应用账户', '币安账户', '罗宾汉账户', '富达账户', '嘉信账户', '先锋账户', '大通账户', '驾照照片', '身份证照片', '工作许可号', '出生证号码', '房产证号码', '车辆产权证', '汽车产权号', '船舶登记号', '航空器登记号', '持枪许可号', '狩猎执照号', '钓鱼执照号', '专业执照号', '营业执照号码', '承包商执照号', '医疗执照号', '律师执照号', '教师资格证号', '飞行员执照号', '商业驾照号', '危险品背书', '安全审查等级', '保密等级', '背景调查日期', '药检日期', '指纹卡', 'DNA样本编号', '血液样本编号', '组织样本编号', '标本编号', '牙科病历', '正畸记录', '治疗记录明细', '咨询记录明细', '精神科记录', '物质滥用记录', '康复记录明细', '临终关怀记录', '养老院记录', '居家护理记录', '护理人员姓名', '护理人员电话', '授权委托文件', '生前信托文件', '遗产文件', '监护案件', '儿童福利案件', '寄养案件', '小额索赔案件', '交通罚单号', '停车罚单号', '超速罚单', '酒驾记录', '逮捕日期', '定罪日期', '宣判日期', '释放日期', '假释日期', '缓刑结束日期', '囚犯编号', '预订编号', '面部照片', 'DNA档案', '人脸识别模板', '声纹模板', '虹膜模板', '视网膜模板', '掌纹模板', '步态档案', '击键档案', '行为档案', '心理档案', '性格测试结果', '智商测试结果', '能力测试结果', '药物筛查结果', '酒精测试结果', '呼气测试结果', '测谎结果']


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
    for s in ['brokerage statement download guide', 'discharge summary template',
              'salary band structure explained', 'public key fingerprint',
              '证券账户对账单 下载指南', '出院小结 模板', '薪资等级 结构说明']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "53"
    out = redact_text(f"brokerage statement {V} 证券账户对账单 {V} salary band {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
