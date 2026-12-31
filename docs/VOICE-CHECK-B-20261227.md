# VOICE-CHECK-B 2026-12-27

范围：语音残留面——`src/voice/wake.py`（唤醒词文本/采样/wav
自检/录音验证/常驻监听开关与事件）+ `src/ai/tools/voice_tools.py`
（Bot 转写/合成工具入口与结果面）；voice-check 声纹/字幕/分离、
speech/timbre/session/audio 已覆盖面不重做。探针先实证。

真缺陷与修复（扩唯一权威 `src/common/voice_shape_value.py`，
旗标委托 `restart_value.judged_flag`、样本/路径委托 `audio_value`）：
1. `contains_wake_word` 容器/数字 AttributeError 崩；现垃圾读
   无唤醒词。
2. `spot_samples` 标量 len 崩、裸串进引擎；`spot_wav_file`
   容器 Path TypeError。现一维真数字判定，垃圾读 False/人话拒绝。
3. 常驻监听 `listening_enabled="false"` 存量与
   `set_listening_enabled("false")` 经 bool() 假开监听。现只认
   真 True。
4. 唤醒事件 source 容器原样进面板（含 secret）、无界；监听
   线程错误原文骑行状态。现有界真文本读 mic、错误只留类型名。
5. `check_recording` 容器文件名 TypeError、字符串数据先报
   引擎缺失掩盖形状。现形状先判人话 ValueError。
6. voice_tools：容器路径崩、speed repr（含 secret）回吐、
   容器文本进合成后 strip 崩、容器 out_path 崩、异常原文
   骑行、篡改结果 voice/engine/sample_rate/cost 原样回吐。
   现入口全判定、错误只留类型名、结果面判定清洗。

验证：守卫先红 7 后绿 7 passed；回归 voice guards/tools/
logic/sweep 32 passed，1 红为 `--noconftest` 缺 JARVIS_DATA_DIR
fixture 环境（高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删坏行，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真麦克风唤醒/真引擎合成转写。
