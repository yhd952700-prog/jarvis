# SCREEN-CHECK 2026-12-26 屏幕隐私核查登记

屏幕隐私唯一权威 `src/common/screen_privacy.py` 核查；
iban/pii/leak/redaction-check 已覆盖面不重做，PII 判定
复用 `src/common/redaction.redact_pii_with_report` 唯一权威。

## 真缺陷与修复（探针先实证）
1. **PII 类别全漏**：此前只接 `redact_text` 密钥层，
   身份证/护照/标注地址/点分隔银行卡全原样，
   phonenumbers 缺席时国内手机 `138 0013 8000` 亦原样，
   `contains_sensitive` 全读 False。现合流
   `redact_pii_with_report`，报告新增
   id_card/passport/address/email 计数，状态类别同步。
2. **标注值无分隔/无校验和漏**：`密码 hunter2`、
   `密码是 hunter2`、`Password hunter2`、`【密码】hunter2`、
   `密 码：hunter2`、`验证码 123456`、`验证码：123 456`
   （只遮前组）、`PIN 1234`、标注银行卡号/银行账号
   （非 Luhn）、标注电话 `电话：9871 8421` 全原样。
   现标注值同判（标签使 span 确定，与标注 IBAN 同口径）；
   无分隔密码只认含数字凭据形，`密码错误`/
   `Password required` 不误遮；`spin:` 不再因 pin 子串误遮。
3. **卡号分隔漏**：制表/换行分隔卡号原样。现空格/连字符/
   点/制表/换行同判，仍 Luhn 过才遮，订单号不误遮。
4. **contains 不可扫描放行**：bytes/list 输入读 False。
   现非空非文本读 True（contains_secret 口径），
   iban 守卫同轮配套；mask 非文本仍读空不 repr。
5. **报告形状无判定**：负数/bool/str 计数与
   `phone_available="false"` 照收，total 可崩。现构造判定，
   计数非负真整数、phone_available 真 bool。
6. **图像区坏区域静默跳过/崩**：regions=None/str 崩
   TypeError/ValueError 混杂，字符串坐标崩，NaN/Inf/bool
   坐标照画，fill=(999,0,0) 静默变红，非字节图崩形不一，
   无大小/像素门（解压炸弹面），EXIF 方向不摆正
   （显示坐标遮错位、敏感区仍露），透明像素底下 RGB
   convert 直丢 alpha 骑行。现全判定 fail-closed 抛
   ValueError 不回图；20MB/40MP 门；EXIF 摆正后按显示
   坐标遮；透明先合成黑底；小数坐标向外扩整像素；
   输出 PNG 不带元数据。状态新增 image_masking 如实分档。

## 登记残留
- OCR 逐行遮蔽：敏感串跨行拆分（标签一行、值下一行；
  卡号拆两行）未覆盖，归 OCR 批；单文本面换行分隔已判。
- OCR privacy 计数键仍四键（TS ocr 判定 COUNT_KEYS），
  id_card/passport/address/email 已遮但 OCR 计数未扩，
  扩键归 dual 批；screen 报告本体计数完整。
- 纯字母无分隔密码（`密码 correcthorse`）不判，防普通文案误遮。
- 裸国际电话靠 phonenumberslite（已声明依赖
  `phonenumberslite>=9.0.46`，本机 venv 未装，真引擎未验）；
  标注电话与国内电话不依赖引擎。
- 存量坏行不回写清洗（删数据待 Hughes 批）。

## 验证
守卫 `tests/test_screen_check_20261226.py` 先红 6 后绿 6；
回归见 JOURNAL-screen-check-20261226.md（`--noconftest`
高载如实标注，终态以 CI 为准）。
