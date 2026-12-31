---
name: general-search
description: "通用搜索：对给定的候选结果去重并按查询命中与日期排序，只排序、不联网抓取。"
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
    - id: search
      interpreter: python
      script: scripts/search.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：联网检索能力或浏览器能力，用于实时抓取候选结果；本脚本本身只排序给定的候选结果，不联网抓取，不产生新结果。"
---

# 通用搜索（general-search）

给一个查询词和一组候选结果（标题、链接、摘要、来源、可选发布日期），做三件事：
归一化查询词、按归一化链接去重、按命中词数与发布日期排序。

本技能只排序给定的候选结果，绝不联网抓取，绝不编造搜索结果，绝不冒充已联网。

## 步骤

1. 归一化查询词：去首尾空白、压缩连续空白为单个空格、全部小写，得到 `normalized_query`；按空白切分得到查询词表。
2. 归一化链接：每条候选的 `url` 去首尾空白、全部小写、去掉末尾 `/`；归一化后相同的链接只保留首次出现的一条，其余记为去重移除。
3. 计分：对每条保留的候选，在 `title` 与 `snippet` 合并后的小写文本中查每个查询词是否出现（子串命中）；`score` 为命中查询词的个数，`matched_terms` 为按查询词顺序列出的命中词。
4. 排序：先按 `score` 降序；同分时按 `published` 日期降序；无日期的排在同分有日期的之后；仍相同则保持去重后的原有顺序。
5. 输出：单条 JSON 对象，含 `normalized_query`、排序后的 `results`（每条带 `score` 与 `matched_terms`）、`total` 与 `duplicates_removed`，并写明 `live_fetch: false`。

## 输入（entrypoint `search`，stdin JSON）

```json
{
  "query": "  Solar   Panel Efficiency ",
  "candidates": [
    {"title": "Solar Panel Efficiency Guide", "url": "https://example.com/solar-guide",
     "snippet": "How to improve solar panel efficiency at home",
     "source": "Example Blog", "published": "2026-01-10"},
    {"title": "Solar Panel Installation", "url": "https://example.com/install",
     "snippet": "panel mounting tips", "source": "Example Blog",
     "published": "2026-02-01"}
  ]
}
```

- `query`：必填，非空字符串。
- `candidates`：必填，列表，可为空；每条为对象，含 `title`、`url`、`snippet`、`source`，`published` 可选（ISO 日期，如 `2026-01-10`；缺失或无法解析时按无日期处理）。

## 输出（stdout JSON）

`{skill, version, query, normalized_query, live_fetch: false, note, total, input_count, duplicates_removed, results: [{title, url, snippet, source, published, score, matched_terms}]}`

`query` 与 `normalized_query` 均为归一化后的查询词；`results` 按步骤 4 的顺序排列；`published` 原样回传，缺失时为 `null`。

## 工具调用（Bot 真机执行时）

- 实时抓取候选结果：浏览器能力或联网检索能力（真机所需见下）；抓到的候选结果以同样 JSON 喂给本技能 `search` 入口。
- 本技能脚本本身不联网、不读盘、不写盘，只做归一化、去重与排序。

## 验收口径

- 归一化正确：`"  Solar   Panel Efficiency "` → `"solar panel efficiency"`。
- 去重正确：仅大小写或末尾 `/` 不同的同一链接只保留首次出现的一条，`duplicates_removed` 计数准确。
- 排序正确：`score` 高的在前；同分时日期新的在前；同分无日期的排在最后。
- 空候选列表不报错：`results` 为 `[]`，`total` 为 0。
- 非法输入失败：`query` 为空或 `candidates` 不是列表时，stdout 为 `{"status": "failed", "error": "..."}` 且 exit 1。
- 输出诚实：`live_fetch` 恒为 `false`，结果只来自输入的候选，不编造条目。

## 事实依据（改动须主线裁定）

- 归一化、去重、计分与排序规则由本技能定义（见上文步骤），不引用任何外部权威来源；规则改动须主线裁定。
- 本技能不宣称任何搜索结果的真实性：标题、链接、摘要、来源与日期一律原样取自输入，排序不改变其内容。

## 真机所需

- 联网检索能力或浏览器能力：用于实时抓取候选结果；无此能力时只能排序已给定的候选，不能现抓新结果。
- 排序本身不花钱、不联网、不产生新结果；实时抓取的费用与权限（如付费检索接口）不在本技能内，须另行批准。
