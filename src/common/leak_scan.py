"""明文凭据的正向扫描器（诊断包导出闸 / 发布闸 / 验收脚本共用）。

为什么单独一层、且**不复用** ``redaction.leak_violations``
---------------------------------------------------------
2026-11-08 的泄漏审计里出现过"自检与脱敏共漏"：脱敏正则漏了 ``key``，自检因为
复用同一套特征也跟着漏。这里的规则表是一份独立实现，专门给脱敏链路提供第二意见：

* 诊断包在**写 zip 之前**用它再扫一遍，命中即拒绝导出；
* 发布闸与 ``scripts/acceptance/log_leak_scan.py`` 用同一份规则扫落盘证据；
* 已经脱敏成 ``***REDACTED***`` 的占位符不算命中，但**占位符后面残留的尾巴**
  （``Bearer sk-***REDACTED***abc123``）必须算命中——否则"脱敏不彻底"会被
  占位符骗过去。

纯标准库；形状判定归同目录 scan_value（同为纯标准库），打包单独运行时两文件同拷。
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass

from src.common.scan_value import (
    benign_value,
    count_or_zero,
    hits_clean,
    member_basename,
    omitted_clean,
    single_line,
    text_for_scan,
)

#: 这些取值是"状态词"而不是凭据（``key=configured`` 在日志里大量出现）。
#: 只放明确的非秘密取值；像 ``ABCDEF`` 这种看起来像 Key 的一律保留为命中。
BENIGN_VALUES = frozenset(
    {
        "configured",
        "unconfigured",
        "none",
        "unset",
        "missing",
        "present",
        "required",
        "optional",
        "redacted",
        "masked",
        "hidden",
        "true",
        "false",
        "null",
        "none",
        "mock",
        "test",
        "demo",
        "default",
        "env",
        "file",
        "auto",
        "unknown",
        "not_set",
        "notset",
        "set",
        "yes",
        "no",
        "n/a",
        "disabled",
        "enabled",
        "absent",
        "available",
        "unavailable",
        "已配置",
        "未配置",
        "无",
        "未知",
    }
)


@dataclass(frozen=True)
class Rule:
    """一条正向特征；``value_group`` 非空时，捕获值要再过一遍良性词过滤。"""

    label: str
    pattern: re.Pattern[str]
    value_group: int | None = None


#: 规则顺序即输出顺序。注释里的"为什么"是给后来人看的，别随手删。
RULES: tuple[Rule, ...] = (
    # 脱敏残留：占位符后面还跟着 4 个以上凭据字符，说明只遮了一半。
    Rule(
        "脱敏残留",
        re.compile(r"(?i)\*\*\*REDACTED\*\*\*[A-Za-z0-9._~+=-]{4,}"),
    ),
    # OpenAI / DeepSeek 风格。``sk-***`` 交给"脱敏残留"判断，这里不重复。
    Rule("sk 明文", re.compile(r"(?i)(?<![A-Za-z0-9_])sk-(?!\*\*\*REDACTED\*\*\*)\*{0,3}[A-Za-z0-9_-]{8,}")),
    # 裸 Basic（无 Authorization 头时同样是明文凭据；令牌须像 base64，
    # 含数字或大小写混合或 +/=，避免误伤 "Basic understanding"）。
    Rule(
        "Basic 明文",
        re.compile(
            r"(?i)\bbasic\s+(?!\*\*\*REDACTED\*\*\*)"
            r"(?=[A-Za-z0-9+/=]*\d|[A-Za-z0-9+/=]*[+/=]|"
            r"(?=[A-Za-z0-9+/=]*(?-i:[a-z]))(?=[A-Za-z0-9+/=]*(?-i:[A-Z])))"
            r"[A-Za-z0-9+/]{8,}={0,2}"
        ),
    ),
    # Digest 参数（response 哈希/username/nonce 都是凭据材料）。
    Rule(
        "Digest 明文",
        re.compile(
            r"(?i)\bdigest\s+(?:username|realm|nonce|uri|response|qop|nc|"
            r"cnonce|algorithm|opaque)\s*="
        ),
    ),
    # 裸 Bearer（错误体回显、SDK 异常原文最常见）。
    Rule(
        "Bearer 明文",
        re.compile(r"(?i)\bbearer[\s:]+[\"']?(?!\*\*\*REDACTED\*\*\*)\*{0,3}[A-Za-z0-9._~+/=-]{8,}"),
    ),
    # 带 Authorization 头的完整凭据。
    Rule(
        "Authorization 头",
        re.compile(
            r"(?i)\b(?:authorization|proxy-authorization)\s*:\s*"
            r"(?:basic|bearer|digest|token|api[-_ ]?key|ntlm|negotiate|kerberos|spnego)"
            r"\s+(?!\*\*\*REDACTED\*\*\*)\*{0,3}[A-Za-z0-9._~+/=:-]{6,}"
            r"|\b(?:authorization|proxy-authorization)\s*:\s*"
            r"(?:aws4-hmac-sha256|hawk|oauth)\s+(?!\*\*\*REDACTED\*\*\*)\S"
            r"|\b(?:authorization|proxy-authorization)\s*:\s*"
            r"(?!basic\b|bearer\b|digest\b|token\b|api[-_ ]?key\b)"
            r"[A-Za-z][A-Za-z0-9_-]*\s+(?!\*\*\*REDACTED\*\*\*)"
            r"(?=[^\s]*(?:\d|[._~+/=-])[^\s]{7,}|[^\r\n]*=)\S"
        ),
    ),
    # URL query 里的裸 key（审计 F2 的核心漏点）。
    Rule(
        "?key= 明文",
        re.compile(r"(?i)[?&]key=([^\s&\"']{4,})"),
        value_group=1,
    ),
    # JSON 字段里的裸 key。
    Rule(
        '"key": 明文',
        re.compile(r'(?i)"key"\s*:\s*"([^"]{4,})"'),
        value_group=1,
    ),
    # 形如 key=... 的 KV（日志 / 配置文件）。``?key=``/``&key=`` 由上面的规则接管。
    Rule(
        "key= 明文",
        re.compile(
            r"(?i)(?<![A-Za-z0-9_?&])key\s*=\s*([^\s&,;\"'）)]{4,})"
        ),
        value_group=1,
    ),
    # 带前缀的 key 字段（api_key / access_key / azure_key ...）；
    # 环境赋值 OPENAI_API_KEY=/FOO_KEY= 标签前是分隔符，同样命中，
    # monkey=/hotkey= 标签前是字母，不误伤。
    Rule(
        "带前缀 key 明文",
        re.compile(
            r"(?i)(?<![A-Za-z0-9])(?:api[_-]?key|access[_-]?key|secret[_-]?key|"
            r"azure[_-]?key|subscription[_-]?key|accountkey|sharedaccesskey|"
            r"presharedkey|privatekeyid|clientkeydata|userpassword|"
            r"priv[_-]?key|secret[_-]?id|application[_-]?key|"
            r"clear[_-]?text[_-]?password|rpc[_-]?password|rpc[_-]?auth|"
            r"master[_-]?auth|auth[_-]?pass|cbor[_-]?hex|macaroon|"
            r"x-session|x-honeycomb-team|"
            r"(?:[A-Za-z0-9]+[_-])+key)\b[\"']?\s*(?:=>|::|[=:])\s*[\"']?"
            r"([^\s,;\"'）)}]{4,})"
        ),
        value_group=1,
    ),
    # 常见凭据字段（password/token/secret 家族；值过良性词过滤）。
    Rule(
        "凭据字段明文",
        re.compile(
            r"(?i)(?<![A-Za-z0-9])"
            r"(?:passwords?|passwd|passphrase|pass[_-]?phrase|pwd|"
            r"private[_-]?key(?:[_-]?id)?|preshared[_-]?key|"
            r"shared[_-]?access[_-]?key|client[_-]?key[_-]?data|userpassword|"
            r"x-session|x-honeycomb-team|client[_-]?secret|otp(?:[_-]?code)?|"
            r"totp(?:[_-]?secret)?|pin(?:[_-]?code)?|ssn|"
            r"verification[_-]?code|security[_-]?code|(?:cvv|cvc)2?|"
            r"social[_-]?security(?:[_-]?number)?|"
            r"recovery[ _-]?codes?|backup[ _-]?codes?|auth[_-]?code|backup[_-]?phrase|restore[_-]?phrase|secret[_-]?phrase|login[_-]?code|access[_-]?code|"
            r"code[_-]?verifier|client[_-]?assertion|"
            r"pgpassword|rediscli[_-]?auth|db[_-]?pass|passcode|activation[_-]?code|"
            r"priv[_-]?key|secret[_-]?id|application[_-]?key|"
            r"clear[_-]?text[_-]?password|rpc[_-]?password|rpc[_-]?auth|"
            r"master[_-]?auth|auth[_-]?pass|cbor[_-]?hex|macaroon|"
            r"password[_-]?salt|keytab|saml[_-]?response|seed[_-]?hex|"
            r"pass|auth|seed|psk|hmac|"
            r"signature|snmp[_-]?community|community[_-]?string|"
            r"session[_-]?id|sessionid|phpsessid|jsessionid|connect\.sid|sid|"
            r"api[_-]?keys?|credentials?|"
            r"seed[ _-]?phrase|mnemonic(?:[ _-]?phrase)?|助记词|恢复短语|种子短语|钱包种子|私钥短语|备份短语)"
            r"[\"']?\s*(?:=>|::|[=:]|%3[da]|\\u003[da])\s*(?:[\[{]\s*)?[\"']?([^\s,;\"'）)}]{3,})"
        ),
        value_group=1,
    ),
    Rule(
        "凭据字段明文",
        re.compile(
            r"(?i)(?<![A-Za-z0-9])"
            r"(?:access[_-]?token|refresh[_-]?token|auth[_-]?token|"
            r"id[_-]?token|session[_-]?token|secrets?|token)"
            r"[\"']?\s*(?:=>|[=:])\s*(?:[\[{]\s*)?[\"']?([^\s,;\"'）)}]{8,})"
        ),
        value_group=1,
    ),
    # 驼峰前缀字段（openaiApiKey/myClientSecret/npmAuthToken）。
    Rule(
        "凭据字段明文",
        re.compile(
            r"(?<![A-Za-z0-9])(?-i:[a-z][a-z0-9]*?(?:ApiKey|AccessKey|"
            r"SecretKey|PrivateKey|ClientSecret|AccessToken|RefreshToken|"
            r"AuthToken|SessionToken)"
            r"|(?!has|is|with)[a-z][a-z0-9]*Password|[A-Z]{2,}Password)"
            r"[\"']?\s*(?:=>|[=:])\s*[\"']?([^\s,;\"'）)}]{4,})"
        ),
        value_group=1,
    ),
    # URL 查询凭据（appid/预签名签名/session 等，?key= 已有专规）。
    Rule(
        "查询凭据明文",
        re.compile(
            r"(?i)[?&#;](?:appid|sig|(?:x-(?:amz|goog)-)?signature|auth|code|"
            r"ticket|access|token|session[_-]?id|sid|auth[_-]?code|"
            r"access[_-]?token|id[_-]?token|refresh[_-]?token|dkey)"
            r"\s*=\s*([^\s&#\"']{4,})"
        ),
        value_group=1,
    ),
    # netrc / 空格分隔口令（password <value>，值须像凭据）。
    Rule(
        "凭据字段明文",
        re.compile(
            r"(?i)\b(?:machine\s+\S+\s+login\s+\S+\s+)?(?:password|passwd)\s+(?:is\s+)?"
            r"(?!(?:instructions?|guide|policy|reset|manager|requirements?|"
            r"expir(?:y|ed|es)|length|field|input|box|page|screen|form|"
            r"protection|authentication|recovery|change|update|check|"
            r"validation|strength|history|age|complexity)\b)"
            r"(?=(?:[^\s]*\d|[^\s]{12,}\b))([^\s,;\"'）)}]{4,})"
        ),
        value_group=1,
    ),
    # 中文凭据标签（验证码：/密码是）与 XML 凭据标签。
    Rule(
        "凭据字段明文",
        re.compile(
            # ci49: separator is required -- a prose list
            # (``密钥、令牌或密码``) mentions the fields, it
            # does not disclose a value.
            r"(?:密码|口令|密钥|令牌|凭证|私钥|验证码|动态码|安全码|授权码|邀请码|重置码|校验码|登录码|访问码|激活码|兑换码|确认码|礼品卡|注册码|恢复码|备用码|卡密|凭据|连接字符串|连接串|会话|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码|密令|暗号|暗语|通行证|数字证书|证书|数字签名|签名|生物特征|指纹|人脸|声纹|虹膜|密保问题|安全问题|密匙|秘钥|恢复短语|备份码|密钥对|密钥库|信任库|掌纹|生物识别|授权码|许可码|银行卡号|身份证号|护照号|证件号|防伪码|会员卡号|卡号|密钥文件|证书文件|私钥文件|银行账号|银行卡账号|支付账号|收款账号|账户号|身份证|护照|驾驶证|社保号|医保号|纳税人识别号|统一社会信用代码|银行账户|支付账户|收款账户|账户信息|银行信息|支付信息|证件信息|登录账号|用户账号|公积金账号|开户账号|结算账号|工资账号|营业执照号|组织机构代码|行驶证|开户行|对公账户|私人账户|卡片信息|身份信息|个人信息|联系方式|手机号码|电话号码|邮箱地址|家庭住址|通讯地址|收货地址|会员号|客户号|员工号|学号|工号|车牌号|发动机号|车架号|设备号|序列号|许可证号|病历号|住院号|档案号|信用代码|机构代码|证书号|出生证号|结婚证号|房产证号|不动产权号|订单号|发票号|保单号|理赔号|合同号|运单号|快递单号|物流单号|提单号|箱号|批号|房号|座位号|航班号|车次号|预订号|预约号|交易号|流水号|支付单号|退款单号|工单号|案件号|案号|出生日期|生日|母亲姓名|工资单|工资|薪资|收入|存款余额|账户余额|信用分|征信|经纬度|实时位置|定位信息|车牌|车辆识别号|签证号|工作许可|居留许可|出生证明|结婚证|死亡证明|房产证|土地证|行驶证号|保险单|银行流水|纳税申报|病史|诊断|处方|血型|基因数据|位置历史|浏览历史|搜索历史|聊天记录|通话记录|消息记录|收货人|收件人|紧急联系人|家庭成员|配偶姓名|子女姓名|信用额度|可用额度|贷款金额|房贷金额|年收入|净资产|养老金|退休账户|投资账户|证券账户|存款金额|取款金额|转账金额|汇款金额|付款金额|退款金额|钱包余额|现金余额|积分余额|理赔金额|赔偿金额|遣散费|奖金金额|时薪|月租|押金金额|医疗账单|住院账单|保险费|免赔额|处方编号|患者姓名|患者编号|病历编号|健康记录|疫苗记录|用药清单|治疗方案|心理健康|精神病史|残疾状况|怀孕状况|艾滋病状况|药检结果|基因检测|面部识别|虹膜扫描|政治倾向|宗教信仰|工会会员|投票记录|犯罪记录|逮捕记录|法院记录|离婚判决|抚养协议|赡养费|破产申请|债务金额|信用报告|信用历史|付款历史|购买历史|订单历史|交易历史|登录历史|访问历史|活动历史|使用历史|观看历史|下载历史|背景调查|安全许可|车库密码|员工工牌|门禁卡|蓝牙地址|托管账户|信托基金|年金金额|股票持仓|投资组合|退税金额|失业救济|社保待遇|伤残待遇|退伍军人待遇|医保编号|医疗补助编号|健康计划编号|受益人姓名|最近亲属|化验结果|检查结果|活检结果|过敏清单|免疫记录|牙科记录|治疗笔记|咨询笔记|物质滥用|成瘾史|性健康|生殖健康|生育治疗|流产记录|当前位置|工作地址|私人消息|私信内容|聊天日志|通话日志|短信记录|语音信箱|联系人列表|日记条目|搜索查询|绩效评估|处分记录|离职原因|薪酬记录|薪酬包|股票期权|股权授予|人事档案|员工记录|成绩单|平均绩点|考试成绩|学生档案|成绩报告|诉讼详情|和解协议|认罪协议|缓刑记录|假释记录|限制令|保护令|移民状态|签证状态|公民身份|遣返记录|庇护申请|寄养记录|收养记录|代孕协议|婚前协议|遗嘱文件|遗产计划|授权委托书|生前遗嘱|预先指示|器官捐献状态|献血记录|疫苗接种状态|性病检测结果|生育状况|月经史|睡眠数据|心率数据|步数数据|体重历史|饮食限制|性取向|性别认同|种族背景|部落归属|退伍军人身份|婚姻状况|家庭状况|月度开支|消费习惯|购物习惯|阅读习惯|媒体消费|政治观点|投票历史|捐赠历史|慈善捐款|竞选捐款|账户持有人|持卡人姓名|出生地|血压|胆固醇|贷款余额|信用卡余额|可用余额|当前余额|总余额|期初余额|期末余额|未还余额|广告标识|浏览数据|位置数据|应纳税所得额|雇主名称|工作邮箱|个人邮箱|家庭电话|微信号|QQ号|恢复邮箱|安全答案|父亲姓名|监护人姓名|证人姓名|主管姓名|经理姓名|同事姓名|房东姓名|租客姓名|邻居姓名|朋友姓名|伴侣姓名|丈夫姓名|妻子姓名|儿子姓名|女儿姓名|兄弟姓名|姐妹姓名|祖母姓名|祖父姓名|叔叔姓名|阿姨姓名|表哥姓名|侄子姓名|侄女姓名|储蓄余额|支票余额|欠款金额|最低还款|信用利用率|股票组合|债券持仓|加密货币持仓|比特币余额|以太坊余额|股息收入|租金收入|养老金收入|社保收入|抚养费金额|税款欠款|预扣税额|首付金额|水电费|电费账单|电话费账单|自付上限|住院费用|医疗费用|血糖值|心率值|体重值|听力测试|核磁结果|疫苗接种日期|当前用药|药物剂量|胰岛素剂量|抑郁评分|焦虑评分|成瘾治疗|康复记录|孕检结果|生育检查|基因检测结果|血检结果|尿检结果|癌症分期|艾滋检测|性病检测|预产期|末次月经|出生体重|新生儿筛查|学习成绩|智商分数|学费金额|奖学金金额|工作经历|就业经历|推荐人姓名|背景调查结果|指纹记录|声纹样本|面部扫描|虹膜数据|屏幕使用时间|应用使用记录|网站访问记录|搜索词条|购物清单|收藏清单|保存地址|支付方式|银行卡信息|礼品卡信息|航空里程|酒店积分|返现余额|商店积分|拒付金额|判决金额|留置金额|法拍金额|工资扣押|抚养条款|探视安排|离婚条款|婚前协议条款|遗嘱内容|信托内容|遗产价值|继承金额|受益人指定|医疗指令|收养文件|移民文件|签证申请|绿卡申请|入籍申请|社保卡信息|医保卡信息|保险卡信息|员工工牌号|健身会员|俱乐部会员|工会会费|教会捐赠|政治捐赠|党派归属|约会资料|赌博记录|博彩记录|彩票奖金|饮酒记录|吸烟记录|吸毒记录|大麻使用|阿片使用|账号|密保)"
            r"\s*(?:[=:：＝]|是)\s*[\"']?([^\s,;、\"'）)}]{4,})"
            r"|(?:密码|口令|密钥|令牌|凭证|私钥|助记词|种子短语|钱包种子|私钥短语|备份短语|凭据|连接字符串|连接串|会话|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码|密令|暗号|暗语|通行证|数字证书|证书|数字签名|签名|生物特征|指纹|人脸|声纹|虹膜|密保问题|安全问题|密匙|秘钥|恢复短语|备份码|密钥对|密钥库|信任库|掌纹|生物识别|授权码|许可码|银行卡号|身份证号|护照号|证件号|防伪码|会员卡号|卡号|密钥文件|证书文件|私钥文件|银行账号|银行卡账号|支付账号|收款账号|账户号|身份证|护照|驾驶证|社保号|医保号|纳税人识别号|统一社会信用代码|银行账户|支付账户|收款账户|账户信息|银行信息|支付信息|证件信息|登录账号|用户账号|公积金账号|开户账号|结算账号|工资账号|营业执照号|组织机构代码|行驶证|开户行|对公账户|私人账户|卡片信息|身份信息|个人信息|联系方式|手机号码|电话号码|邮箱地址|家庭住址|通讯地址|收货地址|会员号|客户号|员工号|学号|工号|车牌号|发动机号|车架号|设备号|序列号|许可证号|病历号|住院号|档案号|信用代码|机构代码|证书号|出生证号|结婚证号|房产证号|不动产权号|订单号|发票号|保单号|理赔号|合同号|运单号|快递单号|物流单号|提单号|箱号|批号|房号|座位号|航班号|车次号|预订号|预约号|交易号|流水号|支付单号|退款单号|工单号|案件号|案号|出生日期|生日|母亲姓名|工资单|工资|薪资|收入|存款余额|账户余额|信用分|征信|经纬度|实时位置|定位信息|车牌|车辆识别号|签证号|工作许可|居留许可|出生证明|结婚证|死亡证明|房产证|土地证|行驶证号|保险单|银行流水|纳税申报|病史|诊断|处方|血型|基因数据|位置历史|浏览历史|搜索历史|聊天记录|通话记录|消息记录|收货人|收件人|紧急联系人|家庭成员|配偶姓名|子女姓名|信用额度|可用额度|贷款金额|房贷金额|年收入|净资产|养老金|退休账户|投资账户|证券账户|存款金额|取款金额|转账金额|汇款金额|付款金额|退款金额|钱包余额|现金余额|积分余额|理赔金额|赔偿金额|遣散费|奖金金额|时薪|月租|押金金额|医疗账单|住院账单|保险费|免赔额|处方编号|患者姓名|患者编号|病历编号|健康记录|疫苗记录|用药清单|治疗方案|心理健康|精神病史|残疾状况|怀孕状况|艾滋病状况|药检结果|基因检测|面部识别|虹膜扫描|政治倾向|宗教信仰|工会会员|投票记录|犯罪记录|逮捕记录|法院记录|离婚判决|抚养协议|赡养费|破产申请|债务金额|信用报告|信用历史|付款历史|购买历史|订单历史|交易历史|登录历史|访问历史|活动历史|使用历史|观看历史|下载历史|背景调查|安全许可|车库密码|员工工牌|门禁卡|蓝牙地址|托管账户|信托基金|年金金额|股票持仓|投资组合|退税金额|失业救济|社保待遇|伤残待遇|退伍军人待遇|医保编号|医疗补助编号|健康计划编号|受益人姓名|最近亲属|化验结果|检查结果|活检结果|过敏清单|免疫记录|牙科记录|治疗笔记|咨询笔记|物质滥用|成瘾史|性健康|生殖健康|生育治疗|流产记录|当前位置|工作地址|私人消息|私信内容|聊天日志|通话日志|短信记录|语音信箱|联系人列表|日记条目|搜索查询|绩效评估|处分记录|离职原因|薪酬记录|薪酬包|股票期权|股权授予|人事档案|员工记录|成绩单|平均绩点|考试成绩|学生档案|成绩报告|诉讼详情|和解协议|认罪协议|缓刑记录|假释记录|限制令|保护令|移民状态|签证状态|公民身份|遣返记录|庇护申请|寄养记录|收养记录|代孕协议|婚前协议|遗嘱文件|遗产计划|授权委托书|生前遗嘱|预先指示|器官捐献状态|献血记录|疫苗接种状态|性病检测结果|生育状况|月经史|睡眠数据|心率数据|步数数据|体重历史|饮食限制|性取向|性别认同|种族背景|部落归属|退伍军人身份|婚姻状况|家庭状况|月度开支|消费习惯|购物习惯|阅读习惯|媒体消费|政治观点|投票历史|捐赠历史|慈善捐款|竞选捐款|账户持有人|持卡人姓名|出生地|血压|胆固醇|贷款余额|信用卡余额|可用余额|当前余额|总余额|期初余额|期末余额|未还余额|广告标识|浏览数据|位置数据|应纳税所得额|雇主名称|工作邮箱|个人邮箱|家庭电话|微信号|QQ号|恢复邮箱|安全答案|父亲姓名|监护人姓名|证人姓名|主管姓名|经理姓名|同事姓名|房东姓名|租客姓名|邻居姓名|朋友姓名|伴侣姓名|丈夫姓名|妻子姓名|儿子姓名|女儿姓名|兄弟姓名|姐妹姓名|祖母姓名|祖父姓名|叔叔姓名|阿姨姓名|表哥姓名|侄子姓名|侄女姓名|储蓄余额|支票余额|欠款金额|最低还款|信用利用率|股票组合|债券持仓|加密货币持仓|比特币余额|以太坊余额|股息收入|租金收入|养老金收入|社保收入|抚养费金额|税款欠款|预扣税额|首付金额|水电费|电费账单|电话费账单|自付上限|住院费用|医疗费用|血糖值|心率值|体重值|听力测试|核磁结果|疫苗接种日期|当前用药|药物剂量|胰岛素剂量|抑郁评分|焦虑评分|成瘾治疗|康复记录|孕检结果|生育检查|基因检测结果|血检结果|尿检结果|癌症分期|艾滋检测|性病检测|预产期|末次月经|出生体重|新生儿筛查|学习成绩|智商分数|学费金额|奖学金金额|工作经历|就业经历|推荐人姓名|背景调查结果|指纹记录|声纹样本|面部扫描|虹膜数据|屏幕使用时间|应用使用记录|网站访问记录|搜索词条|购物清单|收藏清单|保存地址|支付方式|银行卡信息|礼品卡信息|航空里程|酒店积分|返现余额|商店积分|拒付金额|判决金额|留置金额|法拍金额|工资扣押|抚养条款|探视安排|离婚条款|婚前协议条款|遗嘱内容|信托内容|遗产价值|继承金额|受益人指定|医疗指令|收养文件|移民文件|签证申请|绿卡申请|入籍申请|社保卡信息|医保卡信息|保险卡信息|员工工牌号|健身会员|俱乐部会员|工会会费|教会捐赠|政治捐赠|党派归属|约会资料|赌博记录|博彩记录|彩票奖金|饮酒记录|吸烟记录|吸毒记录|大麻使用|阿片使用|账号|密保)\s+"
            r"(?=(?:[^\s]*\d|[^\s]{12,}\b))([^\s,;、\"'）)}]{4,})"
        ),
        value_group=1,
    ),
    Rule(
        "凭据字段明文",
        re.compile(
            r"(?i)<(?:password|passwd|api[_-]?key|secret|token|credential|"
            r"private[_-]?key|client[_-]?secret|verification[_-]?code)>"
            r"([^\s<]{4,})<"
        ),
        value_group=1,
    ),
    # URL 里内嵌的用户名:口令。
    Rule(
        "URL userinfo",
        re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^:/\s@]*:(?!\*\*\*REDACTED\*\*\*)[^@/\s]+@"),
    ),
    # 常见托管平台的令牌前缀。
    Rule(
        "厂商前缀令牌",
        re.compile(
            r"\b(?:(?:sk|rk)_(?:live|test)_|hf_|glpat-|gh[pousr]_|xox[baprs]-|"
            r"AIza|npm_|pypi-|github_pat_|ATATT|whsec_|shp(?:at|ss|ca|pa)_|"
            r"sq0(?:atp|csp)-|EAACEdEose0cBA|lin_api_|ntn_|secret_|"
            r"gl(?:rt|dt|soat|cbt|agent)-|do[oprt]_v1_|HRKU-|xprv|"
            r"pplx-|sbp_|tskey-(?:api|auth|client)-|sntrys_eyJ|phx_|"
            r"lsv2_(?:pt|sk)_|pcsk_|fw_|ops_eyJ|"
            r"dckr_pat_|gl(?:sa|c)_|NRAK-|PMAK-|pscale_(?:tkn|pw)_|rnd_"
            r"|xai-|gsk_|r8_|dapi[0-9a-f]{16,}|ya29\.[A-Za-z0-9._-]{4,}|"
            r"sb_secret_|tvly-(?:dev-)?|jina_|csk-|LTAI|AKID|"
            r"pat-(?:na1|eu1|ap1)-|sgp_|bkua_|CCIPAT_)"
            r"[A-Za-z0-9._-]{8,}"
            r"|\b(?:ck|cs)_[0-9a-f]{32,}|\bsq[au]_[0-9a-f]{32,}"
            r"|\bpk_\d{8}[A-Z0-9]{20,}|\bsdk-[A-Za-z0-9]{32,}"
            r"|\bsecret-[A-Za-z0-9]{32,}|\bkey-[0-9a-f]{32}\b"
            r"|\bre_[A-Za-z0-9]{32,}|\bsk_(?:sbox_)?[A-Za-z0-9]{24,}"
            r"|\bSWMTKN-1-[A-Za-z0-9-]{20,}|\bK10[0-9a-f]{64}::(?:server|agent):\S+"
            r"|\btoken-[a-z0-9]{5}:[A-Za-z0-9]{16,}|\bsha256~[A-Za-z0-9._-]{16,}"
            r"|\boy2[A-Za-z0-9]{20,}|\bcio[A-Za-z0-9]{20,}|\brubygems[A-Za-z0-9]{20,}"
            r"|\batlasv1\.[A-Za-z0-9._-]{16,}|\bpul-[A-Za-z0-9]{16,}"
            r"|\b00[A-Za-z0-9_-]{38,}|\bsecret-(?:test|live)-[A-Za-z0-9=_-]{16,}"
            r"|\bdyn_[A-Za-z0-9]{20,}|nvapi-[A-Za-z0-9_-]{16,}"
            r"|nfp_[A-Za-z0-9_-]{16,}|sk_car_[A-Za-z0-9_-]{16,}"
            r"|as-[A-Za-z0-9]{22,}"
            r"|\b[xyzt]prv[A-Za-z0-9]{50,}"
            r"|\bFlyV1\s+fm\d_[A-Za-z0-9_-]{16,}"
            r"|\bfo1_[A-Za-z0-9_-]{16,}"
            r"|\b1/\d{10,}:[0-9a-f]{32}\b"
            r"|\bF[Qw]oGZXIvYXdzE[A-Za-z0-9._~+/=-]{20,}"
            r"|\bAGE-SECRET-KEY-1[A-Z0-9]{20,}"
            r"|\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"
            r"|\bpat[A-Za-z0-9]{14}\.[0-9a-f]{32,}"
            r"|\bdp\.(?:st|pt|sa|scim|audit)\.[A-Za-z0-9._-]{16,}"
            r"|\bhv[sb]\.[A-Za-z0-9._-]{16,}"
            r"|\b[A-Za-z0-9_-]{24,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,}"
            r"|\b1//0[A-Za-z0-9_-]{20,}|\bSK[0-9a-f]{32}\b"
        ),
    ),
    Rule("AWS 访问键", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{12,}")),
    Rule(
        "JWT",
        re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{4,}"),
    ),
    # Cookie 头里的多段凭据（单段可能是普通会话 ID，多段才是"值里还有 KV"）。
    Rule(
        "Cookie 多段",
        re.compile(
            r"(?i)\b(?:set-)?cookie\s*:\s*(?!\s*\*)[^\r\n=]+=[^;\r\n]+;\s*[^=\r\n]+="
        ),
    ),
    # 单段会话 Cookie（theme=dark 这类普通段不算，只认会话形名字）。
    Rule(
        "Cookie 会话段",
        re.compile(
            r"(?i)\b(?:set-)?cookie\s*:\s*[^=\r\n;]*"
            r"(?:session|sid|auth|token|jwt|connect\.sid|phpsessid|jsessionid|"
            r"remember|csrf|xsrf)[^=\r\n;]*=\s*\"?([^\s;\"']{4,})"
        ),
        value_group=1,
    ),
    Rule("私钥块", re.compile(
        r"(?i)-----BEGIN [A-Z0-9 ]*(?:PRIVATE KEY(?: BLOCK)?|NKEY SEED|PGP MESSAGE)-----"
        r"|PuTTY-User-Key-File-\d+:[\s\S]*?Private-Lines:\s*\d+\s+"
        r"(?!\*\*\*REDACTED\*\*\*)[A-Za-z0-9+/=]{20,}|\$ANSIBLE_VAULT;"
        r"|\$(?:argon2(?:id|i|d)\$|2[aby]\$\d{2}\$[./A-Za-z0-9]{53}"
        r"|[156y7]\$(?:rounds=\d+\$)?[^$\s\"']+\$[./A-Za-z0-9]{16,})")),
    # URL 路径键（RPC/Loggly/Sentry DSN）、哈希材料、特殊空格标签。
    Rule(
        "URL 路径键明文",
        re.compile(
            r"(?i)https://[^\s/]*(?:alchemy\.com/v2|infura\.io/v3|"
            r"quiknode\.pro|blastapi\.io|p2pify\.com|getblock\.io|"
            r"nodereal\.io/v1|blockpi\.network/v1/rpc|tenderly\.co|"
            r"conduit\.xyz|thirdweb\.com)/"
            r"(?!\*\*\*REDACTED\*\*\*)[A-Za-z0-9_-]{16,}"
            r"|https://(?:rpc\.ankr\.com|[^\s/]*moralis-nodes\.com)"
            r"/[A-Za-z0-9_-]+/(?!\*\*\*REDACTED\*\*\*)[A-Za-z0-9_-]{16,}"
            r"|https://logs-01\.loggly\.com/inputs/[0-9a-f-]{36}"
            r"|https://(?!\*\*\*REDACTED)[A-Za-z0-9_-]{16,}"
            r"(?::[^@/\s]+)?@[^\s/]*ingest\.sentry\.io"
        ),
    ),
    Rule(
        "口令哈希明文",
        re.compile(
            r":\d+:[0-9a-fA-F]{32}:[0-9a-fA-F]{32}:::|\*[0-9A-F]{40}\b"
            r"|\bmd5[0-9a-f]{32}\b|\$apr1\$[^$\s]+\$[./A-Za-z0-9]{22}"
            r"|\{(?:SHA|SSHA|MD5|CRYPT)\}[A-Za-z0-9+/=]{16,}"
            r"|\$9\$[A-Za-z0-9./+-]{10,}"
            r"|(?i:\bpassword\s+(?:ENC\s+(?!\*\*\*REDACTED)\S+"
            r"|7\s+[0-9A-Fa-f]{4,}))"
            r"|(?i:untrusted comment: (?:minisign|signify) secret key\s*\r?\n?"
            r"RWR[A-Za-z0-9+/=]{16,})"
            r"|(?i:-{4,5} ?BEGIN [A-Z0-9 ]*PRIVATE KEY)"
        ),
    ),
    Rule(
        "凭据字段明文",
        re.compile(
            r"(?i)\b(?:requirepass\s+|unseal[\s_-]?key(?:\s+\d+)?\s*[:=]\s*)"
            r"([^\s,;\"'）)}]{3,})"
        ),
        value_group=1,
    ),
    Rule(
        "凭据字段明文",
        re.compile(r"\bldapsearch\b[^\r\n]*?\s-w\s+([^\s,;\"'）)}]{3,})"),
        value_group=1,
    ),
    Rule(
        "凭据字段明文",
        re.compile(r"(?i:--token\s+[a-z0-9]{6}\.[a-z0-9]{16}\b)"),
    ),
    # 命令形口令（sshpass/curl -u/mysql -p/docker login -p/
    # redis-cli -a/mongosh -p/htpasswd -b）；提示输入/stdin 不误伤。
    Rule("凭据字段明文",
         re.compile(r"(?i)\bsshpass\s+-p\s*([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\b(?:curl|wget)\b[^\r\n]*?\s(?:-u|--user)"
                    r"[=\s]+[^\s:@/]+:([^\s@\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\b(?:mysql|mariadb|mysqldump|mariadb-dump)\b"
                    r"[^\r\n]*?\s-p(?=[^\s-])([^\s,;\"']{4,})"),
         value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\b(?:docker|podman|nerdctl)\s+login\b[^\r\n]*?"
                    r"\s(?:-p|--password)[=\s]+([^\s,;\"']{4,})"),
         value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bredis-cli\b[^\r\n]*?\s(?:-a|--pass)"
                    r"[=\s]+([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\b(?:mongosh|mongo)\b[^\r\n]*?"
                    r"\s(?:-p|--password)[=\s]+([^\s,;\"']{4,})"),
         value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bhtpasswd\s+-b(?![a-z]*n)\w*\s+\S+\s+\S+\s+"
                    r"([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bgpg\b[^\r\n]*?\s--passphrase(?:-fd)?"
                    r"[=\s]+([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bzip\b[^\r\n]*?\s-P\s*([^\s,;\"']{4,})"),
         value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\b(?:7z|7za|rar)\b[^\r\n]*?\s-p"
                    r"([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bopenssl\b[^\r\n]*?\s-pass\s+pass:"
                    r"([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\baws\s+configure\s+set\b[^\r\n]*?"
                    r"\b(?:aws_secret_access_key|aws_session_token)\s+"
                    r"([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\baz\s+login\b[^\r\n]*?\s(?:-p|--password)"
                    r"[=\s]+([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bhtpasswd\s+-(?=[a-z]*n)(?=[a-z]*b)[a-z]+"
                    r"\s+\S+\s+([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bopenssl\s+passwd\s+(?:-salt\s+\S+\s+"
                    r"|-in\s+\S+\s+|-{1,2}[a-z0-9]+\s+"
                    r"|\*\*\*REDACTED\*\*\*\s+)*"
                    r"(?![-\s])(?=[^\s]*\d|[^\s]{12,})"
                    r"([^\s,;\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bConvertTo-SecureString\b[^\r\n]*?"
                    r"\s-String\s+[\"']([^\"']{4,})"), value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\b(?:os\.)?environ\s*\[\s*[\"'][^\"']*"
                    r"(?:password|passwd|token|secret|api[_-]?key|credential)"
                    r"[^\"']*[\"']\s*\]\s*=\s*[\"']([^\"']{4,})"),
         value_group=1),
    Rule("凭据字段明文",
         re.compile(r"(?i)\bprocess\.env\.[A-Za-z0-9_]*"
                    r"(?:PASSWORD|PASSWD|TOKEN|SECRET|API[_-]?KEY|CREDENTIAL)"
                    r"[A-Za-z0-9_]*\s*=\s*[\"']([^\"']{4,})"),
         value_group=1),
    # 标点拆分 sk- 令牌与 BTC WIF 私钥。
    Rule("sk 明文", re.compile(r"\bs[^\w\s]k-[A-Za-z0-9_-]{8,}")),
    Rule("厂商前缀令牌",
         re.compile(r"\b[5KL][1-9A-HJ-NP-Za-km-z]{50,51}\b")),
    # 路径令牌 URL（magic/reset/invite/verify/<token>）。
    Rule("URL 路径键明文", re.compile(
        r"(?i)https?://[^\s/]+/(?:magic[-_]?link|magic|reset[-_]?password|"
        r"password[-_]?reset|reset|invite|invitation|verify[-_]?email|verify|"
        r"confirm(?:ation)?|activat(?:e|ion)|unlock|sign[-_]?in|login|auth)/"
        r"(?!\*\*\*REDACTED\*\*\*)"
        r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}")),
    # SQL PASSWORD/IDENTIFIED BY 与 Redis ACL >口令。
    Rule("凭据字段明文", re.compile(
        r"(?i)\b(?:password\s+|identified\s+by\s+)(['\"])"
        r"(?!\*\*\*REDACTED\*\*\*)[^'\"]+\1"
        r"|\bidentified\s+by\s+(?!\*\*\*REDACTED)\S{4,}"
        r"|\bacl\s+setuser\b[^\r\n]*?\s[><](?!\*\*\*REDACTED)\S{4,}")),
    # 空格/是分隔验证码与 invite/magic code/link 字段。
    Rule("凭据字段明文", re.compile(
        r"(?i)\b(?:verification|security|reset|magic|invite|confirmation|"
        r"one[- ]time|pin|auth|login|access|otp|activation|device|user|pairing|link|setup|enrollment|provisioning|claim|redeem|redemption|promo|discount|secret|entry|door|gate|lock|alarm|safe|vault|bank|card|temporary|temp|signin|sign-in|two-step|step-up|challenge|unlock|verify|email|sms|text|phone|mobile|whatsapp|telegram|mnemonic|response|check|control|safety|rescue|emergency|master|override|bypass|admin|root|superuser|maintenance|service|technician|installer|dealer|factory|engineering|debug|diagnostic)\s+code\s*(?:is\s+|[:=]\s*)?"
        r"(\d{3}[ -]\d{3}\b|"
        r"(?=[A-Za-z0-9]*\d|(?=[A-Za-z0-9]*(?-i:[A-Z]))(?=[A-Za-z0-9]*(?-i:[a-z])))"
        r"[A-Za-z0-9]{4,})"), value_group=1),
    # 中文空格/是分隔验证码（验证码 123456）：与 redaction
    # _SPACE_CODE 中文分支同判，值须含数字，状态词不误伤。
    Rule("凭据字段明文", re.compile(
        r"(?:验证码|动态码|安全码|授权码|邀请码|重置码|校验码|登录码|访问码|激活码|兑换码|确认码|礼品卡|注册码|恢复码|备用码|卡密|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码)\s*(?:是\s*)?"
        r"(?=[A-Za-z0-9]*\d)([A-Za-z0-9]{4,})"), value_group=1),
    Rule("凭据字段明文", re.compile(
        r"(?i)(?<![A-Za-z0-9])(?:invite|magic|reset|confirm(?:ation)?|"
        r"verif(?:y|ication)|unlock|activat(?:e|ion))[_-]?(?:code|link)"
        r"\s*[\"']?\s*[=:]\s*[\"']?([^\s,;\"'）)}]{4,})"), value_group=1),
    Rule("凭据字段明文", re.compile(
        r"(?i)\b(?:x-csrf-?token|x-xsrf-?token)\s*[:=]?\s+"
        r"(?!\*\*\*REDACTED)([A-Za-z0-9._~+/=-]{8,})"), value_group=1),
    Rule("Cookie 会话段", re.compile(
        r"(?i)(?<![A-Za-z0-9_-])session\s*=\s*"
        r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))"
        r"([A-Za-z0-9._~-]{16,})"), value_group=1),
    # 厂商/协议令牌补漏（与 redaction 独立镜像）。
    Rule("厂商前缀令牌", re.compile(
        r"\bGOCSPX-[A-Za-z0-9_-]{16,}|\bATCTT3xFfGN0[A-Za-z0-9._-]{16,}"
        r"|\bAKCp[A-Za-z0-9._-]{20,}|\bphc_[A-Za-z0-9]{16,}"
        r"|\bEAAA[A-Za-z0-9_-]{40,}"
        r"|\baccess_token\$(?:production|sandbox)\$[0-9a-f]{8,}\$[A-Za-z0-9._-]{16,}"
        r"|\b00[A-Za-z0-9]{13,15}![A-Za-z0-9._-]{20,}"
        r"|\bsyt_[A-Za-z0-9_-]{16,}"
        r"|\bnsec1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{20,}"
        r"|\b(?:edsk|spsk|p2sk)[1-9A-HJ-NP-Za-km-z]{40,}"
        r"|\bS[A-Z2-7]{55}\b|\b\d{6}(?:-\d{6}){7}\b"
        r"|\bv[1-4]\.(?:local|public)\.[A-Za-z0-9._~-]{16,}"
        r"|\bvmess://[A-Za-z0-9+/=_-]{20,}"
        r"|\beyJhIjoi[A-Za-z0-9+/=_-]{40,}"
        r"|\bxapp-[A-Za-z0-9-]{10,}")),
    # Webhook/Telegram 路径令牌与代理 URL。
    Rule("URL 路径键明文", re.compile(
        r"(?i)https://hooks\.slack\.com/services/(?!\*\*\*REDACTED)[^\s\"'<>]+"
        r"|https://(?:discord|discordapp)\.com/api/webhooks/\d+/"
        r"(?!\*\*\*REDACTED)[^\s\"'<>]+"
        r"|https://open\.(?:feishu\.cn|larksuite\.com)/open-apis/bot/v2/hook/"
        r"(?!\*\*\*REDACTED)[^\s\"'<>]+"
        r"|https?://[^\s/]+/(?:webhooks?|hook)/"
        r"(?!\*\*\*REDACTED)"
        r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}"
        r"|(?<!\d)\d{8,10}:[A-Za-z0-9_-]{30,}\b"
        r"|\b(?:vless|trojan|hysteria2?)://[^\s@]+@"
        r"|\bss://[A-Za-z0-9+/=_-]{16,}@"
        r"|\btuic://[^\s@]+:[^\s@]+@")),
    # 配置/命令位置口令与空格 token 标签。
    Rule("凭据字段明文", re.compile(
        r"(?i)\b(?:masterauth\s+|sentinel\s+auth-pass\s+"
        r"|snmp-server\s+community\s+|tacacs-server\b[^\r\n]*?\bkey\s+"
        r"|message-digest-key\s+\d+\s+md5\s+|key-string\s+"
        r"|authentication\s+text\s+|psksecret\s+ENC\s+"
        r"|password\s+(?:simple|cipher)\s+|access\s+grant\s*[:=]\s*)"
        r"([^\s,;\"'）)}]{4,})"), value_group=1),
    Rule("凭据字段明文", re.compile(
        r"(?i)\bsnmp-server\s+user\b[^\r\n]*?\bauth\s+(?:sha|md5)\s+"
        r"([^\s,;\"'）)}]{4,})"
        r"|\bpriv\s+(?:aes|des)(?:\s+\d+)?\s+"
        r"(?=[^\s]*\d|[^\s]{12,}\b)([^\s,;\"'）)}]{4,})"),
        value_group=1),
    Rule("凭据字段明文", re.compile(
        r"(?i)\b(?:api(?:\s+|[_-])?token|access(?:\s+|[_-])?token|auth(?:\s+|[_-])?token|"
        r"refresh(?:\s+|[_-])?token|session(?:\s+|[_-])?token|token|api(?:\s+|[_-])?key|"
        r"secret(?:\s+|[_-])?key|private(?:\s+|[_-])?key|access(?:\s+|[_-])?key|"
        r"signing(?:\s+|[_-])?key|encryption(?:\s+|[_-])?key|master(?:\s+|[_-])?key|"
        r"client(?:\s+|[_-])?secret|session(?:\s+|[_-])?id|magic(?:\s+|[_-])?link|"
        r"passphrase|pass\s+phrase|pwd|otp|recovery\s+code|"
        r"backup\s+code|cookie|authorization|credentials?|recovery(?:\s+|[_-])?key|seed(?:\s+|[_-])?phrase|mnemonic(?:\s+phrase)?|wallet\s+seed|private\s+seed|backup\s+phrase|restore\s+phrase|secret\s+phrase|service\s+account\s+key|ssh\s+key|signing\s+secret|shared\s+secret|consumer\s+secret|client\s+key|consumer\s+key|license\s+key|activation\s+key|product\s+key|serial\s+key|decryption\s+key|passcode|pass\s+code|confirm(?:ation)?\s+code|referral\s+code|gift\s+card|voucher\s+code|coupon\s+code|jwt|signature|webhook\s+secret|app\s+secret|api\s+secret|network\s+key|pre-?shared\s+key|psk|two[-\s]factor\s+code|2fa\s+code|mfa\s+code|totp|hotp|authenticator\s+code|account\s+key|storage\s+key|connection\s+string|deploy\s+key|registration(?:\s+|[_-])?code|invitation(?:\s+|[_-])?code|session|csrf|oauth|pin|captcha|seed|wallet|keystore|truststore|activation\s+code|device\s+code|user\s+code|pairing\s+code|link\s+code|setup\s+code|enrollment\s+code|provisioning\s+code|claim\s+code|redeem\s+code|redemption\s+code|promo\s+code|discount\s+code|secret\s+code|entry\s+code|door\s+code|gate\s+code|lock\s+code|alarm\s+code|safe\s+code|vault\s+code|bank\s+code|card\s+code|temporary\s+code|temp\s+code|signin\s+code|sign-in\s+code|two-step\s+code|step-up\s+code|challenge\s+code|unlock\s+code|verify\s+code|email\s+code|sms\s+code|text\s+code|phone\s+code|mobile\s+code|whatsapp\s+code|telegram\s+code|cvv|cvc|recovery\s+phrase|(?:kerberos\s+|service\s+)?ticket|(?:saml\s+|client\s+)?assertion|code\s+verifier|verifier|(?:password\s+)?salt|(?:password\s+)?hash|macaroon|keytab|access\s+pass|pass|mnemonic\s+code|response\s+code|security\s+(?:question|answer)|biometric|fingerprint|face\s+id|voiceprint|certificate|digital\s+signature|nonce|attestation|keypair|key\s+pair|key\s+material|secret\s+material|backup\s+codes|recovery\s+codes|authenticator|cert(?:\s+chain)?|thumbprint|jwk|xprv|chain\s+code|entropy|credentials?\s+files?|secret\s+file|identity\s+file|key\s+file|keyfile|keychain|bitlocker|filevault|veracrypt|machine\s+identity|ssh\s+identity|provisioning\s+profile|service\s+account|(?:login|account|access|connection|server|database|ftp|smtp|payment|bank|card|billing)\s+details|(?:safe|lock|door|vault)\s+combination|combination\s+lock|social\s+security|ssn|passport\s+number|driver'?s?\s+licen[cs]e|tax\s+id|vat\s+number|iban|swift\s+code|routing\s+number|account\s+number|card\s+number|credit\s+card|debit\s+card|payment\s+card|bank\s+account|sort\s+code|gift\s+card\s+number|email\s+details|loyalty\s+card|(?:membership|member|customer|client|employee|student|loyalty|license|permit|registration|serial|insurance)\s+number|(?:account|customer|member|employee|user|client|tenant|subscription|device|hardware|machine|install|installation|activation|patient|national|resident|citizen|voter|employer)\s+id|health\s+insurance|medical\s+record|ein|duns|lei\s+code|swift\s+bic|bic\s+code|branch\s+code|ifsc|bsb|aba\s+number|clabe|cbu|(?:wallet|bitcoin|ethereum)\s+address|seed\s+words|recovery\s+words|screen\s+lock|pattern\s+lock|unlock\s+pattern|yubikey|smart\s+card|sim\s+card|esim|imei|imsi|iccid|mac\s+address|(?:order|invoice|tracking|policy|claim|reference|confirmation|reservation|transaction|parcel|waybill|container|plate|phone|mobile|telephone|case|ticket|seat|flight|room|batch|lot|contract|receipt|voucher|coupon|visa|mileage)\s+number|(?:transaction|payment|invoice|order|shipment|tracking|passport)\s+id|booking\s+reference|frequent\s+flyer|pnr|air\s+waybill|vin|license\s+plate|(?:ip|email|home|mailing|billing|shipping)\s+address|gps\s+coordinates|date\s+of\s+birth|birth\s+date|(?:mother\s+)?maiden\s+name|salary|account\s+balance|credit\s+score|gift\s+card\s+balance|(?:loyalty|reward)\s+points|green\s+card|work\s+permit|residence\s+permit|property\s+deed|land\s+title|vehicle\s+registration|insurance\s+policy|bank\s+statement|tax\s+return|pay\s+stub|payslip|medical\s+history|diagnosis|prescription|blood\s+type|genetic\s+data|dna\s+profile|(?:location|browsing|search|chat|call|message)\s+history|(?:credit\s+limit|available\s+credit|(?:loan|mortgage|pension|deposit|withdrawal|transfer|payment|refund|claim|settlement|bonus|deductible|alimony|debt)\s+amount|annual\s+income|net\s+worth|(?:retirement|investment|brokerage|savings|checking)\s+account|wire\s+transfer|(?:wallet|cash|points)\s+balance|severance\s+pay|hourly\s+wage|monthly\s+rent|security\s+deposit|(?:medical|hospital)\s+bill|insurance\s+premium|prescription\s+number|patient\s+name|medical\s+record\s+number|health\s+record|vaccination\s+record|medication\s+list|treatment\s+plan|mental\s+health|psychiatric\s+history|(?:disability|pregnancy|hiv)\s+status|(?:drug|genetic)\s+test|biometric\s+data|facial\s+recognition|voice\s+print|(?:retina|iris)\s+scan|(?:political|religious)\s+affiliation|union\s+membership|(?:voting|criminal|arrest|court)\s+record|divorce\s+decree|custody\s+agreement|child\s+support|bankruptcy\s+filing|credit\s+(?:report|history)|(?:payment|purchase|order|transaction|login|access|activity|usage|viewing|download)\s+history|background\s+check|security\s+clearance|clearance\s+level|garage\s+code|(?:employee|id|access)\s+badge|bluetooth\s+address|escrow\s+account|trust\s+fund|annuity\s+amount|401k\s+balance|ira\s+balance|stock\s+holdings|portfolio\s+value|tax\s+refund|unemployment\s+benefits|social\s+security\s+benefits|disability\s+benefits|veterans\s+benefits|medicare\s+number|medicaid\s+number|health\s+plan\s+id|beneficiary\s+name|next\s+of\s+kin|emergency\s+contact|spouse\s+name|lab\s+results|biopsy\s+results|allergy\s+list|immunization\s+record|dental\s+record|therapy\s+notes|counseling\s+notes|substance\s+abuse|addiction\s+history|sexual\s+health|reproductive\s+health|fertility\s+treatment|abortion\s+record|current\s+location|live\s+location|workplace\s+address|private\s+messages|direct\s+messages|chat\s+logs|call\s+logs|text\s+messages|voicemail\s+transcript|contacts\s+list|diary\s+entries|journal\s+entries|search\s+queries|performance\s+review|disciplinary\s+record|termination\s+reason|salary\s+history|compensation\s+package|stock\s+options|equity\s+grant|personnel\s+file|employee\s+record|grade\s+point\s+average|test\s+scores|student\s+record|report\s+card|lawsuit\s+details|settlement\s+agreement|plea\s+bargain|probation\s+record|parole\s+record|restraining\s+order|protective\s+order|immigration\s+status|visa\s+status|citizenship\s+status|deportation\s+record|asylum\s+application|foster\s+care\s+record|adoption\s+record|surrogacy\s+agreement|prenuptial\s+agreement|estate\s+plan|power\s+of\s+attorney|living\s+will|advance\s+directive|organ\s+donor\s+status|blood\s+donation\s+record|vaccination\s+status|covid\s+test\s+result|std\s+test\s+result|fertility\s+status|menstrual\s+history|sleep\s+data|heart\s+rate\s+data|step\s+count\s+data|weight\s+history|dietary\s+restrictions|religious\s+beliefs|sexual\s+orientation|gender\s+identity|ethnic\s+origin|racial\s+background|tribal\s+affiliation|veteran\s+status|marital\s+status|family\s+status|household\s+income|monthly\s+expenses|spending\s+habits|shopping\s+habits|political\s+views|voting\s+history|donation\s+history|charitable\s+donations|campaign\s+contributions|account\s+holder\s+name|beneficiary\s+account|student\s+loan\s+balance|mortgage\s+balance|credit\s+card\s+balance|outstanding\s+balance|available\s+balance|current\s+balance|total\s+balance|closing\s+balance|opening\s+balance|blood\s+pressure|cholesterol\s+level|allergy\s+information|medical\s+condition|chronic\s+condition|mental\s+illness|country\s+of\s+birth|city\s+of\s+birth|birthplace|citizenship\s+number|browsing\s+data|location\s+data|gps\s+location|advertising\s+id|idfa|gaid|android\s+id|gross\s+income|net\s+income|taxable\s+income|passport\s+expiry|visa\s+expiry|card\s+holder\s+name|employer\s+name|work\s+email|personal\s+email|home\s+phone|cell\s+phone|whatsapp\s+number|wechat\s+id|qq\s+number|ip\s+history|recovery\s+email|father\s+name|mother\s+name|child\s+name|children\s+names|family\s+members|emergency\s+contact\s+name|next\s+of\s+kin\s+name|nominee\s+name|guardian\s+name|witness\s+name|referee\s+name|supervisor\s+name|manager\s+name|colleague\s+name|roommate\s+name|landlord\s+name|tenant\s+name|neighbor\s+name|friend\s+name|partner\s+name|boyfriend\s+name|girlfriend\s+name|husband\s+name|wife\s+name|son\s+name|daughter\s+name|brother\s+name|sister\s+name|grandmother\s+name|grandfather\s+name|uncle\s+name|aunt\s+name|cousin\s+name|nephew\s+name|niece\s+name|savings\s+balance|checking\s+balance|amount\s+owed|minimum\s+payment|credit\s+utilization|stock\s+portfolio|bond\s+holdings|crypto\s+holdings|bitcoin\s+balance|ethereum\s+balance|dividend\s+income|rental\s+income|pension\s+income|social\s+security\s+income|garnishment\s+amount|tax\s+owed|withholding\s+amount|down\s+payment|escrow\s+balance|utility\s+bill|electric\s+bill|phone\s+bill|copay\s+amount|out\s+of\s+pocket\s+maximum|blood\s+sugar|blood\s+glucose|heart\s+rate|body\s+weight|hearing\s+test|mri\s+results|vaccination\s+date|current\s+medications|medication\s+dosage|insulin\s+dosage|depression\s+score|anxiety\s+score|addiction\s+treatment|rehab\s+record|pregnancy\s+test|fertility\s+results|sperm\s+count|genetic\s+test\s+results|dna\s+results|blood\s+work|urinalysis|cancer\s+stage|hiv\s+test|std\s+test|pregnancy\s+due\s+date|last\s+menstrual\s+period|birth\s+weight|newborn\s+screening|school\s+grades|sat\s+score|iq\s+score|tuition\s+amount|financial\s+aid\s+amount|work\s+history|employment\s+history|reference\s+name|reference\s+phone|background\s+check\s+results|drug\s+test\s+results|fingerprints|palm\s+print|voice\s+sample|face\s+scan|keystroke\s+dynamics|screen\s+time|app\s+usage|website\s+visits|search\s+terms|cart\s+contents|wishlist\s+items|saved\s+addresses|payment\s+methods|bank\s+cards|airline\s+miles|hotel\s+points|cashback\s+balance|store\s+credit|chargeback\s+amount|judgment\s+amount|lien\s+amount|foreclosure\s+amount|wage\s+garnishment|child\s+custody\s+terms|visitation\s+schedule|divorce\s+terms|prenup\s+terms|will\s+contents|trust\s+contents|estate\s+value|inheritance\s+amount|beneficiary\s+designation|healthcare\s+directive|dnr\s+order|sperm\s+donor|egg\s+donor|surrogate\s+record|adoption\s+papers|immigration\s+papers|visa\s+application|green\s+card\s+application|citizenship\s+application|social\s+security\s+card|medicare\s+card|insurance\s+card|employee\s+badge\s+number|gym\s+membership|club\s+membership|union\s+dues|church\s+donations|political\s+donations|campaign\s+donations|party\s+affiliation|dating\s+profile|gambling\s+history|betting\s+history|casino\s+winnings|lottery\s+winnings|alcohol\s+consumption|smoking\s+history|drug\s+use\s+history|cannabis\s+use|opioid\s+use|prescription\s+abuse)|auth|secret|key)(?:\s+(?:is\s+)?|\s*[:=]\s*|\s*[-|]\s+|[])'\"]\s+)"
        r"(?=[A-Za-z0-9._~-]*\d|(?=[A-Za-z0-9._~-]*(?-i:[A-Z]))"
        r"(?=[A-Za-z0-9._~-]*(?-i:[a-z])))"
        r"([A-Za-z0-9._~-]{12,})"), value_group=1),
    Rule("凭据字段明文", re.compile(
        r"(?i)\bencrypt\s*[:=]\s*([A-Za-z0-9+/]{40,}={0,2})"
        r"|\bsecret\s+'([^']{4,})'"), value_group=1),
    # 助记词多词空格形（seed phrase w1 w2 ... w12）：无等号时
    # 通用 kv 只吃第一词，其余词整段残留；6+ 词才算，散文不误伤。
    Rule("凭据字段明文", re.compile(
        r"(?i)(?<![A-Za-z0-9])(?:seed[ _-]?phrase|mnemonic(?:[ _-]?phrase)?|"
        r"助记词|恢复短语|种子短语|钱包种子|私钥短语|备份短语)"
        r"\s+(?!(?:is|should|must|never|stored|explained)\b)"
        r"(?=(?:\S+\s+){5,}\S+)(\S+)"), value_group=1),
    Rule("凭据字段明文", re.compile(
        r"(?i)\brabbitmqctl\s+add_user\s+\S+\s+([^\s,;\"'）)}]{4,})"
        r"|\bmc\s+alias\s+set\s+\S+\s+\S+\s+[^\s,;\"'）)}]{4,}"
        r"\s+([^\s,;\"'）)}]{4,})"
        r"|\betcdctl\s+user\s+add\s+[^\s:]+:([^\s,;\"'）)}]{4,})"
        r"|\bipmitool\b[^\r\n]*?\s-P\s*([^\s,;\"'）)}]{4,})"
        r"|\bunrar\b[^\r\n]*?\s-p([^\s,;\"'）)}]{4,})"
        r"|\bopenssl\s+enc\b[^\r\n]*?\s-k\s+([^\s,;\"'）)}]{4,})"
        r"|\bset\s+password\b[^\r\n]*?=\s*(?:password\s*\(\s*)?'([^']{4,})'"),
        value_group=1),
    # 结构化秘密文件。
    Rule("凭据字段明文", re.compile(
        r"(?im)WIFI:[^\r\n]*?;P:([^;\r\n]{4,})"
        r"|^(?:\*|localhost|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+|"
        r"\d{1,3}(?:\.\d{1,3}){3}):(?:\d{2,5}|\*):[^:\s]+:[^:\s]+:"
        r"([^\s]{4,})$"), value_group=1),
    Rule("私钥块", re.compile(
        r"(?i)-{4,5} ?BEGIN OpenVPN Static key V\d ?-{4,5}"
        r"|==\s*ed25519v1-secret:\s*type0\s*==\r?\n"
        r"(?!\*\*\*REDACTED)[A-Za-z0-9+/=]{20,}"
        r"|\b[0-9a-f]{10}:0:[0-9a-f]{64,}:[0-9a-f]{64,}\b")),
    Rule("凭据字段明文", re.compile(
        r"(?i)<add\s+key=\"[^\"]*(?:password|api[_-]?key|secret|token)"
        r"[^\"]*\"\s+value=\"([^\"]{4,})\""
        r"|\bkey\s*[:=]\s*[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}:"
        r"([A-Za-z0-9_-]{16,})"
        r"|\bsecret[_-]?key\s*[:=]\s*\[(?:\d{1,3},\s*){31,}\d{1,3}\]"),
        value_group=1),
    # base64 标签/前缀（password:/api_key:/token:/secret:/sk-/Bearer）。
    Rule("厂商前缀令牌", re.compile(
        r"\b(?:cGFzc3dvcmQ6|cGFzc3dvcmQ9|YXBpX2tleTo|YXBpX2tleT0|dG9rZW46|"
        r"dG9rZW49|c2VjcmV0Og|c2VjcmV0PQ|c2st|QmVhcmVyIA|"
        r"Y2xpZW50X3NlY3JldDo|Y2xpZW50X3NlY3JldD0)[A-Za-z0-9+/=_-]{4,}")),
)


_CONFUSABLES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i",
    "\u0458": "j", "\u0455": "s", "\u04bb": "h",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K",
    "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P",
    "\u0421": "C", "\u0422": "T", "\u0425": "X",
    "\u03bf": "o", "\u03c1": "p", "\u03bd": "v", "\u03ba": "k",
    "\u03b9": "i", "\u03c7": "x", "\u03b1": "a",
}
_ENCODED = re.compile(
    r"(?<=[A-Za-z])(?:%([0-9A-Fa-f]{2})|&#(\d{1,3});"
    r"|&#[xX]([0-9A-Fa-f]{1,2});|\\u00([0-9A-Fa-f]{2})"
    r"|\\x([0-9A-Fa-f]{2}))(?=[A-Za-z0-9])"
    r"|(?<=[A-Za-z])(?:&#(\d{1,3});|&#[xX]([0-9A-Fa-f]{1,2});)"
    r"|(?<![A-Za-z0-9])(?:%([0-9A-Fa-f]{2})|&#(\d{1,3});"
    r"|&#[xX]([0-9A-Fa-f]{1,2});|\\u00([0-9A-Fa-f]{2})"
    r"|\\x([0-9A-Fa-f]{2}))(?=[A-Za-z]{2,}[\"']?\s*[=:]|[A-Za-z][-_])"
    r"|(?<=[A-Za-z])(?:%([0-9A-Fa-f]{2})|\\u00([0-9A-Fa-f]{2})"
    r"|\\x([0-9A-Fa-f]{2}))(?=[A-Za-z0-9])")
_SPACED_LABEL = re.compile(
    r"(?i)(?<![A-Za-z])(?:"
    + "|".join(r"[\s.\-_/]".join(label) for label in
               ("password", "passwd", "token", "secret", "apikey"))
    + r")(?=\s*[=:])")
_SPACED_CN_LABEL = re.compile(
    r"(?:"
    + "|".join(r"\s".join(label) for label in
               ("密码", "口令", "密钥", "令牌", "验证码", "动态码",
                "安全码", "授权码", "助记词"))
    + r")(?=\s*(?:[=:：＝]|是))")


#: 变体/leet/包裹凭据标签（magic•link/magic密link/p@ssword/[password]/
#: password•）：分隔符、非 ASCII 插入、leet 字母、包裹与尾变体点
#: 此前整段漏遮且自检假干净。只在已知凭据词+赋值符时折回规范形，
#: token_count/password manager 等散文不动。
_CRED_LABEL_CANON = {
    "password": "password", "passwd": "passwd",
    "passphrase": "pass_phrase", "passcode": "passcode",
    "token": "token", "secret": "secret", "apikey": "api_key",
    "accesstoken": "access_token", "refreshtoken": "refresh_token",
    "sessiontoken": "session_token", "authtoken": "auth_token",
    "idtoken": "id_token", "clientsecret": "client_secret",
    "privatekey": "private_key", "verificationcode": "verification_code",
    "securitycode": "security_code", "invitecode": "invite_code",
    "invitelink": "invite_link", "magiclink": "magic_link",
    "magiccode": "magic_code", "resetcode": "reset_code",
    "resetlink": "reset_link", "confirmcode": "confirm_code",
    "confirmationcode": "confirmation_code",
    "activationcode": "activation_code", "onetimecode": "one_time_code",
    "onetimepassword": "one_time_password", "backupcode": "backup_code",
    "backupcodes": "backup_codes", "recoverycode": "recovery_code",
    "recoverycodes": "recovery_codes", "encryptionkey": "encryption_key",
    "signingsecret": "signing_secret", "signingkey": "signing_key",
    "webhooksecret": "webhook_secret", "csrftoken": "csrf_token",
    "xsrftoken": "xsrf_token", "sessionid": "session_id",
    "credential": "credential", "credentials": "credentials",
    "authorization": "authorization", "cookie": "cookie",
    "otp": "otp", "totp": "totp", "pin": "pin",
    "seedphrase": "seed_phrase", "mnemonic": "mnemonic",
    "accesskey": "access_key", "secretkey": "secret_key",
    "sharedsecret": "shared_secret", "appsecret": "app_secret",
    "apisecret": "api_secret", "consumersecret": "consumer_secret",
    "masterkey": "master_key", "rootpassword": "root_password",
    "adminpassword": "admin_password", "dbpassword": "db_password",
    "databaseurl": "database_url", "connectionstring": "connection_string",
    "authcode": "auth_code", "unlockcode": "unlock_code",
    "verifycode": "verify_code", "verificationlink": "verification_link",
}
_CRED_LABEL_VARIANT = re.compile(
    r"(?<![A-Za-z0-9])[\[\(\u00ab\u3010]?("
    r"[A-Za-z0-9@$]{1,32}"
    r"(?:(?:[_\-/\u2022\u00b7\u2044\u29f5\u2982\u2e31\u0589\u0964"
    r"\u2237\u02f8.]|[^\x00-\x7f\s=:：＝]{1,3})[A-Za-z0-9@$]{1,32}){0,3}"
    r")[\]\)\u00bb\u3011\u2022\u00b7\u3002]?"
    r"(?=\s*[\"']?\s*(?:=>|::|[=:：＝]))")
_LEET = {"@": "a", "4": "a", "0": "o", "3": "e", "1": "i",
         "5": "s", "7": "t", "$": "s", "8": "b"}


def _fold_cred_label_variants(text: str) -> str:
    if "=" not in text and ":" not in text and "：" not in text:
        return text

    def repl(m):
        squashed = "".join(
            _LEET.get(c, c) for c in m.group(1).lower()
            if c.isascii() and (c.isalnum() or c in _LEET))
        return _CRED_LABEL_CANON.get(squashed, m.group(0))

    return _CRED_LABEL_VARIANT.sub(repl, text)


def _evasion_view(body: str) -> str:
    """规避视图（独立实现，不复用 redaction）：NFKC 折全角、剥零宽/
    组合标记/bidi 插入、同形字折叠、编码标签解码、空格拆分标签折回。
    只影响扫描判定，不回吐原文。"""
    body = "".join(c for c in body
                   if c not in "\u200b\u200c\u200d\u2060\ufeff"
                               "\u00ad\u034f\u061c\u180e")
    if not body.isascii():
        out = []
        for i, c in enumerate(body):
            o = ord(c)
            invisible = (0xFE00 <= o <= 0xFE0F or 0xE0100 <= o <= 0xE01EF
                         or 0xE0000 <= o <= 0xE007F
                         or o in (0x2028, 0x2029)
                         or 0x202A <= o <= 0x202E or 0x2066 <= o <= 0x2069
                         or unicodedata.category(c).startswith("M"))
            if invisible and out and out[-1].isascii() and out[-1].isalnum() \
                    and i + 1 < len(body) and body[i + 1].isascii() \
                    and body[i + 1].isalnum():
                continue
            folded = _CONFUSABLES.get(c)
            if folded is not None:
                prev = body[i - 1] if i else ""
                nxt = body[i + 1] if i + 1 < len(body) else ""
                if (prev.isascii() and prev.isalpha()) or \
                        (nxt.isascii() and nxt.isalpha()):
                    c = folded
            out.append(c)
        body = "".join(out)
    body = unicodedata.normalize("NFKC", body)
    if any(t in body for t in ("%", "&#", "\\u", "\\x")):
        def repl(m):
            part = next(g for g in m.groups() if g is not None)
            code = int(part) if (m.group(2) or m.group(6)
                                 or m.group(9)) else int(part, 16)
            if 0x30 <= code <= 0x39 or 0x41 <= code <= 0x5A \
                    or 0x61 <= code <= 0x7A or code in (0x3D, 0x3A, 0x2D, 0x5F, 0x2E):
                return chr(code)
            return m.group(0)
        body = _ENCODED.sub(repl, body)
    if any(c in body for c in " .-_/"):
        body = _SPACED_LABEL.sub(
            lambda m: re.sub(r"[\s.\-_/]", "", m.group(0)).lower(), body)
        body = _SPACED_CN_LABEL.sub(
            lambda m: re.sub(r"\s", "", m.group(0)), body)
    body = _fold_cred_label_variants(body)
    return body


def _is_benign(value: str) -> bool:
    """状态词/纯占位符才良性（判定归 scan_value）。"""
    return benign_value(value, BENIGN_VALUES)


def scan_text(text) -> dict[str, int]:
    """扫描一段文本，返回 ``{特征标签: 命中条数}``（无命中返回空 dict）。

    bytes 按 latin-1 扫；None/空读无命中；其余不可扫描形状 fail-closed
    计一处「不可扫描」，导出闸据此拒绝，绝不静默放行。
    """
    if text is None or (type(text) is str and not text) or (
            type(text) is bytes and not text):
        return {}
    body = text_for_scan(text)
    if body is None:
        return {"不可扫描": 1}
    body = _evasion_view(body)
    hits: dict[str, int] = {}
    for rule in RULES:
        count = 0
        for match in rule.pattern.finditer(body):
            if rule.value_group is not None:
                value = match.group(rule.value_group) or next(
                    (g for g in match.groups() if g), "")
                if _is_benign(value):
                    continue
            count += 1
        if count:
            hits[rule.label] = hits.get(rule.label, 0) + count
    return hits


def total_hits(hits) -> int:
    return sum(hits_clean(hits).values())


def format_hits(hits: dict[str, int]) -> str:
    """把命中字典压成一行可写进日志/文案的文本（不含任何明文值）。"""
    return "、".join(f"{label}={count}" for label, count in hits_clean(hits).items())


#: 降级导出时写进包内的剔除清单文件名（网关与桌面共用同一名字）。
OMITTED_MEMBERS_NAME = "REDACTED-MEMBERS.txt"

#: 包内的规则命中分布：只写「哪条规则在哪个文件上命中几次」，不含任何命中内容。
#: 支持人员据此判断是用户数据的问题，还是我们的扫描规则误判。
SCAN_RULE_HIT_NAME = "scan_rule_hit.json"

#: 内部审计事件名：诊断包因扫描规则命中而**整体**拒绝导出。
BLOCKED_EVENT = "diagnostic.bundle.blocked"

#: 审计事件写内部日志（jarvis.log / error.log），不返回给用户、不进诊断包。
audit_log = logging.getLogger("jarvis.audit")

#: 包内日志成员的重命名表：避免把 "error" 这类词直接摆到用户面前，
#: 让人误以为软件坏了。本机源文件名不变（仍是 ``error.log``），只改压缩包里的成员名。
LOG_MEMBER_ALIASES = {"error.log": "issue.log"}

#: README 里的改名映射：用户手上叫 ``error.log``，包里叫 ``issue.log.txt``，
#: 支持人员点名要文件时两边必须对得上。
LOG_MEMBER_ALIAS_NOTE = (
    "logs/issue.log.txt 就是数据目录下 error.log 的尾部"
    "（包内改名，避免“error”字样）。"
)


def log_member_name(name) -> str:
    """包内日志基名（error.log → issue.log）；路径只取基名，垃圾读 unnamed.log。"""
    base = member_basename(name)
    return LOG_MEMBER_ALIASES.get(base.lower(), base)


def log_bundle_blocked(source: str, omitted, *, hits=None) -> None:
    """写一条**内部**审计事件：只记成员名、规则名与条数，不记任何命中内容。

    ``source`` 是导出路径（``gateway`` / ``desktop``）；``hits`` 用于「说明文件
    自己命中」这类 ``omitted`` 为空但已知规则的兜底分支。
    """
    items = omitted_clean(omitted)
    merged: dict[str, int] = hits_clean(hits)
    for item in items:
        for label, count in item["hits"].items():
            merged[label] = merged.get(label, 0) + count
    audit_log.error(
        "evt=%s source=%s files=%s rules=%s",
        BLOCKED_EVENT,
        single_line(source, 64) or "-",
        ",".join(item["name"] for item in items) or "-",
        format_hits(merged) or "-",
    )


def scan_rule_hit_report(omitted) -> dict:
    """``scan_rule_hit.json`` 的内容：规则 × 文件 × 次数，不含任何命中内容。"""
    items = omitted_clean(omitted)
    return {
        "schema": 1,
        "note": "只记录哪条规则在哪个文件上命中几次，不含任何命中内容。",
        "total_omitted": len(items),
        "hits": [
            {"file": item["name"], "rules": item["hits"], "total": item["total"]}
            for item in items
        ],
    }


def completeness_line(included: int, omitted: int) -> str:
    """README 里那句「本次包含 N 个文件，未包含 M 个」——N+M 就是计划收集总数。"""
    included, omitted = count_or_zero(included), count_or_zero(omitted)
    if omitted:
        return (
            f"本次包含 {included} 个文件，未包含 {omitted} 个"
            "（仍含明文凭据，已在导出前剔除；原始文件仍留在你的电脑上）。"
        )
    return f"本次包含 {included} 个文件，未包含 0 个（计划收集的文件全部包含）。"


def omitted_note(omitted, *, log_prefix: str = "logs/") -> str:
    """包首页那句"少了几个文件"的说明（网关 README / 桌面 README 共用）。

    ``omitted`` 的每一项至少要有 ``name``；有 ``total`` 时只用于清单，不进这句话。
    """
    items = omitted_clean(omitted)
    log_count = sum(1 for item in items if item["name"].startswith(single_line(log_prefix, 64)))
    if log_count == len(items):
        return (
            f"为保护你的密钥，{len(items)} 个日志文件未包含"
            "（仍含明文凭据，已在导出前剔除）。"
        )
    return (
        f"为保护你的密钥，{len(items)} 个文件未包含"
        f"（其中日志 {log_count} 个；其余仍含明文凭据，已在导出前剔除）。"
    )


def omitted_members_text(omitted) -> str:
    """被剔除成员清单：只有文件名与命中条数，**不写任何命中内容**。"""
    items = omitted_clean(omitted)
    lines = [
        "REDACTED-MEMBERS — 因含明文凭据而未包含的文件",
        "================================================",
        "",
        "导出前扫描发现下列成员仍含明文凭据（例如脱敏只遮了一半的 Key）。",
        "为了保护你的密钥，它们没有进入本压缩包；原始文件仍留在你的电脑上。",
        "",
    ]
    for item in items:
        name = item["name"]
        total = item["total"]
        detail = format_hits(item["hits"])
        lines.append(f"- {name}：命中 {total} 处（{detail or '疑似密钥'}）")
    lines.append("")
    lines.append(
        "下一步：先退出贾维斯，把数据目录 logs 下的日志改名备份——"
        "jarvis.log、error.log、desktop-gateway.log 都改，"
        "例如把 .log 改成 .log.bak-日期（jarvis.log 变成 jarvis.log.bak-20261108）；"
        "不要直接删除，这些日志是排查证据。"
        "轮转文件（.log.1）建议一起改名：网关导出不收它，桌面导出会收。"
    )
    return "\n".join(lines) + "\n"


def omitted_readme(
    readme: str,
    omitted,
    *,
    marker: str,
    log_prefix: str = "logs/",
    member_name: str = OMITTED_MEMBERS_NAME,
) -> str:
    """把剔除说明插到 README 的 ``marker`` 之前；找不到 marker 时追加到末尾。"""
    items = omitted_clean(omitted)
    if not items:
        return readme
    member = member_basename(member_name)
    note = (
        omitted_note(items, log_prefix=log_prefix)
        + f"清单见 {member}。"
        + f"\n{member} 只是一份文本清单（不是病毒或损坏文件），用记事本打开即可。"
    )
    if type(readme) is str and type(marker) is str and marker and marker in readme:
        return readme.replace(marker, f"{note}\n\n{marker}", 1)
    base = readme if type(readme) is str else ""
    return f"{base}\n\n{note}\n"


__all__ = [
    "BENIGN_VALUES",
    "BLOCKED_EVENT",
    "LOG_MEMBER_ALIASES",
    "LOG_MEMBER_ALIAS_NOTE",
    "OMITTED_MEMBERS_NAME",
    "RULES",
    "Rule",
    "SCAN_RULE_HIT_NAME",
    "audit_log",
    "completeness_line",
    "format_hits",
    "log_bundle_blocked",
    "log_member_name",
    "omitted_members_text",
    "omitted_note",
    "omitted_readme",
    "scan_rule_hit_report",
    "scan_text",
    "total_hits",
]
