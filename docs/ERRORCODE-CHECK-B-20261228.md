# ERRORCODE-CHECK-B 2026-12-28

范围：错误码残留新形状——根级 error_types
JarvisError/Provider*/classify_error。errorcode 首批
（容器/secret/status/retry/attempts/evil 属性/注册表锁）、
CodedError（error-check）、ErrorDefinition/registry 本体
（definition-check a–c）已判定面未重做，探针只临时目录
先实证全中。24 家嘲讽按 Hughes 令常开到变态真狠，本批
还账点：标注照骑 message、影子 severity/kind 读幻影、
evil str 子类崩/伪造、巨 int retry 崩、短语子串否定误报。

真缺陷与修复（判定唯一权威
`src/common/errorcode_value.py`，标注/空格 token 委托
mascot、影子词委托 retention `shadow_word`、命名空间尾
委托 definition、短语委托 executor `intent_mentions`，
不另立副本）：

1. **标注/空格 token/bidi 文本照骑**：`my pin is 1234`、
   `bank_account <digits>`、`credit score 750`、
   `teacher account:alice`、`team nu11`、`magiclink<值>`、
   bidi/填充符照进 message。现脱敏后判定（占位符中性化，
   掩码邮箱/secret 的诊断句保留），未掩码标注/第二身份
   落兜底；`token count 5`/`bank account explained`/
   `read:docs guide` 散文保留。
2. **影子 severity 读幻影**：`【high】`/`h1gh`/
   `severity:high`/`ErrorSeverity.HIGH`/`high。` 降级
   medium。现读真档；垃圾仍 medium。
3. **影子 upstream_kind 误分类**：`RATE_LIMITED`/
   `rate-limited`/`【rate_limited】`/`rate_1imited`/
   `kind:rate_limited`/带空格读未知走通用 API 错误
   （限流重试信号丢失）。现读真 kind，未知 exact kind
   保留通用路径，垃圾/容器读缺失。
4. **evil str 子类崩/伪造**：strip 抛错崩构造、伪造
   strip 把 low 读 high。现 exact str only。
5. **巨 int retry_after 崩**：`10**400` float 溢出
   OverflowError。现先界后转，超界读 None；0 仍 None
   （只认正数定版不变）。
6. **classify 短语子串/否定误报**：`not a rate limit`、
   `connectionless`、`this is not unauthorized`、
   `rate limiting is disabled` 误分类。现整词+否定感知
   只回类别不回原文；标注 secret 短语
   （invalid api key sk-…）仍判 401 且不泄 secret。

验证：守卫 `tests/test_errorcode_check_b_20261228.py`
先红 6 后绿 6，与首批同跑 13 passed；窄回归见 journal
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9
见 journal；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述拼写今后落兜底/
读真词/不误分类，散文与掩码诊断句保留。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
