# VOICE-CHECK-D 2026-12-27

范围：语音引擎入口残留面——`tts.split_sentences/synthesize_speech`、
`stt.transcribe_audio/transcribe_segments`、`providers` 本机/云端
合成与云端转写入口；voice-check 声纹/字幕/分离、voice-check-b
唤醒/工具、voice-check-c 网关 HTTP、speech-check 双引擎适配已
覆盖面不重做。探针先实证。

真缺陷与修复（扩唯一权威 `src/common/voice_shape_value.py`，
语速委托 `ratio_value`，不另立副本）：
1. `split_sentences` 容器文本 KeyError、数字/列表崩。现真文本
   有界判定，人话 ValueError。
2. `synthesize_speech` 容器文本 AttributeError、容器音色
   repr（含 secret）进报错、字符串语速 TypeError。现入口
   文本/音色/语速全判定中性拒绝，垃圾零触达引擎。
3. 转写字符串录音直达引擎、容器文件名/语言崩。现字节/
   文件名/语言形状先判，垃圾零触达引擎。
4. 云端合成容器文本 strip 崩、语速 repr 回吐；云端转写容器
   文件名/语言直达云端。现入口判定，垃圾零发请求。

验证：守卫先红 4 后绿 4 passed；回归 voice-check-b/c/d
17 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删坏行，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真麦克风/真引擎/真账号。
