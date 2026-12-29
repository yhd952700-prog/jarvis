# DETAIL-CHECK 2026-12-28（detail-check）

范围：详情残留新形状；error 首批/c、errorcode 首批/b、definition
已判定面未重做，探针只临时目录先实证全中。判定仍归
`src/common/error_detail.py`（字符类/兜底选取归 TS
`error.detail` 唯一权威，标注/secret 判定委托 errorcode
`error_text`，不另立副本）。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：安全字符集内标注照骑透传。

## 真缺陷与修复
1. **标注/空格 token/secret 照骑透传**：`my pin is 1234`、
   `teacher account：alice`、`lead human密alice`、`team nu11`、
   `credit score 750`、`信用分750`、粘连 magiclink、身份证号、
   `password hunter2`、`bank account 123456789`、手机号全在
   安全字符集内，`safe_error_message` 原样透传进 HTTP detail，
   errorcode 面早已兜底。现委托 `error_text`：只有原样返回的
   文本可透传，被脱敏/拒绝的送 TS 核心不安全事实、按 code
   选常量兜底；`token count 5`/`bank account explained`/
   `password manager notes`/中文业务文案保留。
2. **evil str message 透传**：`__str__` 返回 str 子类照骑。
   现 exact str only，读空按 code 兜底；verdict fallback
   同 exact str。

## 验证
守卫 `tests/test_detail_check_20261228.py` 先红 3 后绿 4；
窄回归 detail+dual+error 首批/c（`--noconftest` 高载标注，
终态以 CI 为准）。tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述拼写今后按 code
读常量兜底，干净散文保留。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
