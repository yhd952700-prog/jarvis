"""cluster26: pension/benefit/platform-account/medical/legal labels three mirrors + CN."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ['wire transfer confirmation', 'ach transfer details', 'direct deposit account', 'payroll account', 'hsa account', 'fsa account', '529 plan balance', 'annuity value', 'auto insurance claim', 'home insurance claim', 'long term care policy', 'allergy record', 'surgical history', 'pharmacy account', 'flexible spending account', 'military id', 'veteran id card', 'tribal id', 'refugee id', 'naturalization certificate number', 'consular report of birth', 'sim number', 'expunged record', 'juvenile record', 'sex offender registry', 'background check report', 'drug test report', 'i-9 form', 'w-4 form', 'diploma number', 'fafsa information', 'financial aid package', 'eviction notice', 'foreclosure notice', 'property tax bill', 'global entry number', 'tsa precheck number', 'known traveler number', 'ancestry results', 'github account', 'gitlab account', 'aws account', 'azure account', 'gcp account', 'icloud account', 'outlook account', 'yahoo account', 'hotmail account', 'proton mail account', 'amazon prime account', 'hulu account', 'disney plus account', 'apple music account', 'xbox account', 'playstation account', 'nintendo account', 'epic games account', 'roblox account', 'minecraft account', 'twitch account', 'pinterest account', 'linkedin account', 'zoom account', 'slack account', 'microsoft account', 'adobe account', 'dropbox account', 'box account', 'evernote account', 'notion account', 'airbnb account', 'uber account', 'lyft account', 'doordash account', 'instacart account', 'grubhub account', 'ebay account', 'etsy account', 'shopify account', 'stripe account', 'square account', 'wise account', 'revolut account', 'monzo account', 'starling account', 'barclays account', 'hsbc account', 'lloyds account', 'natwest account', 'santander account', 'wells fargo account', 'bank of america account', 'citi account', 'capital one account', 'amex account', 'discover account', 'usaa account', 'navy federal account', 'goldman sachs account', 'morgan stanley account', 'merrill lynch account', 'etrade account', 'td ameritrade account', 'interactive brokers account', 'kraken account', 'gemini account', 'bitstamp account', 'huobi account', 'okx account', 'bybit account', 'kucoin account', 'gate io account', 'bitfinex account', 'bitget account', 'mexc account', 'forex account', 'cfd account', 'isa account', 'sipp account', 'junior isa account', 'lifetime isa account', 'help to buy isa', 'premium bonds', 'nsandi account', 'junior sipp', 'workplace pension', 'state pension', 'private pension', 'defined benefit pension', 'defined contribution pension', 'annuity income', 'pension lump sum', 'tax free cash', 'drawdown account', 'pension pot value', 'cash equivalent transfer value', 'cetv amount', 'guaranteed minimum pension', 'pension credit', 'attendance allowance', 'carers allowance', 'disability living allowance', 'personal independence payment', 'employment support allowance', 'jobseekers allowance', 'income support', 'council tax benefit', 'child tax credit', 'working tax credit', 'universal credit', 'winter fuel payment', 'maternity allowance', 'statutory maternity pay', 'statutory sick pay', 'bereavement support payment', 'widowed parents allowance', 'guardians allowance', 'industrial injuries benefit', 'national insurance record', 'state pension forecast', 'pension statement', 'dependants pension', 'survivors pension', 'widows pension', 'death in service benefit', 'life assurance policy', 'critical illness policy', 'income protection policy', 'mortgage protection policy', 'payment protection insurance', 'ppi claim', 'endowment policy']
CN = ['电汇确认', '自动转账详情', '工资直存账户', '工资账户', '健康储蓄账户', '弹性支出账户', '教育储蓄计划余额', '年金价值', '车险理赔', '房屋保险理赔', '租客保险保单', '长期护理保单', '伤残保险保单', '过敏记录', '手术史', '药房账户', '军人证号', '退伍军人证', '难民证号', '外国人登记号', '海外出生报告', '删除记录', '青少年记录', '性犯罪者登记', '限制令编号', '背景调查报告', '药检报告', 'I9表格', 'W4表格', '文凭编号', '助学金信息', '经济援助方案', '驱逐通知', '止赎通知', '房产税账单', '登机证', '全球入境号', 'TSA预检号', '已知旅客号', '祖源结果', 'GitHub账户', 'GitLab账户', 'AWS账户', 'Azure账户', '谷歌云账户', 'iCloud账户', 'Outlook账户', '雅虎账户', 'Hotmail账户', '质子邮件账户', '亚马逊会员账户', 'Hulu账户', '迪士尼账户', '苹果音乐账户', 'Xbox账户', 'PlayStation账户', '任天堂账户', 'Epic账户', 'Roblox账户', '我的世界账户', 'Twitch账户', 'Pinterest账户', '领英账户', 'Zoom账户', 'Slack账户', '微软账户', 'Adobe账户', 'Dropbox账户', 'Box账户', '印象笔记账户', 'Notion账户', '爱彼迎账户', '优步账户', 'Lyft账户', 'DoorDash账户', 'Instacart账户', 'Grubhub账户', 'eBay账户', 'Etsy账户', 'Shopify账户', 'Stripe账户', 'Square账户', 'Wise账户', 'Revolut账户', 'Monzo账户', 'Starling账户', '巴克莱账户', '汇丰账户', '劳埃德账户', '国民西敏账户', '桑坦德账户', '富国账户', '花旗账户', '第一资本账户', '运通账户', '发现账户', 'USAA账户', '海军联邦账户', '高盛账户', '摩根士丹利账户', '美林账户', 'Etrade账户', '德美利账户', '盈透账户', 'Kraken账户', 'Gemini账户', 'Bitstamp账户', '火币账户', '欧易账户', 'Bybit账户', '库币账户', '芝麻开门账户', 'Bitfinex账户', 'Bitget账户', '抹茶账户', '外汇账户', '差价合约账户', '点差投注账户', '个人储蓄账户', '青少年个人储蓄', '终身个人储蓄', '购房储蓄', '有奖债券', '国民储蓄账户', '养老金一次性付款', '免税现金', '提取账户', '养老金池价值', '现金等值转移', '养老金抵免', '护理津贴', '照顾者津贴', '伤残生活津贴', '个人独立支付', '就业支持津贴', '求职者津贴', '收入支持', '市政税福利', '儿童税收抵免', '工作税收抵免', '通用抵免', '冬季燃料支付', '生育津贴金额', '丧亲支持支付', '丧偶父母津贴', '监护人津贴', '工伤福利', '收入减少津贴', '退休津贴', '国民保险记录', '国家养老金预测', '养老金报表', '家属养老金', '幸存者养老金', '寡妇养老金', '在职死亡福利', '重大疾病保单', '收入保障保单', '抵押保障保单', '付款保障保险', '分红保单']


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
    for s in ['github account settings page', 'state pension forecast explained',
              'universal credit claim guide', 'public key fingerprint',
              'GitHub账户 设置页面', '国家养老金预测 说明', '通用抵免 申请指南']:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "58"
    out = redact_text(f"github account {V} GitHub账户 {V} state pension {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
