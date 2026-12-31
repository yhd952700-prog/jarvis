---
name: trade-social
description: "社媒获客：给一款产品，出五平台发布文案 + 询盘回复要点（只出文案，绝不真实发布、不真实发消息）。"
version: 1.0.0
author: Jarvis
source_tier: own
category: trade
capabilities: []
allowed-tools: []
permissions:
  env: [JARVIS_TRADE_WHATSAPP, JARVIS_TRADE_EMAIL, JARVIS_TRADE_SITE]
  network: false
  filesystem: none
runtime:
  entrypoints:
    - id: draft
      interpreter: python
      script: scripts/draft.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：各平台已连接账号（发布与回复须人工或经审批另行做）；文案本身不花钱。"
---

# 社媒获客（trade-social）

给一款产品，走完"出各平台发布文案 + 询盘回复要点"的链路。
只出文案；绝不真实发布、不真实发消息。

## 步骤

1. 读入产品：产品名、规格、价格（美元 EXW）、MOQ、钩子句、卖点句、钩子类型 A（痛点型）/ B（效果型）/ C（生意型）。
2. 钩子句与卖点句须为英文：含中文字符直接拒绝（文案只用英文，中文钩子不得进入英文文案）。
3. 五平台各出一份：LinkedIn、Instagram、Facebook、TikTok、YouTube；每份含文案正文、标签（产品词 + #wholesale #sourcing #liuhaoglobal，最多 5 个）、CTA（WhatsApp 号 / 邮箱 / 网站，取自环境变量 `JARVIS_TRADE_WHATSAPP` / `JARVIS_TRADE_EMAIL` / `JARVIS_TRADE_SITE`，未设用占位符）。
4. 询盘回复要点：价格（EXW $X/pc，小批量价，大单逐级下调）、MOQ、样品政策（<$100 只做样品，样品费可抵首单）、小单政策（<$500 选 $50 手续费或免费周拼单；先全款再发货，无赊账）、谈判底线（绝不低于 ~25% 全成本净利率）、统一联系方式。
5. 上报触发条件单列：报价低于底线、任何合同条款、账期/信用条款、付款方式改动、超出样品/小单政策——一律上报 Hughes，不自行决定。

## 输入（entrypoint `draft`，stdin JSON）

```json
{
  "hook_type": "A",
  "product": {
    "name": "B5 Centella Sheet Mask",
    "spec": "25ml",
    "price_usd": "0.21",
    "moq": 100,
    "hook_line": "Dull, tired skin by afternoon?",
    "benefit": "One mask, instant calm."
  }
}
```

## 输出（stdout JSON）

`{skill, version, product: {name, spec, price_usd, moq}, hook_type, platforms: {LinkedIn: {caption, hashtags, cta, hook_type}, Instagram: {...}, Facebook: {...}, TikTok: {...}, YouTube: {...}}, inquiry_reply_points: [...], escalation_triggers: [...], summary}`

## 工具调用（Bot 真机执行时）

- 文案生成后不自动发布：发布走各平台已连接账号，由人工或经审批的发布动作另行做；询盘回复由团队按回复要点回，破底线/合同/账期/付款方式改动一律上报。
- 本技能脚本本身不联网、不读盘、不写盘，只组装文案。
- 钩子句与卖点句由调用方提供（台账/段简报里的已定文案）；脚本只组装排版，不编造产品卖点。

## 验收口径

- 五平台齐全，每份有文案、标签、CTA；CTA 含 WhatsApp 联系方式（环境变量注入，未设为占位符）与网站域名。
- 文案只用英文：正文含中文字符即拒绝；标签只用英文字母/数字。
- 询盘回复要点含价格、MOQ、样品政策、小单政策、谈判底线、统一联系方式，缺一不可。
- 上报触发条件 4 项齐全（破底线、合同、账期/付款方式、超政策）。

## 事实依据（改动须主线裁定）

- 文案/口播只用英文，繁體只作品牌署名：MEMORY.md:64。
- 统一联系方式不写死在仓库里：WhatsApp 号 / 邮箱 / 网站由环境变量
  `JARVIS_TRADE_WHATSAPP` / `JARVIS_TRADE_EMAIL` / `JARVIS_TRADE_SITE`
  注入（真实值见 MEMORY.md:16/18，只存本机环境）。
- 团队可直接回复/报价/谈判，绝不低于 ~25% 底线，破底线/合同/账期/付款方式改动一律上报：MEMORY.md:19。
- 小单政策与谈判底线：MEMORY.md:27。
- 五平台：LinkedIn / Instagram / Facebook / TikTok / YouTube（Hughes 40 条/平台 + 团队 160 条/平台，MEMORY.md:19）。

## 真机所需

- 各平台已连接账号：发布与回复须人工或经审批另行做；文案本身不花钱。
- 钩子句与卖点句须调用方给已定文案；没有已定文案时不编造，先问调用方要。
