"""cluster24: identity/pay/medical/digital/legal/account labels three mirrors + CN."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['passport photo', 'visa photo', 'id photo', 'selfie verification', 'face verification', 'voice verification', 'fingerprint scan', 'swift transfer', 'paycheck amount', 'overtime pay', 'weekly pay', 'take home pay', 'gross pay', 'net pay', 'pay slip', 'wage statement', 'earnings statement', 'child benefit', 'housing benefit', 'food stamps', 'snap benefits', 'welfare payments', 'disability payments', 'retirement savings', '401k contributions', 'ira contributions', 'hsa balance', 'fsa balance', 'college savings', 'emergency fund', 'blood test results', 'urine test', 'stool test', 'biopsy report', 'pathology report', 'radiology report', 'mri scan', 'ct scan', 'ultrasound scan', 'mammogram results', 'pap smear', 'colonoscopy results', 'endoscopy results', 'ekg results', 'ecg results', 'stress test results', 'sleep study', 'genetic screening', 'carrier screening', 'prenatal screening', 'vision test', 'eye exam results', 'dental xray', 'vaccination card', 'immunization card', 'sick note', 'doctor note', 'clipboard contents', 'clipboard history', 'keystrokes', 'typed text', 'draft messages', 'unsent messages', 'archived chats', 'group chat', 'screen recording', 'screen capture', 'webcam footage', 'security camera footage', 'doorbell footage', 'location sharing', 'home coordinates', 'work coordinates', 'frequent locations', 'visited places', 'travel history', 'flight history', 'hotel stays', 'ride history', 'order receipts', 'purchase receipts', 'transaction receipts', 'payment receipts', 'bank receipts', 'atm receipts', 'court summons', 'arrest warrant', 'search warrant', 'child support order', 'spousal support', 'property settlement', 'asset division', 'debt settlement', 'loan agreement', 'mortgage agreement', 'lease agreement', 'rental agreement', 'employment contract', 'offer letter', 'termination letter', 'resignation letter', 'reference letter', 'recommendation letter', 'performance improvement plan', 'written warning', 'disciplinary action', 'hr complaint', 'harassment complaint', 'discrimination complaint', 'emergency contact number', 'next of kin number', 'spouse phone', 'spouse email', 'kids names', 'baby name', 'pet name', 'first school', 'amazon account', 'google account', 'apple id', 'facebook account', 'instagram account', 'tiktok account', 'twitter account', 'linkedin profile', 'netflix account', 'spotify account', 'steam account', 'gaming account', 'bank login', 'online banking', 'mobile banking', 'credit union account', 'wire instructions', 'payment instructions']
CN = ['护照照片', '签证照片', '证件照', '人脸验证', '声音验证', '视网膜扫描', '指纹扫描', '电汇金额', '工资支票金额', '奖金数额', '加班费', '月薪', '年薪', '周薪', '工资条', '工资单据', '收入证明', '退税数额', '儿童福利', '住房福利', '食品券', '福利金', '伤残补助', '退休储蓄', '公积金余额', '医保余额', '养老金余额', '退休金金额', '低保金额', '失业金', '生育津贴', '工伤赔偿', '丧葬费', '抚恤金', '生活费', '教育储蓄', '应急基金', '血常规', '尿常规', '大便检查', '活检报告', '病理报告', '放射报告', '核磁扫描', 'CT扫描', 'B超结果', '乳腺检查', '宫颈筛查', '肠镜结果', '胃镜结果', '心电图结果', '睡眠监测', '基因筛查', '产前筛查', '视力检查', '眼科检查', '牙科X光', '疫苗接种卡', '免疫接种卡', '医疗证明', '病假条', '诊断证明', '残疾证', '剪贴板内容', '剪贴板历史', '键盘记录', '输入记录', '草稿消息', '未发送消息', '归档聊天', '群聊记录', '屏幕录制', '屏幕截图', '摄像头录像', '监控录像', '门铃录像', '位置共享', 'GPS坐标', '家庭坐标', '工作坐标', '常去地点', '到访地点', '出行历史', '航班历史', '住宿记录', '打车记录', '订单收据', '购买收据', '交易收据', '支付收据', '银行回单', '法院传票', '逮捕令', '搜查令', '探视时间表', '抚养费判决', '财产分割', '资产分割', '债务和解', '贷款协议', '抵押协议', '租赁协议', '租房合同', '劳动合同', '录用通知', '解雇通知', '辞职信', '推荐信', '绩效改进计划', '书面警告', '纪律处分', '人事投诉', '骚扰投诉', '歧视投诉', '母亲娘家姓', '紧急联系人电话', '最近亲属电话', '配偶电话', '配偶邮箱', '孩子姓名', '子女名字', '宝宝姓名', '宠物名字', '第一所学校', '亚马逊账户', '谷歌账户', '苹果账号', '脸书账户', '抖音账户', '推特账户', '领英资料', '网飞账户', '游戏账户', '网上银行', '手机银行', '信用社账户', '汇款指示', '付款指示']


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
    for s in ['passport photo requirements guide', 'pay slip template download',
              'travel history of the roman empire', 'public key fingerprint',
              '护照照片 拍摄要求', '工资条 模板下载', '出行历史 专题报道']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "58"
    out = redact_text(f"passport photo {V} 护照照片 {V} pay slip {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
