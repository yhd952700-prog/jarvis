# IBAN-CHECK 2026-12-26 IBAN 核查登记

IBAN 判定收归既有唯一权威 `src/common/redaction.py`
（`find_valid_ibans`，mod-97 验证）；屏幕隐私
`src/common/screen_privacy.py` 删除自有第二份判定改共用，
知识摄入 `src/knowledge/pii.py` 新增 IBAN 面共用同一判定。
pii/leak/redaction-check 已覆盖面不重做。
REDACTION_VERSION 10→11，升版触发旧日志按新规则重扫一轮。

## 真缺陷与修复（探针先实证）
1. **形态漏（日志/屏幕两面同病）**：小写/混合大小写
   `de89370400440532013000`、连字符/点/制表分隔分组、全角字母
   IBAN 全部原样，`pii_violations` 读干净。现大小写、空格/连字符/
   点/制表/换行分隔、全角字母数字同判，mod-97 过才掩。
2. **知识面只遮中段**：无 IBAN 面，银行卡正则把
   `DE89 3704 0044 0532 0130 00` 遮成 `DE89 [REDACTED] 00`，
   国家码与尾段残留。现 IBAN 整段 span 掩码（类型 `iban`）。
3. **标注与结构化字段不遮**：`IBAN: DE00370400440532013000`
   （校验位笔误）、`IBAN号：de89-3704-…` 原样；结构化
   `{"iban": …}`/`bank_iban` 字段不遮。现标注值掩码（标签使
   span 确定，与标注护照同口径；无标注裸串校验不过仍不冒充，
   pii-check 既有口径不变），`iban` 词元与银行账号中文键整值掩码。
4. **两份判定分歧面**：screen_privacy 自有 `_iban_ok`/候选正则
   与 redaction 各写一份。现删旧、共用 `find_valid_ibans`，
   唯一权威。screen 非文本输入此前 `str()` 化成 repr 带原文，
   现读空/False。

## 登记口径
- 国家码/各国长度不做 ISO 注册表严格校验：mod-97 有效的
  假国家码串（如 ZZ…）会被多遮——掩码面宁可多遮，不可因
  注册表过期/新国家漏遮真实账号。本仓无 IBAN 校验 API 面，
  若将来新增收款账号校验，须另批注册表判定，不复用掩码口径。
- 存量坏行不回写清洗（删数据待 Hughes 批）。

## 验证
守卫 `tests/test_iban_check_20261226.py` 先红 3 后绿 4；
回归见 JOURNAL-iban-check-20261226.md（`--noconftest` 高载
如实标注，终态以 CI 为准）。
