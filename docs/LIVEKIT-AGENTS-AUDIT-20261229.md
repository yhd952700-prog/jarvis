# LiveKit Agents 审计登记 2026-12-29（队列 53）

对象：livekit/agents，约 1.6 万星（队列快照），HEAD `d4f413d`。
LICENSE 原文核实：框架 Apache-2.0，可直接用保留声明；turn detection 模型另受 LiveKit Model License（MODEL_LICENSE 原文：只能与 LiveKit Agents 框架一起用，不能独立或配其他框架）——受限模型不拿不用。本批只学设计未复制代码。只静态审计公开 LICENSE/MODEL_LICENSE/README 纯文本，未安装未运行未碰真实房间/账号/电话，临时克隆已清理。贸易只是贾维斯其中一个功能，本条是语音对话面，与贸易无关。

它是什么：LiveKit 的实时语音/多模态代理框架，agent 作为参与者加入 LiveKit 房间，AgentServer 做 job 调度分发，AgentSession 管 STT/LLM/TTS，语义轮次检测、SIP 电话、MCP 工具、内置测试框架。

## 三堆
- 已有更强：审批门/对外发送必问（它 function tool 无审批权威）、Space 隔离、无默认模型（它示例默认推 LiveKit Inference 云端模型）、花费上限、打断 vs 附和判定（Pipecat 批）、遥测默认关。电话外呼默认面不学。
- 缺且值得学（已落地）：**轮次结束判定**——贾维斯此前轮次结束靠猜（Pipecat 登记触发未还），话没说完就抢答或等到天荒地老都没有唯一权威。落地 `voice_value.judged_turn_end/turn_may_respond`：静音≥500ms + 转写 final + 语义分≥0.7 才 respond；还在说/转写未 final/静音不够/语义 mid-thought 读 wait；静音≥6000ms 上限封顶不无限等；无语义模型时静音≥1500ms 纯静音回落——受限 turn 模型永不成为必需品；垃圾（影子 bool/字符串分/NaN/越界）读 None 永不抢答。
- 不学：LiveKit Model License 的 turn 模型（框架绑定受限）、LiveKit Cloud/Inference 云默认、SIP 电话外呼默认面、整套 WebRTC 房间栈当第二权威、供应商插件目录整包。
- 登记触发：job dispatch 分发判定（worker 负载/房间亲和）、假打断恢复判定、preemptive generation 丢弃判定、会话测试 judge 面，待真语音流水线接通。

## 逐点嘲讽还账（无禁区）
1. 人家语义轮次检测是卖点、贾维斯轮次结束靠猜——判定本批还账，真语音接线仍欠。
2. 人家 turn 模型许可绑框架是软肋，贾维斯纯静音回落不绑任何受限模型——立场更强。
3. 人家 agent 真进房间真打电话，贾维斯判定堆山真运行没接——欠着。
4. 约 1.6 万星 pip 能装真能聊 vs CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——全欠，黑粉顶死盯着。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归 livekit+pipecat 8 passed，ruff F,E9 净，`--noconftest` 标注，终态以 CI 为准。未验：CI 终态、全量 conftest、真语音/真麦克风/真房间、Windows 真机、对方运行时、Hughes 目检。
