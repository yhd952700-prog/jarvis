# REDACTION-CHECK-B 2026-12-27 脱敏核查续批登记

判定扩既有唯一权威 `src/common/redaction.py`（脱敏+自检）与
`src/common/leak_scan.py`（导出闸）；redaction-check 首批、
leak 两批、scan 两批已判定面未重做。REDACTION_VERSION 13→14，
升版触发旧日志按新规则重扫一轮。探针假值、临时目录。

## 真缺陷与修复（探针先实证）
1. **厂商令牌三面全漏**：Linear `lin_api_`、Notion `ntn_`/`secret_`、
   Airtable `pat<14>.<hex>`、Doppler `dp.st.`、Vault `hvs.`、
   GitLab runner `glrt-`、DigitalOcean `dop_v1_`、Heroku `HRKU-`、
   Discord bot 三段令牌、BIP32 `xprv` 脱敏/自检/导出闸全漏。
   现三面同补，良性近形（linear/pattern）不误伤。
2. **标注凭据漏**：`otp_code`/`pin_code`/`totp`/`seed_phrase`/
   `mnemonic`（多词值整行遮）与标注 SSN（`SSN:`/
   `social_security_number=`，无标注九位串不冒充）此前原样。
   现文本三面 + 结构化字段名（redact_secrets/redact_pii_obj）同判。
3. **编码规避漏**：`password%3D值`、`password\u003d值`、
   全角 `ｐａｓｓｗｏｒｄ＝值`、零宽字符插入 `sk-\u200b值`/
   `api_key\u200b=值` 此前脱敏与自检全漏（导出闸已有 NFKC/零宽视图）。
   现脱敏/自检同归一（零宽剥离、全角字母数字等号冒号折半角），
   编码分隔符进 KV 判定。
4. **evil 子类钩子崩且 secret 外抛**：evil dict/list 进
   redact_secrets/redact_pii_obj、evil PathLike 进 redact_text/
   leak_violations、evil str 进 log_fingerprint 均崩且原文外抛；
   未知对象原样骑行。现 exact 类型判定，钩子不跑，
   垃圾 fail-closed 读占位符/不可扫描，合法形状保活。

## 验证
守卫 `tests/test_redaction_check_20261227.py` 先红 4 后绿 4；
窄回归 redaction 两批+leak 两批+scan 两批+vault-log 共 30 passed，
property 1 skipped（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

## 残留
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
裸 ETH 私钥与 Twitter bearer 形态歧义未纳入（标注面已覆盖）；
CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
