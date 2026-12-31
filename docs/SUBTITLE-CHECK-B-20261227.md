# SUBTITLE-CHECK-B 2026-12-27

范围：字幕残留续批 b——`src/common/subtitle_value.py` 本体
exact/secret 形状、`src/ai/simultaneous.py` verdict 旗/stats/
篡改 committed、`src/dual_engine/subtitle_segments.py` 契约
exact/refusal 清洗、`src/voice/subtitles.py` verdict exact、
`src/common/voice_shape_value.py` 段数值/容器 exact。
20261226 首批（verdict 回填/文本/双行）、20261227
（ASS/VTT 标签/bidi/Cf/箭头）、video extract_subtitles
已有输出拒绝已判定面未重做。探针只临时目录先实证全中。

## 真缺陷与修复

1. evil dict/list 造 verdict 行与双行条目、evil float
   `__float__` 把 end=1.0 造 999：verdict/rows/row/indices/
   entry 全 exact 类型，数值 exact int/float，count exact 有界。
2. secret 形转写文本照进 SRT/VTT 与双行响应：字幕文本
   secret 形拒绝（判定委托 session_value 有界窗口扫描，
   新增公开 `secret_shaped_text`，无第二份扫描）；plain 读空。
3. space 全局桶容器/secret 骑行进信封：fallback 同判定，
   垃圾读 `global_legacy`。
4. 同传 verdict `committed/spoken="false"` 真值假真、stats
   垃圾/secret 计数与 mode 骑行、篡改 committed 崩
   IndexError/KeyError、tier secret/bidi 骑行、译文结果
   属性爆炸回吐、committed 无界：旗只认 exact True、action
   exact 文本、stats 计数与 committed 对账且 mode 只认
   sentence-level、committed exact list 封顶 MAX_SEGMENTS、
   tier 判定（`tier_or_default`）、结果属性安全读、译文空
   本地 fail-closed、init exact 文本/callable。
5. 契约 evil Mapping 造 ok/result 与 params、refusal
   name/message/reason secret/bidi/无界骑行、transport
   异常文案骑行：exact dict、refusal 字段 plain 清洗有界、
   异常文案清洗、outcome exact dict。
6. 段形状 evil float 造时间、evil list 容器造段/无界物化：
   voice_shape 数值与容器 exact 类型。

## 验证

守卫 `tests/test_subtitle_check_b_20261227.py` 先红 6 后绿 6；
窄回归守卫+simultaneous+subtitle_segments+speech+voice+
session-g 23 passed / 1 红为本地缺 pysubs2 既有
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号字幕/同传、
pysubs2 真序列化。
