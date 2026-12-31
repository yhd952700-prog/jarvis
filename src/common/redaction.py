"""诊断包与日志共用的文本脱敏 + 独立的自检谓词。

为什么自检不复用脱敏规则
------------------------
如果脱敏漏了一类，拿同一套规则去"自检"必然一起漏。所以这里刻意分成两层：

* :func:`redact_text` —— 把已知敏感形态替换成占位符，尽量保留可读性；
* :func:`leak_violations` —— 一份**独立编写**的泄漏特征清单，正向判断"文本里
  是否还有不该出现的东西"。诊断包只在后者为空时才允许落盘。

覆盖的泄漏类别（脱敏与自检各自实现一遍）：

* 路径里的用户名（``C:\\Users\\张三`` / ``/home/zhangsan`` / ``/root``）；
* 环境变量名（``JARVIS_*`` / ``APP_ENV`` / ``AI_*`` / 全大写三段式常量名）；
* 脚本与安装路径（``scripts/`` / ``packaging/`` / ``installer/`` /
  ``Program Files`` / 仓库名）；
* 层级字段（``parent_id`` / ``root_id`` / ``depth`` / ``ancestor``）；
* 密钥与令牌（PEM、``sk-``、``AIza``、``gsk_``、``ghp_``、``xox?-``、``AKIA``、
  JWT、``Authorization: Basic/Bearer``、URL userinfo、``key=value`` 形式的
  口令 / 恢复码 / 通行短语）；
* 邮箱地址（``name@example.com``）。
"""
from __future__ import annotations

import getpass
import hashlib
import os
import contextlib
import re
import threading
import unicodedata
from typing import Any, Dict, List, Tuple

#: 占位符变更或规则扩展时递增；诊断包的 manifest 会记录它。
#: v5（0.4.6）：补 Grok ``xai-`` 与 Anthropic ``sk-ant-``（之前只有通用
#: ``sk-`` 规则兜底；显式列出后自检与脱敏各自独立覆盖，漏一类能被发现）。
#: v6（2026-12-25）：邮箱 local-part 扩到 RFC 5322 dot-atom/atext 全集
#: （``{@A.AC``、``{user}@example.com`` 等花括号形态此前漏脱敏，
#: hypothesis 属性测扩面复现）；升版触发旧日志按新规则重扫一轮。
#: v7（2026-12-25）：邮箱 local-part 点异常形态（首点/尾点/连点/全点，
#: 如 ``.@0.aa``、``a.@b.aa``）此前整串漏脱敏或残留点段，CI shard9
#: property 复现；脱敏与自检两层同扩，升版触发旧日志重扫一轮。
#: v8（2026-12-26 leak-check）：独立 Basic/Digest 凭据、无 END/小写私钥块、
#: 间隔手机号此前漏脱敏（自检/扫描闸亦有漏判）；升版触发旧日志重扫一轮。
#: v9（2026-12-26 redaction-check）：占位符前缀夹带真秘密自检假干净、
#: Azure AccountKey/中文凭据标签/全角分隔符/webhook/Telegram 漏脱敏、
#: redact_secrets set 与键名骑行、日志 /etc 等绝对路径、港号/间隔身份证；
#: 升版触发旧日志按新规则重扫一轮。
#: v10（2026-12-26 pii-check）：0086/点分隔/全角数字手机号、身份证
#: 6-4-4-4 分组、点分隔银行卡、IBAN（mod-97 验证）、标注护照/地址、
#: pii_violations 补邮箱/护照/地址、结构化数值与 bytes/tuple/float 键；
#: 升版触发旧日志按新规则重扫一轮。
#: v11（2026-12-26 iban-check）：小写/连字符/点/制表分隔/全角字母
#: IBAN 此前三面（日志/屏幕/知识）全漏或只遮中段；标注 IBAN 与
#: 结构化 iban 字段不遮。IBAN 判定收归本模块唯一权威，三面共用；
#: 升版触发旧日志按新规则重扫一轮。
#: v12（2026-12-26 ocr-check）：OCR 跨行拆分敏感串此前逐行遮蔽全漏
#: （标签/值分行、卡号/身份证/IBAN 分行、地址折行、邮箱 @ 分行）；
#: 身份证/银行卡/标注 IBAN/护照分隔符扩到换行，标注地址认折行续行，
#: 邮箱认 @ 与域名点两侧空白；升版触发旧日志按新规则重扫一轮。
#: v13（2026-12-27 leak-check-b）：SendGrid/Shopify/Square/Facebook/
#: Google refresh/Twilio 厂商令牌、PGP 私钥块、空用户 URL 口令、
#: Bearer 无空格与 Authorization ApiKey 方案此前三面全漏；
#: 升版触发旧日志按新规则重扫一轮。
#: v14（2026-12-27 redaction-check）：Linear/Notion/Airtable/Doppler/
#: Vault/GitLab runner/DigitalOcean/Heroku/Discord bot/xprv 厂商令牌、
#: 标注 otp/pin/totp/seed phrase/mnemonic/SSN、%3D 与 \u003d 编码
#: 分隔符、全角字母与零宽字符规避此前三面全漏；evil 子类钩子崩且
#: secret 外抛。升版触发旧日志按新规则重扫一轮。
#: v15（2026-12-27 pii-check）：座机/括号区号/国际电话、SSN 无冒号
#: 标注、车牌/通行证/港澳证件/医保社保公积金/生日/微信 QQ/GPS/VIN/
#: 标注姓名、强形状中文地址、[at] 混淆邮箱此前日志/知识两面全漏；
#: 升版触发旧日志按新规则重扫一轮。
#: v16（2026-12-27 redaction-check 续批）：带前缀环境凭据赋值
#: （OPENAI_API_KEY=/DATABASE_PASSWORD=/MY_TOKEN=）、fragment 令牌、
#: 验证码/verification_code/XML 凭据标签/password =>、Perplexity/
#: Supabase/Tailscale/age/Sentry/PostHog/LangSmith/Pinecone/Fireworks/
#: 1Password 厂商令牌、软连字符等隐形格式字符规避此前三面全漏；
#: 巨 int 崩指纹/PII 对象、结构广度无界、长数字串邮箱正则灾难回溯。
#: 升版触发旧日志按新规则重扫一轮。
#: v17（2026-12-27 leak-check-c）：Authorization NTLM/Negotiate/AWS4/
#: Hawk/OAuth 方案与预签名 Signature/appid、复数/驼峰前缀/拼接环境名/
#: 短标签（pass/auth/seed/psk/otp/pin/session id）凭据字段、netrc 空格
#: 口令、单段会话 Cookie、PuTTY/Ansible Vault/crypt 口令哈希/NKEY seed
#: 私钥材料、Docker/Grafana/NewRelic/Postman 等厂商令牌此前三面全漏；
#: Basic 大小写判定被 (?i) 废掉误伤普通句子。升版触发旧日志重扫一轮。
#: v18（2026-12-27 pii-check-c）：异形 Unicode 数字/全角 ＠．/零宽插入
#: 电话身份证、_ / 分隔电话身份证银行卡、标注银行卡/身份证笔误值/
#: 15 位旧身份证/手机号是/SSN 连写/微信号是/经纬度分开标注/邮编/
#: IMEI/英文车牌/MAC、英文姓名/英文月生日/美式街道地址、驼峰字段名
#: （phoneNumber/fullName 等）与 86 前缀数值手机号此前全漏；零宽剥离
#: 还会把插入规避的号码还原成明文落盘。升版触发旧日志重扫一轮。
#: v19（2026-12-27 redaction-check-d）：同形字标签（西里尔/希腊字母
#: 冒充 password/api_key/token）、组合标记/tag/变体选择符/Zl/bidi
#: 插入标签、百分号/HTML 实体/JSON 转义编码标签与分隔符、YAML 块
#: 标量多行凭据值、pass word 分写此前三面全漏且自检假干净；
#: 升版触发旧日志按新规则重扫一轮。
#: v21（2026-12-27 pii-check-d）：台湾身份证/英文 plate·分隔/联系人是·
#: 收件人空格/客户姓名/负责人姓名/加密钱包/度分秒坐标/lat-lng 分写/
#: 美式括号电话/00 国际前缀/学号工号员工编号军官证号此前漏遮且自检
#: 假干净；升版触发旧日志按新规则重扫一轮。
#: v23（2026-12-28 leak-check-f）：编码首字母/空格拆分凭据标签、
#: 标点拆分 sk- 令牌、命令形口令（sshpass/curl -u/mysql -p/
#: docker login -p/redis-cli -a/mongosh -p/htpasswd -b）、
#: seed phrase/backup codes 空格标签、minisign 短体、BTC WIF
#: 此前三面漏遮且自检/导出闸假干净；升版触发旧日志重扫一轮。
#: v24（2026-12-28 redaction-check-g）：分隔符拆分标签
#: （p.a.s.s.w.o.r.d=/p-a-s-s-...）、命令形口令（gpg --passphrase/
#: zip -P/7z -p/openssl -pass pass:/ConvertTo-SecureString）、
#: environ 括号赋值、passcode/activation_code/password_salt/keytab/
#: SAMLResponse/seed_hex 标签、中文助记词/恢复短语/授权码与空格
#: 拆分中文标签、Fly fo1_ 令牌、PGP MESSAGE 块此前三面漏遮且
#: 自检假干净；升版触发旧日志按新规则重扫一轮。
#: v22（2026-12-28 pii-check-e）：澳门/居住/残疾/教师/律师/不动产/
#: 保单/贷款/病历/序列号/SIM/指纹等标注证件号、统一社会信用代码/
#: 纳税人识别号、抖音/小红书/微信支付/QQ号码/ENS/Plus Code、车牌
#: 空格形、括号区号座机、中文数字电话身份证生日、姓名拼音/英文名、
#: 空格邮箱、工资年薪/诊断/血型/身高体重/婚姻/民族/宗教/政治面貌/
#: 开户行/卡片有效期此前漏遮且自检假干净；升版触发旧日志重扫一轮。
#: v26（2026-12-28 pii-check-g）：学生/毕业/学位/优待/老年/残疾人/
#: 土地/林权/船员/飞行员/发动机/永居/绿卡/门诊/体检/虹膜声纹步态/
#: magic/reset/invite/verify 路径令牌、SQL PASSWORD/IDENTIFIED BY、
#: Redis ACL >口令、引号 Bearer、空格验证码、invite_code/magic_link、
#: X-CSRFToken/session 裸段、nvapi/nfp/as/sk_car 厂商前缀、百分/转义/
#: base64 标签规避此前漏遮且自检假干净；升版触发旧日志重扫一轮。
#: 快递运单/证券股票基金期货/合同理赔/会员/序列设备终端标注值，
#: 支付宝收款付款与平台账号用户名、户籍现居住/户名收款人/学校班级
#: 工作单位、欠款逾期失信资产奖金股权/吸毒服刑前科案底/生育哺乳
#: 性别年龄/党派入党婚姻状态，英文 national insurance/tax/routing/
#: sort/visa/green card/student/employee/medical/policy/claim/
#: maiden name/place of birth/card expiry，艾特点邮箱、幺洞中文数字
#: 电话此前漏遮且自检假干净；升版触发旧日志重扫一轮。
#: v30（2026-12-28 pii-check-i）：报名/献血/出生医学证明/户口本户号/
#: 无犯罪/征信报告/水电燃气表/物业停车/无人机/烟草医疗器械药品食品
#: 排污取水探矿施工预售网签/银行交易流水单号、家属姓名/籍贯曾用名/
#: 鞋码三围近视手术疫苗掌纹笔迹/花呗借呗信用分、门锁保险柜密码自检，
#: 英文出生结婚死亡归化外侨保险箱/报警门禁车库储物柜/常旅客酒店
#: 图书馆健身工会/税务留置 VA 军役背景调查/401k IRA 健康储蓄药房
#: 忠诚征兵收养信托驾照车辆登记车牌社保健康卡学贷房贷支票储蓄
#: 经纪退休账号、性取向性别认同孕期心理 HIV 基因生物识别 DNA
#: 安全审查信用分此前漏遮且自检假干净；升版触发旧日志重扫一轮。
#: v31（2026-12-28 redaction-check-j）：变体/leet/包裹凭据标签
#: （magic•link/magic密link/p@ssword/[password]/password•）与
#: aws configure set 空格值、az login -p、htpasswd -nb、
#: openssl passwd 位置口令此前三面漏遮且自检假干净；
#: 升版触发旧日志按新规则重扫一轮。
#: v32（2026-12-30 vault-security cluster9）：连写/下划线/
#: 连字符凭据标签空格值（api_key/apikey/secret-key/apiKey
#: <v>）、单词标签（passphrase/pwd/otp/cookie/
#: authorization/credential <v>）、中文令牌/凭证空格值
#: 此前三面漏遮且自检假干净；升版触发旧日志重扫一轮。
#: v33（2026-12-30 vault-security cluster10）：recovery key/
#: seed phrase/mnemonic 多词空格形、phrase/code/key/secret
#: 标签族空格值、pin/auth/login/access/otp code 与中文
#: 校验/登录/访问/激活码、助记词/种子短语中文标签此前
#: 三面漏遮且自检假干净；升版触发旧日志重扫一轮。
#: v34（2026-12-30 vault-security cluster11）：空格值标签余族
#: （auth/secret/key/passcode/jwt/signature/psk/totp/gift card/
#: connection string 等 kv 形早已是凭据、空格形漏遮）与中文
#: 兑换码/确认码/礼品卡此前三面漏遮且自检假干净；升版重扫。
#: v35（2026-12-30 vault-security cluster12）：session/csrf/
#: oauth/pin/captcha/registration code/invitation code/seed/
#: wallet/keystore/truststore 空格值与中文注册码/恢复码/
#: 备用码/卡密/凭据/连接串/会话此前三面漏遮且自检假干净；
#: 升版触发旧日志按新规则重扫一轮。
#: v36（2026-12-30 vault-security cluster13）：code 标签族余部
#: （activation/device/user/pairing/link/setup/enrollment/
#: provisioning/claim/redeem/redemption/promo/discount/secret/
#: entry/door/gate/lock/alarm/safe/vault/bank/card/temporary/
#: temp/signin/sign-in/two-step/step-up/challenge/unlock/verify/
#: email/sms/text/phone/mobile/whatsapp/telegram code）、cvv/cvc、
#: recovery phrase 与中文通行码/门禁码/配对码/设备码/用户码/
#: 礼品码/优惠码/临时码/一次性码/短信码/邮箱码/手机码/密令/
#: 暗号/暗语/通行证/密保此前三面漏遮且自检假干净；升版重扫。
REDACTION_VERSION = "45"

REDACTED = "***REDACTED***"
USER_PLACEHOLDER = "<用户>"
ENV_PLACEHOLDER = "<环境变量>"
PATH_PLACEHOLDER = "<程序文件>"
APP_PLACEHOLDER = "<程序目录>"
HIERARCHY_PLACEHOLDER = "<层级字段>"
EMAIL_PLACEHOLDER = "<邮箱>"


def _text_or_none(value) -> str | None:
    """文本形状判定：str 原样、bytes 解码、其余读 None（绝不 str() 化 repr）。

    list/dict 里藏着的秘密被 str() 化后既可能残留、又会把结构伪装成文本；
    脱敏方向读空、自检方向读「不可扫描」，两边都 fail-closed。
    """
    if type(value) is str:
        return value
    if type(value) in (bytes, bytearray):
        return bytes(value).decode("utf-8", "replace")
    if isinstance(value, os.PathLike):
        try:
            path = os.fspath(value)
        except Exception:  # noqa: BLE001 - evil __fspath__ 钩子不跑出原文
            return None
        return path if type(path) is str else None
    return None


#: 规避视图归一：零宽字符剥离、全角字母/数字/等号/冒号折半角。
#: 只影响脱敏/自检判定，良性全角英文折半角可接受（PII 层同口径）。
_EVASION_TABLE = {0xFF10 + i: str(i) for i in range(10)}
_EVASION_TABLE.update({0xFF21 + i: chr(0x41 + i) for i in range(26)})
_EVASION_TABLE.update({0xFF41 + i: chr(0x61 + i) for i in range(26)})
_EVASION_TABLE[0xFF1D] = "="
_EVASION_TABLE[0xFF1A] = ":"
_EVASION_TABLE.update({0xFF20: "@", 0xFF0E: ".", 0xFF3F: "_",
                       0xFF0F: "/", 0xFF0D: "-", 0xFF08: "(", 0xFF09: ")"})
_ZERO_WIDTH = "\u200b\u200c\u200d\u2060\ufeff\u00ad\u034f\u061c\u180e"

#: 同形字折叠：西里尔/希腊字母冒充拉丁字母拼凭据标签
#: （pаssword/api_kеy/tοken）。只在与 ASCII 字母相邻时折，
#: 纯俄文/希腊文词不动。
_CONFUSABLES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i",
    "\u0458": "j", "\u0455": "s", "\u04bb": "h",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K",
    "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P",
    "\u0421": "C", "\u0422": "T", "\u0425": "X",
    "\u03bf": "o", "\u03c1": "p", "\u03bd": "v", "\u03ba": "k",
    "\u03b9": "i", "\u03c7": "x", "\u03b1": "a",
    "\u0391": "A", "\u0392": "B", "\u0395": "E", "\u0397": "H",
    "\u0399": "I", "\u039a": "K", "\u039c": "M", "\u039d": "N",
    "\u039f": "O", "\u03a1": "P", "\u03a4": "T", "\u03a7": "X",
    "\u0396": "Z",
}


def _fold_confusables(text: str) -> str:
    if text.isascii() or not any(c in _CONFUSABLES for c in text):
        return text
    chars = list(text)
    for i, c in enumerate(chars):
        folded = _CONFUSABLES.get(c)
        if folded is None:
            continue
        prev = chars[i - 1] if i else ""
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if (prev.isascii() and prev.isalpha()) or \
                (nxt.isascii() and nxt.isalpha()):
            chars[i] = folded
    return "".join(chars)


def _is_invisible_insertion(c: str) -> bool:
    """标签内插入规避字符：组合标记/tag/变体选择符/Zl/Zp/bidi 控制。"""
    o = ord(c)
    return (
        0xFE00 <= o <= 0xFE0F or 0xE0100 <= o <= 0xE01EF
        or 0xE0000 <= o <= 0xE007F or o in (0x2028, 0x2029)
        or 0x202A <= o <= 0x202E or 0x2066 <= o <= 0x2069
        or unicodedata.category(c).startswith("M")
    )


def _strip_invisible_insertions(text: str) -> str:
    # 只剥 ASCII 字母数字之间的插入（凭据标签/令牌内规避），
    # 不动 emoji 变体选择符、词尾重音等正常呈现。
    if text.isascii() or not any(_is_invisible_insertion(c) for c in text):
        return text
    out = []
    for i, c in enumerate(text):
        if _is_invisible_insertion(c) and out \
                and out[-1].isascii() and out[-1].isalnum() \
                and i + 1 < len(text) and text[i + 1].isascii() \
                and text[i + 1].isalnum():
            continue
        out.append(c)
    return "".join(out)


#: 编码标签/分隔符解码：pass%77ord、pass&#119;ord、password&#61;、
#: pass\u0077ord、pass\x77ord。只解 ASCII 字母数字与 =: 且与字母
#: 相邻，%20/&#169;/孤立转义等正常文本不动。
_ENCODED_LETTER = re.compile(
    r"(?<=[A-Za-z])(?:%([0-9A-Fa-f]{2})|&#(\d{1,3});|&#[xX]([0-9A-Fa-f]{1,2});"
    r"|\\u00([0-9A-Fa-f]{2})|\\x([0-9A-Fa-f]{2}))(?=[A-Za-z0-9])"
    r"|(?<=[A-Za-z])(?:&#(\d{1,3});|&#[xX]([0-9A-Fa-f]{1,2});)"
    # 首字母编码（&#112;assword=/%70assword=/\u0070assword=）：前面无
    # 字母可锚，只在后面跟字母串+赋值分隔符时解，&#112;aragraph 不动。
    r"|(?<![A-Za-z0-9])(?:%([0-9A-Fa-f]{2})|&#(\d{1,3});"
    r"|&#[xX]([0-9A-Fa-f]{1,2});|\\u00([0-9A-Fa-f]{2})"
    r"|\\x([0-9A-Fa-f]{2}))(?=[A-Za-z]{2,}[\"']?\s*[=:]|[A-Za-z][-_])"
    # separator-encoded (sk%2D...): decode -/_/. after a letter too;
    # benign %2D folds only in the judging view, original returned if clean.
    r"|(?<=[A-Za-z])(?:%([0-9A-Fa-f]{2})|\\u00([0-9A-Fa-f]{2})"
    r"|\\x([0-9A-Fa-f]{2}))(?=[A-Za-z0-9])")


def _decode_encoded_label(text: str) -> str:
    if not any(s in text for s in ("%", "&#", "\\u", "\\x")):
        return text

    def repl(m):
        hexpart = next(g for g in m.groups() if g is not None)
        if m.group(2) is not None or m.group(6) is not None \
                or m.group(9) is not None:
            code = int(hexpart)
        else:
            code = int(hexpart, 16)
        if 0x30 <= code <= 0x39 or 0x41 <= code <= 0x5A \
                or 0x61 <= code <= 0x7A or code in (0x3D, 0x3A, 0x2D, 0x5F, 0x2E):
            return chr(code)
        return m.group(0)

    return _ENCODED_LETTER.sub(repl, text)


_SPACED_LABELS = ("password", "passwd", "token", "secret", "apikey")
_SPACED_LABEL = re.compile(
    r"(?i)(?<![A-Za-z])(?:"
    + "|".join(r"[\s.\-_/]".join(label) for label in _SPACED_LABELS)
    + r")(?=\s*[=:])")
_SPACED_CN_LABELS = ("密码", "口令", "密钥", "令牌", "验证码", "动态码",
                     "安全码", "授权码", "助记词")
_SPACED_CN_LABEL = re.compile(
    r"(?:"
    + "|".join(r"\s".join(label) for label in _SPACED_CN_LABELS)
    + r")(?=\s*(?:[=:：＝]|是))")


def _collapse_spaced_labels(text: str) -> str:
    """分隔拆分标签（p a s s/p.a.s.s/p-a-s-s =、密 码：）折回整词；
    只认已知凭据词+赋值符，拼写游戏/密码学等普通文本不动。"""
    if not any(c in text for c in " .-_/"):
        return text
    text = _SPACED_LABEL.sub(
        lambda m: re.sub(r"[\s.\-_/]", "", m.group(0)).lower(), text)
    return _SPACED_CN_LABEL.sub(
        lambda m: re.sub(r"\s", "", m.group(0)), text)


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


def _normalize_evasion(text: str) -> str:
    if any(c in text for c in _ZERO_WIDTH):
        text = "".join(c for c in text if c not in _ZERO_WIDTH)
    text = _strip_invisible_insertions(text)
    text = _fold_confusables(text)
    text = _decode_encoded_label(text)
    text = _collapse_spaced_labels(text)
    text = _fold_cred_label_variants(text)
    text = text.translate(_EVASION_TABLE)
    # 异形十进制数字（阿拉伯-印度/天城文等 Nd 类）折 ASCII，与全角同口径。
    if any(c.isdigit() and not c.isascii() for c in text):
        text = "".join(
            str(unicodedata.decimal(c)) if unicodedata.decimal(c, None) is not None
            else c for c in text)
    return text


def normalize_pii_text(text: str) -> str:
    """PII 判定归一（唯一权威）：零宽剥离、全角/异形数字折半角。

    知识摄入面共用，避免各面各写一份归一。非文本读空。
    """
    body = _text_or_none(text)
    return _normalize_evasion(body) if body else ""


def _normalize_pii_mapped(text: str):
    """归一 + 偏移映射：span 仍指原文（零宽剥离不移位）。"""
    out, index_map = [], []
    for i, c in enumerate(text):
        if c in _ZERO_WIDTH:
            continue
        if c == "\ufe0f" and out and out[-1].isascii() and out[-1].isalnum() \
                and i + 1 < len(text) and text[i + 1].isascii() \
                and text[i + 1].isalnum():
            continue
        folded = c.translate(_EVASION_TABLE)
        if unicodedata.decimal(folded, None) is not None:
            folded = str(unicodedata.decimal(folded))
        out.append(folded)
        index_map.append(i)
    return "".join(out), index_map


def _map_spans(spans, index_map):
    return [(index_map[a], index_map[b - 1] + 1) for a, b in spans if b > a]


# --------------------------------------------------------------------------- #
# 1) 路径中的用户名
# --------------------------------------------------------------------------- #

_USER_PATH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)([A-Za-z]:[\\/]+Users[\\/]+)[^\\/\r\n\"'<>|]+"), rf"\1{USER_PLACEHOLDER}"),
    (
        re.compile(r"(?i)([A-Za-z]:[\\/]+Documents and Settings[\\/]+)[^\\/\r\n\"'<>|]+"),
        rf"\1{USER_PLACEHOLDER}",
    ),
    (
        re.compile(
            r"(/(?:home|Users)/)(?!<用户>)[^/\s\"'<>|]+"
            r"(?: [^/\s\"'<>|]+)*(?=/)"
        ),
        rf"\1{USER_PLACEHOLDER}",
    ),
    (re.compile(r"(/(?:home|Users)/)(?!<用户>)[^/\s\"'<>|]+"), rf"\1{USER_PLACEHOLDER}"),
    # UNC \\server\share\<user>\... 用户段同样遮掉。
    (
        re.compile(r"(\\\\[^\\/\s\"'<>|]+\\[^\\/\s\"'<>|]+\\)[^\\/\s\"'<>|]+"),
        rf"\1{USER_PLACEHOLDER}",
    ),
    # 临时目录会把用户名再拼一次（``pytest-of-Administrator``）。上面的 Users
    # 规则只掩码到 ``Temp`` 为止，这里补掉 ``*-of-<user>`` 这一段。
    (
        re.compile(r"(?i)([\\/](?:pytest|tmp|temp)[-_]of[-_])[^\\/\r\n\"'<>|]+"),
        rf"\1{USER_PLACEHOLDER}",
    ),
    (re.compile(r"(?i)(^|[\s\"'(=/])root(?=/|\s|$)"), rf"\1{USER_PLACEHOLDER}"),
)


_SYSTEM_USER_PATTERN: re.Pattern[str] | None = None
_SYSTEM_USER_TRIED = False


def _mask_system_user(text: str) -> str:
    """把当前系统用户名在自由文本里也遮掉（路径之外的位置）。"""
    global _SYSTEM_USER_PATTERN, _SYSTEM_USER_TRIED
    if not _SYSTEM_USER_TRIED:
        _SYSTEM_USER_TRIED = True
        try:
            user = getpass.getuser()
        except Exception:  # noqa: BLE001 - 取不到用户名时静默跳过
            user = ""
        if len(user) >= 3:
            _SYSTEM_USER_PATTERN = re.compile(
                rf"(?<![A-Za-z0-9_.-]){re.escape(user)}(?![A-Za-z0-9_.-])")
    if _SYSTEM_USER_PATTERN is None:
        return text
    return _SYSTEM_USER_PATTERN.sub(USER_PLACEHOLDER, text)


def mask_user_path(text: str) -> str:
    """只处理路径里的用户名；供需要单独复用的调用方使用。"""
    out = _text_or_none(text)
    if not out:
        return ""
    for pattern, replacement in _USER_PATH_PATTERNS:
        out = pattern.sub(replacement, out)
    return _mask_system_user(out)


# --------------------------------------------------------------------------- #
# 2) 环境变量名 / 3) 脚本与安装路径 / 4) 层级字段
# --------------------------------------------------------------------------- #

_ENV_NAME_PATTERNS: Tuple[re.Pattern[str], ...] = (
    # 必须带下划线后缀：裸 ``JARVIS`` 是产品名（"Jarvis · 贾维斯"），不是变量名。
    re.compile(r"\bJARVIS_[A-Z0-9_]+\b"),
    re.compile(r"\bAPP_ENV\b"),
    re.compile(r"\bAI_[A-Z0-9_]+\b"),
    re.compile(
        r"\b(?:OPENAI|ANTHROPIC|MOONSHOT|DEEPSEEK|OLLAMA|GEMINI|GOOGLE|GROQ|MISTRAL)"
        r"_[A-Z0-9_]+\b"
    ),
    # 通用兜底：三段以上的全大写常量名（JARVIS_AUTH_TTL_SECONDS 之类）。
    re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+){2,}\b"),
)

_PATH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(?i)[A-Za-z]:[\\/][^\s\"'<>|]*[\\/](?:scripts|packaging|installer)[\\/]"
            r"[^\s\"'<>|]*"
        ),
        PATH_PLACEHOLDER,
    ),
    (
        re.compile(r"(?i)\b(?:scripts|packaging|installer)[\\/][A-Za-z0-9_.\-/\\]+"),
        PATH_PLACEHOLDER,
    ),
    (
        re.compile(r"(?i)[A-Za-z]:[\\/]+Program Files(?: \(x86\))?[\\/][^\s\"'<>|]*"),
        PATH_PLACEHOLDER,
    ),
    (re.compile(r"(?i)[A-Za-z]:[\\/][^\s\"'<>|]*Jarvis-AI-OS[^\s\"'<>|]*"), APP_PLACEHOLDER),
)

#: 任意本机绝对路径。``_PATH_PATTERNS`` 只认安装/脚本目录，日志里的 traceback
#: 还会带出数据目录、虚拟环境等其它绝对路径；这里统一折叠成"<本地路径>/文件名"，
#: 既去掉本机目录结构，又保留"是哪个文件出问题"这个技术线索。
_ABS_PATH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?<![A-Za-z0-9_])([A-Za-z]:[\\/])(?:[^\\/\s\"'<>|]+[\\/])*([^\\/\s\"'<>|]+)"),
        r"<本地路径>\\\2",
    ),
    (
        re.compile(
            r"(?<![\w/])/(?:home|Users|root|var|opt|tmp|mnt|srv|usr|app|workspace|etc|private|Volumes|proc|sys)"
            r"(?:/[^\s\"'<>|]+)*/([^/\s\"'<>|]+)"
        ),
        r"<本地路径>/\1",
    ),
)

#: 内部政策 / 设计编号（OD-010、LHX-C-010、C-2、§10.8.3-1）。日志允许技术细节，
#: 但不允许把内部编号带出去。
_POLICY_ID_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"§\s*\d+(?:\.\d+)*"),
    re.compile(
        r"(?<![A-Za-z0-9])(?:LHX-[A-Z]-|OD-|C-)\d+(?:\.\d+)*(?![A-Za-z0-9])",
        re.I,
    ),
)
POLICY_ID_PLACEHOLDER = "内部编号"

_HIERARCHY_KV = re.compile(
    r"(?i)\b(parent[_-]?id|root[_-]?id|depth|ancestors?|ancestor[_-]?ids?)\b"
    r"\s*[:=]\s*(\"[^\"]*\"|'[^']*'|[^\s,;\"'）)]+)"
)
_HIERARCHY_WORD = re.compile(
    r"(?i)\b(parent[_-]?id|root[_-]?id|depth|ancestors?|ancestor[_-]?ids?)\b"
)

# --------------------------------------------------------------------------- #
# 5) 密钥与令牌
# --------------------------------------------------------------------------- #

# 无 END 的截断私钥块（日志轮转/截断常见）与小写标记同样是私钥：
# END 缺席时吃到文末，宁可多遮不可让密钥体残留。
_PRIVATE_KEY_BLOCK = re.compile(
    r"-{4,5} ?BEGIN (?:[A-Z0-9 ]*(?:PRIVATE KEY(?: BLOCK)?|NKEY SEED)"
    r"|OpenVPN Static key V\d) ?-{4,5}.*?"
    r"(?:-{4,5} ?END (?:[A-Z0-9 ]*(?:PRIVATE KEY(?: BLOCK)?|NKEY SEED)"
    r"|OpenVPN Static key V\d) ?-{4,5}|\Z)",
    re.I | re.S,
)

# PGP MESSAGE 是加密载荷整块，同样不得原样落盘（无 END 吃到文末）。
_PGP_MESSAGE_BLOCK = re.compile(
    r"-{4,5} ?BEGIN PGP MESSAGE ?-{4,5}.*?"
    r"(?:-{4,5} ?END PGP MESSAGE ?-{4,5}|\Z)",
    re.I | re.S,
)

# PuTTY .ppk 私钥文件、Ansible Vault 密文块、口令哈希（crypt/bcrypt/argon2）
# 都是凭据材料，无标签也会整段落盘。
_PUTTY_KEY = re.compile(
    r"(PuTTY-User-Key-File-\d+:[^\r\n]*\r?\n(?:[^\r\n]*\r?\n)*?"
    r"Private-Lines:\s*\d+\r?\n)(?:[A-Za-z0-9+/=]{20,}\r?\n?)+"
)
_ANSIBLE_VAULT = re.compile(
    r"\$ANSIBLE_VAULT;[^\r\n]+(?:\r?\n[0-9a-fA-F]{16,})*"
)
_CRYPT_HASH = re.compile(
    r"\$(?:argon2(?:id|i|d)\$[^\s\"']+"
    r"|2[aby]\$\d{2}\$[./A-Za-z0-9]{53}"
    r"|[156y7]\$(?:rounds=\d+\$)?[^$\s\"']+\$[./A-Za-z0-9]{16,})"
)

# Authorization 非 Bearer/Basic 方案：NTLM/Negotiate 是单令牌，
# AWS4/Hawk/OAuth 是逗号参数串（Signature/mac/oauth_signature 在尾部，
# 通用规则只吃第一个词会残留签名）。
_AUTH_TOKEN_SCHEME = re.compile(
    r"(?i)\b((?:authorization|proxy-authorization)\s*:\s*"
    r"(?:ntlm|negotiate|kerberos|spnego)\s+)[A-Za-z0-9._~+/=-]{8,}"
)
_AUTH_PARAMS_SCHEME = re.compile(
    r"(?i)\b((?:authorization|proxy-authorization)\s*:\s*"
    r"(?:aws4-hmac-sha256|hawk|oauth)\s+)[^\r\n]+"
)
# 未知 Authorization 方案（SSWS/JWT/HOBA/Mutual/自定义/vapid/Signature）：
# 通用规则只吃方案词，令牌/签名参数整段残留。首词须像凭据（含数字/符号
# 或 key=value 参数串）才整行遮，普通句子（required for access）不误伤。
_AUTH_UNKNOWN_SCHEME = re.compile(
    r"(?i)\b((?:authorization|proxy-authorization)\s*:\s*"
    r"(?!basic\b|bearer\b|digest\b|token\b|api[-_ ]?key\b)"
    r"[A-Za-z][A-Za-z0-9_-]*\s+)"
    r"(?=[^\s]*(?:\d|[._~+/=-])[^\s]{7,}|[^\r\n]*=)[^\r\n]+"
)
# RPC/日志服务 URL 路径里的键（Alchemy/Infura/QuickNode/Ankr/Blast/
# Chainstack/GetBlock/NodeReal/BlockPI/Tenderly/Thirdweb/Moralis/Loggly）
# 与 Sentry DSN 公钥（userinfo 无口令，邮箱规则会误吃且导出闸漏判）。
_URL_PATH_KEY = re.compile(
    r"(?i)(https://[^\s/]*(?:alchemy\.com/v2|infura\.io/v3|"
    r"quiknode\.pro|blastapi\.io|p2pify\.com|getblock\.io|"
    r"nodereal\.io/v1|blockpi\.network/v1/rpc|tenderly\.co|"
    r"conduit\.xyz|thirdweb\.com)/)"
    r"[A-Za-z0-9_-]{16,}"
    r"|(https://(?:rpc\.ankr\.com|[^\s/]*moralis-nodes\.com)"
    r"/[A-Za-z0-9_-]+/)[A-Za-z0-9_-]{16,}"
    r"|(https://logs-01\.loggly\.com/inputs/)"
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
    r"|(https://)[A-Za-z0-9_-]{16,}(?::[^@/\s]+)?"
    r"(?=@[^\s/]*ingest\.sentry\.io)"
)
# 口令哈希/材料：pwdump LM:NT、MySQL *40hex、Postgres md5、htpasswd
# apr1/{SHA}、Juniper $9$、Fortinet ENC、Cisco type7、minisign/signify。
_HASH_MATERIAL = re.compile(
    r":\d+:[0-9a-fA-F]{32}:[0-9a-fA-F]{32}:::"
    r"|\*[0-9A-F]{40}\b|\bmd5[0-9a-f]{32}\b"
    r"|\$apr1\$[^$\s]+\$[./A-Za-z0-9]{22}"
    r"|\{(?:SHA|SSHA|MD5|CRYPT)\}[A-Za-z0-9+/=]{16,}"
    r"|\$9\$[A-Za-z0-9./+-]{10,}"
    r"|(?i:\b(password\s+ENC\s+))\S+"
    r"|(?i:\b(password\s+7\s+))[0-9A-Fa-f]{4,}"
    r"|(?i:(untrusted comment: (?:minisign|signify) secret key\s*\r?\n?))"
    r"RWR[A-Za-z0-9+/=]{16,}"
)
# 空格/冒号分隔的特殊标签：requirepass、ldap -w、Unseal Key N。
# Redis masterauth/sentinel auth-pass、SNMP community/v3、TACACS key、
# OSPF/EIGRP/HSRP/VRRP 网络认证、FortiGate psksecret ENC、华为
# password simple/cipher 都是位置口令，无等号通用 kv 接不住。
_SPACE_LABEL_CRED = re.compile(
    r"(?i)\b(requirepass\s+)[^\s,;\"']+"
    r"|\b(ldapsearch\b[^\r\n]*?\s-w\s+)[^\s,;\"']+"
    r"|\b(unseal[\s_-]?key(?:\s+\d+)?\s*[:=]\s*)[^\s,;\"']+"
    r"|\b(masterauth\s+)[^\s,;\"']+"
    r"|\b(sentinel\s+auth-pass\s+)[^\s,;\"']+"
    r"|\b(snmp-server\s+community\s+)[^\s,;\"']+"
    r"|\b(snmp-server\s+user\b[^\r\n]*?\bauth\s+(?:sha|md5)\s+)[^\s,;\"']+"
    r"|\b(priv\s+(?:aes|des)(?:\s+\d+)?\s+)"
    r"(?=[^\s]*\d|[^\s]{12,}\b)[^\s,;\"']+"
    r"|\b(tacacs-server\b[^\r\n]*?\bkey\s+)[^\s,;\"']+"
    r"|\b(message-digest-key\s+\d+\s+md5\s+)[^\s,;\"']+"
    r"|\b(key-string\s+)[^\s,;\"']+"
    r"|\b(authentication\s+text\s+)[^\s,;\"']+"
    r"|\b(psksecret\s+ENC\s+)[^\s,;\"']+"
    r"|\b(password\s+(?:simple|cipher)\s+)[^\s,;\"']+"
    r"|\b(access\s+grant\s*[:=]\s*)[^\s,;\"']+"
    # 空格凭据标签（api token/api key/secret key/client secret
    # <v>）：值够长且含数字或大小写混合才遮，"token expired" /
    # "api key rotation" 类散文不误伤。key/secret 两词标签此前
    # 不在名单，空格形整段落盘（vault-security cluster8）；
    # 连写/下划线/连字符形（api_key/apikey/secret-key/apiKey）
    # 与单词标签（passphrase/pwd/otp/cookie/authorization/
    # credential）同病，cluster9 同批补齐三镜像。
    r"|\b((?:api(?:\s+|[_-])?token|access(?:\s+|[_-])?token|auth(?:\s+|[_-])?token|"
    r"refresh(?:\s+|[_-])?token|session(?:\s+|[_-])?token|token|api(?:\s+|[_-])?key|"
    r"secret(?:\s+|[_-])?key|private(?:\s+|[_-])?key|access(?:\s+|[_-])?key|"
    r"signing(?:\s+|[_-])?key|encryption(?:\s+|[_-])?key|master(?:\s+|[_-])?key|"
    r"client(?:\s+|[_-])?secret|session(?:\s+|[_-])?id|magic(?:\s+|[_-])?link|"
    r"passphrase|pass\s+phrase|pwd|otp|recovery\s+code|"
    r"backup\s+code|cookie|authorization|credentials?|recovery(?:\s+|[_-])?key|seed(?:\s+|[_-])?phrase|mnemonic(?:\s+phrase)?|wallet\s+seed|private\s+seed|backup\s+phrase|restore\s+phrase|secret\s+phrase|service\s+account\s+key|ssh\s+key|signing\s+secret|shared\s+secret|consumer\s+secret|client\s+key|consumer\s+key|license\s+key|activation\s+key|product\s+key|serial\s+key|decryption\s+key|passcode|pass\s+code|confirm(?:ation)?\s+code|referral\s+code|gift\s+card|voucher\s+code|coupon\s+code|jwt|signature|webhook\s+secret|app\s+secret|api\s+secret|network\s+key|pre-?shared\s+key|psk|two[-\s]factor\s+code|2fa\s+code|mfa\s+code|totp|hotp|authenticator\s+code|account\s+key|storage\s+key|connection\s+string|deploy\s+key|registration(?:\s+|[_-])?code|invitation(?:\s+|[_-])?code|session|csrf|oauth|pin|captcha|seed|wallet|keystore|truststore|activation\s+code|device\s+code|user\s+code|pairing\s+code|link\s+code|setup\s+code|enrollment\s+code|provisioning\s+code|claim\s+code|redeem\s+code|redemption\s+code|promo\s+code|discount\s+code|secret\s+code|entry\s+code|door\s+code|gate\s+code|lock\s+code|alarm\s+code|safe\s+code|vault\s+code|bank\s+code|card\s+code|temporary\s+code|temp\s+code|signin\s+code|sign-in\s+code|two-step\s+code|step-up\s+code|challenge\s+code|unlock\s+code|verify\s+code|email\s+code|sms\s+code|text\s+code|phone\s+code|mobile\s+code|whatsapp\s+code|telegram\s+code|cvv|cvc|recovery\s+phrase|(?:kerberos\s+|service\s+)?ticket|(?:saml\s+|client\s+)?assertion|code\s+verifier|verifier|(?:password\s+)?salt|(?:password\s+)?hash|macaroon|keytab|access\s+pass|pass|mnemonic\s+code|response\s+code|security\s+(?:question|answer)|biometric|fingerprint|face\s+id|voiceprint|certificate|digital\s+signature|nonce|attestation|keypair|key\s+pair|key\s+material|secret\s+material|backup\s+codes|recovery\s+codes|authenticator|cert(?:\s+chain)?|thumbprint|jwk|xprv|chain\s+code|entropy|credentials?\s+files?|secret\s+file|identity\s+file|key\s+file|keyfile|keychain|bitlocker|filevault|veracrypt|machine\s+identity|ssh\s+identity|provisioning\s+profile|service\s+account|(?:login|account|access|connection|server|database|ftp|smtp|payment|bank|card|billing)\s+details|(?:safe|lock|door|vault)\s+combination|combination\s+lock|social\s+security|ssn|passport\s+number|driver'?s?\s+licen[cs]e|tax\s+id|vat\s+number|iban|swift\s+code|routing\s+number|account\s+number|card\s+number|credit\s+card|debit\s+card|payment\s+card|bank\s+account|sort\s+code|gift\s+card\s+number|email\s+details|loyalty\s+card|(?:membership|member|customer|client|employee|student|loyalty|license|permit|registration|serial|insurance)\s+number|(?:account|customer|member|employee|user|client|tenant|subscription|device|hardware|machine|install|installation|activation|patient|national|resident|citizen|voter|employer)\s+id|health\s+insurance|medical\s+record|ein|duns|lei\s+code|swift\s+bic|bic\s+code|branch\s+code|ifsc|bsb|aba\s+number|clabe|cbu|(?:wallet|bitcoin|ethereum)\s+address|seed\s+words|recovery\s+words|screen\s+lock|pattern\s+lock|unlock\s+pattern|yubikey|smart\s+card|sim\s+card|esim|imei|imsi|iccid|mac\s+address|(?:order|invoice|tracking|policy|claim|reference|confirmation|reservation|transaction|parcel|waybill|container|plate|phone|mobile|telephone|case|ticket|seat|flight|room|batch|lot|contract|receipt|voucher|coupon|visa|mileage)\s+number|(?:transaction|payment|invoice|order|shipment|tracking|passport)\s+id|booking\s+reference|frequent\s+flyer|pnr|air\s+waybill|vin|license\s+plate|(?:ip|email|home|mailing|billing|shipping)\s+address|gps\s+coordinates|date\s+of\s+birth|birth\s+date|(?:mother\s+)?maiden\s+name|salary|account\s+balance|credit\s+score|gift\s+card\s+balance|(?:loyalty|reward)\s+points|green\s+card|work\s+permit|residence\s+permit|property\s+deed|land\s+title|vehicle\s+registration|insurance\s+policy|bank\s+statement|tax\s+return|pay\s+stub|payslip|medical\s+history|diagnosis|prescription|blood\s+type|genetic\s+data|dna\s+profile|(?:location|browsing|search|chat|call|message)\s+history|(?:credit\s+limit|available\s+credit|(?:loan|mortgage|pension|deposit|withdrawal|transfer|payment|refund|claim|settlement|bonus|deductible|alimony|debt)\s+amount|annual\s+income|net\s+worth|(?:retirement|investment|brokerage|savings|checking)\s+account|wire\s+transfer|(?:wallet|cash|points)\s+balance|severance\s+pay|hourly\s+wage|monthly\s+rent|security\s+deposit|(?:medical|hospital)\s+bill|insurance\s+premium|prescription\s+number|patient\s+name|medical\s+record\s+number|health\s+record|vaccination\s+record|medication\s+list|treatment\s+plan|mental\s+health|psychiatric\s+history|(?:disability|pregnancy|hiv)\s+status|(?:drug|genetic)\s+test|biometric\s+data|facial\s+recognition|voice\s+print|(?:retina|iris)\s+scan|(?:political|religious)\s+affiliation|union\s+membership|(?:voting|criminal|arrest|court)\s+record|divorce\s+decree|custody\s+agreement|child\s+support|bankruptcy\s+filing|credit\s+(?:report|history)|(?:payment|purchase|order|transaction|login|access|activity|usage|viewing|download)\s+history|background\s+check|security\s+clearance|clearance\s+level|garage\s+code|(?:employee|id|access)\s+badge|bluetooth\s+address|escrow\s+account|trust\s+fund|annuity\s+amount|401k\s+balance|ira\s+balance|stock\s+holdings|portfolio\s+value|tax\s+refund|unemployment\s+benefits|social\s+security\s+benefits|disability\s+benefits|veterans\s+benefits|medicare\s+number|medicaid\s+number|health\s+plan\s+id|beneficiary\s+name|next\s+of\s+kin|emergency\s+contact|spouse\s+name|lab\s+results|biopsy\s+results|allergy\s+list|immunization\s+record|dental\s+record|therapy\s+notes|counseling\s+notes|substance\s+abuse|addiction\s+history|sexual\s+health|reproductive\s+health|fertility\s+treatment|abortion\s+record|current\s+location|live\s+location|workplace\s+address|private\s+messages|direct\s+messages|chat\s+logs|call\s+logs|text\s+messages|voicemail\s+transcript|contacts\s+list|diary\s+entries|journal\s+entries|search\s+queries|performance\s+review|disciplinary\s+record|termination\s+reason|salary\s+history|compensation\s+package|stock\s+options|equity\s+grant|personnel\s+file|employee\s+record|grade\s+point\s+average|test\s+scores|student\s+record|report\s+card|lawsuit\s+details|settlement\s+agreement|plea\s+bargain|probation\s+record|parole\s+record|restraining\s+order|protective\s+order|immigration\s+status|visa\s+status|citizenship\s+status|deportation\s+record|asylum\s+application|foster\s+care\s+record|adoption\s+record|surrogacy\s+agreement|prenuptial\s+agreement|estate\s+plan|power\s+of\s+attorney|living\s+will|advance\s+directive|organ\s+donor\s+status|blood\s+donation\s+record|vaccination\s+status|covid\s+test\s+result|std\s+test\s+result|fertility\s+status|menstrual\s+history|sleep\s+data|heart\s+rate\s+data|step\s+count\s+data|weight\s+history|dietary\s+restrictions|religious\s+beliefs|sexual\s+orientation|gender\s+identity|ethnic\s+origin|racial\s+background|tribal\s+affiliation|veteran\s+status|marital\s+status|family\s+status|household\s+income|monthly\s+expenses|spending\s+habits|shopping\s+habits|political\s+views|voting\s+history|donation\s+history|charitable\s+donations|campaign\s+contributions|account\s+holder\s+name|beneficiary\s+account|student\s+loan\s+balance|mortgage\s+balance|credit\s+card\s+balance|outstanding\s+balance|available\s+balance|current\s+balance|total\s+balance|closing\s+balance|opening\s+balance|blood\s+pressure|cholesterol\s+level|allergy\s+information|medical\s+condition|chronic\s+condition|mental\s+illness|country\s+of\s+birth|city\s+of\s+birth|birthplace|citizenship\s+number|browsing\s+data|location\s+data|gps\s+location|advertising\s+id|idfa|gaid|android\s+id|gross\s+income|net\s+income|taxable\s+income|passport\s+expiry|visa\s+expiry|card\s+holder\s+name|employer\s+name|work\s+email|personal\s+email|home\s+phone|cell\s+phone|whatsapp\s+number|wechat\s+id|qq\s+number|ip\s+history|recovery\s+email|father\s+name|mother\s+name|child\s+name|children\s+names|family\s+members|emergency\s+contact\s+name|next\s+of\s+kin\s+name|nominee\s+name|guardian\s+name|witness\s+name|referee\s+name|supervisor\s+name|manager\s+name|colleague\s+name|roommate\s+name|landlord\s+name|tenant\s+name|neighbor\s+name|friend\s+name|partner\s+name|boyfriend\s+name|girlfriend\s+name|husband\s+name|wife\s+name|son\s+name|daughter\s+name|brother\s+name|sister\s+name|grandmother\s+name|grandfather\s+name|uncle\s+name|aunt\s+name|cousin\s+name|nephew\s+name|niece\s+name|savings\s+balance|checking\s+balance|amount\s+owed|minimum\s+payment|credit\s+utilization|stock\s+portfolio|bond\s+holdings|crypto\s+holdings|bitcoin\s+balance|ethereum\s+balance|dividend\s+income|rental\s+income|pension\s+income|social\s+security\s+income|garnishment\s+amount|tax\s+owed|withholding\s+amount|down\s+payment|escrow\s+balance|utility\s+bill|electric\s+bill|phone\s+bill|copay\s+amount|out\s+of\s+pocket\s+maximum|blood\s+sugar|blood\s+glucose|heart\s+rate|body\s+weight|hearing\s+test|mri\s+results|vaccination\s+date|current\s+medications|medication\s+dosage|insulin\s+dosage|depression\s+score|anxiety\s+score|addiction\s+treatment|rehab\s+record|pregnancy\s+test|fertility\s+results|sperm\s+count|genetic\s+test\s+results|dna\s+results|blood\s+work|urinalysis|cancer\s+stage|hiv\s+test|std\s+test|pregnancy\s+due\s+date|last\s+menstrual\s+period|birth\s+weight|newborn\s+screening|school\s+grades|sat\s+score|iq\s+score|tuition\s+amount|financial\s+aid\s+amount|work\s+history|employment\s+history|reference\s+name|reference\s+phone|background\s+check\s+results|drug\s+test\s+results|fingerprints|palm\s+print|voice\s+sample|face\s+scan|keystroke\s+dynamics|screen\s+time|app\s+usage|website\s+visits|search\s+terms|cart\s+contents|wishlist\s+items|saved\s+addresses|payment\s+methods|bank\s+cards|airline\s+miles|hotel\s+points|cashback\s+balance|store\s+credit|chargeback\s+amount|judgment\s+amount|lien\s+amount|foreclosure\s+amount|wage\s+garnishment|child\s+custody\s+terms|visitation\s+schedule|divorce\s+terms|prenup\s+terms|will\s+contents|trust\s+contents|estate\s+value|inheritance\s+amount|beneficiary\s+designation|healthcare\s+directive|dnr\s+order|sperm\s+donor|egg\s+donor|surrogate\s+record|adoption\s+papers|immigration\s+papers|visa\s+application|green\s+card\s+application|citizenship\s+application|social\s+security\s+card|medicare\s+card|insurance\s+card|employee\s+badge\s+number|gym\s+membership|club\s+membership|union\s+dues|church\s+donations|political\s+donations|campaign\s+donations|party\s+affiliation|dating\s+profile|gambling\s+history|betting\s+history|casino\s+winnings|lottery\s+winnings|alcohol\s+consumption|smoking\s+history|drug\s+use\s+history|cannabis\s+use|opioid\s+use|prescription\s+abuse)|auth|secret|key)(?:\s+(?:is\s+)?|\s*[:=]\s*|\s*[-|]\s+|[])'\"]\s+))"
    r"(?=[A-Za-z0-9._~-]*\d|(?=[A-Za-z0-9._~-]*(?-i:[A-Z]))"
    r"(?=[A-Za-z0-9._~-]*(?-i:[a-z])))[A-Za-z0-9._~-]{12,}"
    # Consul/Nomad gossip encrypt 键：标签普通，值是 32 字节 base64。
    r"|\b(encrypt\s*[:=]\s*)[A-Za-z0-9+/]{40,}={0,2}"
    # DuckDB CREATE SECRET ... SECRET '<v>'。
    r"|\b(secret\s+')[^']+(')"
)
# netrc / 空格分隔口令（password <value>）：值须像凭据（含数字或够长），
# 避免误伤 "password is incorrect" 这类普通句子。
_SPACE_PASSWORD = re.compile(
    r"(?i)\b((?:machine\s+\S+\s+login\s+\S+\s+)?(?:password|passwd)\s+(?:is\s+)?)"
    r"(?!(?:instructions?|guide|policy|reset|manager|requirements?|"
    r"expir(?:y|ed|es)|length|field|input|box|page|screen|form|"
    r"protection|authentication|recovery|change|update|check|"
    r"validation|strength|history|age|complexity)\b)"
    r"(?=(?:[^\s]*\d|[^\s]{12,}\b))([^\s,;\"'）)]+)"
)

# 独立 Basic 凭据（无 Authorization 头时错误体/SDK 异常原文常见）。
# 令牌须像 base64（含数字或大小写混合或 +/=），避免误伤 "Basic understanding"。
_BASIC_CRED = re.compile(
    r"(?i)\b(Basic\s+)"
    r"(?=[A-Za-z0-9+/=]*\d|[A-Za-z0-9+/=]*[+/=]|"
    r"(?=[A-Za-z0-9+/=]*(?-i:[a-z]))(?=[A-Za-z0-9+/=]*(?-i:[A-Z])))"
    r"[A-Za-z0-9+/]{8,}={0,2}"
)

# Digest 整行参数（username/nonce/response...）都是凭据材料，整段遮掉；
# 通用 Authorization 规则只吃第一个词，response 哈希会残留。
_DIGEST_PARAMS = re.compile(
    r"(?i)\b((?:authorization|proxy-authorization)\s*:\s*Digest\s+)[^\r\n]+"
)
_DIGEST_BARE = re.compile(
    r"(?i)\b(Digest\s+(?:username|realm|nonce|uri|response|qop|nc|cnonce|"
    r"algorithm|opaque)\s*=)[^\r\n]+"
)

_KV_SECRET = re.compile(
    # ``key`` 必须单独列出：``?key=`` / ``&key=`` / ``"key":`` 这类查询参数与
    # JSON 字段在真实日志里非常常见，之前不在名单内，凭据会原样落盘。
    # ``(?<![A-Za-z0-9])`` 防止误伤 ``monkey=``、``hotkey=``，也保证
    # ``key_fp=`` 这类非密字段不被吃掉；带前缀环境赋值
    # （OPENAI_API_KEY=/DATABASE_PASSWORD=/MY_TOKEN=）标签前是分隔符，
    # 同样是凭据赋值，不得因前缀漏遮。
    r"(?i)((?<![A-Za-z0-9])(?<!without[_-])(?<!has[_-])(?:api[_-]?keys?|access[_-]?key|secret[_-]?key|"
    r"(?:aws[_-]?)?secret[_-]?access[_-]?key|azure[_-]?key|subscription[_-]?key|"
    r"integrity[_-]?key|account[_-]?key|shared[_-]?access[_-]?signature|"
    r"signing[_-]?key|private[_-]?key(?:[_-]?id)?|client[_-]?secret|refresh[_-]?token|"
    r"access[_-]?token|session[_-]?token|id[_-]?token|auth[_-]?token|"
    r"recovery[_-]?codes?|backup[_-]?codes?|auth[_-]?code|backup[_-]?phrase|restore[_-]?phrase|secret[_-]?phrase|login[_-]?code|access[_-]?code|code[_-]?verifier|"
    r"client[_-]?assertion|verification[_-]?code|security[_-]?code|"
    r"one[_-]?time[_-]?(?:code|password)|(?:cvv|cvc)2?|"
    r"passphrase|pass[_-]?phrase|token|pass(?:word|[_ ]word)s?|passwd|pwd|cookie|authorization|"
    r"otp(?:[_-]?code)?|totp(?:[_-]?secret)?|pin(?:[_-]?code)?|ssn|"
    r"social[_-]?security(?:[_-]?number)?|"
    r"pgpassword|rediscli[_-]?auth|db[_-]?pass|passcode|activation[_-]?code|"
    r"(?:invite|magic|reset|confirm(?:ation)?|verif(?:y|ication)|unlock|"
    r"activat(?:e|ion))[_-]?(?:code|link)|"
    r"password[_-]?salt|keytab|saml[_-]?response|seed[_-]?hex|"
    r"pass|auth|seed|psk|hmac|signature|"
    r"snmp[_-]?community|community[_-]?string|shared[_-]?access[_-]?key|"
    r"session[_-]?id|sessionid|phpsessid|jsessionid|connect\.sid|sid|"
    r"preshared[_-]?key|client[_-]?key[_-]?data|userpassword|"
    r"x-session|x-honeycomb-team|"
    r"priv[_-]?key|secret[_-]?id|application[_-]?key|"
    r"clear[_-]?text[_-]?password|rpc[_-]?password|rpc[_-]?auth|"
    r"master[_-]?auth|auth[_-]?pass|cbor[_-]?hex|macaroon|"
    r"credentials?|secrets?|key|"
    # 驼峰前缀字段（openaiApiKey/myClientSecret/npmAuthToken）：凭据词以
    # 大写开头，前缀是小写字母，普通 lookbehind 会把整段放行。
    # 驼峰 Password（storePassword/keyPassword/DBPassword）同理，
    # hasPassword 布尔事实不遮。
    r"(?-i:[a-z][a-z0-9]*?(?:ApiKey|AccessKey|SecretKey|PrivateKey|"
    r"ClientSecret|AccessToken|RefreshToken|AuthToken|SessionToken)"
    r"|(?!has|is|with)[a-z][a-z0-9]*Password|[A-Z]{2,}Password)"
    r")\s*[\"']?\s*"
    r"(?:=>|::|[=:：＝]|%3[da]|\\u003[da])\s*)"
    # 复数/对象值是列表或字典，整段吃掉，否则只遮第一项残留其余。
    # Bare value must contain an ASCII alnum: "Key：请去掉 api_key
    # 字段" is Chinese prose mentioning a key, not a credential
    # assignment; pure-CJK values after a Chinese label still
    # redact via _CN_KV_SECRET (ci33-misc vendor refusal text).
    r"(\[[\s\S]*?\]|\{[^\}\r\n]*\}|\"[^\"]*\"|'[^']*'"
    r"|[^\s,;\"'）)]*[A-Za-z0-9][^\s,;\"'）)]*)"
)

# YAML 块标量凭据（password: | / api_key: >- 后缩进多行值）：
# kv 规则只吃掉 |/> 本身，缩进值行整段残留。整块吃掉，保留后续键。
_YAML_BLOCK_CRED = re.compile(
    r"(?im)^([ \t]*(?:[-*][ \t]*)?(?:passwords?|passwd|api[_-]?key|secret|"
    r"token|credentials?|private[_-]?key|client[_-]?secret|passphrase)"
    r"\s*:)\s*[|>][+-]?\d?[ \t]*\r?\n"
    r"((?:[ \t]+[^\r\n]*(?:\r?\n|$))+)"
)

# XML 凭据标签（<password>值</password>）无等号冒号，kv 规则接不住。
_XML_CRED = re.compile(
    r"(?i)(<(?:password|passwd|api[_-]?key|secret|token|credential|"
    r"private[_-]?key|client[_-]?secret|verification[_-]?code)>)[^<]+"
    r"(</(?:password|passwd|api[_-]?key|secret|token|credential|"
    r"private[_-]?key|client[_-]?secret|verification[_-]?code)>)"
)

# 助记词/种子短语是多词值，通用 kv 只吃第一词会残留其余词；整行遮。
_SEED_PHRASE = re.compile(
    r"(?i)((?<![A-Za-z0-9])(?:seed[ _-]?phrase|mnemonic(?:[ _-]?phrase)?|助记词|恢复短语|种子短语|钱包种子|私钥短语|备份短语"
    r"|backup[ _-]?codes?|recovery[ _-]?codes?)"
    r"\s*[\"']?\s*(?:(?:[=:：＝]|%3[da]|\\u003[da])\s*|\s+(?!(?:is|should|must|never|stored|explained)\b)(?=(?:\S+\s+){5,}\S+)))"
    r"(?!(?:none|configured|unconfigured|unset|missing|present|required|"
    r"optional|redacted|masked|hidden|disabled|enabled)\b)[^\r\n]+"
)

#: ``Cookie`` / ``Set-Cookie`` 是整行多段 ``name=value; name=value``，通用
#: kv 规则只能吃掉第一段，后面的会话凭据仍会明文落盘。整行替换最稳妥。
_COOKIE_HEADER = re.compile(
    r"(?i)\b((?:set[-_])?cookies?\s*(?::|=)\s*)(?=\S*=)([^\r\n]+)"
    r"|\b((?:set[-_])?cookies?\s+)(?=[A-Za-z0-9_\-]+=)([^\r\n]+)")

#: URL 查询参数里的凭据（``?key=`` / ``&sig=`` / ``&code=`` ...）。放在
#: ``_KV_SECRET`` 之前：先按参数名精确截断，避免 kv 规则把后续参数一起吞掉。
_QUERY_CRED = re.compile(
    r"(?i)([?&#;](?:key|api[_-]?key|appid|sig|(?:x-(?:amz|goog)-)?signature|"
    r"auth|code|ticket|access|token|session[_-]?id|sid|auth[_-]?code|"
    r"access[_-]?token|id[_-]?token|refresh[_-]?token|dkey)"
    r"\s*=\s*)([^\s&#]+)"
)

# 中文凭据标签与全角分隔符（密码：/口令=/密钥：）同样是凭据赋值。
_CN_KV_SECRET = re.compile(
    r"((?:密码|口令|密钥|令牌|凭证|私钥|验证码|动态码|安全码|授权码|邀请码|重置码|校验码|登录码|访问码|激活码|兑换码|确认码|礼品卡|注册码|恢复码|备用码|卡密|凭据|连接字符串|连接串|会话|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码|密令|暗号|暗语|通行证|数字证书|证书|数字签名|签名|生物特征|指纹|人脸|声纹|虹膜|密保问题|安全问题|密匙|秘钥|恢复短语|备份码|密钥对|密钥库|信任库|掌纹|生物识别|授权码|许可码|银行卡号|身份证号|护照号|证件号|防伪码|会员卡号|卡号|密钥文件|证书文件|私钥文件|银行账号|银行卡账号|支付账号|收款账号|账户号|身份证|护照|驾驶证|社保号|医保号|纳税人识别号|统一社会信用代码|银行账户|支付账户|收款账户|账户信息|银行信息|支付信息|证件信息|登录账号|用户账号|公积金账号|开户账号|结算账号|工资账号|营业执照号|组织机构代码|行驶证|开户行|对公账户|私人账户|卡片信息|身份信息|个人信息|联系方式|手机号码|电话号码|邮箱地址|家庭住址|通讯地址|收货地址|会员号|客户号|员工号|学号|工号|车牌号|发动机号|车架号|设备号|序列号|许可证号|病历号|住院号|档案号|信用代码|机构代码|证书号|出生证号|结婚证号|房产证号|不动产权号|订单号|发票号|保单号|理赔号|合同号|运单号|快递单号|物流单号|提单号|箱号|批号|房号|座位号|航班号|车次号|预订号|预约号|交易号|流水号|支付单号|退款单号|工单号|案件号|案号|出生日期|生日|母亲姓名|工资单|工资|薪资|收入|存款余额|账户余额|信用分|征信|经纬度|实时位置|定位信息|车牌|车辆识别号|签证号|工作许可|居留许可|出生证明|结婚证|死亡证明|房产证|土地证|行驶证号|保险单|银行流水|纳税申报|病史|诊断|处方|血型|基因数据|位置历史|浏览历史|搜索历史|聊天记录|通话记录|消息记录|收货人|收件人|紧急联系人|家庭成员|配偶姓名|子女姓名|信用额度|可用额度|贷款金额|房贷金额|年收入|净资产|养老金|退休账户|投资账户|证券账户|存款金额|取款金额|转账金额|汇款金额|付款金额|退款金额|钱包余额|现金余额|积分余额|理赔金额|赔偿金额|遣散费|奖金金额|时薪|月租|押金金额|医疗账单|住院账单|保险费|免赔额|处方编号|患者姓名|患者编号|病历编号|健康记录|疫苗记录|用药清单|治疗方案|心理健康|精神病史|残疾状况|怀孕状况|艾滋病状况|药检结果|基因检测|面部识别|虹膜扫描|政治倾向|宗教信仰|工会会员|投票记录|犯罪记录|逮捕记录|法院记录|离婚判决|抚养协议|赡养费|破产申请|债务金额|信用报告|信用历史|付款历史|购买历史|订单历史|交易历史|登录历史|访问历史|活动历史|使用历史|观看历史|下载历史|背景调查|安全许可|车库密码|员工工牌|门禁卡|蓝牙地址|托管账户|信托基金|年金金额|股票持仓|投资组合|退税金额|失业救济|社保待遇|伤残待遇|退伍军人待遇|医保编号|医疗补助编号|健康计划编号|受益人姓名|最近亲属|化验结果|检查结果|活检结果|过敏清单|免疫记录|牙科记录|治疗笔记|咨询笔记|物质滥用|成瘾史|性健康|生殖健康|生育治疗|流产记录|当前位置|工作地址|私人消息|私信内容|聊天日志|通话日志|短信记录|语音信箱|联系人列表|日记条目|搜索查询|绩效评估|处分记录|离职原因|薪酬记录|薪酬包|股票期权|股权授予|人事档案|员工记录|成绩单|平均绩点|考试成绩|学生档案|成绩报告|诉讼详情|和解协议|认罪协议|缓刑记录|假释记录|限制令|保护令|移民状态|签证状态|公民身份|遣返记录|庇护申请|寄养记录|收养记录|代孕协议|婚前协议|遗嘱文件|遗产计划|授权委托书|生前遗嘱|预先指示|器官捐献状态|献血记录|疫苗接种状态|性病检测结果|生育状况|月经史|睡眠数据|心率数据|步数数据|体重历史|饮食限制|性取向|性别认同|种族背景|部落归属|退伍军人身份|婚姻状况|家庭状况|月度开支|消费习惯|购物习惯|阅读习惯|媒体消费|政治观点|投票历史|捐赠历史|慈善捐款|竞选捐款|账户持有人|持卡人姓名|出生地|血压|胆固醇|贷款余额|信用卡余额|可用余额|当前余额|总余额|期初余额|期末余额|未还余额|广告标识|浏览数据|位置数据|应纳税所得额|雇主名称|工作邮箱|个人邮箱|家庭电话|微信号|QQ号|恢复邮箱|安全答案|父亲姓名|监护人姓名|证人姓名|主管姓名|经理姓名|同事姓名|房东姓名|租客姓名|邻居姓名|朋友姓名|伴侣姓名|丈夫姓名|妻子姓名|儿子姓名|女儿姓名|兄弟姓名|姐妹姓名|祖母姓名|祖父姓名|叔叔姓名|阿姨姓名|表哥姓名|侄子姓名|侄女姓名|储蓄余额|支票余额|欠款金额|最低还款|信用利用率|股票组合|债券持仓|加密货币持仓|比特币余额|以太坊余额|股息收入|租金收入|养老金收入|社保收入|抚养费金额|税款欠款|预扣税额|首付金额|水电费|电费账单|电话费账单|自付上限|住院费用|医疗费用|血糖值|心率值|体重值|听力测试|核磁结果|疫苗接种日期|当前用药|药物剂量|胰岛素剂量|抑郁评分|焦虑评分|成瘾治疗|康复记录|孕检结果|生育检查|基因检测结果|血检结果|尿检结果|癌症分期|艾滋检测|性病检测|预产期|末次月经|出生体重|新生儿筛查|学习成绩|智商分数|学费金额|奖学金金额|工作经历|就业经历|推荐人姓名|背景调查结果|指纹记录|声纹样本|面部扫描|虹膜数据|屏幕使用时间|应用使用记录|网站访问记录|搜索词条|购物清单|收藏清单|保存地址|支付方式|银行卡信息|礼品卡信息|航空里程|酒店积分|返现余额|商店积分|拒付金额|判决金额|留置金额|法拍金额|工资扣押|抚养条款|探视安排|离婚条款|婚前协议条款|遗嘱内容|信托内容|遗产价值|继承金额|受益人指定|医疗指令|收养文件|移民文件|签证申请|绿卡申请|入籍申请|社保卡信息|医保卡信息|保险卡信息|员工工牌号|健身会员|俱乐部会员|工会会费|教会捐赠|政治捐赠|党派归属|约会资料|赌博记录|博彩记录|彩票奖金|饮酒记录|吸烟记录|吸毒记录|大麻使用|阿片使用|账号|密保)\s*(?:[=:：＝]|是)\s*)"
    r"(\"[^\"]*\"|'[^']*'|[^\s,;\"'）)]+)"
)
# 中文空格分隔凭据（密码 hunter2secret）：无 =/是 时值须像凭据
# （含数字或够长），"密码 管理员" 类散文不误伤。
_CN_SPACE_CRED = re.compile(
    r"((?:密码|口令|密钥|令牌|凭证|私钥|助记词|种子短语|钱包种子|私钥短语|备份短语|凭据|连接字符串|连接串|会话|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码|密令|暗号|暗语|通行证|数字证书|证书|数字签名|签名|生物特征|指纹|人脸|声纹|虹膜|密保问题|安全问题|密匙|秘钥|恢复短语|备份码|密钥对|密钥库|信任库|掌纹|生物识别|授权码|许可码|银行卡号|身份证号|护照号|证件号|防伪码|会员卡号|卡号|密钥文件|证书文件|私钥文件|银行账号|银行卡账号|支付账号|收款账号|账户号|身份证|护照|驾驶证|社保号|医保号|纳税人识别号|统一社会信用代码|银行账户|支付账户|收款账户|账户信息|银行信息|支付信息|证件信息|登录账号|用户账号|公积金账号|开户账号|结算账号|工资账号|营业执照号|组织机构代码|行驶证|开户行|对公账户|私人账户|卡片信息|身份信息|个人信息|联系方式|手机号码|电话号码|邮箱地址|家庭住址|通讯地址|收货地址|会员号|客户号|员工号|学号|工号|车牌号|发动机号|车架号|设备号|序列号|许可证号|病历号|住院号|档案号|信用代码|机构代码|证书号|出生证号|结婚证号|房产证号|不动产权号|订单号|发票号|保单号|理赔号|合同号|运单号|快递单号|物流单号|提单号|箱号|批号|房号|座位号|航班号|车次号|预订号|预约号|交易号|流水号|支付单号|退款单号|工单号|案件号|案号|出生日期|生日|母亲姓名|工资单|工资|薪资|收入|存款余额|账户余额|信用分|征信|经纬度|实时位置|定位信息|车牌|车辆识别号|签证号|工作许可|居留许可|出生证明|结婚证|死亡证明|房产证|土地证|行驶证号|保险单|银行流水|纳税申报|病史|诊断|处方|血型|基因数据|位置历史|浏览历史|搜索历史|聊天记录|通话记录|消息记录|收货人|收件人|紧急联系人|家庭成员|配偶姓名|子女姓名|信用额度|可用额度|贷款金额|房贷金额|年收入|净资产|养老金|退休账户|投资账户|证券账户|存款金额|取款金额|转账金额|汇款金额|付款金额|退款金额|钱包余额|现金余额|积分余额|理赔金额|赔偿金额|遣散费|奖金金额|时薪|月租|押金金额|医疗账单|住院账单|保险费|免赔额|处方编号|患者姓名|患者编号|病历编号|健康记录|疫苗记录|用药清单|治疗方案|心理健康|精神病史|残疾状况|怀孕状况|艾滋病状况|药检结果|基因检测|面部识别|虹膜扫描|政治倾向|宗教信仰|工会会员|投票记录|犯罪记录|逮捕记录|法院记录|离婚判决|抚养协议|赡养费|破产申请|债务金额|信用报告|信用历史|付款历史|购买历史|订单历史|交易历史|登录历史|访问历史|活动历史|使用历史|观看历史|下载历史|背景调查|安全许可|车库密码|员工工牌|门禁卡|蓝牙地址|托管账户|信托基金|年金金额|股票持仓|投资组合|退税金额|失业救济|社保待遇|伤残待遇|退伍军人待遇|医保编号|医疗补助编号|健康计划编号|受益人姓名|最近亲属|化验结果|检查结果|活检结果|过敏清单|免疫记录|牙科记录|治疗笔记|咨询笔记|物质滥用|成瘾史|性健康|生殖健康|生育治疗|流产记录|当前位置|工作地址|私人消息|私信内容|聊天日志|通话日志|短信记录|语音信箱|联系人列表|日记条目|搜索查询|绩效评估|处分记录|离职原因|薪酬记录|薪酬包|股票期权|股权授予|人事档案|员工记录|成绩单|平均绩点|考试成绩|学生档案|成绩报告|诉讼详情|和解协议|认罪协议|缓刑记录|假释记录|限制令|保护令|移民状态|签证状态|公民身份|遣返记录|庇护申请|寄养记录|收养记录|代孕协议|婚前协议|遗嘱文件|遗产计划|授权委托书|生前遗嘱|预先指示|器官捐献状态|献血记录|疫苗接种状态|性病检测结果|生育状况|月经史|睡眠数据|心率数据|步数数据|体重历史|饮食限制|性取向|性别认同|种族背景|部落归属|退伍军人身份|婚姻状况|家庭状况|月度开支|消费习惯|购物习惯|阅读习惯|媒体消费|政治观点|投票历史|捐赠历史|慈善捐款|竞选捐款|账户持有人|持卡人姓名|出生地|血压|胆固醇|贷款余额|信用卡余额|可用余额|当前余额|总余额|期初余额|期末余额|未还余额|广告标识|浏览数据|位置数据|应纳税所得额|雇主名称|工作邮箱|个人邮箱|家庭电话|微信号|QQ号|恢复邮箱|安全答案|父亲姓名|监护人姓名|证人姓名|主管姓名|经理姓名|同事姓名|房东姓名|租客姓名|邻居姓名|朋友姓名|伴侣姓名|丈夫姓名|妻子姓名|儿子姓名|女儿姓名|兄弟姓名|姐妹姓名|祖母姓名|祖父姓名|叔叔姓名|阿姨姓名|表哥姓名|侄子姓名|侄女姓名|储蓄余额|支票余额|欠款金额|最低还款|信用利用率|股票组合|债券持仓|加密货币持仓|比特币余额|以太坊余额|股息收入|租金收入|养老金收入|社保收入|抚养费金额|税款欠款|预扣税额|首付金额|水电费|电费账单|电话费账单|自付上限|住院费用|医疗费用|血糖值|心率值|体重值|听力测试|核磁结果|疫苗接种日期|当前用药|药物剂量|胰岛素剂量|抑郁评分|焦虑评分|成瘾治疗|康复记录|孕检结果|生育检查|基因检测结果|血检结果|尿检结果|癌症分期|艾滋检测|性病检测|预产期|末次月经|出生体重|新生儿筛查|学习成绩|智商分数|学费金额|奖学金金额|工作经历|就业经历|推荐人姓名|背景调查结果|指纹记录|声纹样本|面部扫描|虹膜数据|屏幕使用时间|应用使用记录|网站访问记录|搜索词条|购物清单|收藏清单|保存地址|支付方式|银行卡信息|礼品卡信息|航空里程|酒店积分|返现余额|商店积分|拒付金额|判决金额|留置金额|法拍金额|工资扣押|抚养条款|探视安排|离婚条款|婚前协议条款|遗嘱内容|信托内容|遗产价值|继承金额|受益人指定|医疗指令|收养文件|移民文件|签证申请|绿卡申请|入籍申请|社保卡信息|医保卡信息|保险卡信息|员工工牌号|健身会员|俱乐部会员|工会会费|教会捐赠|政治捐赠|党派归属|约会资料|赌博记录|博彩记录|彩票奖金|饮酒记录|吸烟记录|吸毒记录|大麻使用|阿片使用|账号|密保)\s+)"
    r"(?=(?:[^\s]*\d|[^\s]{12,}\b))([^\s,;\"'）)]+)"
)
# 空格分隔的凭据头（x-api-key <value>，无冒号形态）。
_HEADER_SPACE_CRED = re.compile(
    r"(?i)\b((?:x-api-key|api-key|x-auth-token|x-csrf-?token|x-xsrf-?token)"
    r"\s*[:=]?\s+)[A-Za-z0-9._~+/=-]{8,}"
)
# Webhook URL 本身即凭据（Slack/Discord/飞书/Lark/通用 webhook|hook
# 路径令牌），路径段不得原样落盘；普通 slug 无数字/大写不误伤。
_WEBHOOK_URL = re.compile(
    r"(?i)(https://hooks\.slack\.com/services/)[^\s\"'<>]+"
    r"|(https://(?:discord|discordapp)\.com/api/webhooks/\d+/)[^\s\"'<>]+"
    r"|(https://open\.(?:feishu\.cn|larksuite\.com)/open-apis/bot/v2/hook/)"
    r"[^\s\"'<>]+"
    r"|(https?://[^\s/]+/(?:webhooks?|hook)/)"
    r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}"
)
# Telegram bot token：<bot id>:<35 位左右令牌>；URL 里 bot 前缀与
# id 粘连（/bot123456789:AA...），\b 接不住。
_TELEGRAM_TOKEN = re.compile(r"(?<!\d)\d{8,10}:[A-Za-z0-9_-]{30,}\b")

# 命令形口令：sshpass -p/curl -u user:pass/mysql -p<pass>/
# docker login -p/redis-cli -a/mongosh -p/htpasswd -b。此前整段落盘；
# -p 单独提示输入、--password-stdin、curl -u 无口令不误伤。
_COMMAND_CRED = re.compile(
    r"(?i)\b(sshpass\s+-p\s*)[^\s,;\"']+"
    r"|\b((?:curl|wget)\b[^\r\n]*?\s(?:-u|--user)[=\s]+[^\s:@/]+:)"
    r"[^\s@\"']+"
    r"|\b((?:mysql|mariadb|mysqldump|mariadb-dump)\b[^\r\n]*?\s-p)"
    r"(?=[^\s-])[^\s,;\"']+"
    r"|\b((?:docker|podman|nerdctl)\s+login\b[^\r\n]*?"
    r"\s(?:-p|--password)[=\s]+)[^\s,;\"']+"
    r"|\b(redis-cli\b[^\r\n]*?\s(?:-a|--pass)[=\s]+)[^\s,;\"']+"
    r"|\b((?:mongosh|mongo)\b[^\r\n]*?\s(?:-p|--password)[=\s]+)"
    r"[^\s,;\"']+"
    r"|\b(htpasswd\s+-b(?![a-z]*n)\w*\s+\S+\s+\S+\s+)[^\s,;\"']+"
    r"|\b(gpg\b[^\r\n]*?\s--passphrase(?:-fd)?[=\s]+)[^\s,;\"']+"
    r"|\b(zip\b[^\r\n]*?\s-P\s*)[^\s,;\"']+"
    r"|\b((?:7z|7za|rar)\b[^\r\n]*?\s-p)[^\s,;\"']+"
    r"|\b(openssl\b[^\r\n]*?\s-pass\s+pass:)[^\s,;\"']+"
    r"|\b(ConvertTo-SecureString\b[^\r\n]*?\s-String\s+[\"'])[^\"']+"
    r"|\b((?:os\.)?environ\s*\[\s*[\"'][^\"']*(?:password|passwd|token|"
    r"secret|api[_-]?key|credential)[^\"']*[\"']\s*\]\s*=\s*[\"'])[^\"']+"
    r"|\b(process\.env\.[A-Za-z0-9_]*(?:PASSWORD|PASSWD|TOKEN|SECRET|"
    r"API[_-]?KEY|CREDENTIAL)[A-Za-z0-9_]*\s*=\s*[\"'])[^\"']+"
    # 位置口令命令：rabbitmqctl add_user、mc alias set（access+secret
    # 两段）、etcdctl user add user:pass、ipmitool -P、unrar -p、
    # openssl enc -k、MySQL SET PASSWORD = PASSWORD('...')。
    r"|\b(rabbitmqctl\s+add_user\s+\S+\s+)[^\s,;\"']+"
    r"|\b(mc\s+alias\s+set\s+\S+\s+\S+\s+)[^\s,;\"']+\s+[^\s,;\"']+"
    r"|\b(etcdctl\s+user\s+add\s+[^\s:]+:)[^\s,;\"']+"
    r"|\b(ipmitool\b[^\r\n]*?\s-P\s*)[^\s,;\"']+"
    r"|\b(unrar\b[^\r\n]*?\s-p)[^\s,;\"']+"
    r"|\b(openssl\s+enc\b[^\r\n]*?\s-k\s+)[^\s,;\"']+"
    r"|\b(set\s+password\b[^\r\n]*?=\s*password\s*\(\s*')[^']+(')"
    r"|\b(set\s+password\b[^\r\n]*?=\s*')[^']+(')"
    # aws configure set 空格值、az login -p、htpasswd -nb（无文件段）、
    # openssl passwd 位置口令此前整段落盘。
    r"|\b(aws\s+configure\s+set\b[^\r\n]*?\b(?:aws_secret_access_key"
    r"|aws_session_token)\s+)[^\s,;\"']+"
    r"|\b(az\s+login\b[^\r\n]*?\s(?:-p|--password)[=\s]+)[^\s,;\"']+"
    r"|\b(htpasswd\s+-(?=[a-z]*n)(?=[a-z]*b)[a-z]+\s+\S+\s+)[^\s,;\"']+"
    r"|\b(openssl\s+passwd\s+(?:-salt\s+\S+\s+|-in\s+\S+\s+"
    r"|-{1,2}[a-z0-9]+\s+|\*\*\*REDACTED\*\*\*\s+)*)"
    r"(?![-\s])(?=[^\s]*\d|[^\s]{12,})[^\s,;\"']+"
)
# 路径令牌 URL（magic-link/reset-password/invite/verify-email/<token>）：
# 链接本身即凭据，token 段不得原样落盘；普通 slug（team-settings）
# 无数字/大写不误伤。
_PATH_TOKEN_URL = re.compile(
    r"(?i)(https?://[^\s/]+/(?:magic[-_]?link|magic|reset[-_]?password|"
    r"password[-_]?reset|reset|invite|invitation|verify[-_]?email|verify|"
    r"confirm(?:ation)?|activat(?:e|ion)|unlock|sign[-_]?in|login|auth)/)"
    r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}"
)
# SQL 口令（PASSWORD 'x' / IDENTIFIED BY 'x'）与 Redis ACL >口令：
# 通用空格口令规则吃不掉引号值，整段落盘。
_SQL_CRED = re.compile(
    r"(?i)\b(password\s+|identified\s+by\s+)(['\"])[^'\"]+\2"
    r"|\b(identified\s+by\s+)[^\s,;'\")]+"
    r"|\b(acl\s+setuser\b[^\r\n]*?\s)[><][^\s]+"
)
# 空格/是分隔验证码（验证码 123456 / verification code is 123456 /
# magic code: <alnum>）：值须含数字，required 等状态词不误伤。
_SPACE_CODE = re.compile(
    r"(?i)\b((?:verification|security|reset|magic|invite|confirmation|"
    r"one[- ]time|pin|auth|login|access|otp|activation|device|user|pairing|link|setup|enrollment|provisioning|claim|redeem|redemption|promo|discount|secret|entry|door|gate|lock|alarm|safe|vault|bank|card|temporary|temp|signin|sign-in|two-step|step-up|challenge|unlock|verify|email|sms|text|phone|mobile|whatsapp|telegram|mnemonic|response|check|control|safety|rescue|emergency|master|override|bypass|admin|root|superuser|maintenance|service|technician|installer|dealer|factory|engineering|debug|diagnostic)\s+code\s*(?:is\s+|[:=]\s*)?)"
    r"(?:\d{3}[ -]\d{3}\b|"
    r"(?=[A-Za-z0-9]*\d|(?=[A-Za-z0-9]*(?-i:[A-Z]))(?=[A-Za-z0-9]*(?-i:[a-z])))"
    r"[A-Za-z0-9]{4,})"
    r"|((?:验证码|动态码|安全码|授权码|邀请码|重置码|校验码|登录码|访问码|激活码|兑换码|确认码|礼品卡|注册码|恢复码|备用码|卡密|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码)\s*(?:是\s*)?)"
    r"(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{4,}"
)
# 裸 session Cookie 段（session=<长令牌>）：短状态值 session=active 不动。
_SESSION_KV = re.compile(
    r"(?i)(?<![A-Za-z0-9_-])(session\s*=\s*)"
    r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}"
)
# base64 标签/前缀（password:/api_key:/token:/secret:/sk-/Bearer 的
# base64 形）：整段是编码凭据，解码即明文。
_B64_LABEL = re.compile(
    r"\b(?:cGFzc3dvcmQ6|cGFzc3dvcmQ9|YXBpX2tleTo|YXBpX2tleT0|dG9rZW46|"
    r"dG9rZW49|c2VjcmV0Og|c2VjcmV0PQ|c2st|QmVhcmVyIA|"
    r"Y2xpZW50X3NlY3JldDo|Y2xpZW50X3NlY3JldD0)[A-Za-z0-9+/=_-]{4,}"
)
# 标点拆分令牌（s,k-.../s(k-...）：distill 判定面已认，脱敏面同判。
_SPLIT_SK = re.compile(r"\bs[^\w\s]k-[A-Za-z0-9_-]{8,}")
# BTC WIF 私钥（5/K/L 开头 base58 51-52 位，形态 distinctive）。
_BTC_WIF = re.compile(r"\b[5KL][1-9A-HJ-NP-Za-km-z]{50,51}\b")
# 厂商/协议令牌补漏：Google OAuth client secret、Bitbucket/Artifactory/
# PostHog/Square/PayPal/Salesforce/Matrix/Nostr/Tezos/Stellar/BitLocker/
# PASETO/vmess/Cloudflare tunnel（单段 base64 JSON）。
_VENDOR_EXTRA = re.compile(
    r"\bGOCSPX-[A-Za-z0-9_-]{16,}"
    r"|\bATCTT3xFfGN0[A-Za-z0-9._-]{16,}"
    r"|\bAKCp[A-Za-z0-9._-]{20,}"
    r"|\bphc_[A-Za-z0-9]{16,}"
    r"|\bEAAA[A-Za-z0-9_-]{40,}"
    r"|\baccess_token\$(?:production|sandbox)\$[0-9a-f]{8,}\$[A-Za-z0-9._-]{16,}"
    r"|\b00[A-Za-z0-9]{13,15}![A-Za-z0-9._-]{20,}"
    r"|\bsyt_[A-Za-z0-9_-]{16,}"
    r"|\bnsec1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{20,}"
    r"|\b(?:edsk|spsk|p2sk)[1-9A-HJ-NP-Za-km-z]{40,}"
    r"|\bS[A-Z2-7]{55}\b"
    r"|\b\d{6}(?:-\d{6}){7}\b"
    r"|\bv[1-4]\.(?:local|public)\.[A-Za-z0-9._~-]{16,}"
    r"|\bvmess://[A-Za-z0-9+/=_-]{20,}"
    r"|\beyJhIjoi[A-Za-z0-9+/=_-]{40,}"
)
# 结构化秘密文件：WiFi 二维码 P: 段、.pgpass 行、Tor onion 私钥体、
# ZeroTier identity.secret、NuGet XML 属性凭据、Ably key 形。
_STRUCTURED_SECRET = re.compile(
    r"(?im)(WIFI:[^\r\n]*?;P:)[^;\r\n]+"
    r"|^((?:\*|localhost|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+|"
    r"\d{1,3}(?:\.\d{1,3}){3}):(?:\d{2,5}|\*):[^:\s]+:[^:\s]+:)"
    r"(?!\*\*\*REDACTED\*\*\*)[^\s]{4,}$"
    r"|(==\s*ed25519v1-secret:\s*type0\s*==\r?\n)[A-Za-z0-9+/=]{20,}"
    r"|\b[0-9a-f]{10}:0:[0-9a-f]{64,}:[0-9a-f]{64,}\b"
    r"|(<add\s+key=\"(?:[^\"]*(?:password|api[_-]?key|secret|token)"
    r"[^\"]*)\"\s+value=\")[^\"]+(\")"
    r"|(\bkey\s*[:=]\s*[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}:)"
    r"[A-Za-z0-9_-]{16,}"
)

_SECRET_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (_PRIVATE_KEY_BLOCK, "***PRIVATE-KEY-REDACTED***"),
    (_PGP_MESSAGE_BLOCK, REDACTED),
    (_DIGEST_PARAMS, rf"\1{REDACTED}"),
    (_DIGEST_BARE, rf"\1{REDACTED}"),
    (_BASIC_CRED, rf"\1{REDACTED}"),
    (_COOKIE_HEADER, lambda m: (m.group(1) or m.group(3)) + REDACTED),
    (re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{8,})"), "sk-***REDACTED***"),
    # Anthropic：``sk-ant-api03-...``（通用 sk- 规则已兜底，这里显式列出，
    # 避免将来改短 sk- 下限时悄悄漏掉最长的那一家）。
    (re.compile(r"\b(sk-ant-[A-Za-z0-9_-]{8,})"), "sk-ant-***REDACTED***"),
    # Grok（xAI）：``xai-...``—— 之前两套清单都没有，日志里会明文漏出。
    (re.compile(r"\b(xai-[A-Za-z0-9]{16,})"), "xai-***REDACTED***"),
    # Stripe：``sk_live_`` / ``sk_test_`` / ``rk_live_``（连字符规则覆盖不到）
    (re.compile(r"\b((?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,})"), "sk_***REDACTED***"),
    (re.compile(r"\b(hf_[A-Za-z0-9]{20,})"), "hf_***REDACTED***"),
    (re.compile(r"\b(r8_[A-Za-z0-9]{20,})"), "r8_***REDACTED***"),
    (re.compile(r"\b(dapi[0-9a-f]{16,})"), "dapi***REDACTED***"),
    (re.compile(r"\b(ya29\.[A-Za-z0-9._-]{10,})"), "ya29.***REDACTED***"),
    (re.compile(r"\b(xapp-[A-Za-z0-9-]{10,})"), "xapp-***REDACTED***"),
    (re.compile(r"\b(npm_[A-Za-z0-9]{20,})"), "npm_***REDACTED***"),
    (re.compile(r"\b(pypi-[A-Za-z0-9._-]{20,})"), "pypi-***REDACTED***"),
    (re.compile(r"\b(github_pat_[A-Za-z0-9_]{20,})"), "github_pat_***REDACTED***"),
    (re.compile(r"\b(glpat-[A-Za-z0-9._-]{16,})"), "glpat-***REDACTED***"),
    (re.compile(r"\b(ATATT[A-Za-z0-9._-]{10,})"), "ATATT***REDACTED***"),
    (re.compile(r"\b(whsec_[A-Za-z0-9]{16,})"), "whsec_***REDACTED***"),
    # SendGrid/Shopify/Square/Facebook/Google refresh/Twilio 厂商令牌。
    (re.compile(r"\b(SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,})"), "SG.***REDACTED***"),
    (re.compile(r"\b(shp(?:at|ss|ca|pa)_[A-Za-z0-9]{16,})"), "shp***REDACTED***"),
    (re.compile(r"\b(sq0(?:atp|csp)-[A-Za-z0-9_-]{16,})"), "sq0***REDACTED***"),
    (re.compile(r"\b(EAACEdEose0cBA[A-Za-z0-9]{10,})"), "EAAC***REDACTED***"),
    (re.compile(r"\b(1//0[A-Za-z0-9_-]{20,})"), REDACTED),
    (re.compile(r"\b(SK[0-9a-f]{32})\b"), "SK***REDACTED***"),
    # Linear/Notion/Airtable/Doppler/Vault/GitLab runner/DigitalOcean/
    # Heroku/Discord bot/BIP32 xprv 厂商令牌。
    (re.compile(r"\b(lin_api_[A-Za-z0-9]{20,})"), "lin_api_***REDACTED***"),
    (re.compile(r"\b(ntn_[A-Za-z0-9]{20,})"), "ntn_***REDACTED***"),
    (re.compile(r"\b(secret_[A-Za-z0-9]{32,})"), "secret_***REDACTED***"),
    (re.compile(r"\b(pat[A-Za-z0-9]{14}\.[0-9a-f]{32,})"), "pat***REDACTED***"),
    (re.compile(r"\b(dp\.(?:st|pt|sa|scim|audit)\.[A-Za-z0-9._-]{16,})"),
     "dp.***REDACTED***"),
    (re.compile(r"\b(hv[sb]\.[A-Za-z0-9._-]{16,})"), "hv***REDACTED***"),
    (re.compile(r"\b(gl(?:rt|dt|soat|cbt|agent)-[A-Za-z0-9._-]{16,})"),
     "gl***REDACTED***"),
    (re.compile(r"\b(do[oprt]_v1_[0-9a-f]{32,})"), "do***REDACTED***"),
    (re.compile(r"\b(HRKU-[0-9a-fA-F-]{20,})"), "HRKU-***REDACTED***"),
    (re.compile(r"\b([A-Za-z0-9_-]{24,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,})"),
     REDACTED),
    (re.compile(r"\b(xprv[A-Za-z0-9]{50,})"), "xprv***REDACTED***"),
    # Perplexity/Supabase/Tailscale/age/Sentry/PostHog/LangSmith/
    # Pinecone/Fireworks/1Password 厂商令牌（前缀 distinctive 才纳入）。
    (re.compile(r"\b(pplx-[A-Za-z0-9]{16,})"), "pplx-***REDACTED***"),
    (re.compile(r"\b(sbp_[A-Za-z0-9]{16,})"), "sbp_***REDACTED***"),
    (re.compile(r"\b(tskey-(?:api|auth|client)-[A-Za-z0-9._-]{16,})"),
     "tskey-***REDACTED***"),
    (re.compile(r"\b(AGE-SECRET-KEY-1[A-Z0-9]{20,})"), "AGE-***REDACTED***"),
    (re.compile(r"\b(sntrys_eyJ[A-Za-z0-9._-]{16,})"), "sntrys_***REDACTED***"),
    (re.compile(r"\b(phx_[A-Za-z0-9]{16,})"), "phx_***REDACTED***"),
    (re.compile(r"\b(lsv2_(?:pt|sk)_[A-Za-z0-9._-]{16,})"), "lsv2_***REDACTED***"),
    (re.compile(r"\b(pcsk_[A-Za-z0-9._-]{16,})"), "pcsk_***REDACTED***"),
    (re.compile(r"\b(fw_[A-Za-z0-9]{20,})"), "fw_***REDACTED***"),
    (re.compile(r"\b(ops_eyJ[A-Za-z0-9._-]{16,})"), "ops_***REDACTED***"),
    (_PUTTY_KEY, rf"\1{REDACTED}"),
    (_ANSIBLE_VAULT, REDACTED),
    (_CRYPT_HASH, REDACTED),
    (_AUTH_PARAMS_SCHEME, rf"\1{REDACTED}"),
    (_AUTH_TOKEN_SCHEME, rf"\1{REDACTED}"),
    # Docker/Grafana/NewRelic/Postman/PlanetScale/Render/Fly/Supabase/
    # Tavily/Jina/Cerebras/WooCommerce/阿里腾讯云/HubSpot/ClickUp/
    # Sourcegraph/Sonar/Buildkite/CircleCI/LaunchDarkly/Statsig/Mailgun/
    # Asana/AWS 会话/BIP32 变体/Resend/通用 sk_ hex 厂商令牌。
    (re.compile(
        r"\b(?:dckr_pat_[A-Za-z0-9_-]{16,}|gl(?:sa|c)_[A-Za-z0-9_-]{16,}"
        r"|NRAK-[A-Z0-9]{16,}|PMAK-[A-Za-z0-9-]{16,}"
        r"|pscale_(?:tkn|pw)_[A-Za-z0-9_-]{16,}|rnd_[A-Za-z0-9]{16,}"
        r"|sb_secret_[A-Za-z0-9_-]{16,}|tvly-(?:dev-)?[A-Za-z0-9_-]{16,}"
        r"|jina_[A-Za-z0-9]{20,}|csk-[A-Za-z0-9]{16,}"
        r"|(?:ck|cs)_[0-9a-f]{32,}|LTAI[A-Za-z0-9]{12,}|AKID[A-Za-z0-9]{16,}"
        r"|pat-(?:na1|eu1|ap1)-[0-9a-f-]{20,}|pk_\d{8}[A-Z0-9]{20,}"
        r"|sgp_[A-Za-z0-9_-]{20,}|sq[au]_[0-9a-f]{32,}"
        r"|bkua_[A-Za-z0-9_-]{20,}|CCIPAT_[A-Za-z0-9_-]{16,}"
        r"|sdk-[A-Za-z0-9]{32,}|secret-[A-Za-z0-9]{32,}"
        r"|key-[0-9a-f]{32}\b|re_[A-Za-z0-9]{32,}"
        r"|sk_(?:sbox_)?[A-Za-z0-9]{24,}|[xyzt]prv[A-Za-z0-9]{50,}"
        r"|SWMTKN-1-[A-Za-z0-9-]{20,}|K10[0-9a-f]{64}::(?:server|agent):\S+"
        r"|token-[a-z0-9]{5}:[A-Za-z0-9]{16,}|sha256~[A-Za-z0-9._-]{16,}"
        r"|oy2[A-Za-z0-9]{20,}|cio[A-Za-z0-9]{20,}|rubygems[A-Za-z0-9]{20,}"
        r"|atlasv1\.[A-Za-z0-9._-]{16,}|pul-[A-Za-z0-9]{16,}"
        r"|00[A-Za-z0-9_-]{38,}|secret-(?:test|live)-[A-Za-z0-9=_-]{16,}"
        r"|dyn_[A-Za-z0-9]{20,}|nvapi-[A-Za-z0-9_-]{16,}"
        r"|nfp_[A-Za-z0-9_-]{16,}|sk_car_[A-Za-z0-9_-]{16,}"
        r"|as-[A-Za-z0-9]{22,})"
    ), REDACTED),
    (re.compile(r"\bFlyV1\s+fm\d_[A-Za-z0-9_-]{16,}"), REDACTED),
    (re.compile(r"\bfo1_[A-Za-z0-9_-]{16,}"), REDACTED),
    (re.compile(r"\b1/\d{10,}:[0-9a-f]{32}\b"), REDACTED),
    (re.compile(r"\bF[Qw]oGZXIvYXdzE[A-Za-z0-9._~+/=-]{20,}"), REDACTED),
    (re.compile(r"(?i)(--token\s+)[a-z0-9]{6}\.[a-z0-9]{16}\b"),
     rf"\1{REDACTED}"),
    (_AUTH_UNKNOWN_SCHEME, rf"\1{REDACTED}"),
    (_URL_PATH_KEY, lambda m: (m.group(1) or m.group(2) or m.group(3)
                               or m.group(4)) + REDACTED),
    (_HASH_MATERIAL, lambda m: (m.group(1) or m.group(2) or m.group(3)
                                or "") + REDACTED),
    (_SPACE_LABEL_CRED, lambda m: next(g for g in m.groups()[:-1] if g)
     + REDACTED + (m.group(m.lastindex) if m.groups()[-1] == "'" else "")),
    (_SPACE_PASSWORD, rf"\1{REDACTED}"),
    (_COMMAND_CRED, lambda m: next(g for g in m.groups() if g and g != "'")
     + REDACTED + ("'" if m.groups()[-1] == "'" or "'" in m.groups() else "")),
    (_PATH_TOKEN_URL, rf"\1{REDACTED}"),
    (_SQL_CRED, lambda m: (m.group(1) or m.group(3) or m.group(4))
     + (m.group(2) or "") + REDACTED + (m.group(2) or "")),
    (_SPACE_CODE, lambda m: (m.group(1) or m.group(2)) + REDACTED),
    (_SESSION_KV, rf"\1{REDACTED}"),
    (_B64_LABEL, REDACTED),
    (_SPLIT_SK, REDACTED),
    (_BTC_WIF, REDACTED),
    (_VENDOR_EXTRA, REDACTED),
    (_STRUCTURED_SECRET, lambda m: next(
        (g for g in m.groups() if g and g != '"'), "") + REDACTED
     + ('"' if '"' in m.groups() else "")),
    (_YAML_BLOCK_CRED, lambda m: m.group(1) + " " + REDACTED
     + ("\n" if m.group(2).endswith("\n") else "")),
    (_XML_CRED, rf"\1{REDACTED}\2"),
    (_SEED_PHRASE, rf"\1{REDACTED}"),
    (re.compile(r"\b(AIza[0-9A-Za-z_\-]{20,})"), "AIza***REDACTED***"),
    (re.compile(r"\b(gsk_[A-Za-z0-9]{16,})"), "gsk_***REDACTED***"),
    (re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{16,})"), "gh***REDACTED***"),
    (re.compile(r"\b(xox[baprs]-[A-Za-z0-9-]{8,})"), "xox-***REDACTED***"),
    (re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{12,})"), REDACTED),
    (re.compile(r"(?i)\b(Bearer[\s:]+)[\"']?[A-Za-z0-9._~+/=-]{8,}[\"']?"), rf"\1{REDACTED}"),
    (
        re.compile(
            r"(?i)\b((?:authorization|proxy-authorization)\s*:\s*)"
            r"(?:basic|bearer|digest|token|api[-_ ]?key)?[\s:]*[A-Za-z0-9._~+/=:-]{6,}"
        ),
        rf"\1{REDACTED}",
    ),
    (
        re.compile(r"\b(eyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{4,})"),
        "***JWT-REDACTED***",
    ),
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://[^:/\s@]*:)([^@/\s]+)(@)", re.I), rf"\1{REDACTED}\3"),
    (_WEBHOOK_URL, lambda m: next(g for g in m.groups() if g) + REDACTED),
    (_TELEGRAM_TOKEN, REDACTED),
    (_HEADER_SPACE_CRED, rf"\1{REDACTED}"),
    (_CN_KV_SECRET, rf"\1{REDACTED}"),
    (_CN_SPACE_CRED, rf"\1{REDACTED}"),
    (_QUERY_CRED, rf"\1{REDACTED}"),
    (_KV_SECRET, rf"\1{REDACTED}"),
    (re.compile(r"(?i)\b(AI_PROVIDER_KEY\s*=\s*)([^\s\"']+)"), rf"\1{REDACTED}"),
)

#: 邮箱地址本身也是可识别信息；放在密钥规则之后，避免先吃掉 URL userinfo
#: （``https://user:pw@host`` 会先被 userinfo 规则处理成 ``***REDACTED***@host``）。
# local-part 按 RFC 5322 dot-atom：atext 全集（含 {}|~^` 等）以点分段。
# 只认 [A-Za-z0-9._%+-] 会漏掉合法的花括号等形态（{@A.AC）；脱敏方向
# 宁可多吃相邻标点，也不让地址或域名残留。点的位置不设限：首点/尾点/
# 连点/全点（.@0.aa、a.@b.aa、a..b@c.aa）虽非合法 dot-atom，日志里
# 出现即按邮箱形态整串吃掉，否则整串漏脱敏或残留点段。域名仍要求
# 带点 + 字母 TLD，故 "meet @ noon. Tomorrow"、
# "@pytest.mark.parametrize" 等正常文本不误伤。
_ATEXT = r"[\w!#$%&'*+\-/=?^`{|}~]"
# 本地部/域名有界（RFC 5321 上限量级）：无界 + 在长数字串上灾难回溯。
_EMAIL_PATTERN = re.compile(
    rf"(?:{_ATEXT}|\.){{1,64}}[\t\r\n]{{0,4}}@[\t\r\n]{{0,4}}"
    r"[A-Za-z0-9.-]{1,253}[\t\r\n]{0,4}\.[\t\r\n]{0,4}[A-Za-z]{2,63}")


def redact_text(text: str) -> str:
    """把常见敏感形态替换为固定占位串（幂等）。非文本形状读空，不 repr。"""
    original = _text_or_none(text)
    if not original:
        return ""
    out = _normalize_evasion(original)
    normalized = out
    for pattern, replacement in _SECRET_PATTERNS:
        out = pattern.sub(replacement, out)
    out = _EMAIL_PATTERN.sub(EMAIL_PLACEHOLDER, out)
    for pattern, replacement in _PATH_PATTERNS:
        out = pattern.sub(replacement, out)
    out = mask_user_path(out)
    for pattern in _POLICY_ID_PATTERNS:
        out = pattern.sub(POLICY_ID_PLACEHOLDER, out)
    for pattern in _ENV_NAME_PATTERNS:
        out = pattern.sub(ENV_PLACEHOLDER, out)
    out = _HIERARCHY_KV.sub(rf"\1={HIERARCHY_PLACEHOLDER}", out)
    out = _HIERARCHY_WORD.sub(HIERARCHY_PLACEHOLDER, out)
    if out == normalized:
        # No secret/path/env shape matched in the folded evasion
        # view: return the benign original verbatim (full-width
        # punctuation in user-facing Chinese must not be folded
        # to half-width), only zero-width evasion chars stripped.
        return "".join(c for c in original if c not in _ZERO_WIDTH)
    return out


def sanitize_text(text: str) -> str:
    """语义化别名：所有要进诊断包的文本都走这里。"""
    return redact_text(text)


def redact_log_text(text: str) -> str:
    """``error.log`` 落盘前的脱敏：比诊断包更严，任意本机绝对路径都折叠。

    诊断包需要保留 ``C:\\Users\\<用户>\\...`` 这类可读路径用于排障；日志不需要，
    只要保留"是哪个文件出的问题"。所以这里先把整个绝对路径折叠成
    ``<本地路径>/文件名``，再走通用脱敏（密钥、环境变量、层级字段、政策编号）。
    """
    out = _text_or_none(text)
    if not out:
        return ""
    for pattern, replacement in _ABS_PATH_PATTERNS:
        out = pattern.sub(replacement, out)
    return redact_text(out)


# --------------------------------------------------------------------------- #
# 独立自检：正向的"泄漏特征清单"
# --------------------------------------------------------------------------- #
# 这个元组刻意不复用上面的正则以保证独立性；修改脱敏规则时，这里必须单独
# 复核。每个条目是 (类别标签, 正则)。命中即视为仍有泄漏。
# 只有精确占位符才良性：***真秘密 / <真秘密> 是夹带，不是已脱敏。
_BENIGN_VALUE = (
    r"(?![\"']?(?:[A-Za-z0-9_-]*\*\*\*[A-Z-]*REDACTED\*\*\*|"
    r"\[REDACTED\]|\*{3,}|"
    r"<(?:redacted|邮箱|用户|环境变量|程序文件|程序目录|层级字段|电话|身份证|银行卡|护照|地址|证件|姓名)>)"
    r"(?![A-Za-z0-9]))"
)

_LEAK_FEATURES: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    # 用户名路径
    (
        "用户名路径",
        re.compile(r"(?i)[A-Za-z]:[\\/]+Users[\\/]+(?!<用户>)[^\\/\r\n\"'<>|]+"),
    ),
    (
        "用户名路径",
        re.compile(r"(?i)[A-Za-z]:[\\/]+Documents and Settings[\\/]+(?!<用户>)[^\\/\r\n\"'<>|]+"),
    ),
    ("用户名路径", re.compile(r"/(?:home|Users)/(?!<用户>)[^/\s\"'<>|]+")),
    (
        "用户名路径",
        re.compile(
            r"(?i)[\\/](?:pytest|tmp|temp)[-_]of[-_](?!<用户>)[^\\/\s\"'<>|]+"
        ),
    ),
    # 环境变量名
    ("环境变量名", re.compile(r"\bJARVIS_[A-Z0-9_]+\b")),
    ("环境变量名", re.compile(r"\bAPP_ENV\b")),
    ("环境变量名", re.compile(r"\bAI_[A-Z0-9_]+\b")),
    ("环境变量名", re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+){2,}\b")),
    # 脚本与安装路径
    (
        "脚本或安装路径",
        re.compile(r"(?i)\b(?:scripts|packaging|installer)[\\/][^\s\"'<>|]+"),
    ),
    (
        "脚本或安装路径",
        re.compile(r"(?i)\b[A-Za-z]:[\\/][^\s\"'<>|]*(?:scripts|packaging|installer)[\\/]"),
    ),
    (
        "脚本或安装路径",
        re.compile(r"(?i)\b[A-Za-z]:[\\/]+Program Files(?: \(x86\))?[\\/]"),
    ),
    ("脚本或安装路径", re.compile(r"(?i)Jarvis-AI-OS[\\/][^\s\"'<>|]+")),
    # 层级字段
    (
        "层级字段",
        re.compile(r"(?i)\b(parent[_-]?id|root[_-]?id|depth|ancestors?|ancestor[_-]?ids?)\b"),
    ),
    # 密钥与令牌（各家独立模式，避免与脱敏共用同一条正则）
    ("密钥或令牌", re.compile(r"(?i)-----BEGIN [A-Z0-9 ]*(?:PRIVATE KEY(?: BLOCK)?|NKEY SEED)-----")),
    ("密钥或令牌", re.compile(
        r"PuTTY-User-Key-File-\d+:[\s\S]*?Private-Lines:\s*\d+\s+"
        r"(?!\*\*\*REDACTED\*\*\*)[A-Za-z0-9+/=]{20,}")),
    ("密钥或令牌", re.compile(r"\$ANSIBLE_VAULT;")),
    ("密钥或令牌", re.compile(
        r"\$(?:argon2(?:id|i|d)\$|2[aby]\$\d{2}\$[./A-Za-z0-9]{53}"
        r"|[156y7]\$(?:rounds=\d+\$)?[^$\s\"']+\$[./A-Za-z0-9]{16,})")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:authorization|proxy-authorization)\s*:\s*"
        r"(?:ntlm|negotiate|kerberos|spnego)\s+" + _BENIGN_VALUE
        + r"[A-Za-z0-9._~+/=-]{8,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:authorization|proxy-authorization)\s*:\s*"
        r"(?:aws4-hmac-sha256|hawk|oauth)\s+" + _BENIGN_VALUE + r"\S")),
    ("密钥或令牌", re.compile(
        r"\b(?:dckr_pat_[A-Za-z0-9_-]{16,}|gl(?:sa|c)_[A-Za-z0-9_-]{16,}"
        r"|NRAK-[A-Z0-9]{16,}|PMAK-[A-Za-z0-9-]{16,}"
        r"|pscale_(?:tkn|pw)_[A-Za-z0-9_-]{16,}|rnd_[A-Za-z0-9]{16,}"
        r"|sb_secret_[A-Za-z0-9_-]{16,}|tvly-(?:dev-)?[A-Za-z0-9_-]{16,}"
        r"|jina_[A-Za-z0-9]{20,}|csk-[A-Za-z0-9]{16,}"
        r"|(?:ck|cs)_[0-9a-f]{32,}|LTAI[A-Za-z0-9]{12,}|AKID[A-Za-z0-9]{16,}"
        r"|pat-(?:na1|eu1|ap1)-[0-9a-f-]{20,}|pk_\d{8}[A-Z0-9]{20,}"
        r"|sgp_[A-Za-z0-9_-]{20,}|sq[au]_[0-9a-f]{32,}"
        r"|bkua_[A-Za-z0-9_-]{20,}|CCIPAT_[A-Za-z0-9_-]{16,}"
        r"|sdk-[A-Za-z0-9]{32,}|secret-[A-Za-z0-9]{32,}"
        r"|key-[0-9a-f]{32}\b|re_[A-Za-z0-9]{32,}"
        r"|sk_(?:sbox_)?[A-Za-z0-9]{24,}|[xyzt]prv[A-Za-z0-9]{50,}"
        r"|SWMTKN-1-[A-Za-z0-9-]{20,}|K10[0-9a-f]{64}::(?:server|agent):\S+"
        r"|token-[a-z0-9]{5}:[A-Za-z0-9]{16,}|sha256~[A-Za-z0-9._-]{16,}"
        r"|oy2[A-Za-z0-9]{20,}|cio[A-Za-z0-9]{20,}|rubygems[A-Za-z0-9]{20,}"
        r"|atlasv1\.[A-Za-z0-9._-]{16,}|pul-[A-Za-z0-9]{16,}"
        r"|00[A-Za-z0-9_-]{38,}|secret-(?:test|live)-[A-Za-z0-9=_-]{16,}"
        r"|dyn_[A-Za-z0-9]{20,})")),
    ("密钥或令牌", re.compile(r"\bFlyV1\s+fm\d_[A-Za-z0-9_-]{16,}")),
    ("密钥或令牌", re.compile(r"\bfo1_[A-Za-z0-9_-]{16,}")),
    ("密钥或令牌", re.compile(r"(?i)-{4,5} ?BEGIN PGP MESSAGE ?-{4,5}")),
    ("密钥或令牌", re.compile(r"\b1/\d{10,}:[0-9a-f]{32}\b")),
    ("密钥或令牌", re.compile(r"\bF[Qw]oGZXIvYXdzE[A-Za-z0-9._~+/=-]{20,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:machine\s+\S+\s+login\s+\S+\s+)?(?:password|passwd)\s+(?:is\s+)?"
        r"(?!(?:instructions?|guide|policy|reset|manager|requirements?|"
        r"expir(?:y|ed|es)|length|field|input|box|page|screen|form|"
        r"protection|authentication|recovery|change|update|check|"
        r"validation|strength|history|age|complexity)\b)"
        r"(?=(?:[^\s]*\d|[^\s]{12,}\b))" + _BENIGN_VALUE + r"\S")),
    ("密钥或令牌", re.compile(r"(?i)\bsk-[A-Za-z0-9_-]{8,}")),
    ("密钥或令牌", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{8,}")),
    ("密钥或令牌", re.compile(r"\bxai-[A-Za-z0-9]{16,}")),
    # 下面这批前缀与 ``_SECRET_PATTERNS`` 一一对应，但正则各写一遍：
    # 自检必须独立于脱敏，否则"漏一类"会被同一份规则原样漏过去。
    ("密钥或令牌", re.compile(r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,}")),
    ("密钥或令牌", re.compile(r"\bhf_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\br8_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bdapi[0-9a-f]{16,}")),
    ("密钥或令牌", re.compile(r"\bya29\.[A-Za-z0-9._-]{10,}")),
    ("密钥或令牌", re.compile(r"\bxapp-[A-Za-z0-9-]{10,}")),
    ("密钥或令牌", re.compile(r"\bnpm_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bpypi-[A-Za-z0-9._-]{20,}")),
    ("密钥或令牌", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("密钥或令牌", re.compile(r"\bglpat-[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bATATT[A-Za-z0-9._-]{10,}")),
    ("密钥或令牌", re.compile(r"\bwhsec_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}")),
    ("密钥或令牌", re.compile(r"\bshp(?:at|ss|ca|pa)_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\bsq0(?:atp|csp)-[A-Za-z0-9_-]{16,}")),
    ("密钥或令牌", re.compile(r"\bEAACEdEose0cBA[A-Za-z0-9]{10,}")),
    ("密钥或令牌", re.compile(r"\b1//0[A-Za-z0-9_-]{20,}")),
    ("密钥或令牌", re.compile(r"\bSK[0-9a-f]{32}\b")),
    ("密钥或令牌", re.compile(r"\blin_api_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bntn_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bsecret_[A-Za-z0-9]{32,}")),
    ("密钥或令牌", re.compile(r"\bpat[A-Za-z0-9]{14}\.[0-9a-f]{32,}")),
    ("密钥或令牌", re.compile(r"\bdp\.(?:st|pt|sa|scim|audit)\.[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bhv[sb]\.[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bgl(?:rt|dt|soat|cbt|agent)-[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bdo[oprt]_v1_[0-9a-f]{32,}")),
    ("密钥或令牌", re.compile(r"\bHRKU-[0-9a-fA-F-]{20,}")),
    ("密钥或令牌", re.compile(r"\b[A-Za-z0-9_-]{24,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,}")),
    ("密钥或令牌", re.compile(r"\bxprv[A-Za-z0-9]{50,}")),
    ("密钥或令牌", re.compile(r"\bpplx-[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\bsbp_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\btskey-(?:api|auth|client)-[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bAGE-SECRET-KEY-1[A-Z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bsntrys_eyJ[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bphx_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\blsv2_(?:pt|sk)_[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bpcsk_[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bfw_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bops_eyJ[A-Za-z0-9._-]{16,}")),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)<(?:password|passwd|api[_-]?key|secret|token|credential|"
            r"private[_-]?key|client[_-]?secret|verification[_-]?code)>"
            + _BENIGN_VALUE + r"[^<\s]{4,}<"
        ),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?im)^[ \t]*(?:[-*][ \t]*)?(?:passwords?|passwd|api[_-]?key|"
            r"secret|token|credentials?|private[_-]?key|client[_-]?secret|"
            r"passphrase)\s*:\s*[|>][+-]?\d?[ \t]*\r?\n[ \t]+"
            + _BENIGN_VALUE + r"\S"
        ),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)(?<![A-Za-z0-9])(?:seed[ _-]?phrase|mnemonic(?:[ _-]?phrase)?|助记词|恢复短语|种子短语|钱包种子|私钥短语|备份短语"
            r"|backup[ _-]?codes?|recovery[ _-]?codes?)"
            r"\s*[\"']?\s*(?:(?:[=:：＝]|%3[da]|\\u003[da])\s*|\s+(?!(?:is|should|must|never|stored|explained)\b)(?=(?:\S+\s+){5,}\S+))" + _BENIGN_VALUE
            + r"(?!(?:none|configured|unconfigured|unset|missing|present|"
            r"required|optional|redacted|masked|hidden|disabled|enabled)\b)\S"
        ),
    ),
    ("密钥或令牌", re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}")),
    ("密钥或令牌", re.compile(r"\bgsk_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{12,}")),
    ("密钥或令牌", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{8,}")),
    ("密钥或令牌", re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{4,}")),
    (
        "密钥或令牌",
        re.compile(r"(?i)\bBearer[\s:]+[\"']?" + _BENIGN_VALUE + r"[A-Za-z0-9._~+/=:-]{8,}"),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)\bBasic\s+"
            r"(?=[A-Za-z0-9+/=]*\d|[A-Za-z0-9+/=]*[+/=]|"
            r"(?=[A-Za-z0-9+/=]*(?-i:[a-z]))(?=[A-Za-z0-9+/=]*(?-i:[A-Z])))"
            r"[A-Za-z0-9+/]{8,}={0,2}"
        ),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)\bDigest\s+(?:username|realm|nonce|uri|response|qop|nc|"
            r"cnonce|algorithm|opaque)\s*="
        ),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)(?<![A-Za-z])(?:recovery[_-]?code|passphrase|pass[_-]?phrase)\s*"
            r"[\"']?\s*[=:：＝]\s*" + _BENIGN_VALUE
            + r"(?!(?:configured|unconfigured|none|unset|missing|present|"
            r"required|optional|redacted|masked|hidden|true|false|null|"
            r"mock|test|demo|default|unknown|disabled|enabled)\b)\S{3,}"
        ),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)(?<![A-Za-z0-9])(?<!without[_-])(?<!has[_-])(?:api[_-]?keys?|access[_-]?key|secret[_-]?key|"
            r"(?:aws[_-]?)?secret[_-]?access[_-]?key|azure[_-]?key|subscription[_-]?key|"
            r"integrity[_-]?key|account[_-]?key|shared[_-]?access[_-]?signature|"
            r"signing[_-]?key|private[_-]?key(?:[_-]?id)?|token|pass(?:word|[_ ]word)s?|passwd|pwd|"
            r"otp(?:[_-]?code)?|totp(?:[_-]?secret)?|pin(?:[_-]?code)?|ssn|"
            r"verification[_-]?code|security[_-]?code|(?:cvv|cvc)2?|"
            r"social[_-]?security(?:[_-]?number)?|"
            r"recovery[_-]?codes?|backup[_-]?codes?|auth[_-]?code|backup[_-]?phrase|restore[_-]?phrase|secret[_-]?phrase|login[_-]?code|access[_-]?code|"
            r"code[_-]?verifier|client[_-]?assertion|"
            r"pgpassword|rediscli[_-]?auth|db[_-]?pass|passcode|activation[_-]?code|"
            r"password[_-]?salt|keytab|saml[_-]?response|seed[_-]?hex|"
            r"pass|auth|seed|psk|hmac|"
            r"signature|snmp[_-]?community|community[_-]?string|shared[_-]?access[_-]?key|"
            r"session[_-]?id|sessionid|phpsessid|jsessionid|connect\.sid|sid|"
            r"preshared[_-]?key|client[_-]?key[_-]?data|userpassword|"
            r"x-session|x-honeycomb-team|"
            r"priv[_-]?key|secret[_-]?id|application[_-]?key|"
            r"clear[_-]?text[_-]?password|rpc[_-]?password|rpc[_-]?auth|"
            r"master[_-]?auth|auth[_-]?pass|cbor[_-]?hex|macaroon|"
            r"client[_-]?secret|access[_-]?token|id[_-]?token|auth[_-]?token|"
            r"refresh[_-]?token|session[_-]?token|cookie|credentials?|secrets?|key|"
            r"(?-i:[a-z][a-z0-9]*?(?:ApiKey|AccessKey|SecretKey|PrivateKey|"
            r"ClientSecret|AccessToken|RefreshToken|AuthToken|SessionToken)"
            r"|(?!has|is|with)[a-z][a-z0-9]*Password|[A-Z]{2,}Password)"
            r")\s*"
            r"[\"']?\s*(?:=>|::|[=:：＝]|%3[da]|\\u003[da])\s*"
            # Value must contain an ASCII alnum (see _KV_SECRET):
            # Chinese prose after "Key：" is not a credential.
            + _BENIGN_VALUE + r"(?=\S{3,})\S*[A-Za-z0-9]\S*"
        ),
    ),
    # URL 查询参数里的凭据（``?key=`` / ``&sig=`` ...）。脱敏后值是
    # ``***REDACTED***``，负向断言保证自检不会把占位符当泄漏。
    (
        "密钥或令牌",
        re.compile(
            r"(?i)[?&#;](?:key|api[_-]?key|appid|sig|(?:x-(?:amz|goog)-)?signature|"
            r"auth|code|ticket|access|token|session[_-]?id|sid|auth[_-]?code|"
            r"access[_-]?token|id[_-]?token|refresh[_-]?token|dkey)"
            r"\s*=\s*" + _BENIGN_VALUE + r"[^\s&#]{3,}"
        ),
    ),
    ("密钥或令牌", re.compile(r"(?i)\b(?:authorization|proxy-authorization)\s*:\s*(?:api[-_ ]?key|token)\s+" + _BENIGN_VALUE + r"[A-Za-z0-9._~+/=:-]{6,}")),
    # Cookie / Set-Cookie 整行多段。
    (
        "密钥或令牌",
        re.compile(r"(?i)\b(?:set-)?cookie\s*:\s*" + _BENIGN_VALUE + r"\S"),
    ),
    (
        "密钥或令牌",
        re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^:/\s@]*:" + _BENIGN_VALUE + r"[^@/\s]+@"),
    ),
    (
        "密钥或令牌",
        re.compile(r"(?:密码|口令|密钥|令牌|凭证|私钥|验证码|动态码|安全码|授权码|邀请码|重置码|校验码|登录码|访问码|激活码|兑换码|确认码|礼品卡|注册码|恢复码|备用码|卡密|凭据|连接字符串|连接串|会话|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码|密令|暗号|暗语|通行证|数字证书|证书|数字签名|签名|生物特征|指纹|人脸|声纹|虹膜|密保问题|安全问题|密匙|秘钥|恢复短语|备份码|密钥对|密钥库|信任库|掌纹|生物识别|授权码|许可码|银行卡号|身份证号|护照号|证件号|防伪码|会员卡号|卡号|密钥文件|证书文件|私钥文件|银行账号|银行卡账号|支付账号|收款账号|账户号|身份证|护照|驾驶证|社保号|医保号|纳税人识别号|统一社会信用代码|银行账户|支付账户|收款账户|账户信息|银行信息|支付信息|证件信息|登录账号|用户账号|公积金账号|开户账号|结算账号|工资账号|营业执照号|组织机构代码|行驶证|开户行|对公账户|私人账户|卡片信息|身份信息|个人信息|联系方式|手机号码|电话号码|邮箱地址|家庭住址|通讯地址|收货地址|会员号|客户号|员工号|学号|工号|车牌号|发动机号|车架号|设备号|序列号|许可证号|病历号|住院号|档案号|信用代码|机构代码|证书号|出生证号|结婚证号|房产证号|不动产权号|订单号|发票号|保单号|理赔号|合同号|运单号|快递单号|物流单号|提单号|箱号|批号|房号|座位号|航班号|车次号|预订号|预约号|交易号|流水号|支付单号|退款单号|工单号|案件号|案号|出生日期|生日|母亲姓名|工资单|工资|薪资|收入|存款余额|账户余额|信用分|征信|经纬度|实时位置|定位信息|车牌|车辆识别号|签证号|工作许可|居留许可|出生证明|结婚证|死亡证明|房产证|土地证|行驶证号|保险单|银行流水|纳税申报|病史|诊断|处方|血型|基因数据|位置历史|浏览历史|搜索历史|聊天记录|通话记录|消息记录|收货人|收件人|紧急联系人|家庭成员|配偶姓名|子女姓名|信用额度|可用额度|贷款金额|房贷金额|年收入|净资产|养老金|退休账户|投资账户|证券账户|存款金额|取款金额|转账金额|汇款金额|付款金额|退款金额|钱包余额|现金余额|积分余额|理赔金额|赔偿金额|遣散费|奖金金额|时薪|月租|押金金额|医疗账单|住院账单|保险费|免赔额|处方编号|患者姓名|患者编号|病历编号|健康记录|疫苗记录|用药清单|治疗方案|心理健康|精神病史|残疾状况|怀孕状况|艾滋病状况|药检结果|基因检测|面部识别|虹膜扫描|政治倾向|宗教信仰|工会会员|投票记录|犯罪记录|逮捕记录|法院记录|离婚判决|抚养协议|赡养费|破产申请|债务金额|信用报告|信用历史|付款历史|购买历史|订单历史|交易历史|登录历史|访问历史|活动历史|使用历史|观看历史|下载历史|背景调查|安全许可|车库密码|员工工牌|门禁卡|蓝牙地址|托管账户|信托基金|年金金额|股票持仓|投资组合|退税金额|失业救济|社保待遇|伤残待遇|退伍军人待遇|医保编号|医疗补助编号|健康计划编号|受益人姓名|最近亲属|化验结果|检查结果|活检结果|过敏清单|免疫记录|牙科记录|治疗笔记|咨询笔记|物质滥用|成瘾史|性健康|生殖健康|生育治疗|流产记录|当前位置|工作地址|私人消息|私信内容|聊天日志|通话日志|短信记录|语音信箱|联系人列表|日记条目|搜索查询|绩效评估|处分记录|离职原因|薪酬记录|薪酬包|股票期权|股权授予|人事档案|员工记录|成绩单|平均绩点|考试成绩|学生档案|成绩报告|诉讼详情|和解协议|认罪协议|缓刑记录|假释记录|限制令|保护令|移民状态|签证状态|公民身份|遣返记录|庇护申请|寄养记录|收养记录|代孕协议|婚前协议|遗嘱文件|遗产计划|授权委托书|生前遗嘱|预先指示|器官捐献状态|献血记录|疫苗接种状态|性病检测结果|生育状况|月经史|睡眠数据|心率数据|步数数据|体重历史|饮食限制|性取向|性别认同|种族背景|部落归属|退伍军人身份|婚姻状况|家庭状况|月度开支|消费习惯|购物习惯|阅读习惯|媒体消费|政治观点|投票历史|捐赠历史|慈善捐款|竞选捐款|账户持有人|持卡人姓名|出生地|血压|胆固醇|贷款余额|信用卡余额|可用余额|当前余额|总余额|期初余额|期末余额|未还余额|广告标识|浏览数据|位置数据|应纳税所得额|雇主名称|工作邮箱|个人邮箱|家庭电话|微信号|QQ号|恢复邮箱|安全答案|父亲姓名|监护人姓名|证人姓名|主管姓名|经理姓名|同事姓名|房东姓名|租客姓名|邻居姓名|朋友姓名|伴侣姓名|丈夫姓名|妻子姓名|儿子姓名|女儿姓名|兄弟姓名|姐妹姓名|祖母姓名|祖父姓名|叔叔姓名|阿姨姓名|表哥姓名|侄子姓名|侄女姓名|储蓄余额|支票余额|欠款金额|最低还款|信用利用率|股票组合|债券持仓|加密货币持仓|比特币余额|以太坊余额|股息收入|租金收入|养老金收入|社保收入|抚养费金额|税款欠款|预扣税额|首付金额|水电费|电费账单|电话费账单|自付上限|住院费用|医疗费用|血糖值|心率值|体重值|听力测试|核磁结果|疫苗接种日期|当前用药|药物剂量|胰岛素剂量|抑郁评分|焦虑评分|成瘾治疗|康复记录|孕检结果|生育检查|基因检测结果|血检结果|尿检结果|癌症分期|艾滋检测|性病检测|预产期|末次月经|出生体重|新生儿筛查|学习成绩|智商分数|学费金额|奖学金金额|工作经历|就业经历|推荐人姓名|背景调查结果|指纹记录|声纹样本|面部扫描|虹膜数据|屏幕使用时间|应用使用记录|网站访问记录|搜索词条|购物清单|收藏清单|保存地址|支付方式|银行卡信息|礼品卡信息|航空里程|酒店积分|返现余额|商店积分|拒付金额|判决金额|留置金额|法拍金额|工资扣押|抚养条款|探视安排|离婚条款|婚前协议条款|遗嘱内容|信托内容|遗产价值|继承金额|受益人指定|医疗指令|收养文件|移民文件|签证申请|绿卡申请|入籍申请|社保卡信息|医保卡信息|保险卡信息|员工工牌号|健身会员|俱乐部会员|工会会费|教会捐赠|政治捐赠|党派归属|约会资料|赌博记录|博彩记录|彩票奖金|饮酒记录|吸烟记录|吸毒记录|大麻使用|阿片使用|账号|密保)\s*(?:[=:：＝]|是)\s*" + _BENIGN_VALUE + r"\S{4,}"
                   r"|(?:密码|口令|密钥|令牌|凭证|私钥|助记词|种子短语|钱包种子|私钥短语|备份短语|凭据|连接字符串|连接串|会话|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码|密令|暗号|暗语|通行证|数字证书|证书|数字签名|签名|生物特征|指纹|人脸|声纹|虹膜|密保问题|安全问题|密匙|秘钥|恢复短语|备份码|密钥对|密钥库|信任库|掌纹|生物识别|授权码|许可码|银行卡号|身份证号|护照号|证件号|防伪码|会员卡号|卡号|密钥文件|证书文件|私钥文件|银行账号|银行卡账号|支付账号|收款账号|账户号|身份证|护照|驾驶证|社保号|医保号|纳税人识别号|统一社会信用代码|银行账户|支付账户|收款账户|账户信息|银行信息|支付信息|证件信息|登录账号|用户账号|公积金账号|开户账号|结算账号|工资账号|营业执照号|组织机构代码|行驶证|开户行|对公账户|私人账户|卡片信息|身份信息|个人信息|联系方式|手机号码|电话号码|邮箱地址|家庭住址|通讯地址|收货地址|会员号|客户号|员工号|学号|工号|车牌号|发动机号|车架号|设备号|序列号|许可证号|病历号|住院号|档案号|信用代码|机构代码|证书号|出生证号|结婚证号|房产证号|不动产权号|订单号|发票号|保单号|理赔号|合同号|运单号|快递单号|物流单号|提单号|箱号|批号|房号|座位号|航班号|车次号|预订号|预约号|交易号|流水号|支付单号|退款单号|工单号|案件号|案号|出生日期|生日|母亲姓名|工资单|工资|薪资|收入|存款余额|账户余额|信用分|征信|经纬度|实时位置|定位信息|车牌|车辆识别号|签证号|工作许可|居留许可|出生证明|结婚证|死亡证明|房产证|土地证|行驶证号|保险单|银行流水|纳税申报|病史|诊断|处方|血型|基因数据|位置历史|浏览历史|搜索历史|聊天记录|通话记录|消息记录|收货人|收件人|紧急联系人|家庭成员|配偶姓名|子女姓名|信用额度|可用额度|贷款金额|房贷金额|年收入|净资产|养老金|退休账户|投资账户|证券账户|存款金额|取款金额|转账金额|汇款金额|付款金额|退款金额|钱包余额|现金余额|积分余额|理赔金额|赔偿金额|遣散费|奖金金额|时薪|月租|押金金额|医疗账单|住院账单|保险费|免赔额|处方编号|患者姓名|患者编号|病历编号|健康记录|疫苗记录|用药清单|治疗方案|心理健康|精神病史|残疾状况|怀孕状况|艾滋病状况|药检结果|基因检测|面部识别|虹膜扫描|政治倾向|宗教信仰|工会会员|投票记录|犯罪记录|逮捕记录|法院记录|离婚判决|抚养协议|赡养费|破产申请|债务金额|信用报告|信用历史|付款历史|购买历史|订单历史|交易历史|登录历史|访问历史|活动历史|使用历史|观看历史|下载历史|背景调查|安全许可|车库密码|员工工牌|门禁卡|蓝牙地址|托管账户|信托基金|年金金额|股票持仓|投资组合|退税金额|失业救济|社保待遇|伤残待遇|退伍军人待遇|医保编号|医疗补助编号|健康计划编号|受益人姓名|最近亲属|化验结果|检查结果|活检结果|过敏清单|免疫记录|牙科记录|治疗笔记|咨询笔记|物质滥用|成瘾史|性健康|生殖健康|生育治疗|流产记录|当前位置|工作地址|私人消息|私信内容|聊天日志|通话日志|短信记录|语音信箱|联系人列表|日记条目|搜索查询|绩效评估|处分记录|离职原因|薪酬记录|薪酬包|股票期权|股权授予|人事档案|员工记录|成绩单|平均绩点|考试成绩|学生档案|成绩报告|诉讼详情|和解协议|认罪协议|缓刑记录|假释记录|限制令|保护令|移民状态|签证状态|公民身份|遣返记录|庇护申请|寄养记录|收养记录|代孕协议|婚前协议|遗嘱文件|遗产计划|授权委托书|生前遗嘱|预先指示|器官捐献状态|献血记录|疫苗接种状态|性病检测结果|生育状况|月经史|睡眠数据|心率数据|步数数据|体重历史|饮食限制|性取向|性别认同|种族背景|部落归属|退伍军人身份|婚姻状况|家庭状况|月度开支|消费习惯|购物习惯|阅读习惯|媒体消费|政治观点|投票历史|捐赠历史|慈善捐款|竞选捐款|账户持有人|持卡人姓名|出生地|血压|胆固醇|贷款余额|信用卡余额|可用余额|当前余额|总余额|期初余额|期末余额|未还余额|广告标识|浏览数据|位置数据|应纳税所得额|雇主名称|工作邮箱|个人邮箱|家庭电话|微信号|QQ号|恢复邮箱|安全答案|父亲姓名|监护人姓名|证人姓名|主管姓名|经理姓名|同事姓名|房东姓名|租客姓名|邻居姓名|朋友姓名|伴侣姓名|丈夫姓名|妻子姓名|儿子姓名|女儿姓名|兄弟姓名|姐妹姓名|祖母姓名|祖父姓名|叔叔姓名|阿姨姓名|表哥姓名|侄子姓名|侄女姓名|储蓄余额|支票余额|欠款金额|最低还款|信用利用率|股票组合|债券持仓|加密货币持仓|比特币余额|以太坊余额|股息收入|租金收入|养老金收入|社保收入|抚养费金额|税款欠款|预扣税额|首付金额|水电费|电费账单|电话费账单|自付上限|住院费用|医疗费用|血糖值|心率值|体重值|听力测试|核磁结果|疫苗接种日期|当前用药|药物剂量|胰岛素剂量|抑郁评分|焦虑评分|成瘾治疗|康复记录|孕检结果|生育检查|基因检测结果|血检结果|尿检结果|癌症分期|艾滋检测|性病检测|预产期|末次月经|出生体重|新生儿筛查|学习成绩|智商分数|学费金额|奖学金金额|工作经历|就业经历|推荐人姓名|背景调查结果|指纹记录|声纹样本|面部扫描|虹膜数据|屏幕使用时间|应用使用记录|网站访问记录|搜索词条|购物清单|收藏清单|保存地址|支付方式|银行卡信息|礼品卡信息|航空里程|酒店积分|返现余额|商店积分|拒付金额|判决金额|留置金额|法拍金额|工资扣押|抚养条款|探视安排|离婚条款|婚前协议条款|遗嘱内容|信托内容|遗产价值|继承金额|受益人指定|医疗指令|收养文件|移民文件|签证申请|绿卡申请|入籍申请|社保卡信息|医保卡信息|保险卡信息|员工工牌号|健身会员|俱乐部会员|工会会费|教会捐赠|政治捐赠|党派归属|约会资料|赌博记录|博彩记录|彩票奖金|饮酒记录|吸烟记录|吸毒记录|大麻使用|阿片使用|账号|密保)\s+" + _BENIGN_VALUE
                   + r"(?=(?:[^\s]*\d|[^\s]{12,}\b))\S{4,}"),
    ),
    (
        "密钥或令牌",
        re.compile(r"(?i)\b(?:x-api-key|api-key|x-auth-token)\s+[A-Za-z0-9._~+/=-]{8,}"),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)https://hooks\.slack\.com/services/(?!\*\*\*REDACTED)[^\s\"'<>]+"
            r"|https://(?:discord|discordapp)\.com/api/webhooks/\d+/"
            r"(?!\*\*\*REDACTED)[^\s\"'<>]+"
        ),
    ),
    ("密钥或令牌", re.compile(r"(?<!\d)\d{8,10}:[A-Za-z0-9_-]{30,}\b")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:authorization|proxy-authorization)\s*:\s*"
        r"(?!basic\b|bearer\b|digest\b|token\b|api[-_ ]?key\b)"
        r"[A-Za-z][A-Za-z0-9_-]*\s+" + _BENIGN_VALUE
        + r"(?=[^\s]*(?:\d|[._~+/=-])[^\s]{7,}|[^\r\n]*=)\S")),
    ("密钥或令牌", re.compile(
        r"(?i)https://[^\s/]*(?:alchemy\.com/v2|infura\.io/v3|"
        r"quiknode\.pro|blastapi\.io|p2pify\.com|getblock\.io|"
        r"nodereal\.io/v1|blockpi\.network/v1/rpc|tenderly\.co|"
        r"conduit\.xyz|thirdweb\.com)/" + _BENIGN_VALUE + r"[A-Za-z0-9_-]{16,}"
        r"|https://(?:rpc\.ankr\.com|[^\s/]*moralis-nodes\.com)"
        r"/[A-Za-z0-9_-]+/" + _BENIGN_VALUE + r"[A-Za-z0-9_-]{16,}"
        r"|https://logs-01\.loggly\.com/inputs/[0-9a-f-]{36}"
        r"|https://[A-Za-z0-9_-]{16,}(?::[^@/\s]+)?@[^\s/]*ingest\.sentry\.io")),
    ("密钥或令牌", re.compile(
        r":\d+:[0-9a-fA-F]{32}:[0-9a-fA-F]{32}:::|\*[0-9A-F]{40}\b"
        r"|\bmd5[0-9a-f]{32}\b|\$apr1\$[^$\s]+\$[./A-Za-z0-9]{22}"
        r"|\{(?:SHA|SSHA|MD5|CRYPT)\}[A-Za-z0-9+/=]{16,}"
        r"|\$9\$[A-Za-z0-9./+-]{10,}"
        r"|(?i:\bpassword\s+(?:ENC\s+\S+|7\s+[0-9A-Fa-f]{4,}))"
        r"|(?i:untrusted comment: (?:minisign|signify) secret key\s*\r?\n?"
        r"RWR[A-Za-z0-9+/=]{16,})"
        r"|(?i:-{4,5} ?BEGIN [A-Z0-9 ]*PRIVATE KEY)")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:requirepass\s+|unseal[\s_-]?key(?:\s+\d+)?\s*[:=]\s*)"
        + _BENIGN_VALUE + r"\S{3,}"
        r"|\bldapsearch\b[^\r\n]*?\s-w\s+" + _BENIGN_VALUE + r"\S{3,}"
        r"|(?i:--token\s+[a-z0-9]{6}\.[a-z0-9]{16}\b)")),
    ("密钥或令牌", re.compile(
        r"(?i)\bsshpass\s+-p\s*" + _BENIGN_VALUE + r"\S{4,}"
        r"|\b(?:curl|wget)\b[^\r\n]*?\s(?:-u|--user)[=\s]+[^\s:@/]+:"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|\b(?:mysql|mariadb|mysqldump|mariadb-dump)\b[^\r\n]*?\s-p"
        r"(?=[^\s-])" + _BENIGN_VALUE + r"\S{4,}"
        r"|\b(?:docker|podman|nerdctl)\s+login\b[^\r\n]*?"
        r"\s(?:-p|--password)[=\s]+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bredis-cli\b[^\r\n]*?\s(?:-a|--pass)[=\s]+"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|\b(?:mongosh|mongo)\b[^\r\n]*?\s(?:-p|--password)[=\s]+"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|\bhtpasswd\s+-b(?![a-z]*n)\w*\s+\S+\s+\S+\s+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bgpg\b[^\r\n]*?\s--passphrase(?:-fd)?[=\s]+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bzip\b[^\r\n]*?\s-P\s*" + _BENIGN_VALUE + r"\S{4,}"
        r"|\b(?:7z|7za|rar)\b[^\r\n]*?\s-p" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bopenssl\b[^\r\n]*?\s-pass\s+pass:" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bConvertTo-SecureString\b[^\r\n]*?\s-String\s+[\"']" + _BENIGN_VALUE + r"[^\"']{4,}"
        r"|\b(?:os\.)?environ\s*\[\s*[\"'][^\"']*(?:password|passwd|token|"
        r"secret|api[_-]?key|credential)[^\"']*[\"']\s*\]\s*=\s*[\"']"
        + _BENIGN_VALUE + r"[^\"']{4,}"
        r"|\bprocess\.env\.[A-Za-z0-9_]*(?:PASSWORD|PASSWD|TOKEN|SECRET|"
        r"API[_-]?KEY|CREDENTIAL)[A-Za-z0-9_]*\s*=\s*[\"']"
        + _BENIGN_VALUE + r"[^\"']{4,}")),
    ("密钥或令牌", re.compile(r"\bs[^\w\s]k-[A-Za-z0-9_-]{8,}")),
    ("密钥或令牌", re.compile(r"\b[5KL][1-9A-HJ-NP-Za-km-z]{50,51}\b")),
    ("密钥或令牌", re.compile(
        r"(?i)https?://[^\s/]+/(?:magic[-_]?link|magic|reset[-_]?password|"
        r"password[-_]?reset|reset|invite|invitation|verify[-_]?email|verify|"
        r"confirm(?:ation)?|activat(?:e|ion)|unlock|sign[-_]?in|login|auth)/"
        + _BENIGN_VALUE
        + r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}")),
    ("密钥或令牌", re.compile(
        r"\b(?:nvapi-[A-Za-z0-9_-]{16,}|nfp_[A-Za-z0-9_-]{16,}"
        r"|sk_car_[A-Za-z0-9_-]{16,}|as-[A-Za-z0-9]{22,})")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:password\s+|identified\s+by\s+)(['\"])"
        + _BENIGN_VALUE + r"[^'\"]+\1"
        r"|\bidentified\s+by\s+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bacl\s+setuser\b[^\r\n]*?\s[><]" + _BENIGN_VALUE + r"\S{4,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:verification|security|reset|magic|invite|confirmation|"
        r"one[- ]time|pin|auth|login|access|otp|activation|device|user|pairing|link|setup|enrollment|provisioning|claim|redeem|redemption|promo|discount|secret|entry|door|gate|lock|alarm|safe|vault|bank|card|temporary|temp|signin|sign-in|two-step|step-up|challenge|unlock|verify|email|sms|text|phone|mobile|whatsapp|telegram|mnemonic|response|check|control|safety|rescue|emergency|master|override|bypass|admin|root|superuser|maintenance|service|technician|installer|dealer|factory|engineering|debug|diagnostic)\s+code\s*(?:is\s+|[:=]\s*)?"
        + _BENIGN_VALUE
        + r"(?:\d{3}[ -]\d{3}\b|"
        r"(?=[A-Za-z0-9]*\d|(?=[A-Za-z0-9]*(?-i:[A-Z]))(?=[A-Za-z0-9]*(?-i:[a-z])))"
        r"[A-Za-z0-9]{4,})"
        r"|(?:验证码|动态码|安全码|授权码|邀请码|重置码|校验码|登录码|访问码|激活码|兑换码|确认码|礼品卡|注册码|恢复码|备用码|卡密|通行码|门禁码|配对码|设备码|用户码|礼品码|优惠码|临时码|一次性码|短信码|邮箱码|手机码)\s*(?:是\s*)?"
        + _BENIGN_VALUE + r"(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{4,}")),
    ("密钥或令牌", re.compile(
        r"(?i)(?<![A-Za-z0-9])(?:invite|magic|reset|confirm(?:ation)?|"
        r"verif(?:y|ication)|unlock|activat(?:e|ion))[_-]?(?:code|link)"
        r"\s*[\"']?\s*[=:：＝]\s*" + _BENIGN_VALUE + r"\S{4,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:x-csrf-?token|x-xsrf-?token)\s*[:=]?\s+"
        + _BENIGN_VALUE + r"[A-Za-z0-9._~+/=-]{8,}")),
    ("密钥或令牌", re.compile(
        r"(?i)(?<![A-Za-z0-9_-])session\s*=\s*" + _BENIGN_VALUE
        + r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}")),
    ("密钥或令牌", re.compile(
        r"\b(?:cGFzc3dvcmQ6|cGFzc3dvcmQ9|YXBpX2tleTo|YXBpX2tleT0|dG9rZW46|"
        r"dG9rZW49|c2VjcmV0Og|c2VjcmV0PQ|c2st|QmVhcmVyIA|"
        r"Y2xpZW50X3NlY3JldDo|Y2xpZW50X3NlY3JldD0)[A-Za-z0-9+/=_-]{4,}")),
    ("密钥或令牌", re.compile(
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
        r"|\beyJhIjoi[A-Za-z0-9+/=_-]{40,}")),
    ("密钥或令牌", re.compile(
        r"(?i)https://open\.(?:feishu\.cn|larksuite\.com)/open-apis/bot/v2/hook/"
        + _BENIGN_VALUE + r"[^\s\"'<>]+"
        r"|https?://[^\s/]+/(?:webhooks?|hook)/" + _BENIGN_VALUE
        + r"(?=[A-Za-z0-9._~-]*\d|[A-Za-z0-9._~-]*(?-i:[A-Z]))[A-Za-z0-9._~-]{16,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:masterauth\s+|sentinel\s+auth-pass\s+"
        r"|snmp-server\s+community\s+|tacacs-server\b[^\r\n]*?\bkey\s+"
        r"|message-digest-key\s+\d+\s+md5\s+|key-string\s+"
        r"|authentication\s+text\s+|psksecret\s+ENC\s+"
        r"|password\s+(?:simple|cipher)\s+|access\s+grant\s*[:=]\s*)"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|(?i:\bsnmp-server\s+user\b[^\r\n]*?\bauth\s+(?:sha|md5)\s+)"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|(?i:\bsnmp-server\s+user\b[^\r\n]*?\bpriv\s+(?:aes|des)(?:\s+\d+)?\s+)"
        + _BENIGN_VALUE + r"\S{4,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:api(?:\s+|[_-])?token|access(?:\s+|[_-])?token|auth(?:\s+|[_-])?token|"
        r"refresh(?:\s+|[_-])?token|session(?:\s+|[_-])?token|token|api(?:\s+|[_-])?key|"
        r"secret(?:\s+|[_-])?key|private(?:\s+|[_-])?key|access(?:\s+|[_-])?key|"
        r"signing(?:\s+|[_-])?key|encryption(?:\s+|[_-])?key|master(?:\s+|[_-])?key|"
        r"client(?:\s+|[_-])?secret|session(?:\s+|[_-])?id|magic(?:\s+|[_-])?link|"
        r"passphrase|pass\s+phrase|pwd|otp|recovery\s+code|"
        r"backup\s+code|cookie|authorization|credentials?|recovery(?:\s+|[_-])?key|seed(?:\s+|[_-])?phrase|mnemonic(?:\s+phrase)?|wallet\s+seed|private\s+seed|backup\s+phrase|restore\s+phrase|secret\s+phrase|service\s+account\s+key|ssh\s+key|signing\s+secret|shared\s+secret|consumer\s+secret|client\s+key|consumer\s+key|license\s+key|activation\s+key|product\s+key|serial\s+key|decryption\s+key|passcode|pass\s+code|confirm(?:ation)?\s+code|referral\s+code|gift\s+card|voucher\s+code|coupon\s+code|jwt|signature|webhook\s+secret|app\s+secret|api\s+secret|network\s+key|pre-?shared\s+key|psk|two[-\s]factor\s+code|2fa\s+code|mfa\s+code|totp|hotp|authenticator\s+code|account\s+key|storage\s+key|connection\s+string|deploy\s+key|registration(?:\s+|[_-])?code|invitation(?:\s+|[_-])?code|session|csrf|oauth|pin|captcha|seed|wallet|keystore|truststore|activation\s+code|device\s+code|user\s+code|pairing\s+code|link\s+code|setup\s+code|enrollment\s+code|provisioning\s+code|claim\s+code|redeem\s+code|redemption\s+code|promo\s+code|discount\s+code|secret\s+code|entry\s+code|door\s+code|gate\s+code|lock\s+code|alarm\s+code|safe\s+code|vault\s+code|bank\s+code|card\s+code|temporary\s+code|temp\s+code|signin\s+code|sign-in\s+code|two-step\s+code|step-up\s+code|challenge\s+code|unlock\s+code|verify\s+code|email\s+code|sms\s+code|text\s+code|phone\s+code|mobile\s+code|whatsapp\s+code|telegram\s+code|cvv|cvc|recovery\s+phrase|(?:kerberos\s+|service\s+)?ticket|(?:saml\s+|client\s+)?assertion|code\s+verifier|verifier|(?:password\s+)?salt|(?:password\s+)?hash|macaroon|keytab|access\s+pass|pass|mnemonic\s+code|response\s+code|security\s+(?:question|answer)|biometric|fingerprint|face\s+id|voiceprint|certificate|digital\s+signature|nonce|attestation|keypair|key\s+pair|key\s+material|secret\s+material|backup\s+codes|recovery\s+codes|authenticator|cert(?:\s+chain)?|thumbprint|jwk|xprv|chain\s+code|entropy|credentials?\s+files?|secret\s+file|identity\s+file|key\s+file|keyfile|keychain|bitlocker|filevault|veracrypt|machine\s+identity|ssh\s+identity|provisioning\s+profile|service\s+account|(?:login|account|access|connection|server|database|ftp|smtp|payment|bank|card|billing)\s+details|(?:safe|lock|door|vault)\s+combination|combination\s+lock|social\s+security|ssn|passport\s+number|driver'?s?\s+licen[cs]e|tax\s+id|vat\s+number|iban|swift\s+code|routing\s+number|account\s+number|card\s+number|credit\s+card|debit\s+card|payment\s+card|bank\s+account|sort\s+code|gift\s+card\s+number|email\s+details|loyalty\s+card|(?:membership|member|customer|client|employee|student|loyalty|license|permit|registration|serial|insurance)\s+number|(?:account|customer|member|employee|user|client|tenant|subscription|device|hardware|machine|install|installation|activation|patient|national|resident|citizen|voter|employer)\s+id|health\s+insurance|medical\s+record|ein|duns|lei\s+code|swift\s+bic|bic\s+code|branch\s+code|ifsc|bsb|aba\s+number|clabe|cbu|(?:wallet|bitcoin|ethereum)\s+address|seed\s+words|recovery\s+words|screen\s+lock|pattern\s+lock|unlock\s+pattern|yubikey|smart\s+card|sim\s+card|esim|imei|imsi|iccid|mac\s+address|(?:order|invoice|tracking|policy|claim|reference|confirmation|reservation|transaction|parcel|waybill|container|plate|phone|mobile|telephone|case|ticket|seat|flight|room|batch|lot|contract|receipt|voucher|coupon|visa|mileage)\s+number|(?:transaction|payment|invoice|order|shipment|tracking|passport)\s+id|booking\s+reference|frequent\s+flyer|pnr|air\s+waybill|vin|license\s+plate|(?:ip|email|home|mailing|billing|shipping)\s+address|gps\s+coordinates|date\s+of\s+birth|birth\s+date|(?:mother\s+)?maiden\s+name|salary|account\s+balance|credit\s+score|gift\s+card\s+balance|(?:loyalty|reward)\s+points|green\s+card|work\s+permit|residence\s+permit|property\s+deed|land\s+title|vehicle\s+registration|insurance\s+policy|bank\s+statement|tax\s+return|pay\s+stub|payslip|medical\s+history|diagnosis|prescription|blood\s+type|genetic\s+data|dna\s+profile|(?:location|browsing|search|chat|call|message)\s+history|(?:credit\s+limit|available\s+credit|(?:loan|mortgage|pension|deposit|withdrawal|transfer|payment|refund|claim|settlement|bonus|deductible|alimony|debt)\s+amount|annual\s+income|net\s+worth|(?:retirement|investment|brokerage|savings|checking)\s+account|wire\s+transfer|(?:wallet|cash|points)\s+balance|severance\s+pay|hourly\s+wage|monthly\s+rent|security\s+deposit|(?:medical|hospital)\s+bill|insurance\s+premium|prescription\s+number|patient\s+name|medical\s+record\s+number|health\s+record|vaccination\s+record|medication\s+list|treatment\s+plan|mental\s+health|psychiatric\s+history|(?:disability|pregnancy|hiv)\s+status|(?:drug|genetic)\s+test|biometric\s+data|facial\s+recognition|voice\s+print|(?:retina|iris)\s+scan|(?:political|religious)\s+affiliation|union\s+membership|(?:voting|criminal|arrest|court)\s+record|divorce\s+decree|custody\s+agreement|child\s+support|bankruptcy\s+filing|credit\s+(?:report|history)|(?:payment|purchase|order|transaction|login|access|activity|usage|viewing|download)\s+history|background\s+check|security\s+clearance|clearance\s+level|garage\s+code|(?:employee|id|access)\s+badge|bluetooth\s+address|escrow\s+account|trust\s+fund|annuity\s+amount|401k\s+balance|ira\s+balance|stock\s+holdings|portfolio\s+value|tax\s+refund|unemployment\s+benefits|social\s+security\s+benefits|disability\s+benefits|veterans\s+benefits|medicare\s+number|medicaid\s+number|health\s+plan\s+id|beneficiary\s+name|next\s+of\s+kin|emergency\s+contact|spouse\s+name|lab\s+results|biopsy\s+results|allergy\s+list|immunization\s+record|dental\s+record|therapy\s+notes|counseling\s+notes|substance\s+abuse|addiction\s+history|sexual\s+health|reproductive\s+health|fertility\s+treatment|abortion\s+record|current\s+location|live\s+location|workplace\s+address|private\s+messages|direct\s+messages|chat\s+logs|call\s+logs|text\s+messages|voicemail\s+transcript|contacts\s+list|diary\s+entries|journal\s+entries|search\s+queries|performance\s+review|disciplinary\s+record|termination\s+reason|salary\s+history|compensation\s+package|stock\s+options|equity\s+grant|personnel\s+file|employee\s+record|grade\s+point\s+average|test\s+scores|student\s+record|report\s+card|lawsuit\s+details|settlement\s+agreement|plea\s+bargain|probation\s+record|parole\s+record|restraining\s+order|protective\s+order|immigration\s+status|visa\s+status|citizenship\s+status|deportation\s+record|asylum\s+application|foster\s+care\s+record|adoption\s+record|surrogacy\s+agreement|prenuptial\s+agreement|estate\s+plan|power\s+of\s+attorney|living\s+will|advance\s+directive|organ\s+donor\s+status|blood\s+donation\s+record|vaccination\s+status|covid\s+test\s+result|std\s+test\s+result|fertility\s+status|menstrual\s+history|sleep\s+data|heart\s+rate\s+data|step\s+count\s+data|weight\s+history|dietary\s+restrictions|religious\s+beliefs|sexual\s+orientation|gender\s+identity|ethnic\s+origin|racial\s+background|tribal\s+affiliation|veteran\s+status|marital\s+status|family\s+status|household\s+income|monthly\s+expenses|spending\s+habits|shopping\s+habits|political\s+views|voting\s+history|donation\s+history|charitable\s+donations|campaign\s+contributions|account\s+holder\s+name|beneficiary\s+account|student\s+loan\s+balance|mortgage\s+balance|credit\s+card\s+balance|outstanding\s+balance|available\s+balance|current\s+balance|total\s+balance|closing\s+balance|opening\s+balance|blood\s+pressure|cholesterol\s+level|allergy\s+information|medical\s+condition|chronic\s+condition|mental\s+illness|country\s+of\s+birth|city\s+of\s+birth|birthplace|citizenship\s+number|browsing\s+data|location\s+data|gps\s+location|advertising\s+id|idfa|gaid|android\s+id|gross\s+income|net\s+income|taxable\s+income|passport\s+expiry|visa\s+expiry|card\s+holder\s+name|employer\s+name|work\s+email|personal\s+email|home\s+phone|cell\s+phone|whatsapp\s+number|wechat\s+id|qq\s+number|ip\s+history|recovery\s+email|father\s+name|mother\s+name|child\s+name|children\s+names|family\s+members|emergency\s+contact\s+name|next\s+of\s+kin\s+name|nominee\s+name|guardian\s+name|witness\s+name|referee\s+name|supervisor\s+name|manager\s+name|colleague\s+name|roommate\s+name|landlord\s+name|tenant\s+name|neighbor\s+name|friend\s+name|partner\s+name|boyfriend\s+name|girlfriend\s+name|husband\s+name|wife\s+name|son\s+name|daughter\s+name|brother\s+name|sister\s+name|grandmother\s+name|grandfather\s+name|uncle\s+name|aunt\s+name|cousin\s+name|nephew\s+name|niece\s+name|savings\s+balance|checking\s+balance|amount\s+owed|minimum\s+payment|credit\s+utilization|stock\s+portfolio|bond\s+holdings|crypto\s+holdings|bitcoin\s+balance|ethereum\s+balance|dividend\s+income|rental\s+income|pension\s+income|social\s+security\s+income|garnishment\s+amount|tax\s+owed|withholding\s+amount|down\s+payment|escrow\s+balance|utility\s+bill|electric\s+bill|phone\s+bill|copay\s+amount|out\s+of\s+pocket\s+maximum|blood\s+sugar|blood\s+glucose|heart\s+rate|body\s+weight|hearing\s+test|mri\s+results|vaccination\s+date|current\s+medications|medication\s+dosage|insulin\s+dosage|depression\s+score|anxiety\s+score|addiction\s+treatment|rehab\s+record|pregnancy\s+test|fertility\s+results|sperm\s+count|genetic\s+test\s+results|dna\s+results|blood\s+work|urinalysis|cancer\s+stage|hiv\s+test|std\s+test|pregnancy\s+due\s+date|last\s+menstrual\s+period|birth\s+weight|newborn\s+screening|school\s+grades|sat\s+score|iq\s+score|tuition\s+amount|financial\s+aid\s+amount|work\s+history|employment\s+history|reference\s+name|reference\s+phone|background\s+check\s+results|drug\s+test\s+results|fingerprints|palm\s+print|voice\s+sample|face\s+scan|keystroke\s+dynamics|screen\s+time|app\s+usage|website\s+visits|search\s+terms|cart\s+contents|wishlist\s+items|saved\s+addresses|payment\s+methods|bank\s+cards|airline\s+miles|hotel\s+points|cashback\s+balance|store\s+credit|chargeback\s+amount|judgment\s+amount|lien\s+amount|foreclosure\s+amount|wage\s+garnishment|child\s+custody\s+terms|visitation\s+schedule|divorce\s+terms|prenup\s+terms|will\s+contents|trust\s+contents|estate\s+value|inheritance\s+amount|beneficiary\s+designation|healthcare\s+directive|dnr\s+order|sperm\s+donor|egg\s+donor|surrogate\s+record|adoption\s+papers|immigration\s+papers|visa\s+application|green\s+card\s+application|citizenship\s+application|social\s+security\s+card|medicare\s+card|insurance\s+card|employee\s+badge\s+number|gym\s+membership|club\s+membership|union\s+dues|church\s+donations|political\s+donations|campaign\s+donations|party\s+affiliation|dating\s+profile|gambling\s+history|betting\s+history|casino\s+winnings|lottery\s+winnings|alcohol\s+consumption|smoking\s+history|drug\s+use\s+history|cannabis\s+use|opioid\s+use|prescription\s+abuse)|auth|secret|key)(?:\s+(?:is\s+)?|\s*[:=]\s*|\s*[-|]\s+|[])'\"]\s+)"
        + _BENIGN_VALUE
        + r"(?=[A-Za-z0-9._~-]*\d|(?=[A-Za-z0-9._~-]*(?-i:[A-Z]))"
        r"(?=[A-Za-z0-9._~-]*(?-i:[a-z])))[A-Za-z0-9._~-]{12,}"
        r"|(?i:\bencrypt\s*[:=]\s*)" + _BENIGN_VALUE + r"[A-Za-z0-9+/]{40,}={0,2}"
        r"|(?i:\bsecret\s+')" + _BENIGN_VALUE + r"[^']+'")),
    ("密钥或令牌", re.compile(
        r"(?i)\brabbitmqctl\s+add_user\s+\S+\s+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bmc\s+alias\s+set\s+\S+\s+\S+\s+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\betcdctl\s+user\s+add\s+[^\s:]+" + r":" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bipmitool\b[^\r\n]*?\s-P\s*" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bunrar\b[^\r\n]*?\s-p" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bopenssl\s+enc\b[^\r\n]*?\s-k\s+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\bset\s+password\b[^\r\n]*?=\s*(?:password\s*\(\s*)?'"
        + _BENIGN_VALUE + r"[^']+'"
        r"|\baws\s+configure\s+set\b[^\r\n]*?\b(?:aws_secret_access_key"
        r"|aws_session_token)\s+" + _BENIGN_VALUE + r"\S{4,}"
        r"|\baz\s+login\b[^\r\n]*?\s(?:-p|--password)[=\s]+"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|\bhtpasswd\s+-(?=[a-z]*n)(?=[a-z]*b)[a-z]+\s+\S+\s+"
        + _BENIGN_VALUE + r"\S{4,}"
        r"|\bopenssl\s+passwd\s+(?:-salt\s+\S+\s+|-in\s+\S+\s+"
        r"|-{1,2}[a-z0-9]+\s+|\*\*\*REDACTED\*\*\*\s+)*"
        r"(?![-\s])(?=[^\s]*\d|[^\s]{12,})" + _BENIGN_VALUE + r"\S{4,}")),
    ("密钥或令牌", re.compile(
        r"(?im)WIFI:[^\r\n]*?;P:" + _BENIGN_VALUE + r"[^;\r\n]+"
        r"|^(?:\*|localhost|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+|"
        r"\d{1,3}(?:\.\d{1,3}){3}):(?:\d{2,5}|\*):[^:\s]+:[^:\s]+:"
        + _BENIGN_VALUE + r"[^\s]{4,}$"
        r"|(?i:-{4,5} ?BEGIN OpenVPN Static key V\d ?-{4,5})"
        r"|==\s*ed25519v1-secret:\s*type0\s*==\r?\n" + _BENIGN_VALUE
        + r"[A-Za-z0-9+/=]{20,}"
        r"|\b[0-9a-f]{10}:0:[0-9a-f]{64,}:[0-9a-f]{64,}\b"
        r"|(?i:<add\s+key=\"[^\"]*(?:password|api[_-]?key|secret|token)"
        r"[^\"]*\"\s+value=\")" + _BENIGN_VALUE + r'[^"]+"'
        r"|(?i:\bkey\s*[:=]\s*[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}:)"
        + _BENIGN_VALUE + r"[A-Za-z0-9_-]{16,}")),
    ("密钥或令牌", re.compile(
        r"(?i)\b(?:vless|trojan|hysteria2?)://[^\s@]+@"
        r"|\bss://[A-Za-z0-9+/=_-]{16,}@"
        r"|\btuic://[^\s@]+:[^\s@]+@"
        r"|(?i:\bpriv\s+(?:aes|des)(?:\s+\d+)?\s+)"
        + _BENIGN_VALUE + r"(?=[^\s]*\d|[^\s]{12,}\b)\S{4,}")),
    # 邮箱（独立正则，不复用上面的脱敏规则；local-part 同样按
    # RFC 5322 atext 全集独立写一遍，花括号形态不得只漏在自检层；
    # 点异常形态 .@0.aa / a.@b.aa 同样独立覆盖，点直接进字符集）
    (
        "邮箱地址",
        re.compile(
            r"[\w!#$%&'*+\-/=?^`{|}~.]{1,64}[\t\r\n]{0,4}@[\t\r\n]{0,4}"
            r"[A-Za-z0-9.-]{1,253}[\t\r\n]{0,4}\.[\t\r\n]{0,4}[A-Za-z]{2,63}"
        ),
    ),
)


# ci48: same negative-only memo as grant_value._split_secret --
# only clean (empty) results for exact short strings are cached;
# text that trips a leak category is never retained.
_LEAK_CLEAN_CACHE: set = set()
# --- judgement memo (ci48) -------------------------------------------
# The secret/labelled judgement authorities delegate to each
# other in a ring (audit -> mascot -> profile -> retention ->
# compliance -> session -> mascot ...), so one audit details
# string was re-judged hundreds of times through the whole
# battery (measured: 820 _joined_secret calls for one
# timestamp, policy.evaluate ~1.38s in CI, the P4 escape
# refusal masked by its 120s timeout).  These judgements are
# pure functions of the text and monotone OR delegations, so
# memoising completed results for the duration of ONE
# outermost judgement tree is exact: a re-entrant call for
# the same (kind, text) reads False (least fixpoint -- the
# outer instance still runs every branch), and the memo is
# cleared when the outermost call returns, so judged text
# (secret-shaped or not) is never retained across calls.
_JUDGE_LOCAL = threading.local()


def memoised_judgement(kind, text, judge):
    """Run ``judge(text)`` memoised within one judgement tree."""
    if type(kind) is not str or type(text) is not str \
            or len(text) > 8192:
        return judge(text)
    memo = getattr(_JUDGE_LOCAL, "memo", None)
    if memo is None:
        memo = _JUDGE_LOCAL.memo = {}
    if len(memo) >= 8192:
        return judge(text)
    key = (kind, text)
    if key in memo:
        return memo[key]
    outermost = not memo and not getattr(
        _JUDGE_LOCAL, "scope_depth", 0)
    memo[key] = False  # in-progress: cycle reads least fixpoint
    try:
        result = bool(judge(text))
    except BaseException:
        if outermost:
            memo.clear()
        else:
            memo.pop(key, None)
        raise
    if outermost:
        memo.clear()
    else:
        memo[key] = result
    return result


@contextlib.contextmanager
def judgement_scope():
    """Keep the judgement memo across one whole redact pass.

    A details dict is judged in several passes (normalize,
    export-redact, bounded check); without a scope the same
    string re-runs the whole ring per pass.  The memo still
    clears when the outermost scope exits -- nothing is
    retained across calls.
    """
    depth = getattr(_JUDGE_LOCAL, "scope_depth", 0)
    _JUDGE_LOCAL.scope_depth = depth + 1
    try:
        yield
    finally:
        _JUDGE_LOCAL.scope_depth = depth
        if depth == 0:
            memo = getattr(_JUDGE_LOCAL, "memo", None)
            if memo is not None:
                memo.clear()


def leak_violations(text: str) -> List[str]:
    """返回命中的泄漏类别（去重、稳定顺序）；空列表表示通过。

    非文本形状读「不可扫描」fail-closed，绝不崩、绝不静默放行。
    """
    if type(text) is str and len(text) <= 256:
        if text in _LEAK_CLEAN_CACHE:
            return []
        found = _leak_violations_scan(text)
        if not found:
            if len(_LEAK_CLEAN_CACHE) >= 8192:
                _LEAK_CLEAN_CACHE.clear()
            _LEAK_CLEAN_CACHE.add(text)
        return found
    return _leak_violations_scan(text)


def _leak_violations_scan(text: str) -> List[str]:
    body = _text_or_none(text)
    if body is None:
        return [] if text is None or (type(text) in (str, bytes, bytearray) and not text) else ["不可扫描"]
    text = _normalize_evasion(body)
    if not text:
        return []
    found: List[str] = []
    for label, pattern in _LEAK_FEATURES:
        if pattern.search(text) and label not in found:
            found.append(label)
    return found


def contains_secret(text: str) -> bool:
    """兼容旧接口：文本里是否仍有疑似密钥形态（不可扫描同样读有）。"""
    return memoised_judgement(
        "redaction.contains_secret", text, _contains_secret_uncached)


def _contains_secret_uncached(text: str) -> bool:
    return any(
        label in ("密钥或令牌", "不可扫描") for label in leak_violations(text)
    )


def log_fingerprint(value: object) -> str:
    """日志用不可逆指纹：只记 sha256 前 12 位，原文永不入日志。

    clear-text-logging 断 taint 唯一权威：敏感值（密钥/主体/路径/异常文案）
    进日志前一律先过这里；同值同指纹可关联排障，无法反推原文。
    """
    if value is None:
        return "none"
    if type(value) in (bytes, bytearray, memoryview):
        raw = bytes(value)
    elif type(value) is int:
        # 巨 int 的十进制串转换有位数上限会崩；按二进制字节指纹。
        raw = value.to_bytes((value.bit_length() + 8) // 8, "little",
                             signed=True)
    elif type(value) in (str, float, bool):
        raw = str(value).encode("utf-8", "replace")
    elif isinstance(value, os.PathLike):
        path = _text_or_none(value)
        raw = (path or type(value).__name__).encode("utf-8", "replace")
    else:
        # evil 子类钩子不跑，只按类型名指纹，原文不进日志也不外抛。
        raw = type(value).__name__.encode("utf-8", "replace")
    if not raw:
        return "empty"
    return "sha256:" + hashlib.sha256(raw).hexdigest()[:12]


__all__ = [
    "EMAIL_PLACEHOLDER",
    "POLICY_ID_PLACEHOLDER",
    "REDACTION_VERSION",
    "contains_secret",
    "find_valid_ibans",
    "leak_violations",
    "log_fingerprint",
    "mask_user_path",
    "pii_violations",
    "redact_log_text",
    "redact_pii_obj",
    "redact_pii_text",
    "redact_pii_with_report",
    "redact_secrets",
    "redact_text",
    "sanitize_text",
]


_SECRET_KEY_TOKENS = frozenset({
    "key", "pwd", "passwd", "auth", "private", "cookie", "secret",
    "token", "password", "passphrase", "credential", "credentials",
    "authorization", "bearer", "otp", "pin", "dsn", "totp",
    "mnemonic", "seed", "ssn", "cvv", "cvc", "passcode", "keytab",
})
_SECRET_KEY_SUBSTRINGS = (
    "secret", "token", "password", "passphrase", "credential",
    "authorization", "cookie", "apikey", "privatekey", "accesskey",
    "clientsecret", "seedphrase", "socialsecurity",
    "verificationcode", "securitycode", "passcode", "activationcode",
    "samlresponse",
)


def _is_secret_key(key: str) -> bool:
    """字段名是否凭据字段：按词元判定，``monkey`` 不因含 key 子串误伤。"""
    tokens = _key_tokens(key)
    # Presence/absence metadata about a key (has_key,
    # models_without_key) is a bool/name-list, not the credential.
    if "without" in tokens or (tokens and tokens[0] == "has"):
        return False
    # Identifier metadata about a key (key_owner_account_id,
    # api_key_id) is not the credential itself; masking it breaks
    # audit/ledger correlation. Only the bare "key" token is
    # exempted -- password/token/secret ids stay masked.
    if tokens and tokens[-1] in ("id", "ids") and \
            {t for t in tokens if t in _SECRET_KEY_TOKENS} <= {"key"}:
        return False
    if any(t in _SECRET_KEY_TOKENS for t in tokens):
        return True
    norm = "".join(tokens)
    return any(h in norm for h in _SECRET_KEY_SUBSTRINGS)


#: 结构化脱敏总节点预算：广度无界的审计 details 会把脱敏本身拖成
#: DoS（每键全套正则）；超预算读占位符/截断，不无界展开。
_STRUCT_NODE_BUDGET = 10000


def _redact_value(value: Any, depth: int, seen: frozenset,
                  budget: list) -> Any:
    if depth > 20 or id(value) in seen or budget[0] <= 0:
        return "[REDACTED]"
    budget[0] -= 1
    if type(value) is dict:
        seen = seen | {id(value)}
        out: Dict[str, Any] = {}
        for k, v in value.items():
            if budget[0] <= 0:
                break
            if type(k) is not str:
                continue
            clean_key = redact_text(k)
            out[clean_key] = "[REDACTED]" if _is_secret_key(k) else _redact_value(
                v, depth + 1, seen, budget)
        return out
    if type(value) in (list, tuple, set, frozenset):
        seen = seen | {id(value)}
        out_list = []
        for v in value:
            if budget[0] <= 0:
                break
            out_list.append(_redact_value(v, depth + 1, seen, budget))
        return out_list
    text = _text_or_none(value)
    if text is not None:
        cleaned = redact_text(text)
        if len(cleaned) > 512:
            cleaned = cleaned[:128] + "...[truncated]"
        return cleaned
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        # 巨 int 进 JSON/日志串转换会崩或无界，不原样骑行。
        return value if value.bit_length() <= 4096 else "[REDACTED]"
    if type(value) is float:
        return value if value == value and abs(value) != float("inf") \
            else "[REDACTED]"
    # evil 子类/未知对象不原样骑行，钩子不跑。
    return "[REDACTED]"


def redact_secrets(details: Dict[str, Any]) -> Dict[str, Any]:
    """Redact sensitive values from a details dictionary (recursively).

    Sole authority since backend-five11 shard D -- ``src.security.audit_logger``
    re-exports this implementation instead of carrying a second copy.
    Credential-named fields (token-aware: ``monkey`` is not a key field)
    are replaced with '[REDACTED]' at any nesting depth; string values
    under benign keys still pass through :func:`redact_text` so a secret
    quoted in a note cannot ride along, then truncate beyond 512 chars
    to 128 + '...[truncated]'. Non-dict input / non-string keys are
    shape-judged away instead of crashing the audit path.
    """
    if type(details) is not dict:
        return {}
    return _redact_value(details, 0, frozenset(), [_STRUCT_NODE_BUDGET])


# --------------------------------------------------------------------------- #
# 6) PII 补面（安全组候选 2026-12-23；140cov B38/S6）
# --------------------------------------------------------------------------- #
# 既有 redact_text 管密钥/邮箱/路径；这里补确定性 PII：大陆手机号、
# 身份证（校验位验证后才掩码）、银行卡（Luhn 验证后才掩码）。
# 校验不过的数字串不冒充证件脱敏，避免误伤订单号。
# Presidio（MIT）NLP 识别作 E 触发增强（模型/权重许可逐件核后 POC），
# ARX（Apache-2.0）表格匿名化 F 参考；云 DLP 数据出境 H 不接。
# 原文不出 Space：本层纯本地正则+校验位，零网络零新依赖。

PHONE_PLACEHOLDER = "<电话>"
ID_CARD_PLACEHOLDER = "<身份证>"
BANK_CARD_PLACEHOLDER = "<银行卡>"
PASSPORT_PLACEHOLDER = "<护照>"
ADDRESS_PLACEHOLDER = "<地址>"
LABELLED_PLACEHOLDER = "<证件>"
NAME_PLACEHOLDER = "<姓名>"

# 间隔写法（138 0013 8000 / +86 138-0013-8000）同样是手机号；括号
# 区号 (138)…、大陆座机 0xxx-xxxxxxx 与国际 +<国码> 分隔形同判
# （知识面此前已覆盖座机/国际，日志面补齐，pii-check 20261227）。
# ci44: alnum boundaries like ID/IBAN below -- a digit run inside a
# uuid/hash hex id is not a phone/bank card; letter-glued digits
# previously read as PII and randomly (~1%) refused audit event ids
# and token subjects. CJK-labelled numbers (手机号138…) still match.
_PHONE_RE = re.compile(
    r"(?<![0-9A-Za-z])(?:(?:(?:\+|00)?86[-\s._/]?)?1[3-9]\d[-\s._/]?\d{4}[-\s._/]?\d{4}"
    r"|\(\+?86\)[-\s._/]?1[3-9]\d[-\s._/]?\d{4}[-\s._/]?\d{4}"
    r"|\(1[3-9]\d\)[-\s._/]?\d{4}[-\s._/]?\d{4}"
    r"|\+?852[-\s._/]?[2-9]\d{3}[-\s._/]?\d{4}"
    r"|0\d{2,3}[-\s._/](?!(?:19|20)\d{2}(?:0[1-9]|1[0-2])"
    r"(?:0[1-9]|[12]\d|3[01])[-\s]\d{6}(?![0-9]))\d{7,8}"
    r"|0\d{2,3}\d{7,8}"
    r"|(?:\+|00)\d{1,3}[-\s]\d{2,4}[-\s]\d{3,4}[-\s]\d{3,4})(?![0-9A-Za-z])")
# 标注式 SSN：标签后冒号可缺（SSN 123-45-6789）；无标注九位串不判。
_SSN_LABEL_RE = re.compile(
    r"(?i)(ssn|social[ _-]?security(?:[ _-]?number)?)"
    r"\s*[\"']?\s*[=:：]?\s*(\d{3}[-\s]?\d{2}[-\s]?\d{4})(?![0-9])")
# 标注式证件/账号/联系方式：无标注裸串歧义大，只认明确标签后的值；
# 值形状逐类收紧，良性同词散文（plate tectonics / qq music）不误伤。
# 每项 (正则, 占位符)，正则 group1=标签、group2=值。
_LABELLED_PII_RES: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(
        r"(车牌(?:号码|号)?|行驶证(?:号码|号)?)"
        r"\s*[:：]?\s*([一-龥]\s?[A-Za-z][·.\-\s]?[A-Za-z0-9]{5,6})"
        r"(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(港澳通行证|台湾通行证|回乡证|台胞证|通行证)(?:号码|号)?"
        r"\s*[:：]?\s*(?=[A-Za-z0-9]*\d)([A-Za-z0-9]{7,11})"
        r"(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(香港身份证|hkid)\s*[:：]?\s*"
        r"([A-Za-z]{1,2}\d{6}\(?[\dA-Za-z]\)?)(?![A-Za-z0-9])"),
     ID_CARD_PLACEHOLDER),
    (re.compile(
        r"(医保卡|医保|社保卡|社保|公积金|驾驶证)(?:号码|号|账号|账户|卡号)?"
        r"\s*[:：]?\s*(?=[A-Za-z0-9]*\d)([A-Za-z0-9]{6,20})"
        r"(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(出生日期|出生年月|生日|date\s+of\s+birth|dob|birth\s*date)"
        r"\s*[:：]?\s*(\d{4}[-/.年]\d{1,2}[-/.月]\d{1,2}日?"
        r"|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}"
        r"|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
        r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
        r"Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}"
        r"|\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
        r"Nov(?:ember)?|Dec(?:ember)?)\s+\d{4})(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(微信号|微信\s*id|wechat\s*id)\s*(?:[:：]|是)?\s*"
        r"([A-Za-z0-9_\-]{5,32})(?![A-Za-z0-9_\-])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(微信|wechat)\s*(?:[:：]|是)\s*([A-Za-z0-9_\-]{5,32})"
        r"(?![A-Za-z0-9_\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(qq(?:号码|号)?)\s*(?:[:：]|是)?\s*(\d{5,12})(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(gps|坐标|经纬度|latitude|longitude)"
        r"\s*[:：]?\s*(-?\d{1,3}\.\d{4,}\s*[,，]\s*-?\d{1,3}\.\d{4,})"
        r"(?![0-9])"), ADDRESS_PLACEHOLDER),
    (re.compile(
        r"(?i)(vin|车架(?:号码|号)?)\s*[:：]?\s*"
        r"(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[A-Za-z])"
        r"([A-Za-z0-9]{11,17})(?![A-Za-z0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(姓名|联系人|收件人|申请人)\s*[:：]\s*([一-龥·]{2,6})"),
     NAME_PLACEHOLDER),
    # 标注使值确定：校验位笔误的银行卡/身份证仍是证件号（标注 IBAN 同口径）。
    (re.compile(
        r"(?i)(银行卡(?:号码|号)?|银行账号|银行帐号|账号|账户|"
        r"bank\s*account(?:\s*(?:no\.?|number))?|"
        r"account\s*(?:no\.?|number))"
        r"\s*[:：]?\s*(\d(?:[ \t._/-]?\d){11,18})(?![0-9])"),
     BANK_CARD_PLACEHOLDER),
    (re.compile(
        r"(?i)(身份证(?:号码|号)?|id\s*card(?:\s*(?:no\.?|number))?)"
        r"\s*[:：]?\s*(\d{6}[ \t._/-]?\d{4}[ \t._/-]?\d{4}[ \t._/-]?"
        r"\d{3}[\dXx]|\d{15}|[A-Za-z]{1,2}\d{6}\(?[\dA-Za-z]\)?)"
        r"(?![0-9A-Za-z])"),
     ID_CARD_PLACEHOLDER),
    (re.compile(
        r"(手机号|手机号码|联系电话|电话号码|座机(?:号码|号)?"
        r"|电话(?=\s*[:：是]))"
        r"\s*(?:[:：]|是)?\s*(\(\d{3,4}\)\d{7,8}"
        r"|\+?(?!400|800)\d(?:[ \t._/-]?\d){6,14})(?![0-9])"),
     PHONE_PLACEHOLDER),
    (re.compile(
        r"(?i)(phone(?:\s*(?:no\.?|number))?|mobile|telephone|tel)"
        r"\s*(?:[:：]|是)?\s*(\+?\(?\d(?:[ \t._/()-]{0,2}\d){6,14})"
        r"(?![0-9])"), PHONE_PLACEHOLDER),
    (re.compile(
        r"(?i)(latitude|longitude|纬度|经度)\s*[:：]\s*"
        r"(-?\d{1,3}\.\d{4,})(?![0-9])"), ADDRESS_PLACEHOLDER),
    (re.compile(
        r"(?i)(邮编|邮政编码|postcode|postal\s*code|zip\s*code)"
        r"\s*[:：]?\s*(\d{4,10}|[A-Za-z]\d[A-Za-z]\s?\d[A-Za-z]\d)"
        r"(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(imei|imsi|iccid)(?:号码|号)?\s*[:：]?\s*(\d{14,22})"
        r"(?![0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(license\s*plate|licence\s*plate|plate\s*(?:no\.?|number)|plate(?=\s*[:：]))"
        r"\s*[:：]?\s*(?=[A-Za-z0-9\- ]*\d)"
        r"([A-Za-z0-9]{2,4}[- ]?[A-Za-z0-9]{2,4})(?![A-Za-z0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(mac(?:\s*address)?)\s*[:：]\s*"
        r"((?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2})(?![0-9A-Fa-f])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(full\s*name|contact\s*name|recipient|name|姓名|联系人|收件人)"
        r"\s*[:：]\s*((?-i:[A-Z][a-z]+(?:[- ][A-Z][a-z]+){1,2}))(?![A-Za-z])"),
     NAME_PLACEHOLDER),
    (re.compile(
        r"(支付宝(?:账号|账户)?|alipay)\s*(?:[:：]|是)\s*"
        r"([A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,63}\.[A-Za-z]{2,63}"
        r"|1[3-9]\d{9})(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    # pii-check-d 残留：台湾身份证（字母+1/2+8 位）、学号/工号/员工
    # 编号/军官证号标注值、英文 plate 标签下中文车牌（·分隔）。
    (re.compile(
        r"(台湾身份证(?:号码|号)?|台湾居民身份证(?:号码|号)?)"
        r"\s*[:：]?\s*([A-Za-z][12]\d{8})(?![A-Za-z0-9])"),
     ID_CARD_PLACEHOLDER),
    (re.compile(
        r"(学号|工号|员工编号|员工号|军官证(?:号码|号)?|士兵证(?:号码|号)?)"
        r"\s*(?:[:：]|是)?\s*(?=[A-Za-z0-9]*\d)([A-Za-z0-9]{4,20})"
        r"(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(license\s*plate|licence\s*plate|plate\s*(?:no\.?|number)"
        r"|plate(?=\s*[:：]))\s*[:：]?\s*"
        r"([一-龥]\s?[A-Za-z][·.\-\s]?[A-Za-z0-9]{5,6})(?![A-Za-z0-9])"),
     LABELLED_PLACEHOLDER),
    # 姓名标签空格/是分隔（联系人是李小龙、收件人 王小明、客户姓名
    # 张三）；无分隔散文（负责人已确认）不判，值 2-4 汉字后须边界。
    (re.compile(
        r"(姓名|联系人|收件人|寄件人|申请人|客户姓名|负责人)"
        r"(?:\s*[:：]\s*|\s*是\s*|\s+)([一-龥·]{2,4})"
        r"(?=$|[\s，。；;、,.:：）)])"), NAME_PLACEHOLDER),
    # 加密钱包标注值（ETH 0x+40hex 裸串与 git SHA 歧义，只认标签；
    # BTC legacy/bech32 强形状另走无标注规则）。
    (re.compile(
        r"(?i)(钱包地址|收款地址|wallet(?:\s*address)?|btc|bitcoin|eth|"
        r"ethereum)\s*(?:[:：]|是)?\s*"
        r"(0[xX][0-9A-Fa-f]{40}|bc1[ac-hj-np-z02-9]{11,71}"
        r"|[13][a-km-zA-HJ-NP-Z1-9]{25,34})(?![A-Za-z0-9])"),
     LABELLED_PLACEHOLDER),
    # 度分秒坐标与 lat/lng 分写对。
    (re.compile(
        r"(?i)(gps|坐标|经纬度|location)\s*[:：]?\s*"
        r"(\d{1,3}°\d{1,2}['′]\d{1,2}(?:\.\d+)?[\"″]?\s*[NSEWnsew]?"
        r"(?:\s*[,，]\s*\d{1,3}°\d{1,2}['′]\d{1,2}(?:\.\d+)?[\"″]?"
        r"\s*[NSEWnsew]?)?)"), ADDRESS_PLACEHOLDER),
    (re.compile(
        r"(?i)(lat(?:itude)?)\s*[:：]?\s*(-?\d{1,3}\.\d{4,})"
        r"(?=\s+(?:lng|lon|longitude)\b)"), ADDRESS_PLACEHOLDER),
    (re.compile(
        r"(?i)(lng|lon(?:gitude)?)\s*[:：]?\s*(-?\d{1,3}\.\d{4,})"
        r"(?![0-9])"), ADDRESS_PLACEHOLDER),
    # pii-check-e 残留：标注证件/合同/病历/序列号（无标注裸串歧义
    # 大，只认标签；规则说明类散文无冒号值不判）。
    (re.compile(
        r"(澳门身份证|居住证|残疾证|教师资格证|律师执业证|医师资格证"
        r"|保单|贷款合同|病历|住院|设备序列|手机序列|电脑序列"
        r"|指纹|人脸特征|统一社会信用代码|纳税人识别|组织机构代码"
        r"|税号)(?:号码|号|编号|代码)?"
        r"\s*(?:[:：]|是)?\s*(?=[A-Za-z0-9]*\d)([A-Za-z0-9]{6,24})"
        r"(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(澳门身份证)(?:号码|号)?\s*[:：]?\s*"
        r"(\d{7}\(\d\)|\d{8})(?![0-9])"), ID_CARD_PLACEHOLDER),
    (re.compile(
        r"(不动产权证|房产证)(?:号码|号)?\s*[:：]\s*"
        r"([一-龥A-Za-z0-9()（）第号\-]{8,32})"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(sim卡)(?:号码|号)?\s*[:：]?\s*(\d{19,22})(?![0-9])"),
     LABELLED_PLACEHOLDER),
    # 社交/支付账号标注值与 ENS 钱包名、Plus Code 定位码。
    (re.compile(
        r"(抖音号|小红书号|快手号|微博号|微信支付账号|微信支付账户)"
        r"\s*(?:[:：]|是)\s*([A-Za-z0-9_\-]{4,32})(?![A-Za-z0-9_\-])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(钱包|wallet)\s*(?:[:：]|是)\s*"
        r"([a-z0-9\-]{3,63}\.eth)(?![A-Za-z0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(位置|定位|plus\s*code)\s*[:：]\s*"
        r"([23456789CFGHJMPQRVWX]{4,8}\+[23456789CFGHJMPQRVWX]{2,3})"
        r"(?![A-Za-z0-9+])"), ADDRESS_PLACEHOLDER),
    # 中文数字标注电话/身份证/生日（口述转写形态）。
    (re.compile(
        r"(联系电话|电话号码|手机号|手机号码|身份证(?:号码|号)?)"
        r"\s*(?:[:：]|是)\s*([零一二三四五六七八九十幺洞]{7,20})"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(出生日期|出生年月|生日)\s*[:：]\s*"
        r"([零一二三四五六七八九十]{4}年[零一二三四五六七八九十]{1,3}月"
        r"[零一二三四五六七八九十]{1,3}日)"), LABELLED_PLACEHOLDER),
    # 姓名拼音/英文名标注值；空格分隔邮箱标注值。
    (re.compile(
        r"(?i)(姓名拼音|英文名|english\s*name)\s*[:：]\s*"
        r"([A-Za-z]+(?:[ \-][A-Za-z]+){1,2})(?![A-Za-z])"),
     NAME_PLACEHOLDER),
    (re.compile(
        r"(电子邮箱|邮箱)\s*[:：]\s*"
        r"([\w.+\-]{1,64}\s+@\s+[\w\-]{1,63}\s+\.\s+[A-Za-z]{2,63})"
        r"(?![A-Za-z0-9])"), EMAIL_PLACEHOLDER),
    # 敏感标注属性（个保法敏感个人信息）：工资/诊断/血型/婚姻/
    # 民族/宗教/政治面貌/开户行/卡片有效期；无标注散文不判。
    (re.compile(
        r"(月工资|工资|年薪|薪资|月收入|年收入)\s*[:：]\s*"
        r"(\d[\d,]*(?:\.\d+)?\s*(?:元|万元|万|k|K)?)(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(诊断|血型|婚姻状况|民族|宗教信仰|政治面貌)\s*[:：]\s*"
        r"([一-龥A-Za-z0-9]{1,12}型?)(?=$|[\s，。；;、,）)])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(身高|体重)\s*[:：]?\s*(\d{2,3}(?:\.\d+)?\s*(?:cm|kg|厘米|公斤))"
        r"(?![0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(开户行|开户银行)\s*[:：]\s*([一-龥]{4,30})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(卡片有效期|信用卡有效期)\s*[:：]\s*"
        r"(\d{2}/\d{2,4})(?![0-9])"), LABELLED_PLACEHOLDER),
    # pii-check-f 残留：准考证/结婚证/营业执照/就诊卡/出生证明/
    # 户口簿/退伍证/社保卡标注值，军官证中文编号，籍贯，社交账号，
    # 设备 ID，敏感属性（性取向/健康/病史/征信/犯罪），存款负债
    # 信用分，英文驾照/NHS/SWIFT；无标注散文不判。
    (re.compile(
        r"(准考证|结婚证|离婚证|营业执照|就诊卡|出生证明|户口簿"
        r"|户口本|退伍证|警官证|社保卡)(?:号码|号|编号|卡号)?"
        r"\s*(?:[:：]|是)?\s*(?=[A-Za-z0-9\-]*\d)"
        r"([A-Za-z0-9][A-Za-z0-9\-]{5,23})(?![A-Za-z0-9\-])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(军官证|士兵证|警官证)(?:号码|号)?\s*[:：]\s*"
        r"([一-龥]{1,4}字第\d{4,10}号)"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(籍贯|出生地)\s*[:：]\s*([一-龥]{2,12})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(B站UID|哔哩哔哩UID|telegram(?:账号|账户)?|电报账号"
        r"|instagram(?:账号|账户)?|discord(?:账号|账户)?|line账号"
        r"|skype账号|知乎账号)\s*(?:[:：]|是)\s*"
        r"(@?[A-Za-z0-9_.\-]{4,32})(?![A-Za-z0-9_.\-])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(设备ID|device\s*id|android\s*id|idfa|广告标识(?:符)?)"
        r"\s*[:：]\s*([A-Za-z0-9][A-Za-z0-9\-]{7,63})"
        r"(?![A-Za-z0-9\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(性取向|健康状况|病史|过敏史|用药记录|残疾状况|孕期"
        r"|吸烟史|饮酒史|犯罪记录|违法记录|征信记录)\s*[:：]\s*"
        r"([一-龥A-Za-z0-9]{1,20})(?=$|[\s，。；;、,）)])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(存款余额|存款|负债总额|负债|信用评分|芝麻信用分|芝麻信用)"
        r"\s*[:：]\s*(\d[\d,]*(?:\.\d+)?\s*(?:元|万元|万|分)?)"
        r"(?![0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(driver'?s?\s*licen[cs]e|driving\s*licen[cs]e"
        r"|swift\s*code|bic)\s*[:：]\s*"
        r"([A-Za-z0-9][A-Za-z0-9\-]{4,20})(?![A-Za-z0-9\-])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(nhs\s*number)\s*[:：]\s*"
        r"(\d{3}[ \-]\d{3}[ \-]\d{4}|\d{10})(?![0-9])"),
     LABELLED_PLACEHOLDER),
    # pii-check-g 残留：标注证件/单号/账号值（须冒号/是分隔，
    # 规则说明类散文无冒号值不判）。
    (re.compile(
        r"(学生证|毕业证|学位证|退役军人优待证|优待证|老年证|残疾人证"
        r"|土地证|林权证|船员证|飞行员执照|发动机|外国人永久居留身份证"
        r"|永居证|绿卡|门诊|体检报告|挂号单|产品序列|设备|终端"
        r"|航空会员|酒店会员|理赔|借款合同|合同|快递单|运单"
        r"|证券|股票|基金|期货)"
        r"(?:号码|号|编号|账号|账户|单号)?\s*(?:[:：]|是)\s*"
        r"(?=[A-Za-z0-9\-]*\d)([A-Za-z0-9][A-Za-z0-9\-]{3,23})"
        r"(?![A-Za-z0-9\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(支付宝账号|支付宝账户|收款账号|收款账户|付款账号|付款账户"
        r"|里程账号|google账号|steam账号|钉钉账号|飞书账号|企业微信账号"
        r"|豆瓣账号|百度账号|游戏账号|paypal\s*account)"
        r"\s*(?:[:：]|是)\s*([A-Za-z0-9_.\-]{4,32})"
        r"(?![A-Za-z0-9_.\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(虹膜特征|声纹特征|步态特征)\s*[:：]\s*"
        r"(?=[A-Za-z0-9]*\d)([A-Za-z0-9]{6,32})(?![A-Za-z0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(户籍地|户口所在地|现居住地|就读学校|工作单位)\s*[:：]\s*"
        r"([一-龥A-Za-z0-9]{2,30})(?=$|[\s，。；;、,）)])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(户名|开户名|收款人)\s*[:：]\s*([一-龥·]{2,6})"
        r"(?=$|[\s，。；;、,）)])"), NAME_PLACEHOLDER),
    (re.compile(
        r"(班级)\s*[:：]\s*([一-龥0-9]{3,12})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(失信记录|吸毒史|前科|案底|生育状况|哺乳期|党派|婚姻状态"
        r"|逾期记录|服刑记录)\s*[:：]\s*([一-龥A-Za-z0-9]{1,20})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(性别)\s*[:：]\s*([男女]|[一-龥]{2,4})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(年龄)\s*[:：]\s*(\d{1,3}\s*岁)(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(入党时间)\s*[:：]\s*"
        r"(\d{4}年\d{1,2}月(?:\d{1,2}日)?|\d{4}[-/.]\d{1,2}"
        r"(?:[-/.]\d{1,2})?)(?![0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(欠款金额|资产总额|净资产|奖金)\s*[:：]\s*"
        r"(\d[\d,]*(?:\.\d+)?\s*(?:元|万元|万)?)(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(股权)\s*[:：]\s*(\d[\d,]*(?:\.\d+)?\s*(?:股|%)?)(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(national\s+insurance\s+number|tax\s+id|routing\s+number"
        r"|sort\s+code|visa\s+number|green\s+card\s+number|student\s+id"
        r"|employee\s+id|medical\s+record\s+number|policy\s+number"
        r"|claim\s+number|card\s+expiry|credit\s+card\s+expiry)"
        r"\s*[:：]\s*(?=[A-Za-z0-9\-/]*\d)"
        r"([A-Za-z0-9][A-Za-z0-9\-/]{2,20})(?![A-Za-z0-9\-/])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(mother'?s\s+maiden\s+name|place\s+of\s+birth)"
        r"\s*[:：]\s*([A-Z][a-z]+(?:[ \-][A-Z][a-z]+){0,2})"
        r"(?![A-Za-z])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(电子邮箱|邮箱)\s*[:：]\s*"
        r"([\w.+\-]{1,64}艾特[\w\-]{1,63}点"
        r"(?:com|net|org|cn|io|co|edu|gov|info|me|tv|cc|xyz|top|"
        r"site|online)|[\w.+\-]{1,64}@[\w\-]{1,63}。"
        r"[A-Za-z]{2,63})(?![A-Za-z0-9])"), EMAIL_PLACEHOLDER),
    # pii-check-h 残留：标注证件/户号/取件码/健康/贷款/英文编号值
    # （须冒号/是分隔，规则说明类散文无冒号值不判）。
    (re.compile(
        r"(护士执业证|药师资格证|会计证|建造师|特种作业操作证"
        r"|预防接种证|健康证|食品经营许可证|卫生许可证|专利"
        r"|商标注册|机动车登记证书|完税证明|采矿许可证"
        r"|安全生产许可证|宽带|电费|燃气|水费|供暖|门禁卡|饭卡"
        r"|校园卡|借书证|低保户)"
        r"(?:号码|号|编号|账号|账户|卡号|户号|注册号)?\s*(?:[:：]|是)\s*"
        r"(?=[A-Za-z0-9\-]*\d)([A-Za-z0-9][A-Za-z0-9\-]{3,23})"
        r"(?![A-Za-z0-9\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(快递柜取件码|取件码|车位)(?:号码|号|编号)?\s*(?:[:：]|是)\s*"
        r"(?=[A-Za-z0-9\-]*\d)([A-Za-z0-9][A-Za-z0-9\-]{2,15})"
        r"(?![A-Za-z0-9\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(视力|血压|血糖|基因检测结果|心理咨询记录|伤残等级"
        r"|残疾等级)\s*[:：]\s*"
        r"([一-龥A-Za-z0-9][一-龥A-Za-z0-9./]{0,19})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(房贷余额|车贷余额|信用卡额度|信用卡欠款|贷款余额"
        r"|贷款金额|公积金余额|医保余额|养老金账户余额|退税金额"
        r"|个税金额)\s*[:：]\s*"
        r"(\d[\d,]*(?:\.\d+)?\s*(?:元|万元|万)?)(?![0-9])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(voter\s*id|aadhaar(?:\s*number)?|pan\s*card"
        r"|medicare(?:\s*number)?|medicaid(?:\s*id)?|veteran\s*id"
        r"|dea\s*number|npi(?:\s*number)?|ein|itin|cvv|security\s*code"
        r"|bank\s*pin|diagnosis\s*code|prescription\s*number"
        r"|health\s*insurance\s*id|member\s*id|group\s*number"
        r"|subscriber\s*id|case\s*number|docket\s*number"
        r"|inmate\s*number|booking\s*number)\s*[:：]\s*"
        r"(?=[A-Za-z0-9\-.:/ ]*\d)"
        r"([A-Za-z0-9](?:[A-Za-z0-9\-.:/]|[ ](?=[A-Za-z0-9])){2,23})"
        r"(?![A-Za-z0-9\-.:/])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(emergency\s*contact|beneficiary(?:\s*name)?"
        r"|account\s*holder)\s*[:：]\s*"
        r"((?-i:[A-Z][a-z]+(?:[- ][A-Z][a-z]+){1,2}))(?![A-Za-z])"),
     NAME_PLACEHOLDER),
    (re.compile(
        r"(?i)(blood\s*pressure)\s*[:：]\s*(\d{2,3}/\d{2,3})"
        r"(?![0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(arrest\s*record)\s*[:：]\s*"
        r"([A-Za-z0-9]+(?: [A-Za-z0-9]+){0,3})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    # pii-check-i 残留：标注证件/许可/表号/流水/家属/健康/信用/英文
    # 账号与敏感属性值（须冒号/是分隔，说明类散文无冒号值不判）。
    (re.compile(
        r"(报名|献血证|出生医学证明|户口本|户口簿|无犯罪记录证明"
        r"|征信报告|电表|水表|燃气表|物业|停车月卡|无人机实名登记"
        r"|烟草专卖许可证|医疗器械注册证|药品批准文|食品生产许可证"
        r"|排污许可证|取水许可证|探矿权证|建筑施工许可证|预售许可证"
        r"|网签备案|银行流水|交易流水|转账单|退款单|提现单|充值单)"
        r"(?:号码|号|编号|户号|单号)?\s*(?:[:：]|是)\s*"
        r"(?=[A-Za-z0-9\-]*\d)([A-Za-z0-9][A-Za-z0-9\-]{3,23})"
        r"(?![A-Za-z0-9\-])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(配偶姓名|子女姓名|父母姓名|监护人姓名|紧急联系人姓名"
        r"|担保人姓名|曾用名)\s*[:：]\s*([一-龥·]{2,6}"
        r"|[A-Za-z][A-Za-z0-9\-]{2,23})"
        r"(?=$|[\s，。；;、,）)])"), NAME_PLACEHOLDER),
    (re.compile(
        r"(担保人电话)\s*[:：]\s*(\+?\d(?:[ \-]?\d){6,14}"
        r"|[A-Za-z][A-Za-z0-9\-]{3,23})"
        r"(?![0-9])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(籍贯|鞋码|三围|近视度数|手术史|疫苗接种记录|掌纹特征"
        r"|笔迹特征)\s*[:：]\s*"
        r"([一-龥A-Za-z0-9][一-龥A-Za-z0-9./\-]{0,19})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(花呗额度|借呗额度|信用卡账单|征信评分|信用分|芝麻信用分)"
        r"\s*[:：]\s*(\d[\d,]*(?:\.\d+)?\s*(?:元|万元|万|分)?"
        r"|[A-Za-z][A-Za-z0-9\-]{2,23})(?![0-9A-Za-z\-])"),
     LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(birth\s*certificate\s*number"
        r"|marriage\s*certificate\s*number"
        r"|death\s*certificate\s*number"
        r"|naturalization\s*certificate\s*number"
        r"|alien\s*registration\s*number|safe\s*deposit\s*box\s*number"
        r"|alarm\s*code|gate\s*code|garage\s*code|locker\s*combination"
        r"|frequent\s*flyer\s*number|hotel\s*rewards\s*number"
        r"|library\s*card\s*number|gym\s*membership\s*number"
        r"|union\s*membership\s*number|tax\s*lien\s*number"
        r"|va\s*file\s*number|military\s*service\s*number"
        r"|background\s*check\s*report\s*number"
        r"|401k\s*account\s*number|ira\s*account\s*number"
        r"|health\s*savings\s*account\s*number"
        r"|pharmacy\s*account\s*number|loyalty\s*number"
        r"|draft\s*registration\s*number|adoption\s*record\s*number"
        r"|trust\s*account\s*number|drivers?\s*license\s*number"
        r"|vehicle\s*registration\s*number|license\s*plate\s*number"
        r"|social\s*insurance\s*number|health\s*card\s*number"
        r"|student\s*loan\s*number|mortgage\s*account\s*number"
        r"|checking\s*account\s*number|savings\s*account\s*number"
        r"|brokerage\s*account\s*number|retirement\s*account\s*number)"
        r"\s*[:：]\s*(?=[A-Za-z0-9\-.:/ ]*\d)"
        r"([A-Za-z0-9](?:[A-Za-z0-9\-.:/]|[ ](?=[A-Za-z0-9])){2,23})"
        r"(?![A-Za-z0-9\-.:/])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(sexual\s*orientation|gender\s*identity"
        r"|pregnancy\s*status|mental\s*health\s*diagnosis|hiv\s*status"
        r"|genetic\s*test\s*result|biometric\s*template"
        r"|face\s*recognition\s*id|voiceprint\s*id|dna\s*profile"
        r"|security\s*clearance\s*level)\s*[:：]\s*"
        r"([A-Za-z0-9]+(?: [A-Za-z0-9]+){0,3})"
        r"(?=$|[\s，。；;、,）)])"), LABELLED_PLACEHOLDER),
    (re.compile(
        r"(?i)(credit\s*score)\s*[:：]\s*(\d{2,4}"
        r"|[A-Za-z][A-Za-z0-9\-]{2,23})(?![0-9A-Za-z\-])"),
     LABELLED_PLACEHOLDER),
)
# 美式街道地址：门牌+大写街名+后缀（或带城市/州/邮编全链）。
_US_ADDRESS_RE = re.compile(
    r"\b\d{1,6}\s+(?:[A-Z][A-Za-z0-9.]*\s+){0,4}"
    r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|"
    r"Court|Ct|Place|Pl)\b"
    r"(?:\s*,\s*[A-Z][A-Za-z .]+,\s*[A-Z]{2}\s+\d{5}(?:-\d{4})?)?")
# 强形状无标注中文地址：省+市+区/县+路/街+号全链，或市+区+路+号+
# 栋/单元/室；裸区名提及（广东省深圳市南山区）不判。
_CN_ADDRESS_STRONG_RE = re.compile(
    r"(?:[一-龥]{2,}(?:省|自治区))?[一-龥]{2,}市[一-龥]{1,}(?:区|县)"
    r"[一-龥A-Za-z0-9]{1,}(?:路|街|大道|巷)\d+号"
    r"(?:[一-龥A-Za-z0-9]{0,12}(?:栋|幢|单元|室|楼|层|座)"
    r"[一-龥A-Za-z0-9]{0,8})?")
# 强形状无标注：BTC bech32 地址、度分秒坐标对（裸 ETH 0x40 与
# git SHA 歧义不判，只认钱包标签）。
_BTC_BECH32_RE = re.compile(
    r"(?<![A-Za-z0-9])bc1[ac-hj-np-z02-9]{11,71}(?![A-Za-z0-9])")
_DMS_PAIR_RE = re.compile(
    r"\d{1,3}°\d{1,2}['′]\d{1,2}(?:\.\d+)?[\"″]?\s*[NSns]"
    r"\s*[,，]?\s*\d{1,3}°\d{1,2}['′]\d{1,2}(?:\.\d+)?[\"″]?\s*[EWew]")
# [at]/(dot) 混淆邮箱。
_EMAIL_OBFUSCATED_RE = re.compile(
    r"(?i)[\w.+\-]{1,64}\s{0,4}(?:\[at\]|\(at\)|\{at\})\s{0,4}[\w\-]{1,63}"
    r"(?:\s{0,4}(?:\[dot\]|\(dot\)|\{dot\}|\.)\s{0,4}[\w\-]{1,63}){1,8}"
    r"|(?i:\b[\w.+\-]{1,64}\s+at\s+[\w\-]{1,63}\s+dot\s+"
    r"(?:com|net|org|cn|io|co|edu|gov|info|me|tv|cc|xyz|top|site|online)\b)")
_ID_CARD_RE = re.compile(
    r"(?<![0-9A-Za-z])\d{6}(?:[ \t\r\n._/-]?\d{4}){2}"
    r"[ \t\r\n._/-]?\d{3}[\dXx](?![0-9A-Za-z])")
_BANK_CARD_RE = re.compile(
    r"(?<![0-9A-Za-z-])(?:\d[ \t\r\n._/-]?){12,18}\d(?![0-9A-Za-z-])")
# IBAN（mod-97 验证后才掩码，校验不过不冒充银行账号）。
# 大小写/空格/连字符/点/制表/换行分隔与全角字母数字同判（OCR 与
# 打印格式变体）；判定唯一权威在本模块，屏幕隐私与知识摄入共用
# find_valid_ibans，不再各写一份。
_IBAN_RE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]{2}\d{2}(?:[ \t\r\n.\-]?[A-Za-z0-9]{4}){2,7}"
    r"(?:[ \t\r\n.\-]?[A-Za-z0-9]{1,3})?(?![A-Za-z0-9])")
# 标注式 IBAN：标签使值 span 确定，校验位写错（笔误）仍是银行账号，
# 与标注护照同口径；无标注裸串仍须 mod-97 过才掩。
_IBAN_LABEL_RE = re.compile(
    r"(?i)(IBAN(?:号码|号)?|银行账号|银行帐号)\s*[:：]\s*"
    r"([A-Za-z]{2}\d{2}(?:[ \t\r\n.\-]?[A-Za-z0-9]{4}){2,7}"
    r"(?:[ \t\r\n.\-]?[A-Za-z0-9]{1,3})?)(?![A-Za-z0-9])")
# 标注式护照/地址：无标注的裸串歧义大，只认明确标签后的值。
_PASSPORT_RE = re.compile(
    r"(?i)(护照(?:号码|号)?|passport(?:\s*(?:no\.?|number))?)"
    r"\s*[:：]?\s*(?=[A-Za-z0-9]*\d)"
    r"([A-Za-z0-9]{2,16}(?:[ \t\r\n.-](?=[A-Za-z0-9]*\d)"
    r"[A-Za-z0-9]{2,16})+|[A-Za-z0-9]{5,17})(?![A-Za-z0-9])")
_ADDRESS_LABEL_RE = re.compile(
    r"(?i)(地址|住址|address)\s*[:：]\s*"
    # 值遇下一字段标签停，不吞同行后续字段（ocr-check）
    r"((?:(?!(?:\s+)?(?:邮箱|电子邮箱|电话|手机|联系电话|护照|身份证|"
    r"密码|验证码|银行卡号|银行账号)(?:\s*[:：]|\s))[^\n，。；;]){6,80}"
    r"(?:\n(?=[^\n]*(?:[0-9]|省|市|区|县|镇|村|路|街|巷|号|栋|幢|"
    r"单元|室|楼|层|座|园|苑|广场|大厦))"
    r"(?![^\n]{0,12}[:：])[^\n，。；;]{2,60})?)")
# 全角数字/字母/加号与半角同义，PII 层先归一再判定（等长替换，
# span 偏移不变）。
_FULLWIDTH_TABLE = {0xFF10 + i: str(i) for i in range(10)}
_FULLWIDTH_TABLE[0xFF0B] = "+"
_FULLWIDTH_TABLE.update({0xFF21 + i: chr(0x41 + i) for i in range(26)})
_FULLWIDTH_TABLE.update({0xFF41 + i: chr(0x61 + i) for i in range(26)})

_ID_WEIGHTS = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
_ID_CHECK = "10X98765432"


def _valid_id_card(value: str) -> bool:
    value = re.sub(r"[ \t\r\n._/-]", "", value)
    if len(value) != 18 or not value[:17].isdigit():
        return False
    year, month, day = int(value[6:10]), int(value[10:12]), int(value[12:14])
    if not 1800 <= year <= 2099 or not 1 <= month <= 12:
        return False
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    month_days = (31, 29 if leap else 28, 31, 30, 31, 30,
                  31, 31, 30, 31, 30, 31)
    if not 1 <= day <= month_days[month - 1]:
        return False
    total = sum(int(d) * w for d, w in zip(value[:17], _ID_WEIGHTS))
    return _ID_CHECK[total % 11] == value[17].upper()


def _luhn_ok(digits: str) -> bool:
    if not 13 <= len(digits) <= 19 or not digits.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def _valid_iban(value: str) -> bool:
    compact = re.sub(r"[ \t\r\n.\-]", "", value).upper()
    if not 15 <= len(compact) <= 34:
        return False
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]+", compact):
        return False
    rearranged = compact[4:] + compact[:4]
    numeric = "".join(
        ch if ch.isdigit() else str(ord(ch) - 55) for ch in rearranged)
    return int(numeric) % 97 == 1


def find_valid_ibans(text: str) -> List[Tuple[int, int]]:
    """文本中 mod-97 有效 IBAN 的 span（唯一判定权威，三面共用）。

    全角先等长归一，span 仍指原文偏移；非文本读空。国家码/长度
    不做注册表严格校验：掩码面宁可多遮 mod-97 有效的假国家码串，
    不可漏遮真实账号（登记 docs/IBAN-CHECK-20261226.md）。
    """
    body = _text_or_none(text)
    if not body:
        return []
    normalized, index_map = _normalize_pii_mapped(body)
    return _map_spans(
        [(m.start(), m.end()) for m in _IBAN_RE.finditer(normalized)
         if _valid_iban(m.group(0))], index_map)


def find_labelled_pii_spans(text: str) -> List[Tuple[int, int]]:
    """标注式 PII 值 span（唯一判定权威，知识摄入面共用）。

    全角先等长归一，span 仍指原文偏移；非文本读空。含标注
    SSN/证件/账号/生日/微信 QQ/GPS/VIN/姓名、强形状中文地址与
    [at] 混淆邮箱的值段。
    """
    body = _text_or_none(text)
    if not body:
        return []
    normalized, index_map = _normalize_pii_mapped(body)
    spans: List[Tuple[int, int]] = []
    for pattern, _placeholder in _LABELLED_PII_RES:
        spans.extend(m.span(2) for m in pattern.finditer(normalized))
    spans.extend(m.span(2) for m in _SSN_LABEL_RE.finditer(normalized))
    spans.extend(m.span(0) for m in _CN_ADDRESS_STRONG_RE.finditer(normalized))
    spans.extend(
        m.span(0) for m in _EMAIL_OBFUSCATED_RE.finditer(normalized))
    spans.extend(m.span(0) for m in _US_ADDRESS_RE.finditer(normalized))
    spans.extend(m.span(0) for m in _BTC_BECH32_RE.finditer(normalized))
    spans.extend(m.span(0) for m in _DMS_PAIR_RE.finditer(normalized))
    return _map_spans(spans, index_map)


def redact_pii_with_report(text: str) -> Tuple[str, Dict[str, int]]:
    """PII 脱敏 + 计数报告（可审计：只记类别计数，不记原文）。"""
    counts = {"phone": 0, "id_card": 0, "bank_card": 0,
              "passport": 0, "address": 0, "email": 0, "labelled": 0}
    out = _text_or_none(text)
    if not out:
        return "", counts
    out = _normalize_evasion(out)

    def _id_sub(m: "re.Match[str]") -> str:
        if _valid_id_card(m.group(0)):
            counts["id_card"] += 1
            return ID_CARD_PLACEHOLDER
        return m.group(0)

    def _bank_sub(m: "re.Match[str]") -> str:
        digits = re.sub(r"[ \t\r\n._/-]", "", m.group(0))
        if _luhn_ok(digits):
            counts["bank_card"] += 1
            return BANK_CARD_PLACEHOLDER
        return m.group(0)

    # 顺序：身份证（18 位）先于银行卡（13-19 位）与手机号，
    # 避免长串被短规则先吃掉一部分。
    def _iban_sub(m: "re.Match[str]") -> str:
        if _valid_iban(m.group(0)):
            counts["bank_card"] += 1
            return BANK_CARD_PLACEHOLDER
        return m.group(0)

    def _label_sub(placeholder: str, key: str):
        def _sub(m: "re.Match[str]") -> str:
            counts[key] += 1
            return f"{m.group(1)}：{placeholder}"
        return _sub

    def _iban_label_sub(m: "re.Match[str]") -> str:
        counts["bank_card"] += 1
        return f"{m.group(1)}：{BANK_CARD_PLACEHOLDER}"

    out = _ID_CARD_RE.sub(_id_sub, out)
    out = _IBAN_LABEL_RE.sub(_iban_label_sub, out)
    out = _IBAN_RE.sub(_iban_sub, out)
    out = _SSN_LABEL_RE.sub(_label_sub(ID_CARD_PLACEHOLDER, "id_card"), out)
    for pattern, placeholder in _LABELLED_PII_RES:
        out = pattern.sub(_label_sub(placeholder, "labelled"), out)
    out, n = _CN_ADDRESS_STRONG_RE.subn(ADDRESS_PLACEHOLDER, out)
    counts["address"] += n
    out, n = _US_ADDRESS_RE.subn(ADDRESS_PLACEHOLDER, out)
    counts["address"] += n
    out, n = _EMAIL_OBFUSCATED_RE.subn(EMAIL_PLACEHOLDER, out)
    counts["email"] += n
    out, n = _BTC_BECH32_RE.subn(LABELLED_PLACEHOLDER, out)
    counts["labelled"] += n
    out, n = _DMS_PAIR_RE.subn(ADDRESS_PLACEHOLDER, out)
    counts["address"] += n
    out = _BANK_CARD_RE.sub(_bank_sub, out)
    out, n = _PHONE_RE.subn(PHONE_PLACEHOLDER, out)
    counts["phone"] = n
    out = _PASSPORT_RE.sub(_label_sub(PASSPORT_PLACEHOLDER, "passport"), out)
    out = _ADDRESS_LABEL_RE.sub(_label_sub(ADDRESS_PLACEHOLDER, "address"), out)
    counts["email"] += len(_EMAIL_PATTERN.findall(out))
    return redact_text(out), counts


def redact_pii_text(text: str) -> str:
    """密钥脱敏 + PII 脱敏的出口合流（日志/报表/导出共用）。"""
    return redact_pii_with_report(text)[0]


def pii_violations(text: str) -> List[str]:
    """独立自检：文本里是否仍有可识别 PII（类别标签，去重）。

    非文本形状读「不可扫描」fail-closed。
    """
    body = _text_or_none(text)
    if body is None:
        return [] if text is None or (type(text) in (str, bytes, bytearray) and not text) else ["不可扫描"]
    text = _normalize_evasion(body)
    if not text:
        return []
    # ci44: a bare uuid/sha1/sha256-length hex token is an
    # identifier shape, not PII -- mod-97 IBAN judgement below
    # otherwise randomly (~1%) refuses audit event ids
    # (uuid4().hex), hashes and token subjects. Judgement only:
    # masking surfaces still over-mask mod-97 shapes in prose
    # (find_valid_ibans unchanged), a labelled/prose-embedded
    # value never matches this fullmatch, and leak_violations
    # keeps judging bare hex as a possible secret shape.
    if re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{40}"
                    r"|[0-9a-fA-F]{64}", text.strip()):
        return []
    # A bare decimal (elapsed_ms repr) is a measurement, not
    # a landline fragment (0.000123456789, ci45); labelled /
    # prose-embedded phone shapes still judge below.
    if re.fullmatch(r"-?\d+\.\d+(?:[eE][+-]?\d+)?",
                    text.strip()):
        return []
    found: List[str] = []
    if any(_valid_id_card(m.group(0)) for m in _ID_CARD_RE.finditer(text)):
        found.append("身份证")
    if any(_luhn_ok(re.sub(r"[ \t\r\n._/-]", "", m.group(0)))
           for m in _BANK_CARD_RE.finditer(text)) or any(
            _valid_iban(m.group(0)) for m in _IBAN_RE.finditer(text)) or (
            _IBAN_LABEL_RE.search(text)):
        found.append("银行卡")
    if _PHONE_RE.search(text):
        found.append("电话")
    # 标注式 SSN（无标注九位串歧义大，只认标签后的值，冒号可缺）。
    if re.search(r"(?i)(?:ssn|social[ _-]?security(?:[ _-]?number)?)"
                 r"\s*[\"']?\s*[=:：]?\s*\d{3}[-\s]?\d{2}[-\s]?\d{4}", text):
        found.append("身份证")
    # 标注式证件/账号/联系方式与强地址/[at] 邮箱（独立形态复核）。
    if re.search(
            r"(?:车牌|行驶证)\s*(?:号码|号)?\s*[:：]?\s*"
            r"[一-龥][A-Za-z][·.\-\s]?[A-Za-z0-9]{5,6}"
            r"|(?:港澳通行证|台湾通行证|回乡证|台胞证|通行证|医保卡?|社保|"
            r"公积金|驾驶证)\s*(?:号码|号|账号)?\s*[:：]?\s*"
            r"(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{6,20}"
            r"|(?i:香港身份证|hkid)\s*[:：]?\s*[A-Za-z]{1,2}\d{6}"
            r"|(?:出生日期|出生年月|生日|(?i:date\s+of\s+birth|dob))"
            r"\s*[:：]?\s*(?:\d{4}[-/.年]\d{1,2}[-/.月]\d{1,2}"
            r"|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"
            r"|(?i:微信号|微信\s*id|wechat\s*id)\s*[:：]?\s*[\w\-]{5,32}"
            r"|(?i:微信|wechat)\s*[:：]\s*[\w\-]{5,32}"
            r"|(?i:qq号|qq)\s*[:：]?\s*\d{5,12}"
            r"|(?i:gps|坐标|经纬度)\s*[:：]?\s*-?\d+\.\d{4,}\s*[,，]"
            r"\s*-?\d+\.\d{4,}"
            r"|(?i:vin|车架(?:号码|号)?)\s*[:：]?\s*[A-Za-z0-9]{11,17}"
            r"|(?:姓名|联系人|收件人|申请人)\s*[:：]\s*[一-龥·]{2,6}"
            r"|台湾身份证(?:号码|号)?\s*[:：]?\s*[A-Za-z][12]\d{8}"
            r"|(?:学号|工号|员工编号|员工号|军官证(?:号码|号)?)"
            r"\s*(?:[:：]|是)?\s*(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{4,20}"
            r"|(?i:plate\s*(?:no\.?|number)?\s*[:：])\s*"
            r"[一-龥][A-Za-z][·.\-\s]?[A-Za-z0-9]{5,6}"
            r"|(?:姓名|联系人|收件人|寄件人|申请人|客户姓名|负责人)"
            r"(?:\s*[:：]\s*|\s*是\s*|\s+)[一-龥·]{2,4}"
            r"(?=$|[\s，。；;、,.:：）)])"
            r"|(?i:钱包地址|收款地址|wallet(?:\s*address)?|btc|eth)"
            r"\s*(?:[:：]|是)?\s*(?:0[xX][0-9A-Fa-f]{40}"
            r"|bc1[ac-hj-np-z02-9]{11,71}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})"
            r"|(?<![A-Za-z0-9])bc1[ac-hj-np-z02-9]{11,71}(?![A-Za-z0-9])"
            r"|\d{1,3}°\d{1,2}['′]\d{1,2}(?:\.\d+)?[\"″]?\s*[NSns]"
            r"\s*[,，]?\s*\d{1,3}°\d{1,2}['′]\d{1,2}(?:\.\d+)?"
            r"[\"″]?\s*[EWew]"
            r"|(?i:lat(?:itude)?)\s*[:：]?\s*-?\d{1,3}\.\d{4,}"
            r"\s+(?:lng|lon|longitude)\b"
            r"|(?i:phone(?:\s*(?:no\.?|number))?|mobile|telephone|tel)"
            r"\s*(?:[:：]|是)?\s*\+?\(?\d(?:[ \t._/()-]{0,2}\d){6,14}"
            # pii-check-e 镜像：标注证件/账号/敏感属性同判。
            r"|(?:澳门身份证|居住证|残疾证|教师资格证|律师执业证"
            r"|医师资格证|保单|贷款合同|病历|住院|设备序列|手机序列"
            r"|电脑序列|指纹|人脸特征|统一社会信用代码|纳税人识别"
            r"|组织机构代码|税号)(?:号码|号|编号|代码)?\s*(?:[:：]|是)?\s*"
            r"(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{6,24}"
            r"|澳门身份证(?:号码|号)?\s*[:：]?\s*(?:\d{7}\(\d\)|\d{8})"
            r"|(?:不动产权证|房产证)(?:号码|号)?\s*[:：]\s*"
            r"[一-龥A-Za-z0-9()（）第号\-]{8,32}"
            r"|(?i:sim卡)(?:号码|号)?\s*[:：]?\s*\d{19,22}"
            r"|(?:抖音号|小红书号|快手号|微博号|微信支付账号|微信支付账户)"
            r"\s*(?:[:：]|是)\s*[A-Za-z0-9_\-]{4,32}"
            r"|(?i:qq(?:号码|号)?)\s*(?:[:：]|是)?\s*\d{5,12}"
            r"|(?i:钱包|wallet)\s*(?:[:：]|是)\s*[a-z0-9\-]{3,63}\.eth"
            r"|(?i:位置|定位|plus\s*code)\s*[:：]\s*"
            r"[23456789CFGHJMPQRVWX]{4,8}\+[23456789CFGHJMPQRVWX]{2,3}"
            r"|(?:车牌|行驶证)(?:号码|号)?\s*[:：]?\s*"
            r"[一-龥]\s?[A-Za-z][·.\-\s]?[A-Za-z0-9]{5,6}"
            r"|电话\s*[:：是]\s*(?:\(\d{3,4}\)\d{7,8}"
            r"|\+?(?!400|800)\d(?:[ \t._/-]?\d){6,14})"
            r"|身份证(?:号码|号)?\s*[:：]?\s*"
            r"[A-Za-z]{1,2}\d{6}\(?[\dA-Za-z]\)?"
            r"|(?:联系电话|电话号码|手机号|手机号码|身份证(?:号码|号)?)"
            r"\s*(?:[:：]|是)\s*[零一二三四五六七八九十幺洞]{7,20}"
            r"|(?:出生日期|出生年月|生日)\s*[:：]\s*"
            r"[零一二三四五六七八九十]{4}年"
            r"|(?i:姓名拼音|英文名|english\s*name)\s*[:：]\s*"
            r"[A-Za-z]+(?:[ \-][A-Za-z]+){1,2}"
            r"|(?:电子邮箱|邮箱)\s*[:：]\s*[\w.+\-]{1,64}\s+@\s+"
            r"[\w\-]{1,63}\s+\.\s+[A-Za-z]{2,63}"
            r"|(?:月工资|工资|年薪|薪资|月收入|年收入)\s*[:：]\s*"
            r"\d[\d,]*(?:\.\d+)?"
            r"|(?:诊断|血型|婚姻状况|民族|宗教信仰|政治面貌)\s*[:：]\s*"
            r"[一-龥A-Za-z0-9]{1,12}"
            r"|(?:身高|体重)\s*[:：]?\s*\d{2,3}(?:\.\d+)?\s*"
            r"(?:cm|kg|厘米|公斤)"
            r"|(?:开户行|开户银行)\s*[:：]\s*[一-龥]{4,30}"
            r"|(?:卡片有效期|信用卡有效期)\s*[:：]\s*\d{2}/\d{2,4}"
            # pii-check-f 镜像：新标注证件/籍贯/社交/设备/敏感属性同判。
            r"|(?:准考证|结婚证|离婚证|营业执照|就诊卡|出生证明"
            r"|户口簿|户口本|退伍证|警官证|社保卡)(?:号码|号|编号|卡号)?"
            r"\s*(?:[:：]|是)?\s*(?=[A-Za-z0-9\-]*\d)"
            r"[A-Za-z0-9][A-Za-z0-9\-]{5,23}"
            r"|(?:军官证|士兵证|警官证)(?:号码|号)?\s*[:：]\s*"
            r"[一-龥]{1,4}字第\d{4,10}号"
            r"|(?:籍贯|出生地)\s*[:：]\s*[一-龥]{2,12}"
            r"|(?i:B站UID|哔哩哔哩UID|telegram(?:账号|账户)?|电报账号"
            r"|instagram(?:账号|账户)?|discord(?:账号|账户)?|line账号"
            r"|skype账号|知乎账号)\s*(?:[:：]|是)\s*@?[A-Za-z0-9_.\-]{4,32}"
            r"|(?i:设备ID|device\s*id|android\s*id|idfa|广告标识(?:符)?)"
            r"\s*[:：]\s*[A-Za-z0-9][A-Za-z0-9\-]{7,63}"
            r"|(?:性取向|健康状况|病史|过敏史|用药记录|残疾状况|孕期"
            r"|吸烟史|饮酒史|犯罪记录|违法记录|征信记录)\s*[:：]\s*"
            r"[一-龥A-Za-z0-9]{1,20}"
            r"|(?:存款余额|存款|负债总额|负债|信用评分|芝麻信用分"
            r"|芝麻信用)\s*[:：]\s*\d[\d,]*(?:\.\d+)?"
            r"|(?i:driver'?s?\s*licen[cs]e|driving\s*licen[cs]e"
            r"|nhs\s*number|swift\s*code|bic)\s*[:：]\s*"
            r"[A-Za-z0-9][A-Za-z0-9 \-]{4,20}"
            # pii-check-g 镜像：新标注证件/账号/敏感属性同判。
            r"|(?:学生证|毕业证|学位证|退役军人优待证|优待证|老年证"
            r"|残疾人证|土地证|林权证|船员证|飞行员执照|发动机"
            r"|外国人永久居留身份证|永居证|绿卡|门诊|体检报告|挂号单"
            r"|产品序列|设备|终端|航空会员|酒店会员|理赔|借款合同|合同"
            r"|快递单|运单|证券|股票|基金|期货)"
            r"(?:号码|号|编号|账号|账户|单号)?\s*(?:[:：]|是)\s*"
            r"(?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-]{3,23}"
            r"|(?i:支付宝账号|支付宝账户|收款账号|收款账户|付款账号"
            r"|付款账户|里程账号|google账号|steam账号|钉钉账号|飞书账号"
            r"|企业微信账号|豆瓣账号|百度账号|游戏账号|paypal\s*account)"
            r"\s*(?:[:：]|是)\s*[A-Za-z0-9_.\-]{4,32}"
            r"|(?:虹膜特征|声纹特征|步态特征)\s*[:：]\s*"
            r"(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{6,32}"
            r"|(?:户籍地|户口所在地|现居住地|就读学校|工作单位)\s*[:：]\s*"
            r"[一-龥A-Za-z0-9]{2,30}"
            r"|(?:户名|开户名|收款人)\s*[:：]\s*[一-龥·]{2,6}"
            r"|班级\s*[:：]\s*[一-龥0-9]{3,12}"
            r"|(?:失信记录|吸毒史|前科|案底|生育状况|哺乳期|党派"
            r"|婚姻状态|逾期记录|服刑记录)\s*[:：]\s*[一-龥A-Za-z0-9]{1,20}"
            r"|性别\s*[:：]\s*(?:[男女]|[一-龥]{2,4})"
            r"|年龄\s*[:：]\s*\d{1,3}\s*岁"
            r"|入党时间\s*[:：]\s*\d{4}年\d{1,2}月"
            r"|(?:欠款金额|资产总额|净资产|奖金|股权)\s*[:：]\s*"
            r"\d[\d,]*(?:\.\d+)?"
            r"|(?i:national\s+insurance\s+number|tax\s+id|routing\s+number"
            r"|sort\s+code|visa\s+number|green\s+card\s+number|student\s+id"
            r"|employee\s+id|medical\s+record\s+number|policy\s+number"
            r"|claim\s+number|card\s+expiry|credit\s+card\s+expiry)"
            r"\s*[:：]\s*(?=[A-Za-z0-9\-/]*\d)[A-Za-z0-9][A-Za-z0-9\-/]{2,20}"
            r"|(?i:mother'?s\s+maiden\s+name|place\s+of\s+birth)"
            r"\s*[:：]\s*[A-Z][a-z]+"
            r"|(?:电子邮箱|邮箱)\s*[:：]\s*(?:[\w.+\-]{1,64}艾特"
            r"[\w\-]{1,63}点(?:com|net|org|cn|io|co|edu|gov|info|me|tv|"
            r"cc|xyz|top|site|online)|[\w.+\-]{1,64}@[\w\-]{1,63}。"
            r"[A-Za-z]{2,63})"
            # pii-check-h 镜像：新标注证件/户号/健康/贷款/英文编号同判。
            r"|(?:护士执业证|药师资格证|会计证|建造师|特种作业操作证"
            r"|预防接种证|健康证|食品经营许可证|卫生许可证|专利"
            r"|商标注册|机动车登记证书|完税证明|采矿许可证"
            r"|安全生产许可证|宽带|电费|燃气|水费|供暖|门禁卡|饭卡"
            r"|校园卡|借书证|低保户)"
            r"(?:号码|号|编号|账号|账户|卡号|户号|注册号)?\s*(?:[:：]|是)\s*"
            r"(?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-]{3,23}"
            r"|(?:快递柜取件码|取件码|车位)(?:号码|号|编号)?"
            r"\s*(?:[:：]|是)\s*(?=[A-Za-z0-9\-]*\d)"
            r"[A-Za-z0-9][A-Za-z0-9\-]{2,15}"
            r"|(?:视力|血压|血糖|基因检测结果|心理咨询记录|伤残等级"
            r"|残疾等级)\s*[:：]\s*[一-龥A-Za-z0-9][一-龥A-Za-z0-9./]{0,19}"
            r"|(?:房贷余额|车贷余额|信用卡额度|信用卡欠款|贷款余额"
            r"|贷款金额|公积金余额|医保余额|养老金账户余额|退税金额"
            r"|个税金额)\s*[:：]\s*\d[\d,]*(?:\.\d+)?"
            r"|(?i:voter\s*id|aadhaar(?:\s*number)?|pan\s*card"
            r"|medicare(?:\s*number)?|medicaid(?:\s*id)?|veteran\s*id"
            r"|dea\s*number|npi(?:\s*number)?|ein|itin|cvv"
            r"|security\s*code|bank\s*pin|diagnosis\s*code"
            r"|prescription\s*number|health\s*insurance\s*id"
            r"|member\s*id|group\s*number|subscriber\s*id"
            r"|case\s*number|docket\s*number|inmate\s*number"
            r"|booking\s*number)\s*[:：]\s*"
            r"(?=[A-Za-z0-9\-.:/ ]*\d)[A-Za-z0-9]"
            r"(?:[A-Za-z0-9\-.:/]|[ ](?=[A-Za-z0-9])){2,23}"
            r"|(?i:emergency\s*contact|beneficiary(?:\s*name)?"
            r"|account\s*holder)\s*[:：]\s*[A-Z][a-z]+"
            r"(?:[- ][A-Z][a-z]+){1,2}"
            r"|(?i:blood\s*pressure)\s*[:：]\s*\d{2,3}/\d{2,3}"
            r"|(?i:arrest\s*record)\s*[:：]\s*[A-Za-z0-9]+"
            # pii-check-i 镜像：新标注证件/家属/健康/信用/英文同判。
            r"|(?:报名|献血证|出生医学证明|户口本|户口簿"
            r"|无犯罪记录证明|征信报告|电表|水表|燃气表|物业"
            r"|停车月卡|无人机实名登记|烟草专卖许可证|医疗器械注册证"
            r"|药品批准文|食品生产许可证|排污许可证|取水许可证"
            r"|探矿权证|建筑施工许可证|预售许可证|网签备案|银行流水"
            r"|交易流水|转账单|退款单|提现单|充值单)"
            r"(?:号码|号|编号|户号|单号)?\s*(?:[:：]|是)\s*"
            r"(?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-]{3,23}"
            r"|(?:配偶姓名|子女姓名|父母姓名|监护人姓名"
            r"|紧急联系人姓名|担保人姓名|曾用名)\s*[:：]\s*"
            r"(?:[一-龥·]{2,6}|[A-Za-z][A-Za-z0-9\-]{2,23})"
            r"|担保人电话\s*[:：]\s*(?:\+?\d(?:[ \-]?\d){6,14}"
            r"|[A-Za-z][A-Za-z0-9\-]{3,23})"
            r"|(?:籍贯|鞋码|三围|近视度数|手术史|疫苗接种记录"
            r"|掌纹特征|笔迹特征)\s*[:：]\s*"
            r"[一-龥A-Za-z0-9][一-龥A-Za-z0-9./\-]{0,19}"
            r"|(?:花呗额度|借呗额度|信用卡账单|征信评分|信用分"
            r"|芝麻信用分)\s*[:：]\s*(?:\d[\d,]*(?:\.\d+)?"
            r"|[A-Za-z][A-Za-z0-9\-]{2,23})"
            r"|(?:门锁密码|保险柜密码)\s*[:：]\s*\S+"
            r"|(?i:birth\s*certificate\s*number"
            r"|marriage\s*certificate\s*number"
            r"|death\s*certificate\s*number"
            r"|naturalization\s*certificate\s*number"
            r"|alien\s*registration\s*number"
            r"|safe\s*deposit\s*box\s*number|alarm\s*code|gate\s*code"
            r"|garage\s*code|locker\s*combination"
            r"|frequent\s*flyer\s*number|hotel\s*rewards\s*number"
            r"|library\s*card\s*number|gym\s*membership\s*number"
            r"|union\s*membership\s*number|tax\s*lien\s*number"
            r"|va\s*file\s*number|military\s*service\s*number"
            r"|background\s*check\s*report\s*number"
            r"|401k\s*account\s*number|ira\s*account\s*number"
            r"|health\s*savings\s*account\s*number"
            r"|pharmacy\s*account\s*number|loyalty\s*number"
            r"|draft\s*registration\s*number|adoption\s*record\s*number"
            r"|trust\s*account\s*number|drivers?\s*license\s*number"
            r"|vehicle\s*registration\s*number"
            r"|license\s*plate\s*number|social\s*insurance\s*number"
            r"|health\s*card\s*number|student\s*loan\s*number"
            r"|mortgage\s*account\s*number|checking\s*account\s*number"
            r"|savings\s*account\s*number|brokerage\s*account\s*number"
            r"|retirement\s*account\s*number)\s*[:：]\s*"
            r"(?=[A-Za-z0-9\-.:/ ]*\d)[A-Za-z0-9]"
            r"(?:[A-Za-z0-9\-.:/]|[ ](?=[A-Za-z0-9])){2,23}"
            r"|(?i:sexual\s*orientation|gender\s*identity"
            r"|pregnancy\s*status|mental\s*health\s*diagnosis"
            r"|hiv\s*status|genetic\s*test\s*result|biometric\s*template"
            r"|face\s*recognition\s*id|voiceprint\s*id|dna\s*profile"
            r"|security\s*clearance\s*level)\s*[:：]\s*[A-Za-z0-9]+"
            r"|(?i:credit\s*score)\s*[:：]\s*(?:\d{2,4}"
            r"|[A-Za-z][A-Za-z0-9\-]{2,23})",
            text):
        found.append("证件")
    if re.search(
            r"(?:[一-龥]{2,}(?:省|自治区))?[一-龥]{2,}市[一-龥]+(?:区|县)"
            r"[一-龥A-Za-z0-9]+(?:路|街|大道|巷)\d+号", text):
        if "地址" not in found:
            found.append("地址")
    if re.search(r"(?i)[\w.+\-]{1,64}\s{0,4}(?:\[at\]|\(at\)|\{at\})"
                 r"\s{0,4}[\w\-]{1,63}"
                 r"(?:\s{0,4}(?:\[dot\]|\(dot\)|\{dot\}|\.)\s{0,4}[\w\-]{1,63}){1,8}",
                 text):
        if "邮箱" not in found:
            found.append("邮箱")
    if re.search(
            r"(?i)(?:银行卡(?:号码|号)?|银行账号|账号|账户|bank\s*account|"
            r"account\s*(?:no\.?|number))\s*[:：]?\s*\d(?:[ \t._/-]?\d){11,18}"
            r"|(?:身份证(?:号码|号)?)\s*[:：]?\s*(?:\d{15}|\d{17}[\dXx]"
            r"|\d{6}[ \t._/-]?\d{4}[ \t._/-]?\d{4}[ \t._/-]?\d{3}[\dXx])"
            r"|(?:手机号|联系电话|电话号码)\s*(?:[:：]|是)?\s*\+?\d(?:[ \t._/-]?\d){6,14}"
            r"|(?i:latitude|longitude|纬度|经度)\s*[:：]\s*-?\d{1,3}\.\d{4,}"
            r"|(?i:邮编|邮政编码|postcode|postal\s*code|zip\s*code)\s*[:：]?\s*\d{4,10}"
            r"|(?i:imei|imsi|iccid)(?:号码|号)?\s*[:：]?\s*\d{14,22}"
            r"|(?i:license\s*plate|plate\s*(?:no\.?|number)|plate(?=\s*[:：]))\s*[:：]?\s*[A-Za-z0-9]{2,4}[- ]?[A-Za-z0-9]{2,4}"
            r"|(?i:mac(?:\s*address)?)\s*[:：]\s*(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}"
            r"|(?i:full\s*name|contact\s*name|recipient|name|姓名|联系人|收件人)"
            r"\s*[:：]\s*(?-i:[A-Z][a-z]+(?:[- ][A-Z][a-z]+){1,2})"
            r"|(?:微信号|微信\s*id|(?i:wechat\s*id))\s*(?:[:：]|是)?\s*[\w\-]{5,32}"
            r"|(?i:dob|date\s+of\s+birth|出生日期|生日)\s*[:：]?\s*"
            r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
            r"\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|"
            r"Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})",
            text):
        found.append("证件")
    if re.search(
            r"\b\d{1,6}\s+(?:[A-Z][A-Za-z0-9.]*\s+){0,4}"
            r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|"
            r"Drive|Dr|Court|Ct|Place|Pl)\b", text):
        if "地址" not in found:
            found.append("地址")
    # 自检独立编写：邮箱/护照/地址不复用脱敏正则，只认同类形态。
    if re.search(r"[\w.+-]{1,64}[\t\r\n]{0,4}@[\t\r\n]{0,4}"
                 r"[A-Za-z0-9.-]{1,253}[\t\r\n]{0,4}\.[\t\r\n]{0,4}"
                 r"[A-Za-z]{2,63}", text):
        found.append("邮箱")
    if re.search(r"(?i)\b[\w.+\-]{1,64}\s+at\s+[\w\-]{1,63}\s+dot\s+"
                 r"(?:com|net|org|cn|io|co|edu|gov|info|me|tv|cc|xyz|top|"
                 r"site|online)\b", text):
        if "邮箱" not in found:
            found.append("邮箱")
    if re.search(r"(?i)(?:护照(?:号码|号)?|passport(?:\s*(?:no\.?|number))?)\s*[:：]?\s*"
                 r"(?=[A-Za-z0-9]*\d)(?:[A-Za-z0-9]{2,16}"
                 r"(?:[ \t\r\n.-](?=[A-Za-z0-9]*\d)[A-Za-z0-9]{2,16})+"
                 r"|[A-Za-z0-9]{5,17})(?![A-Za-z0-9])", text):
        found.append("护照")
    if re.search(r"(?i)(?:地址|住址|address)\s*[:：]\s*[^\n，。；;]{6,80}"
                 r"(?:\n(?=[^\n]*(?:[0-9]|省|市|区|县|镇|村|路|街|巷|号|"
                 r"栋|幢|单元|室|楼|层|座|园|苑|广场|大厦))"
                 r"(?![^\n]{0,12}[:：])[^\n，。；;]{2,60})?", text):
        found.append("地址")
    return found


_PII_KEY_TOKENS = frozenset({
    "phone", "telephone", "mobile", "idcard", "bankcard", "card",
    "passport", "address", "email", "ssn", "username", "iban",
    "plate", "wechat", "qq", "dob", "vin", "gps", "landline",
    "hkid", "license", "licence", "birth", "tel", "cellphone",
    "contact", "recipient", "postcode", "zipcode", "latitude",
    "longitude", "imei", "imsi", "iccid", "mac", "alipay", "wallet",
    "salary", "diagnosis", "blood", "marital", "ethnicity", "religion",
    "telegram", "instagram", "discord", "skype", "nhs", "swift", "bic",
    "political", "serial", "policy", "douyin", "height", "weight",
    "gender", "age", "school", "securities", "paypal", "maiden",
    "routing", "tracking", "waybill", "voter", "medicare", "medicaid",
    "aadhaar", "beneficiary", "prescription", "ein", "itin", "inmate",
    "docket", "subscriber", "alarm", "locker", "loyalty", "hiv", "dna",
    "biometric", "voiceprint", "mortgage", "pharmacy", "adoption",
    "probate", "alien", "naturalization",
})
_PII_KEY_CN = ("身份证", "银行卡", "银行账号", "银行帐号", "电话", "手机",
               "护照", "地址", "住址", "姓名", "邮箱", "车牌", "微信",
               "通行证", "医保", "社保", "公积金", "驾驶证", "行驶证",
               "出生", "生日", "车架", "坐标", "经纬度", "联系方式",
               "收件人", "联系人", "申请人", "邮编", "邮政编码", "座机",
               "固话", "纬度", "经度", "支付宝", "学号", "工号",
               "员工编号", "军官证", "钱包", "收款地址", "台湾身份证",
               "工资", "年薪", "薪资", "诊断", "血型", "婚姻", "民族",
               "宗教", "政治面貌", "保单", "病历", "序列号", "信用代码",
               "纳税人", "居住证", "残疾证", "抖音", "小红书", "开户行",
               "身高", "体重", "不动产权", "贷款合同", "指纹", "籍贯", "准考证",
               "结婚证", "就诊卡", "出生证明", "户口簿", "退伍证",
               "营业执照", "性取向", "健康状况", "病史", "过敏史",
               "存款", "负债", "信用评分", "征信", "犯罪记录",
               "残疾状况", "孕期", "吸烟史", "社保卡", "电报",
               "户籍", "户口所在", "现居住", "户名", "收款人", "快递单",
               "运单", "证券", "股票", "基金", "期货", "学生证", "毕业证",
               "学位证", "优待证", "老年证", "残疾人证", "土地证",
               "林权证", "船员证", "发动机", "永居", "绿卡", "门诊",
               "体检报告", "虹膜", "声纹", "步态", "理赔", "合同编号",
               "欠款", "逾期", "失信", "资产", "净资产", "奖金", "吸毒",
               "服刑", "前科", "案底", "生育", "哺乳", "性别", "年龄",
               "就读学校", "班级", "工作单位", "党派", "入党",
               "婚姻状态", "设备号", "终端号", "会员号",
               "宽带", "取件码", "门禁卡", "监护人", "房贷", "车贷",
               "信用卡", "贷款余额", "养老金", "退税", "个税",
               "护士执业证", "健康证", "专利号", "商标注册", "血压",
               "血糖", "视力", "基因检测", "心理咨询", "伤残等级",
               "残疾等级", "低保", "燃气户号", "水费户号", "供暖户号",
               "饭卡", "校园卡", "借书证", "车位号",
               "报名号", "献血证", "出生医学证明", "户口本户号",
               "无犯罪记录", "征信报告", "电表号", "水表号", "燃气表号",
               "物业户号", "停车月卡", "无人机", "烟草专卖",
               "医疗器械注册", "药品批准文号", "食品生产许可证",
               "排污许可证", "取水许可证", "探矿权", "施工许可证",
               "预售许可证", "网签", "曾用名", "鞋码", "三围", "近视",
               "手术史", "疫苗接种", "掌纹", "笔迹", "担保人", "花呗",
               "借呗", "信用分", "流水号", "门锁密码", "保险柜密码")
# name 词元只在人名语境掩码：file_name/model_name 等不是人名。
_NAME_KEY_EXEMPT_PREFIX = frozenset({
    "file", "dir", "path", "model", "tool", "skill", "app", "product",
})


def _key_tokens(key: str) -> List[str]:
    """字段名词元：驼峰/缩写边界同拆（phoneNumber/apiKey），不子串误伤。

    先过规避归一：同形字/编码键名（pаssword/pass%77ord）与明文同判。
    """
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])",
                    " ", _normalize_evasion(key))
    return [t for t in re.split(r"[^a-z0-9]+", spaced.lower()) if t]


def _is_pii_key(key: str) -> bool:
    """字段名是否 PII 字段：按词元判定，``headphones`` 不因含 phone 误伤。"""
    if any(h in key for h in _PII_KEY_CN):
        return True
    tokens = _key_tokens(key)
    if any(t in _PII_KEY_TOKENS for t in tokens):
        return True
    if tokens[:2] == ["social", "security"]:
        return True
    if "device" in tokens and "id" in tokens:
        return True
    pairs = set(zip(tokens, tokens[1:]))
    if pairs & {("student", "id"), ("employee", "id"), ("tax", "id"),
                ("sort", "code"), ("visa", "number"),
                ("policy", "number"), ("claim", "number"),
                ("medical", "record"), ("national", "insurance"),
                ("case", "number"), ("group", "number"),
                ("member", "id"), ("health", "insurance"),
                ("green", "card"), ("birth", "certificate"),
                ("marriage", "certificate"), ("death", "certificate"),
                ("safe", "deposit"), ("frequent", "flyer"),
                ("gym", "membership"), ("union", "membership"),
                ("sexual", "orientation"), ("gender", "identity"),
                ("pregnancy", "status"), ("mental", "health"),
                ("hiv", "status"), ("genetic", "test"),
                ("face", "recognition"), ("dna", "profile"),
                ("credit", "score"), ("tax", "lien"), ("va", "file"),
                ("military", "service"), ("security", "clearance"),
                ("background", "check"), ("health", "savings"),
                ("student", "loan"), ("vehicle", "registration"),
                ("social", "insurance"), ("mortgage", "account"),
                ("checking", "account"), ("savings", "account"),
                ("brokerage", "account"), ("retirement", "account"),
                ("trust", "account"), ("alarm", "code"),
                ("gate", "code"), ("garage", "code"),
                ("locker", "combination"), ("hotel", "rewards"),
                ("draft", "registration"), ("adoption", "record")}:
        return True
    return "name" in tokens and tokens[0] not in _NAME_KEY_EXEMPT_PREFIX


def _numeric_pii_placeholder(value: Any) -> str | None:
    """数值形态的电话/身份证/银行卡同样是 PII（良性键下也不骑行）。"""
    if type(value) is bool:
        return None
    if type(value) is float:
        if not value.is_integer() or abs(value) >= 10**19:
            return None
        value = int(value)
    if type(value) is not int or value < 0 or value.bit_length() > 64:
        # 巨 int 十进制串转换会崩；证件号至多 19 位量级。
        return None
    digits = str(value)
    if re.fullmatch(r"(?:0086|86)?1[3-9]\d{9}", digits):
        return PHONE_PLACEHOLDER
    if len(digits) == 18 and _valid_id_card(digits):
        return ID_CARD_PLACEHOLDER
    if _luhn_ok(digits):
        return BANK_CARD_PLACEHOLDER
    return None


def redact_pii_obj(obj: Any, _depth: int = 0, _seen: frozenset = frozenset(),
                   _budget: list | None = None) -> Any:
    """结构化脱敏：递归 dict/list；PII/凭据字段名整值掩码，字符串走文本层。

    dict 键本身也过文本层（手机号作键同样泄漏）；bytes 解码后脱敏；
    set 读列表；循环/过深读占位符，绝不 RecursionError。
    不改原对象（返回新结构）。"""
    if _budget is None:
        _budget = [_STRUCT_NODE_BUDGET]
    if _depth > 20 or id(obj) in _seen or _budget[0] <= 0:
        return REDACTED
    _budget[0] -= 1
    if type(obj) is dict:
        seen = _seen | {id(obj)}
        out: Dict[Any, Any] = {}
        for key, value in obj.items():
            if _budget[0] <= 0:
                break
            if type(key) is str:
                clean_key = redact_pii_text(key)
            elif type(key) in (bytes, bytearray):
                clean_key = redact_pii_text(bytes(key))
            elif type(key) in (tuple, frozenset):
                clean_key = tuple(
                    redact_pii_obj(item, _depth + 1, seen, _budget) for item in key)
            elif _numeric_pii_placeholder(key) is not None:
                clean_key = _numeric_pii_placeholder(key)
            elif type(key) is bool or key is None:
                clean_key = key
            elif type(key) is int and key.bit_length() <= 4096:
                clean_key = key
            elif type(key) is float and key == key \
                    and abs(key) != float("inf"):
                clean_key = key
            else:
                clean_key = REDACTED
            if type(key) is str and (
                _is_secret_key(key) or _is_pii_key(key)
            ):
                out[clean_key] = REDACTED
            else:
                out[clean_key] = redact_pii_obj(value, _depth + 1, seen, _budget)
        return out
    if type(obj) in (list, tuple, set, frozenset):
        seen = _seen | {id(obj)}
        out_list = []
        for v in obj:
            if _budget[0] <= 0:
                break
            out_list.append(redact_pii_obj(v, _depth + 1, seen, _budget))
        return out_list
    placeholder = _numeric_pii_placeholder(obj)
    if placeholder is not None:
        return placeholder
    text = _text_or_none(obj)
    if text is not None:
        return redact_pii_text(text)
    if type(obj) is bool or obj is None:
        return obj
    if type(obj) is int:
        return obj if obj.bit_length() <= 4096 else REDACTED
    if type(obj) is float:
        return obj if obj == obj and abs(obj) != float("inf") else REDACTED
    # evil 子类/未知对象不原样骑行，钩子不跑。
    return REDACTED
