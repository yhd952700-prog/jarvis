# LEAK-CHECK-C 2026-12-27

范围：泄漏残留 exact/secret/无界形状；leak 首批/b、redaction 首批/b/c、scan/pii 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/redaction.py`（脱敏+自检，REDACTION_VERSION 16→17）+ `src/common/leak_scan.py`（导出闸独立规则）。

## 真缺陷与修复

1. **Authorization 非 Bearer/Basic 方案残留**：NTLM/Negotiate 单令牌、AWS4-HMAC-SHA256/Hawk/OAuth 逗号参数串（Signature/mac/oauth_signature 在尾部）通用规则只吃第一个词，签名/令牌原样落盘，三面全漏。现方案整段判定；预签名 `X-Amz-Signature`/`X-Goog-Signature` 与查询 `appid=` 同补。
2. **标签形状漏判**：复数 `passwords/api_keys/credentials/secrets/recovery_codes/backup_codes`（列表/对象值只遮第一项）、驼峰前缀 `openaiApiKey/myClientSecret/npmAuthToken`、拼接环境名 `PGPASSWORD/REDISCLI_AUTH`、短标签 `pass/db_pass/auth/_auth/seed/psk/otp/pin/cvv2/auth_code/code_verifier/client_assertion/hmac/signature/snmp_community`、会话 `sessionid/PHPSESSID/session_id/sid/X-Session-Id` 此前三面全漏。现全判定，复数列表/对象整段遮；`monkey/hotkey/key_fp/password_length/token_type/secret_name/session_timeout/cookie_name/auth_type` 不误伤。
3. **netrc 空格口令 + 单段会话 Cookie**：`machine … login … password <value>` 与 `password <value>`（值须含数字或够长，普通句子不误伤）、`Cookie: session=…` 单段（导出闸此前只认多段，`theme=dark` 普通段不算）现三面同判。
4. **私钥材料/口令哈希**：PuTTY .ppk `Private-Lines`、Ansible Vault 密文块、crypt/bcrypt/argon2 口令哈希、NATS `NKEY SEED` 块此前三面全漏。现整段遮，脱敏后保留 PuTTY 文件头不算泄漏。
5. **厂商令牌**：Docker `dckr_pat_`、Grafana `glsa_/glc_`、NewRelic `NRAK-`、Postman `PMAK-`、PlanetScale `pscale_tkn_/pw_`、Render `rnd_`、Fly `FlyV1 fm1_`、Supabase `sb_secret_`、Tavily `tvly-`、Jina `jina_`、Cerebras `csk-`、WooCommerce `ck_/cs_` hex、阿里 `LTAI`/腾讯 `AKID`、HubSpot `pat-na1-`、ClickUp `pk_<digits>`、Sourcegraph `sgp_`、Sonar `squ_`、Buildkite `bkua_`、CircleCI `CCIPAT_`、LaunchDarkly `sdk-`、Statsig `secret-`、Mailgun `key-<hex>`、Asana `1/<id>:<hex>`、AWS 会话 `FQoGZXIvYXdzE`、BIP32 `yprv/zprv/tprv`、Resend `re_`、通用 `sk_<hex>` 三面同补（前缀 distinctive 才纳入）。
6. **Basic 大小写判定被 `(?i)` 废掉**：`Basic understanding` 被误遮/误报（注释声称避免、正则实际没做到）。现大小写类 scoped `(?-i:…)`，三面同修。

## 验证

守卫 `tests/test_leak_check_c_20261227.py` 先红 5 后绿 5 passed；窄回归守卫+leak-b+redaction-c/续批+common redaction+observability leak fixes 71 passed / 1 红（`test_log_config_load_scrubs_legacy_logs` 干净基线同红已核，稀疏/环境面）（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；裸 64hex 私钥/无前缀厂商令牌形态歧义未纳入。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
