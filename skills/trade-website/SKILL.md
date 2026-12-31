---
name: trade-website
description: "独立站运营：读产品页快照（标题/价格/主图），按 24 款总表核对，出改动清单（只读 + 出清单，绝不真实改站）。"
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
    - id: audit
      interpreter: python
      script: scripts/audit.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：liuhaoglobal.com 的 WordPress 应用密码（已建，见 TOOLS.md）读产品页；改动清单的执行须人工在 wp-admin 或经审批的 REST 调用另行做。"
---

# 独立站运营（trade-website）

给 24 款总表与一批产品页快照，走完"读页 → 按 24 表核对 → 出改动清单"的链路。
只读 + 出清单；绝不真实改站。

## 步骤

1. 读入 24 表行：每款须有 SKU、产品名、价格（美元）。
2. 读入产品页快照：每页须有 SKU、URL、标题、价格；主图尺寸（宽/高）有就核，无就不核。
3. 逐款核对：
   - 页不存在 → 缺页项，动作"补上产品页（标题/价格/主图按 24 表建）"。
   - 价格：页价须与表价逐分相等；不等 → 待改项，动作"把页面价格改为 $X"；页价不是数字 → 待改项，动作"页面价格不是数字，改为 $X"。
   - 标题：须包含产品名（不分大小写）；不含 → 待改项，动作"修正标题，须包含产品名"。
   - 主图：有尺寸时须为 1920x1280 横图（3:2）；不是 → 待改项，动作"主图改 1920x1280 横图（3:2）"。
4. 页的 SKU 不在 24 表内 → 记为表外页，注明"不在 24 表内；如为长尾页则不在本次核对范围"，不判错。
5. 出改动清单：一致款数、待改项、缺页、表外页、汇总句。

## 输入（entrypoint `audit`，stdin JSON）

```json
{
  "table": [
    {"sku": "01", "name": "B5 Centella Sheet Mask", "price_usd": 0.21},
    {"sku": "03", "name": "Fruit Hand Cream", "price_usd": 0.17}
  ],
  "pages": [
    {"sku": "01", "url": "https://liuhaoglobal.com/product/b5-mask/", "title": "B5 Centella Sheet Mask", "price_usd": 0.21, "image_w": 1920, "image_h": 1280}
  ]
}
```

## 输出（stdout JSON）

`{skill, version, checked, matched, mismatches: [{sku, field, page_value, table_value, action}], missing_pages: [{sku, name, action}], unknown_pages: [{sku, url, note}], summary}`

## 工具调用（Bot 真机执行时）

- 读产品页：浏览器技能 `browser_navigate` / `browser_read`，或 WordPress REST（GET 产品页，已有应用密码，见 TOOLS.md）；读到快照后以同样 JSON 喂给本技能 `audit` 入口。
- 本技能脚本本身不联网、不读盘、不写盘，只比对。
- 改动清单的执行（改价/改标题/补页）不在本技能内：走 wp-admin 人工改，或经审批的 REST 调用另行做。

## 验收口径

- 表价与页价逐分相等才算一致；差一分即待改项，动作写明目标价。
- 缺页、标题不含产品名、主图非 1920x1280 各自单列待改项，不混在一起。
- 表外页（长尾页）不判错，只注明不在核对范围。
- 输出结构完整：checked / matched / mismatches / missing_pages / unknown_pages / summary 齐全。

## 事实依据（改动须主线裁定）

- 24 款总表 24/24 可报价：MEMORY.md:26。
- 网站结构：30 前台展示帖 + 24 定价 SKU + 长尾页；已发产品帖 86（30 前台 + 56 长尾）；前台 30 = 护肤 10、彩妆 10、女装 9、睡衣 1；导航 Home / Products / Custom Sourcing / Insights / FAQ / About / Contact；主图 1920x1280（3:2）：MEMORY.md:28。
- 验收口径"逐页、逐链接、逐价对 24 表"：MEMORY.md:28（上次核查 2026-11-22：170 页、552 图、191 内链全 200；24/24 价格与表一致）。

## 真机所需

- WordPress 应用密码：已建（TOOLS.md 有存放位置与用法），只读产品页；无新增花钱。
- 改站动作须人工或另行审批，本技能不执行。
