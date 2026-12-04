# DeepSearch 多轮研究（能力阶段，宪章决定 ④ 第七项）

Bot 能做 DeepSearch 式多轮研究：给一个问题，走完「拆子问题 → 多轮搜 →
深读 → 带来源引用的报告」，而不是只做一次搜索。

## 两轮流程

1. **R1**：搜问题本身 + 确定性拆出的子问题（问题恒为第 0 个；按显式
   分隔符切分，上限 4 个；模型也可显式传 `sub_questions`）。
2. **R2**：按 R1 标题提炼的高频实词生成跟进查询再搜一轮；同时用真
   浏览器深读排前的 3 个不同来源全文，摘要进来源记录。
3. **综合**：findings 按子问题分组，每条带来源 URL；来源表去重；
   没有来源的子问题进「未确认项」，不编答案。

## 三条腿（全是已合线的现成能力，不另造搜索）

| 腿 | 能力 | 费用/前提 |
|---|---|---|
| 网页检索 | `web_search`（HN / GitHub / arXiv，免 Key） | 免费；须开启联网检索（`JARVIS_WEB_RESEARCH` / 界面开关），未开启诚实报错 |
| 深读 | 真浏览器 `browser_navigate` + `browser_read` | 只读；单篇失败不翻整轮 |
| X 实时 | `x_search_recent`，只查主问题 | **默认不启用**；开启须 X 凭证，按条计费（帖子 $0.005/条），费用累进 `estimated_cost_usd` |

## 工具

一件插件工具 `deep_research`（capability `research.deep`，B 档默认关）：

- `question`（必填）：要研究的问题。
- `sub_questions`（可选）：模型显式给的子问题列表；不给则确定性拆分。
- `max_rounds`（默认 2，上限 3）：`1` 只搜不跟进；`2` 含跟进 + 深读。
- `include_x`（默认 `false`）：显式开启才查 X；无凭证时记
  `not_configured`、入未确认项，不让整轮失败。
- `max_results`（默认 6，上限 12）：每查询返回来源上限。

返回：结构化报告（`report`）+ Markdown（`report_markdown`）。零来源时
`success` 为 False（`no_sources`），但 trace（子问题、各轮查询、各源
错误）照常返回。

## 诚实边界

- 报告里的每条结论都有来源 URL；没有来源的子问题进「未确认项」，
  绝不拿模型知识冒充检索结果。
- fixture 只存在于测试里（`tests/test_deep_research.py` 注入的
  search/read/x 函数）；默认路径一律走真实服务，失败就诚实报错。
- 只读研究：不发帖、不发消息、不改站。
