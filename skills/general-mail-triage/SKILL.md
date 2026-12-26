---
name: general-mail-triage
description: "通用邮件分拣：按给定规则对邮件做大小写不敏感关键词匹配，给每封定分类、优先级与处理动作（只跑规则，不读真邮箱、不做语义理解）。"
version: 1.0.0
author: Jarvis
source_tier: own
category: general
capabilities: []
allowed-tools: []
permissions:
  env: [JARVIS_SKILL_PARAMS]
  network: false
  filesystem: none
runtime:
  entrypoints:
    - id: triage
      interpreter: python
      script: scripts/triage.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：Gmail 或同类邮箱连接器 + 账号 OAuth 授权，由 Bot 把待分拣邮件以 JSON 喂给本技能 triage 入口；脚本本身不联网、不读真邮箱、不发信。"
---

# 通用邮件分拣（general-mail-triage）

给一批邮件与一组规则，按规则顺序、首条命中为准，给每封邮件定分类、
优先级与处理动作，并写明命中了哪条规则、哪个关键词。
只做规则分拣；绝不读真邮箱、不做语义理解、不发信。

## 步骤

1. 读入邮件与规则：每封邮件须有 `id`（唯一标识），可带 `from`、`subject`、
   `body`；每条规则须有 `category`、`action`，`priority` 缺省为"中"，
   `match` 可含 `from_contains` / `subject_contains` / `body_contains`。
2. 按规则顺序逐条试配：同一规则内写明的多个条件须全部命中（AND）；
   首条命中的规则即定案，后面的规则不再试。
3. 匹配一律大小写不敏感子串匹配：关键词经大小写折叠后，看是否作为子串
   出现在对应字段里。
4. 定案：命中规则的邮件取该规则的 `category`、`priority`、`action`，
   `reason` 写明规则序号与命中的关键词；无规则命中的邮件
   `category` 为"未分类"、`priority` 为"中"、`action` 为"人工复核"。
5. 出分拣表：按输入顺序逐封列出定案，汇总已分类 / 未分类计数。
6. 兜底规则：`match` 为空或无任何有效条件的规则匹配全部邮件，
   适合放在规则末尾作默认分类；空字符串条件视为未指定。

## 输入（entrypoint `triage`，stdin JSON）

```json
{
  "emails": [
    {"id": "m1", "from": "boss@example.com", "subject": "Q3 Budget Approval", "body": "Please review."},
    {"id": "m2", "from": "newsletter@shop.com", "subject": "INVOICE #1234 due", "body": "payment due"}
  ],
  "rules": [
    {"match": {"from_contains": "boss@"}, "category": "领导来信", "priority": "高", "action": "优先处理"},
    {"match": {"subject_contains": "invoice"}, "category": "账单", "priority": "中", "action": "归档待付"}
  ]
}
```

## 输出（stdout JSON）

`{skill, version, method, total, classified, unclassified, results: [{id, from, subject, category, priority, action, reason, rule_index}], summary}`

其中 `method` 写明这是规则分拣、不是语义理解；`rule_index` 为 1 起的
规则序号，未命中时为 `null`；`reason` 写明命中的规则序号与关键词，
未命中时写"无规则命中。"。

## 工具调用（Bot 真机执行时）

- 读真邮箱：邮箱连接器（如 Gmail）取回待分拣邮件，Bot 把邮件与规则
  以同样 JSON 喂给本技能 `triage` 入口。
- 本技能脚本本身不联网、不读盘、不写盘，只按给定邮件与规则分拣；
  绝不冒充已读真邮箱。

## 验收口径

- 多条规则可命中时，首条优先：后一条即使也命中也不改定案。
- 大小写不敏感：规则写 `invoice` 能命中主题里的 `INVOICE`。
- 无规则命中时 `category` 为"未分类"、`priority` 为"中"、
  `action` 为"人工复核"，`reason` 写明无规则命中。
- 空邮件列表不报错：`total` 为 0，`results` 为空，汇总计数为 0。
- 非法输入（`emails` 不是列表、规则缺 `category`/`action`、
  `priority` 不在 高/中/低内、邮件缺 `id`）一律打
  `{"status": "failed", "error": "..."}` 到 stdout 并 exit 1。
- 输出结构完整：`results` 与输入邮件一一对应、顺序一致；
  `classified` + `unclassified` = `total`；`method` 明确写明这是规则
  分拣、不是语义理解。

## 事实依据（改动须主线裁定）

- 本技能的分拣语义由本包定义：规则顺序首条优先、大小写不敏感子串
  匹配、未命中为"未分类"、优先级只取 高/中/低三档——以上是技能
  自身的定义行为，不依赖任何外部事实。
- 规则分拣不等于语义理解：关键词命中只证明字面出现，不证明邮件
  真实意图；需要按意图分类时须另用模型判断，不得把本技能输出
  说成语义分类结果。

## 真机所需

- 邮箱连接器（如 Gmail）+ 账号 OAuth 授权：没有连接器与授权时，
  只能用已给的邮件与规则跑分拣，不能现读真邮箱。
- 分拣本身不花钱、不发信；按分拣结果发信、归档、回复等动作不在
  本技能内，须另行批准。
