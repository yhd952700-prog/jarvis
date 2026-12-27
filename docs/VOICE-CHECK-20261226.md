# VOICE-CHECK 2026-12-26

范围：语音残留面 `src/voice/voiceprint.py`（注册/验证/标定/
解码入口）+ `src/voice/subtitles.py`（字幕段提取）+
`src/voice/diarization.py`（SpeakerTurn 直构 + assign 对齐）；
speech/timbre/voice_value/session/audio wav 已覆盖面不重做。
探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/voice_shape_value.py`，
样本一维判定委托 audio_value；清洗/排序/重叠/阈值业务仍归
TS 核与各模块）：
1. 声纹 principal 容器/数字原 AttributeError 漏出（注册/验证/
   标定/删除/状态五入口）。现真文本才过，垃圾读空走既有
   未登录/未注册门 fail-closed。
2. 注册 clips 裸串逐字拆解包报错、3 元组解包报错、样本字符串
   漏 numpy 报错、二维样本误报太短、NaN 样本进特征提取；
   句数无上限。现二元组列表 + 一维有限真数字 + 上限 10 句，
   人话 ValueError。标定相似度 None 原 TypeError 崩、裸串逐字
   读；现只认 list/tuple，垃圾读空回默认未标定。
3. 解码文件名容器原 TypeError 漏出、数据字符串/容器进解码器。
   现真路径/真字节判定，人话拒绝。
4. SpeakerTurn 直构垃圾照存；assign 说话人容器/bool/float
   原样骑行进转写段、段文本容器骑行、段开始时间字符串
   TypeError 崩重叠。现直构判定（有限 0<=start<end、真编号），
   assign 垃圾说话人读诚实未知 None，段文本/时间形状人话拒绝
   （Decimal 等本地模式数值保留）。
5. 字幕段容器文本原 repr 进字幕（可带敏感字段）、bool/float/
   负数说话人变错标签、bool/字符串时间强转、段容器裸串静默
   读空。现形状判定 ValueError；空文本段跳过不验时间旧口径
   保留。

验证：守卫先红 5 后绿 5；回归 diarization/subtitle/voice_deep/
ratio/volume/voice sweep 30 passed，3 红为本地 venv 缺 pysubs2
既有环境问题（stash 对照同红，待 CI）；ruff/premerge 见 journal。
`--noconftest` 高载标注，CI 终态为准。

残留：存量坏行不回写（删数据待 Hughes 批）；TranscriptSegment
直构不判（字幕/assign 入口已判，非法时间旧异常口径保留）。
未验：CI 终态、全量 conftest、常驻旧树、真账号声纹/分离。
