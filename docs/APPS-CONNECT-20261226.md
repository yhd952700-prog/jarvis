# 连接应用热门开源核查（2026-12-26，Hughes 18:50 PST 问）

问题：连接应用页热门开源代码给到贾维斯了？结论：骨干已给
（官方接口直连、聊天 16 个、社媒、Activepieces 正式包门控、
MCP 预设），本批核 Composio / Pipedream / MCP 社区服务器，
适合的抽，不适合的如实拒，不整仓搬、不假连接。

## Composio：不作核心，可选托管连接待 Hughes 批
- SDK（ComposioHQ/composio）MIT；但执行平台、工具目录、
  托管 OAuth、凭证保险库是闭源托管服务，凭证存 Composio 云，
  无免费自托管（自托管/私有云为 Enterprise）。
- 收费（2026-08-15 起价目，多源核对）：Hobby 免费
  100,000 tool calls/月硬停；Pro $29/月含 $29 用量额度，
  超量 $0.0003/call、trigger $0.003/个；托管 OAuth 应用更贵。
- 裁定：与贾维斯「凭证进本机保险库、本地优先」冲突，
  不抽作连接应用核心。若 Hughes 愿把部分账号凭证放其云并
  接受超量收费，可作可选托管连接器单批接（花钱+凭证决策
  归 Hughes），未批不接、不预置假入口。

## Pipedream：拒
- 组件仓为 Pipedream Source Available License，非 OSI 开源，
  禁竞争性商业/托管用途；平台云端独占、不可自托管。
- 收费：开发免费，生产 Startup $99/月（年付）或 $150/月，
  含 100 external users + 10,000 credits，超量 $2/user、
  $0.012/credit；Workflows 2027-03-31 关停。
- 裁定：许可证+收费+不可自托管三重不合，拒；不抽组件代码。

## MCP 社区/官方服务器：逐个审，适合抽单件
- 官方 reference servers（modelcontextprotocol/servers，
  新代码 Apache-2.0、旧代码 MIT）：已预置 filesystem /
  memory / fetch / time / sequential-thinking / git / github
  共 7 件，走既有 store/审批门，添加默认停用。
- 本批新抽：Microsoft Playwright MCP（@playwright/mcp，
  Apache-2.0，免费本机运行）入预设 7→8，NOTICE 同轮登记；
  与既有 Playwright 浏览器引擎同源，不引第二浏览器引擎。
- GitHub 官方 MCP server（github/github-mcp-server，MIT，
  免费）：现预设 github 走已归档 reference 包；换官方包
  需 Docker/二进制形态与令牌面同批核，登记下一批，不假换。
- Brave Search MCP（@brave/brave-search-mcp-server，MIT）：
  服务器免费但 API 按量收费（Search $5/1,000 次、每月 $5
  免费额度、需绑卡），花钱决策归 Hughes，未批不预置。
- 其余社区服务器：官方 Registry 逐个核许可证+安全+维护后
  抽单件，社区服务器官方明示 untested、自担风险，不整仓搬。

## 如实未验
真账号授权（Hughes 本人点击）、Playwright MCP 真启动发现
工具、CI 终态。预置添加默认停用，启用与授权是机主下一步。

## 续批 b（2026-12-26 晚）：GitHub 换官方包 + 社区逐件审
- GitHub 预置已换：删已归档 reference 包
  @modelcontextprotocol/server-github，改 GitHub 官方
  github/github-mcp-server（MIT）官方 Docker 镜像
  ghcr.io/github/github-mcp-server 本机 stdio；令牌仍只走
  保险库 vault 引用、docker 只传变量名不传值。未装 Docker
  如实不可用，不假连接。远程托管版 api.githubcopilot.com
  不预置（凭证面另批）。
- 新抽：Google Chrome DevTools MCP（chrome-devtools-mcp，
  现 BSD-3-Clause，免费本机 npx）入预设 8→9，默认停用、
  --no-usage-statistics 关回传；与 Playwright MCP 分工
  （调试/性能 vs 操作），不引第二浏览器引擎。
- Context7（Upstash，服务器 MIT）：后端索引闭源托管、
  查询出本机、免费 1,000 次/月后收费——不预置作核心，
  可选托管待 Hughes 花钱+数据出境决策。
- Sentry MCP（FSL-1.1 source-available）：特殊许可证拒。
- Supabase/Notion/Firecrawl/Brave/Tavily 等官方服务器
  许可证多干净但需账号/API 收费：账号面归连接应用既有
  权威，不重复预置假入口；用到时逐件接。
- 社区长尾（Smithery/Glama 等目录）：目录本身不背书，
  逐个核许可证+安全+维护后抽单件，不整仓搬。

## 续批 c（2026-12-26 晚）：社区免费本机件逐件审抽
- 新抽三件入预设 9→12，默认停用、无账号无 Key、本机 stdio：
  Microsoft MarkItDown MCP（MIT，uvx markitdown-mcp，文档转
  Markdown；包仍 alpha、只 stdio 不开 HTTP 无认证面）；
  haris-musa Excel MCP（MIT，uvx excel-mcp-server stdio
  --allow-dir . 限目录、宏写默认关）；nickclyde DuckDuckGo
  MCP（MIT，uvx duckduckgo-mcp-server，免费搜索读页、
  私网 URL 默认不放行）。NOTICE 同轮登记。
- 拒/延：Everything 仅测试件不预置；SQLite/PostgreSQL/
  Puppeteer/Redis 等官方归档件不预置（归档无维护，数据库
  归既有工具权威、浏览器归 Playwright）；AGPL 搜索件
  （agent-web-search）特殊许可证拒；OpenSERP 需另起服务
  延后；Desktop Commander/Serena 与终端/编码面重复延后。

## 续批 d（2026-12-26 晚）：社区免费本机件逐件审抽
- 新抽三件入预设 12→15，默认停用、无账号无 Key、本机 stdio：
  blazickjp arXiv MCP（Apache-2.0，uvx arxiv-mcp-server，
  搜/下/读论文，论文存本机；同名 npm 包无关不用）；
  Wikipedia MCP（MIT，uvx wikipedia-mcp，维基公开 API
  无 Key 只读条目）；githejie Calculator MCP（MIT，
  uvx mcp-server-calculator，AST 精确计算不 eval）。
  NOTICE 同轮登记；配套修 c 批漏改计数断言 9→15。
- 拒/延：AntV Chart MCP（MIT）默认图表数据发 AntV 公开
  渲染服务、非纯本机，自托管渲染后端未接前不预置；
  需账号/Key 件（天气/地图付费面等）归连接应用既有权威；
  代码执行类 MCP 与终端面重复且风险高不预置。

## 续批 ax（2026-12-27，Hughes 令补连接应用 + 逐个真试）
- 新增 8 个官方接口入口，后端 PROVIDERS 唯一权威登记，
  目录生成器配套展示行，连接应用 106→114：
  WooCommerce（电商，REST API 密钥）、Freshdesk（客服，
  API Key）、Greenhouse（人事，API Key）、DocuSign（法务，
  官方 OAuth）、Canvas LMS（教育，访问令牌）、Fitbit
  （健康，官方 OAuth）、Home Assistant（家居，自托管开源，
  长期令牌）、Mercury（财务，API 令牌只读）。
- 分类折叠归界面单例线（b40 在跑），本批只经生成器加
  展示行与新细类（电商/客服/人事/法务/教育/健康/家居），
  不手改界面设计。
- 真试结果（本机临时库逐个走入口/连接流程）：
  | 应用 | 入口 | 连接流程 | 结论 |
  |---|---|---|---|
  | WooCommerce/Freshdesk/Greenhouse/Canvas/Home Assistant/Mercury | 能建账号 not_connected | 假 Key 只 saved_unverified、verified=False，不冒充已连 | 待账号 |
  | DocuSign/Fitbit | 能建账号，oauth_available=True | 无 Client ID 如实报错；给 dummy Client ID 能拼官方 authorize URL+scopes | 待账号（+Client ID/Secret） |
  没有不能用的；真账号 Hughes 安装后自己接，接通前
  一律未连接/已保存待验证。
- 如实未验：真账号授权与上游验证、CI 终态、界面折叠
  与双端截图（界面线）。
