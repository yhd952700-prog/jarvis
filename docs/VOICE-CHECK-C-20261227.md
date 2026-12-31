# VOICE-CHECK-C 2026-12-27

范围：语音残留面——`src/gateway/voice.py` HTTP 面（status/
transcribe/speak/turns/deep/segments/diarize/translate）；
voice-check 声纹/字幕/分离、voice-check-b wake/tools、
speech-check 双引擎适配已覆盖面不重做。探针先实证。

真缺陷与修复（扩唯一权威 `src/common/voice_shape_value.py`，
委托 `failure_value`/`voice_value`，不另立副本）：
1. 容器 space `str()` repr（含 secret）进 membership 校验、
   十万字 space 照收。现只认有界单 token，垃圾中性 404，
   空/global 仍未绑。
2. status：providers 非映射崩、容器 provider 骑行、
   `ready="false"` 假就绪、settings 篡改骑行。现全判定，
   ready 只认真 True，打断阈值篡改读默认。
3. 转写/翻译篡改结果容器文本/标签骑行、巨型引擎名照收、
   ValueError 巨型多行原文回吐。现正文/标签有界真文本，
   错误只认有界单行人话否则中性句。
4. 合成头：voice CRLF 注入、容器 engine、字符串成本崩
   格式化、NaN 成本/bool 字数进头、非字节 wav 照发。
   现头标签判定、成本/字数判定、非字节 502。
5. 预算异常篡改字段（容器/inf/None/负/bool）原样回吐。
   现全判定清洗，429 形状不变。
6. 字幕段容器文本崩 strip、bool/inf 时间、字符串 speaker；
   分离轮次 unhashable speaker 崩、垃圾时间骑行；深状态
   非映射崩。现段/轮次形状判定 fail-closed 中性报错。
7. 轮次计时 bool 强转 1.0、NaN 存入。现委托 voice_value
   计时判定，垃圾不记。

验证：守卫先红 6 后绿 6 passed；回归 voice guards/tools/
upload/budget/sweep 40 passed，1 红为 `--noconftest` 缺
JARVIS_DATA_DIR fixture 环境（高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删坏行，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真麦克风/真引擎/真账号。
