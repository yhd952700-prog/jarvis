---
name: general-translate
description: "通用翻译：原文切分、语言检测与术语准备，神经翻译走模型调用，译文回填后做质检（本脚本不自行翻译）。"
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
    - id: translate
      interpreter: python
      script: scripts/translate.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：神经翻译本身需模型调用（DeepSeek Key）；本脚本只做准备与质检，不联网、不写盘。"
---

# 通用翻译（general-translate）

把一段原文翻成目标语言。翻译本身由模型完成；本技能只做三件事：翻前准备（语言检测、按句切分、术语命中）、翻后质检（数字、术语、占位符、长度比、未译片段）、以及诚实声明——脚本绝不假装自己会翻译。

## 步骤

1. 读入原文、目标语言、可选源语言、可选术语表、可选译文草稿。
2. 语言检测：源语言给定则直接采用；未给定时按启发式判断——中文字符占比 > 0.3 判 zh，纯 ASCII 字母为主判 en，否则 unknown。
3. 按句切分原文：句末标点 。！？.!? 保留在句尾；无标点的文本为一段。
4. 术语命中：在原文中出现的术语表条目逐条列出原文词、对应译法与出现次数。
5. 无译文草稿时：只返回准备结果并声明 needs_model 为 true，不翻译、不编造译文。
6. 有译文草稿时：做 QA 检查——数字/日期是否原样保留、术语是否按术语表翻译、占位符 {…} 是否完整、长度比是否在合理范围（0.4–3.5）、未译片段逐条标出。

## 输入（entrypoint `translate`，stdin JSON）

```json
{
  "source_text": "价格是 99 美元。今天天气很好。",
  "target_lang": "en",
  "source_lang": "zh",
  "glossary": [{"term": "美元", "translation": "USD"}],
  "draft": "The price is 99 USD. The weather is great today."
}
```

`source_lang` 与 `draft` 可省；`glossary` 可省，默认为空。

## 输出（stdout JSON）

`{skill, version, source_lang, detected_lang, target_lang, segments, glossary_hits: [{term, translation, count}], needs_model, note?, qa?}`

无草稿时 `needs_model: true`，`note` 写明神经翻译需模型调用、本脚本不自行翻译；有草稿时 `needs_model: false`，`qa: {passed, checks: [{name, passed, detail}], untranslated_fragments, summary}`。

## 工具调用（Bot 真机执行时）

- 神经翻译：模型调用（DeepSeek Key 在真机上配置）；把本技能返回的 `segments` 与 `glossary_hits` 交给模型翻译，术语按术语表译。
- 译文回填后：把模型译文作 `draft` 再跑一次本技能 `translate` 入口，做 QA 检查；QA 未通过的逐条改，不静默放行。
- 本技能脚本本身不联网、不读盘、不写盘，只做准备与质检。

## 验收口径

- 语言检测：中文原文判 zh，英文原文判 en，空原文判 unknown；`source_lang` 给定时直接采用检测值。
- 按句切分：句末标点保留在句尾；多句原文切出的段数与标点数一致。
- 术语命中：原文中出现的术语必命中且计数正确，未出现的术语不命中。
- 无草稿时 `needs_model` 为 true，且输出中没有任何机器编造的译文。
- 有草稿时 QA 能检出：数字丢失、术语未按表翻译、占位符缺失、长度比越界、仍含源语言字符的未译片段。
- 空原文不报错：返回空段列表与 unknown 检测结果。

## 事实依据（改动须主线裁定）

- 语言检测阈值（中文字符占比 > 0.3、ASCII 字母为主判 en）与长度比合理范围（0.4–3.5）为本包内定的启发式口径，不是语言学结论；改动须主线裁定。
- 翻译质量本身由模型与术语表决定，本技能只保证准备与质检的机械正确性，不对译文质量背书。

## 真机所需

- 神经翻译需模型调用：真机上配置 DeepSeek Key；无 Key 时只能跑准备与质检，不能出译文。
- 本脚本不花钱、不联网；模型调用的费用按真机配置结算，不在本技能内。
