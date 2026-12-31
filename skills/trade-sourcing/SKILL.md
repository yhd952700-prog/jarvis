---
name: trade-sourcing
description: "外贸选品询价：筛 1688 供应商页价，按全成本模型算价，出报价表（fixture 跑通，不发真实询盘、不下单、不花钱）。"
version: 1.0.0
author: Jarvis
source_tier: own
category: trade
capabilities: []
allowed-tools: []
permissions:
  env: [JARVIS_SKILL_PARAMS]
  network: false
  filesystem: none
runtime:
  entrypoints:
    - id: quote
      interpreter: python
      script: scripts/quote.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：1688 账号（免费注册）读供应商页价；报价表出数本身不花钱、不发询盘、不下单。"
---

# 外贸选品询价（trade-sourcing）

给一个品类/关键词，走完"筛供应商页价 → 按全成本模型算价 → 出报价表"的链路。
只出报价表；绝不发真实询盘、不下单、不花钱。

## 步骤

1. 读入供应商报价：每家须有供应商名、产品名、成本价（1688 页价，美元）、MOQ；可带标志 `high_moq` / `unquotable` / `backup_only`。
2. 筛：成本缺失/不是数字/<= 0 的排除并写明原因；`unquotable`（特证未验，如防晒）排除；`backup_only`（备用款，如唇油）排除；其余保留。
3. 阶梯 EXW 起价：成本 <$0.10 → ×3.5；$0.10–1.00 → ×2.5；>$1.00 → ×2.0。
4. 全成本订单数学（每家都算）：收入 = 报价 × 订单量；货款 = 成本 × 订单量；固定 ~$98/单；变动 3.5% 收入；税前利润 = 收入 − 货款 − 98 − 3.5% 收入；税 = 8.25% × 税前利润（税前利润 <= 0 时税为 0）；净利率 = （税前利润 − 税）/ 收入。
5. 谈判底线：净利率 < 25% 时，把报价抬到刚好 25% 的底线价并标注"已抬价"；底线价按公式解出（不是试出来的），向上取整到分。
6. 出报价表：按报价价升序；每行写清成本、倍率、阶梯价、底线价、最终报价、报价时净利率、MOQ 与是否满足、标志与备注；被排除的单列原因。

## 输入（entrypoint `quote`，stdin JSON）

```json
{
  "keyword": "sheet mask",
  "order_qty": 1000,
  "offers": [
    {"supplier": "A", "product": "B5 Centella Sheet Mask", "cost_usd": 0.06, "moq": 100},
    {"supplier": "D", "product": "Centella Ampoule", "cost_usd": 0.80, "moq": 1000, "flags": ["high_moq"]}
  ]
}
```

## 输出（stdout JSON）

`{skill, version, keyword, order_qty, currency: "USD", pricing_model: {fixed_usd, variable_rate, tax_rate, tax_note, floor_margin, tiers}, quotes: [{supplier, product, cost_usd, tier_multiplier, exw_price_usd, floor_price_usd, quoted_price_usd, margin_at_quote, moq, moq_ok, flags, notes}], excluded: [{supplier, product, reason}], summary}`

## 工具调用（Bot 真机执行时）

- 读 1688 供应商页价：浏览器技能 `browser_navigate` / `browser_read`（能力阶段第 2 项已合线）；页价读到后以同样 JSON 喂给本技能 `quote` 入口。
- 本技能脚本本身不联网、不读盘、不写盘，只算数。

## 验收口径

- 阶梯倍率三档边界正确：0.09 → ×3.5；0.10 与 1.00 → ×2.5；1.01 → ×2.0。
- 报价时净利率一律 >= 25%（向上取整到分后仍守底线）；低于底线的阶梯价必须抬价并标注。
- `high_moq` 保留但标注"MOQ 1000，只接 OEM 询盘"；`unquotable` / `backup_only` 排除并写明原因；MOQ 高于订单量时标注，不静默丢弃。
- 输出结构完整：quotes 按报价升序，excluded 单列原因，summary 有计数与最低报价。

## 事实依据（改动须主线裁定）

- 全成本模型与阶梯价、底线 25%、小单政策：MEMORY.md:27（Hughes 2026-11-17 定版）。
- 24 表规则（高 MOQ、特证、备用款）：MEMORY.md:26。
- 税按 8.25% 保守计；离岸申报获批可为 0，届时净利率只升不降，不改报价。

## 真机所需

- 1688 账号为免费注册，只读供应商页价；无账号时只能用已给的报价跑表，不能现抓页价。
- 报价表本身不花钱；发真实询盘/下单不在本技能内，须 Hughes 另行批准。
