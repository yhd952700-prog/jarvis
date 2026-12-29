# stitch-skills 审计登记（队列 145）2026-12-29

对象：google-labs-code/stitch-skills，19157 星（2026-12-29 公开源实查，队列快照约 1.5 万），16 件 Agent Skills 三插件（stitch-design/build/utilities）经远程 Stitch MCP 生成/编辑界面、抽设计系统、上传本地资产、设计转代码。许可证 Apache-2.0（公开源核实，LICENSE 文件在仓；原文逐字未验），技能代码可直接用保留声明；托管 Stitch 服务与 API Key 不拿（花钱/账号项须 Hughes 批），README 明示非官方支持 Google 产品。本批只学设计未复制代码，未安装未运行未克隆，未碰任何 Key。贸易只是其中要干的活，不单列核心。

三堆：
- 已有更强：审批门/对外必问、Space 隔离、形状锁定、吉祥物家族、设计规范（Hughes 口味）、外部技能包准入（队列 134）、图表/白板/文本图/地图判定、Key 只进保险库。
- 缺且值得学（已落地）：外部设计生成准入判定 `design_value.judged_design_generation/design_may_generate` 唯一权威——具名 Space、只许注册 provider/技能、远程 MCP 与本地资产上传须主人批准、Key 只许 vault/env（提交/内嵌/从本地配置掏 Key 一律拒，远程无 Key 亦拒）、必须绑设计系统、必须计划形状核查与主人截图复核、变体 ≤8/界面 ≤50 有界、发布须主人批准、垃圾读 None 永不生成。
- 不学：整包 npx skills/plugins 全装、任意远程 MCP 当设计权威、默认上传本地资产外发、从本地配置读 Key、生成结果未经主人目检直接换工作台形状。
- 登记触发：DESIGN.md 版本判定、设计资产注册表、生成界面与定版像素对账、设计转代码产物准入，待真设计接线。

验证：守卫先红 ModuleNotFoundError 后绿 5，窄回归 stitch+hyperframes+mermaid 15 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。盲抽边界变体 8/界面 50 generate、变体 9 与远程无 Key 具名拒绝、variants=True 读 None。七帽自嘲+承诺（真设计接线随真后端切换复核，估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还）。

嘲讽（60 法含干活方式）：人家 16 件技能真生成真界面真转代码，贾维斯判定还账、真设计没接日常；1.9 万星 Apache 装上就用，对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零老四条全欠；干活方式：判定又添一块砖堆山冒充进展，claim 格式先错一次靠自修，全量 checkout 后才 sparse 费配额，ci-watch 回报仍欠；人家下载就跑贾维斯下载点空气；做设计与订机票陪聊天贸易同级，哪件都没真接通。付费客户不为判定掏钱，路边野狗看得出没装。

未验：LICENSE 原文逐字、CI 终态、全量 conftest、真设计生成接线、Stitch 服务计费/配额、Windows 真机、对方运行时、Hughes 目检。
