# SPEECH-CHECK-B 2026-12-27

范围：语音合成残留面——`SynthResult`、云端 TTS 预算
检查/异常/台账/记账、云端音频响应、本机 provider 入口、
`tts_status` 声音名；speech-check 双引擎适配、voice-check-d
引擎入口、网关 HTTP 已覆盖面不重做。探针先实证。

真缺陷与修复（扩唯一权威 `src/common/voice_shape_value.py`，
不另立副本）：
1. 负预估抵已花绕成本上限；容器/NaN/字符串/bool 预估崩
   判定；容器模型 AttributeError。现预估有限非负真数字
   fail-closed，模型垃圾读 unknown 保守计价，字数判定。
2. 预算异常直接构造垃圾 format 崩、模型原样回吐、判定
   视图容器骑行。现全字段规范化，视图只留标量叶子与
   已知枚举文本。
3. `SynthResult` 文本 wav/容器音色/NaN 成本/负字数照收
   骑行调用方。现构造时全字段判定，垃圾中性拒绝。
4. 台账控制符 Space 拖垮状态、无界整读、坏窗行骑行；
   垃圾 now 崩状态/记账；bool 成本记账。现台账有界读、
   坏行跳过、窗键/花费清洗，垃圾时刻读当前时刻。
5. 云端非字节/超大音频照记账照返回。现音频真字节有界
   判定在记账前，垃圾零记账中性报错。本机入口文本先判。

验证：守卫先红 5 后绿 5 passed；回归预算/金额/音色/
voice-check-d 43 passed（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行只跳过不回写不删（Hughes 已批删坏行，
须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真引擎/真账号合成。
