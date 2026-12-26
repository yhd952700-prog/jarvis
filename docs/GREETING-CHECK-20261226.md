# 问候核查 2026-12-26

范围：welcome-check 之外的问候面——收件分诊问候草稿
（`Hello, thank you...`）的标题引用、客服模板问候
（`您好，...`）的客户原文引用、对外草稿问候名残留、
成本路由短问候判定。工作台界面未碰（界面单一负责人）。

已查安全未重做：对外草稿 `Dear X,` 问候名首行首词与
模板 `{name}` 界（welcome-check）、关怀提醒对外问候恒
审批且无发送路径、蒸馏 few-shot 固定问候文案、
Shopify `send_email_welcome` 参数透传。

## 真缺陷与修复

判定仍归既有唯一权威 `src/common/welcome_value.py`，
不建第二权威；新增 `greeting_quote_or_empty`（问候草稿
引用单行有界：空白含换行折叠、控制/格式/孤立代理
拒绝、非字符串读空、截断到调用方上限）。

1. **收件草稿标题注入**：`_draft` 把外部标题原样拼进
   `regarding "..."`——换行注入额外行
   （`RFQ\nBcc: ...`）、控制字符、凭据形状字符串进
   对外草稿，存量非字符串标题以 repr 骑行。现标题先
   过凭据 scrub（与要点同口径）再走问候引用权威；
   坏标题读无引用，诚实 `Hello, thank you...`。
   `_todo` 同走同一引用，不再多行。
2. **客服模板引用客户原文**：模板问候把客户消息截断
   后原样拼进草稿，换行/凭据形状原文进对外草稿。
   现 scrub + 问候引用权威单行有界；引用读空时省略
   括号段，不留空引用。
3. **问候名标点/孤立代理**：`Alice,` / `Alice:` /
   `"Alice"` 拼成 `Dear Alice,,` 类双标点；孤立代理
   名字通过判定、落盘/发送编码时崩。现首词去包围
   引号括号与尾随标点，纯标点读空；`_clean_name`
   拒绝孤立代理（Cs），问候名与模板全名同口径。
4. **成本路由问候子串误判**：短问候探针子串匹配，
   `hi` 命中 `ship it`/`this one`、`thanks` 命中
   `thanksx`，短硬指令被降级轻档。现 ASCII 问候整词
   判定，中文问候无词界保持子串；TS 判定事实形态
   不变（仍只送 has_greeting 布尔）。

## 验证

新测 `tests/test_greeting_check_20261226.py` 先红 5
后绿 5 passed；回归 welcome + dual cost-routing /
inbox-triage / support-draft 共 16 passed；cap02 分诊
分类/草稿/注入子集 + cost grade 子集 11 passed；
flake8 改动文件 rc0。全部 `--noconftest`（主机高载
如实标注，终态以 CI 为准）。证据
JOURNAL-greeting-check-20261226.md。

## 登记残留

- 问候称呼仍首词英文式；敬称（Dr./Mr.）后接姓氏的
  称呼口径、中文全名问候未改（welcome-check 残留）。
- 客服模型草稿（model_draft）文本只截断不清洗残留
  已由 draft-check 归一（scrub + 正文判定），见
  DRAFT-CHECK-20261226.md。
- CI 终态、常驻旧树未含修复、Hughes 视觉验收未验。
