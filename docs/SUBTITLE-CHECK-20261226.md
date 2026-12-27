# SUBTITLE-CHECK 2026-12-26

范围：字幕残留面 `src/voice/subtitles.py`（verdict 回填/文本形状）+
`src/dual_engine/subtitle_segments.py`（契约）+
`src/ai/simultaneous.py`（双行字幕/文本形状）；voice-check 字幕段
形状、TS 清洗判定、speech 段界已覆盖面不重做。探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/subtitle_value.py`；
清洗/排序/纳入业务判定仍归 TS 核，说话人委托 voice_shape_value、
space 委托 contract_value）：
1. verdict rows index 越界 IndexError、负/bool/字符串错段，
   rows 裸串/dict/非 dict 崩，ms bool/float/负/天文照收，
   speaker_label 容器 repr 进字幕，重复行照收。现白名单清洗
   fail-closed（真整数 index 在界内不重复、ms 有界且 start<end、
   标签真编号），垃圾不回吐。
2. verdict code 容器 repr 回吐、index 越界/负错段、field 垃圾
   KeyError/TypeError。现 code 白名单、index/field 判定，
   未知一律 bad verdict。
3. 契约 envelope 容器 repr 成 space、params 裸串漏 ValueError、
   method 容器 TypeError、unwrap 非 map/ error 非 map 崩且容器
   name/message repr、sidecar outcome 垃圾崩。现形状判定
   fail-closed 有界人话。
4. 字幕文本 exploding 属性漏原文、surrogate 照收、空行可伪造
   SRT/VTT 新 cue、百万字/十万段无上限。现真文本有界
   （段 10 万、单段 10 万字）、surrogate 拒绝、空行折叠
   （多行保留）、控制字符折空格；voice_shape 属性安全读。
5. 双行字幕 indices 越界崩/负错行/重复、committed 垃圾崩、
   partial/源句/译文容器 repr 进字幕。现 indices/行白名单
   fail-closed，文本只认真文本，tier 垃圾读 injected。

验证：守卫先红 5 后绿 5；回归 subtitle/voice/dual 字幕/
dual 同传 16 passed 1 红本地缺 pysubs2 既有（voice-check 同红，
待 CI）（`--noconftest` 高载标注，CI 终态为准）；ruff 见 journal。

残留：存量坏行不回写（删数据待 Hughes 批）；ASS 标签文本在
SRT/VTT 为字面文本未剥（pysubs2 序列化口径）；TranscriptSegment
直构不判（入口已判）。
未验：CI 终态、全量 conftest、常驻旧树、真账号字幕/同传。
