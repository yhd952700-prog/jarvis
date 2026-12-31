# T3 Code 审计（队列 133，2026-12-29）

对象：pingdotgg/t3code，外部编码 agent 控制面（Claude Code/Codex/Cursor/OpenCode/ACP），约 10.8 万星队列快照。许可证 MIT（公开源多源核实，商标/品牌不授不拿），可直接用保留声明；只学设计未复制代码，未安装未运行未克隆未碰真实账号。贸易只是其中要干的活，不单列核心。

三堆：已有更强——审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、localhost 绑定、无主人登录墙、订阅登录单入口、Claude/Gemini 凭证借用厂商禁令。缺且值得学已落地——外部 agent 会话准入判定 `agent_value.judged_external_agent_session/external_agent_may_start` 唯一权威：注册 harness、具名 Space+worktree、主人订阅、不转售 token、不借凭证、沙箱必备（上游无自有沙箱）、审批主人可见、花费有界、垃圾 None 永不启动。不学——整套控制面当第二控制台权威、alpha 夜更当稳定面、品牌商标、远程审批绕主人可见。登记触发：ACP harness 注册表、会话恢复判定、worktree 回收判定，待真外部 agent 接线。

验证：守卫先红 ImportError 后绿 5，窄回归 t3code+chartjs+echarts 15 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。七帽自嘲：判定一块砖不是控制面，付费客户不掏钱，野狗看得出没装；承诺真后端估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还；盲抽垃圾 harness/spend 全 None/False。未验：LICENSE 原文逐字、CI 终态、全量 conftest、真外部 agent 接线、Windows 真机、对方运行时、Hughes 目检。

嘲讽（60 法含干活方式）：人家一个界面真驱五家 agent、手机真审批，贾维斯判定还账、真外部 agent 没接日常；约 10.8 万星 MIT 装上真跑对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零老四条全欠；干活方式判定堆山、claim 格式先错一次、ci-watch 回报欠；人家下载就跑贾维斯下载点空气；编码 agent 与订机票陪聊天贸易同级，哪件都没真接通。
