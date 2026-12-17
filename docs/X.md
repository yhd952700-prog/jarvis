# X 实时只读：未提供

> **未提供（Phase 4 stubs 线，2026-12-08）**：X 实时搜索须走 X 官方 API
> （pay-per-use，无免费层），开户/充值待 Hughes 裁定，本线不替他决定。
> 因此 `x_search_recent` / `x_user_timeline` 两件 Bot 工具已撤下注册
> （不在 `PLUGIN_TOOL_CATALOG`、不在 `CHAT_TOOL_GRADES`），调用一律回
> `not_available` + 原因，不发请求、不花钱、不编数据。DeepSearch 的 X 腿
> 与 `include_x` 入口同步删除。本页只留接通方案与费用，供主线裁定用；
> 在 Hughes 裁定开户/充值之前，不要在任何界面、文档或工具描述里暗示它能用。

## 唯一真相源

- `src/x/client.py`：X API v2 只读客户端（未暴露的库代码，无工具注册、
  无分档、无文档入口；待裁定后由另线接线——注册 + 成本上限——再启用）。
- `src/ai/tools/x_tools.py`：两件 Bot 工具，现一律回 `not_available`。
- `src/ai/tools/plugin_tools.py`（插件工具表与 `build_plugin_tools`）、
  `src/gateway/chat_tool_settings.py`（分档表 `CHAT_TOOL_GRADES`）：
  `jarvis.x.*` 两项已撤下。

## 计费与接通方案（主线裁定用）

X API 计费（X 官方价目页 https://docs.x.com/x-api/getting-started/pricing，
2026-12-04 实查；多家 2026-11-14 / 2026-12-01 实测复核一致）：

- **2026-02-06 起 pay-per-use**：新开发者无免费层、无 Basic/Pro 新订阅。
  旧 Basic（$200/月）2026-06-01 后迁移，旧 Pro（$5,000/月）2026-09-01 后弃用。
  旧「Basic $100/月」的说法是迁移前价格，已过期。
- 价目（按返回资源计）：帖子读 **$0.005/条**、用户读 **$0.010/个**、
  自有数据读 $0.001/条、发帖 $0.015/次（含链接 $0.20）；月读上限 300 万条，
  超限走 Enterprise（定制合同）。
- 新户激励（须绑卡 + 首购）：一次性 $20 credits + 首充自动续费匹配至多 $50
  （2026-10-02 起）；仅 Public Utility 类应用保留免费额度。
- 速率（每 15 分钟）：recent search 450/app、300/user，单次至多 100 条。
- 成本示例：每天 10 次搜索、每次回 10 条 → 100 条/天 × $0.005 = **$0.50/天，
  约 $15/月**；时间线每次另加 $0.010 查用户。

接通步骤（需 Hughes 裁定 + 他出 X 开发者账号，不花钱不接）：

1. 在 console.x.com 用 X 账号登录，接受 Developer Agreement，建 Project + App；
2. 取 App 的 Bearer Token（只给 Jarvis，不写进代码、不进聊天记录）；
3. 填进部署环境的 `JARVIS_X_BEARER_TOKEN`（`X_BEARER_TOKEN` 仅作兼容回落）；
4. 把 `jarvis.x.search_recent` / `jarvis.x.user_timeline` 重新登记进
   `PLUGIN_TOOL_CATALOG` + `build_plugin_tools()` + `CHAT_TOOL_GRADES`
   （B 档，默认关），并给调用加上日/月成本上限与超限显性拒绝（与英文 TTS
   的成本上限同口径：每调用预估成本字段 + 日/月上限 + 超限拒绝）；
5. 跑一次 `x_search_recent`，核对返回的帖子与 `estimated_cost_usd`。

Grok Bot 对照（docs.grok.com「Use the computer and apps」）：Grok 侧公开读免连
账号（xAI 自担 X API credits），个人数据（DM、书签、home timeline）才须 X plugin
+ 登录。Jarvis 没有 xAI 那样的安排，所以必须自备开发者账号 + credits——这就是
本项与 Grok 的差距所在，不是代码差距。

## 测试

`tests/test_x_tools.py`：客户端部分（`src/x/client.py`）仍用 `httpx.MockTransport`
喂 canned X API v2 响应，不碰外网——搜索解析 + 计费（2 条 = $0.01）、空结果零
费用、空关键词/非法账号名不发请求、时间线两次调用计费（$0.010 + 帖子费）、
401/429 诚实失败、from_env 读主/备变量、无凭证 `not_configured`；工具层与接线
部分已改写为新契约——两件工具一律回 `not_available`（带凭证的注入客户端也不
调用）、`PLUGIN_TOOL_CATALOG` / `build_plugin_tools()` / `CHAT_TOOL_GRADES`
里均无 `jarvis.x.*`。

跑法：`TMPDIR=/tmp <venv>/bin/python -m pytest tests/test_x_tools.py -q`

## 局限（已知，不藏）

- **未提供**：无 X 凭证、无付费，工具现阶段只会回 `not_available`。
  接通须 Hughes 裁定 + 出账号 + 充值（见上节），并补成本上限。
- 只读：发帖/转推/关注/点赞一律不在本项范围，代码里也没有这些接口。
- `search_recent` 只回近 7 天的帖子；全档搜索是另一条端点，本项不接。
- x.com 公开页抓取违反 X ToS（须书面许可），本项不走抓取路，只走官方 API。
- Hughes 的 X 账号目前只连在 Grok 上；Grok 凭证不可挪用到 Jarvis。
