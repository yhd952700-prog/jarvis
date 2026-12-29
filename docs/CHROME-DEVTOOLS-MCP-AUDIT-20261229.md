# Chrome DevTools MCP 审计（2026-12-29，队列 15）

对象：ChromeDevTools/chrome-devtools-mcp，Google Chrome DevTools 团队官方 MCP 服务器，约 6.4 万星（队列快照）。许可证：v1.16.0 及之前 Apache-2.0，2026-12-14 代码迁入 Chromium devtools-frontend 后仓库转 BSD-3-Clause（公开资料核，LICENSE 未逐字克隆如实登记）；只学设计未复制代码。只静态审计公开资料，未安装未运行，未操作真实桌面/账号，未抓真实站点。

它是什么：给编码代理一台活 Chrome——Puppeteer 输入导航、网络/控制台检查（source map 堆栈）、性能 trace 加 insights、Lighthouse 审计、堆快照找泄漏、模拟/扩展/WebAuthn 等 63 工具 13 类，另有 CLI 与 --slim 三工具模式。

## 三堆
- 已有更强：审批门与硬底线（它 evaluate_script 默认全开、文件导航开关明说不是沙箱）、CDP 绑定令牌判定（Obscura 批）、Space 隔离、egress 同意点名接收方（Freefall 批；它 usage statistics 与 CrUX URL 查询默认开）、无默认模型、形状判定唯一权威。
- 缺且值得学（已落地）：网络头默认脱敏——它 network 工具把 Cookie/Set-Cookie 原样给模型，--redactNetworkHeaders 须主动开，默认脱敏请求被关 not-planned。贾维斯此前无网络头脱敏判定权威（探针实证）。落地 browser_value.judged_network_headers：敏感头（大小写/分隔符/全角/leet 影子拼写折叠）默认 [redacted]，垃圾结构拒绝 None 永不原样放行，条数/长度有界。
- 不学：遥测与 CrUX 默认外发、任意 JS 默认开、真实 profile 直连默认、工具面全开默认（--slim 应为默认的反面教材）。
- 登记触发：性能 trace insights/Lighthouse/堆快照证据面接浏览器验证闭环、--slim 式工具面分级（敏感类显式开）、console source-map 堆栈进交付证据——待浏览器真接批次，不假装已接。

## 逐点嘲讽还账
- 人家官方 DevTools 证据面齐全，贾维斯浏览器验证只有截图——登记触发，未还清如实。
- 人家 Cookie 原样喂模型被骂，贾维斯连脱敏判定都没有——本批落地默认脱敏，还账。
- 人家遥测默认开被骂，贾维斯 egress 同意已点名——已有更强。
- 人家 --slim 三工具省 token，贾维斯工具面分级未做——登记触发。

验证：守卫先红 ImportError 后绿 4，obscura 守卫同跑 7 passed；窄回归 browser_check_guards 收集红为稀疏树缺 src.ai 基线、与本批无关；--noconftest 高载标注，终态以 CI 为准；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实。未验：CI 终态、全量 conftest、对方运行时、真浏览器、Windows 真机、Hughes 目检。
