# REDACTION-CHECK-C 2026-12-27 脱敏核查续批登记

判定扩既有唯一权威 `src/common/redaction.py`（脱敏+自检）与
`src/common/leak_scan.py`（导出闸）；redaction 首批/b、leak 两批、
scan 两批、pii 两批已判定面未重做。REDACTION_VERSION 15→16，
升版触发旧日志按新规则重扫一轮。探针假值、临时目录。

## 真缺陷与修复（探针先实证）
1. **带前缀环境凭据赋值三面全漏**：`OPENAI_API_KEY=`、
   `DATABASE_PASSWORD=`、`MY_TOKEN=`、`FOO_KEY=` 标签前是分隔符，
   旧 lookbehind 把它们全放行（环境变量名被遮、值原样落盘）。
   现标签前只拒字母/数字（`monkey=`/`hotkey=`/`key_fp=` 不误伤），
   脱敏/自检/导出闸同判，状态词（configured/unset）导出闸不命中。
2. **标注形态漏**：fragment 令牌（`#access_token=`）、
   `verification_code`/`security_code`/`cvv`、中文 `验证码：/是`、
   XML `<password>值</password>`、`password => 值`（旧规则只吃
   `=` 后残留真值）此前三面全漏或半漏。现同补，结构化字段
   verification_code/cvv 同判。
3. **厂商令牌漏**：Perplexity `pplx-`、Supabase `sbp_`、Tailscale
   `tskey-`、age `AGE-SECRET-KEY-1`、Sentry `sntrys_eyJ`、PostHog
   `phx_`、LangSmith `lsv2_`、Pinecone `pcsk_`、Fireworks `fw_`、
   1Password `ops_eyJ` 三面同补，良性近形不误伤。
4. **隐形格式字符规避**：软连字符 U+00AD、组合连接符 U+034F、
   阿拉伯字母标记 U+061C、U+180E 插入凭据标签/令牌此前全漏；
   变体选择符 U+FE0F 在 ASCII 之间插入同漏。现归一剥离
   （FE0F 只剥 ASCII 之间，不动 emoji 呈现），导出闸同口径。
5. **巨 int 崩 + 广度无界 + 邮箱灾难回溯**：`log_fingerprint`
   与 `redact_pii_obj` 对 `10**5000` 十进制串转换崩；
   `redact_secrets`/`redact_pii_obj` 广度无界（2 万键数秒）；
   邮箱正则无界 `+` 在 10 万位数字串上灾难回溯（>40s）。
   现巨 int 按二进制指纹/读占位符、非有限 float 读占位符、
   结构总节点预算 10000、邮箱本地部/域名有界（RFC 量级）、
   系统用户名正则缓存（每键热路径）。

## 验证
守卫 `tests/test_redaction_check_c_20261227.py` 先红 5 后绿 5；
窄回归 redaction 三批+leak 两批+scan 两批+pii 两批+vault-log+
property 共 45 passed / 1 skipped，iban/security-candidate5/
sec05-06/observability 共 80 passed / 1 红为干净基线同红
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

## 残留
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
同形异字（西里尔 а 冒充 a）标签规避未纳入，裸 ETH 私钥与
Twitter bearer 形态歧义未纳入（标注面已覆盖）；
CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
