# X 实时只读（能力阶段，宪章决定 ④ 第六项）

> 唯一真相源：代码在 `src/x/client.py`（X API v2 只读客户端）、
> `src/ai/tools/x_tools.py`（两件 Bot 工具）、`src/ai/tools/plugin_tools.py`
> （插件工具表与 `build_plugin_tools`）、`src/gateway/chat_tool_settings.py`
> （分档表 `CHAT_TOOL_GRADES`）。本文档只转述代码，不另造口径；冲突时以代码为准。
>
> **未接通 live（诚实声明，2026-12-04）**：本项交付时 Jarvis 侧没有任何 X 凭证，
> 也没有花任何钱；两件工具在无凭证时回 `not_configured`。本页的“用法”在配好凭证
> 后才成立；测试全部是 fixture 驱动（`tests/test_x_tools.py`），不冒充实时数据。

## 一句话

只读 X API v2 客户端藏在现有插件工具范式之后：关键词搜近期帖子、指定账号
时间线，返回结构化帖子（作者、时间、文本、链接），每次调用都报本次预估费用；
无凭证时诚实报错，不编数据。

## 两个工具

| 工具 | 干什么 | 分档 | 审批 |
| --- | --- | --- | --- |
| `x_search_recent` | 关键词搜近期帖子（近 7 天，至多 100 条） | B，默认关 | 无（只读） |
| `x_user_timeline` | 读指定账号时间线（先查 id 再取帖子） | B，默认关 | 无（只读） |

分档登记在 `CHAT_TOOL_GRADES`（`jarvis.x.*`，两个全在）；工具登记在
`PLUGIN_TOOL_CATALOG` 与 `build_plugin_tools()`；缺任一处，能力审计会报
missing_grades / 工具集缺口。

## 链路

```
Bot 工具调用
  → ToolRegistry.execute（ACTIVE 状态 + 聊天开关 + 权限 fail-closed
    + schema 校验 + 超时 + 审计）
  → x_search_recent / x_user_timeline
      → XClient.from_env()（读 JARVIS_X_BEARER_TOKEN，未设 → not_configured）
      → GET https://api.x.com/2/tweets/search/recent（搜帖子）
        或 GET /2/users/by/username/{username} + GET /2/users/{id}/tweets（时间线）
      → 解析 data + includes.users → 结构化帖子 + 本次预估费用
```

## 返回结构

```json
{
  "success": true,
  "status": "ok",
  "live": true,
  "count": 2,
  "estimated_cost_usd": 0.01,
  "query": "jarvis",
  "posts": [
    {
      "id": "111",
      "author": {"id": "u1", "username": "alice", "name": "Alice"},
      "created_at": "2026-12-04T10:00:00.000Z",
      "text": "Hello from X",
      "url": "https://x.com/alice/status/111"
    }
  ]
}
```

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
  约 $15/月**；时间线每次另加 $0.010 查用户。每次调用的预估费用都写在返回里。

接通步骤（需 Hughes 裁定 + 他出 X 开发者账号，不花钱不接）：

1. 在 console.x.com 用 X 账号登录，接受 Developer Agreement，建 Project + App；
2. 取 App 的 Bearer Token（只给 Jarvis，不写进代码、不进聊天记录）；
3. 填进部署环境的 `JARVIS_X_BEARER_TOKEN`（`X_BEARER_TOKEN` 仅作兼容回落）；
4. 在 Jarvis 设置里打开 `jarvis.x.search_recent` / `jarvis.x.user_timeline`
   两个开关（B 档，默认关）；
5. 跑一次 `x_search_recent`，核对返回的帖子与 `estimated_cost_usd`。

Grok Bot 对照（docs.grok.com「Use the computer and apps」）：Grok 侧公开读免连
账号（xAI 自担 X API credits），个人数据（DM、书签、home timeline）才须 X plugin
+ 登录。Jarvis 没有 xAI 那样的安排，所以必须自备开发者账号 + credits——这就是
本项与 Grok 的差距所在，不是代码差距。

## 测试

`tests/test_x_tools.py`（18 测）：全部用 `httpx.MockTransport` 喂 canned X API v2
响应，不碰外网——搜索解析 + 计费（2 条 = $0.01）、空结果零费用、空关键词/非法
账号名不发请求、时间线两次调用计费（$0.010 + 帖子费）、401/429 诚实失败、
from_env 读主/备变量、无凭证 `not_configured`、接线（插件工具表 + 分档表全覆盖）
与注册表全路径测试（注册 → 校验 → 批 → 激活 → 执行回 `not_configured`）。

跑法：`TMPDIR=/tmp <venv>/bin/python -m pytest tests/test_x_tools.py -q`

## 局限（已知，不藏）

- **未接通 live**：无 X 凭证、无付费，工具现阶段只会回 `not_configured`。
  接通须 Hughes 裁定 + 出账号 + 充值（见上节）。
- 只读：发帖/转推/关注/点赞一律不在本项范围，代码里也没有这些接口。
- `search_recent` 只回近 7 天的帖子；全档搜索是另一条端点，本项不接。
- x.com 公开页抓取违反 X ToS（须书面许可），本项不走抓取路，只走官方 API。
- Hughes 的 X 账号目前只连在 Grok 上；Grok 凭证不可挪用到 Jarvis。
