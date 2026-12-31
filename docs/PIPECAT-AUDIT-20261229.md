# Pipecat 审计登记 2026-12-29（队列 40）

对象：pipecat-ai/pipecat，约 1.8 万星（队列快照），HEAD `7d96b511`。
LICENSE 原文核实 BSD-2-Clause，Copyright (c) 2024–2026 Daily，可直接用保留声明；本批只学设计未复制代码。只静态审计公开 LICENSE/README 与公开资料，未安装未运行，临时克隆已清理。

它是什么：Daily 的实时语音/多模态代理框架，帧流水线 transport→VAD→STT→LLM→TTS，系统帧（InterruptionFrame）高优先级插队，Smart Turn v3 轮次检测，Silero VAD 默认 confidence 0.7 / start 0.2s / stop 0.2s。

## 三堆
- 已有更强：审批门/对外发送必问、Space 隔离、无默认模型、花费上限、语音设置与 barge-in 阈值设置消费面。它流水线无审批权威，云托管默认面不学。
- 缺且值得学（已落地）：**打断判定**——贾维斯此前只有打断设置，没有「真打断 vs 附和 vs 噪音」唯一权威，一声咳嗽或一句「嗯」都能切断 TTS。落地 `voice_value.judged_barge_in/barge_in_may_stop_tts`：置信度≥0.7 且持续≥200ms 且有真词且 agent 正在说才 interrupt；短单词读 backchannel 不停；低置信/太短/无词/agent 没在说读 ignore；垃圾（影子 bool/字符串/NaN/越界）读 None 永不停。
- 不学：云托管默认、电话/PSTN 默认面、200+ 供应商目录整包、基准延迟当可靠性。
- 登记触发：Smart Turn 式轮次结束判定（静音+语义）、系统帧插队队列接线、假打断/漏打断分开计数面，待真语音流水线接通。

## 逐点嘲讽还账
1. 人家打断是系统帧插队、附和不切话，贾维斯连判定都没有——本批还账。
2. 人家 Smart Turn 23 语言本地跑，贾维斯轮次结束靠猜——登记未还。
3. 1.8 万星真能装真能聊 vs CI 红/真后端没接/Windows 没验/正式包没有——全欠，黑粉顶死盯着。
4. 人家语音是主业，贾维斯工作台连谢谢晚安都不认（嘲讽账本实锤）——欠着。

## 验证
守卫先红 ImportError 后绿 4 passed，`--noconftest` 标注，终态以 CI 为准。未验：CI 终态、全量 conftest、真语音/真麦克风、Windows 真机、对方运行时、Hughes 目检。
