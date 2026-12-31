"""cluster17: sensitive-identifier labels three mirrors - email details,
loyalty card, membership/member/customer/client/employee/student/loyalty/
license/permit/registration/serial/insurance number, account/customer/
member/employee/user/client/tenant/subscription/device/hardware/machine/
install/installation/activation/patient/national/resident/citizen/voter/
employer id, health insurance, medical record, ein, duns, lei/bic/branch
code, swift bic, ifsc, bsb, aba number, clabe, cbu, wallet/bitcoin/ethereum
address, seed/recovery words, screen/pattern lock, unlock pattern, yubikey,
smart/sim card, esim, imei, imsi, iccid, mac address + CN 账号族/行驶证/
公积金账号/营业执照号/组织机构代码/开户行/对公账户/私人账户/卡片信息/
身份信息/个人信息/联系方式/手机号码/电话号码/邮箱地址/家庭住址/通讯地址/
收货地址/会员号/客户号/员工号/学号/工号/车牌号/发动机号/车架号/设备号/
序列号/许可证号/开户账号/结算账号/工资账号/病历号/住院号/档案号/信用代码/
机构代码/证书号/出生证号/结婚证号/房产证号/不动产权号."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ["email details", "loyalty card", "membership number", "member number",
      "customer number", "client number", "employee number", "student number",
      "loyalty number", "license number", "permit number",
      "registration number", "serial number", "insurance number",
      "account id", "customer id", "member id", "employee id", "user id",
      "client id", "tenant id", "subscription id", "device id",
      "hardware id", "machine id", "install id", "installation id",
      "activation id", "patient id", "national id", "resident id",
      "citizen id", "voter id", "employer id", "health insurance",
      "medical record", "ein", "duns", "lei code", "swift bic", "bic code",
      "branch code", "ifsc", "bsb", "aba number", "clabe", "cbu",
      "wallet address", "bitcoin address", "ethereum address", "seed words",
      "recovery words", "screen lock", "pattern lock", "unlock pattern",
      "yubikey", "smart card", "sim card", "esim", "imei", "imsi", "iccid",
      "mac address"]
CN = ["账号", "登录账号", "用户账号", "行驶证", "公积金账号", "营业执照号",
      "组织机构代码", "开户行", "对公账户", "私人账户", "卡片信息",
      "身份信息", "个人信息", "联系方式", "手机号码", "电话号码", "邮箱地址",
      "家庭住址", "通讯地址", "收货地址", "会员号", "客户号", "员工号",
      "学号", "工号", "车牌号", "发动机号", "车架号", "设备号", "序列号",
      "许可证号", "开户账号", "结算账号", "工资账号", "病历号", "住院号",
      "档案号", "信用代码", "机构代码", "证书号", "出生证号", "结婚证号",
      "房产证号", "不动产权号"]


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
    for s in ["email details page redesign", "loyalty card program launch",
              "member number lookup guide", "user id naming convention",
              "serial number label printing", "health insurance enrollment",
              "medical record retention policy", "wallet address format note",
              "seed words backup reminder", "screen lock settings page",
              "smart card reader driver", "mac address filtering guide",
              "public key fingerprint", "order number tracking page",
              "账号 注册说明", "手机号码 填写说明", "邮箱地址 验证页面",
              "家庭住址 填写说明", "会员号 查询页面", "车牌号 识别功能",
              "个人信息 保护政策", "联系方式 页面更新"]:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "53"
    out = redact_text(f"member number {V} 账号 {V} imei {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
