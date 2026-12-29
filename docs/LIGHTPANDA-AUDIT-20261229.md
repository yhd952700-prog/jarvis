# Lightpanda 审计登记（2026-12-29）

对象：lightpanda-io/browser，约 4.4 万星（2026-12-29 快照 44,020），
2023-02 建仓，45 releases。Zig 从零写的无头浏览器，非 Chromium/WebKit
分支：HTTP loader + HTML 解析 + DOM + V8，无图形渲染管线；CDP/WebDriver
BiDi/MCP/agent 四面，fetch 可 dump html/markdown/structured_data，
png/pdf 为 text-only rendering。许可证原文核实：仓库 LICENSE 为
AGPL-3.0（GitHub 许可证识别 + LICENSING.md/CLA 在仓）——受限，
只学设计未复制代码，不背 AGPL 网络义务。只静态审计公开 README/
许可证信息，未安装未运行未碰真实站点/账号，无外部克隆。

## 三堆

- 已有更强：审批门/提交审批绑定、Space 隔离、SSRF/egress 与爬取
  范围判定、CDP 绑定令牌、域名限定密钥填充、快照 ref 过期、
  缓存重放判定、元素重定位判定、联网只读判定、无默认模型。
  它 agent 模式自然语言直驱、无审批权威，贾维斯审批常开更强。
- 缺且值得学（已落地）：无头引擎能力判定。此前贾维斯无此权威，
  轻量无渲染引擎的 text-only png 可能冒充截图视觉证据。落地
  `browser_value.judged_browser_engine/browser_engine_may_serve`
  唯一权威：lightweight 只许非视觉任务（提取/DOM/markdown/
  structured_data/click/fill_form），视觉任务（screenshot/
  visual_qa/layout_check/print_pdf）读 needs_full；强于上游默认
  （robots 是 opt-in 旗、telemetry 默认开）：自动化抓取须
  obey_robots 与 telemetry_off 双 exact True，否则 refuse；
  垃圾引擎/任务拼写拒绝 None 永不 serve。
- 不学（禁区）：AGPL 代码整套引入当第二浏览器权威、telemetry
  默认开、robots 默认不遵守、curl|bash 安装、agent 无审批直驱、
  云托管默认、代理绕封面。

## 登记触发

- PandaScript 式确定性回放判定（探索会话冻结为无模型脚本，
  回放前审批绑定+源核对），待真浏览器面接通。
- MCP 会话隔离判定（session id 同享/异隔、DELETE 关闭），
  待 MCP 面接通；贾维斯 Space 隔离须压过 session 共享。
- 选择性资源加载判定（image/stylesheet/worker/iframe 默认不载、
  opt-in），待真抓取面。
- wait-until 条件判定（selector/script/networkidle 超时读
  incomplete 永不报成功），待真抓取面。
- Unix socket 0600 本地 CDP 面，待真浏览器接线时评估。

## 逐点嘲讽还账（无禁区）

1. 人家无渲染引擎分工清楚、贾维斯连引擎能力判定都没有，轻量
   png 可能冒充截图——本批已还。
2. 人家 robots/telemetry 默认面是软肋，贾维斯反着双 exact True
   才放行——立场更强。
3. 人家 4.4 万星 45 个 release 三端能装，贾维斯 CI 红/真后端
   没接/Windows 没验（人家 Windows 还得 WSL2，贾维斯连真机都
   没摸过）/正式包没有 Release 为零——全欠，黑粉顶死盯着。
4. 人家 16x 轻 9x 快有公开基准，贾维斯工作台单文件 13MB+
   负载常年数倍于 1.5 核——欠着。

## 验证

守卫先红 ImportError 后绿 4 passed；窄回归 lightpanda+scrapling+
stagehand 12 passed（--noconftest 标注，终态以 CI 为准）；
ruff F,E9 净。未验：CI 终态、全量 conftest、真浏览器/真抓取、
Windows 真机、对方运行时、Hughes 目检。
