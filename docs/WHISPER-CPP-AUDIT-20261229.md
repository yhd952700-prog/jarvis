# whisper.cpp 审计 2026-12-29

对象 ggml-org/whisper.cpp 约5.66万星 47 releases HEAD c331e9ca。LICENSE原文核实 MIT Copyright (c) 2023-2026 The ggml authors，可直接用保留声明；本批只学设计未复制代码。静态审计公开LICENSE/README，临时克隆已清理，未安装未运行未碰真实音频/账号。贸易只是贾维斯其中一个功能，本审计按通用语音能力对照。

## 三堆
- 已有更强：审批门/硬底线、Space隔离、无默认模型、打断判定、STT语言判定、转写预算判定、遥测默认关。它是推理引擎无审批权威。
- 缺且值得学（已落地）：ASR模型适配判定 voice_value.judged_asr_model/asr_model_may_load 唯一权威：档位运行内存（README表 tiny273/base388/small852/medium2100/large3900/turbo2200 MB）须装得下机器，.en英文专用权重接非英文读 language_mismatch，大档装不下读 too_large，垃圾读None永不载，绝不悄悄换档。
- 不学：整套C++引擎当第二语音权威（已有faster-whisper面）、模型权重整包下载默认、server HTTP面默认开、基准分当可靠性、实验性词级时间戳/说话人分割当已验能力。
- 登记触发：VAD静音段跳过防幻觉判定、量化档（q5_0/q8_0）内存折算判定、流式步长/窗长判定、置信度着色面，待真语音流水线接通。

## 逐点嘲讽（他们有的/想要的功能对照）
1. 人家模型档位内存表写明、.en专用权重分明，贾维斯此前载模型不判装不装得下、语言对不对——本批还账，真引擎接线仍欠。
2. 人家VAD跳静音防空白幻觉，贾维斯静音幻觉判定没有——登记未还。
3. 人家47个release三端真包能装，贾维斯CI红/真后端没接/Windows没验/正式包没有/Release为零——全欠，顶死盯着。
4. 人家离线零依赖单文件引擎，贾维斯判定堆山真语音没接——欠着。

验证：守卫先红ImportError后绿3，窄回归+pipecat 7 passed --noconftest标注，ruff F,E9净，终态以CI为准。未验：CI终态/全量conftest/真音频真麦克风/Windows真机/对方运行时/Hughes目检。
