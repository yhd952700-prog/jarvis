# SCENARIO-CHECK 2026-12-26 情景核查登记

causal-check 已覆盖 scenario_sim 本体（方案名/次品率/溢出/方案数/
seed/并列/结果行）不重做。本批查情景面残留：决策孪生适配层
（src/ai/decision_twin.py）与网关情景面
（src/gateway/simulation_api.py）。判定仍归 TS 核心
（decision.twin / scenario.validation）；形状判定新唯一权威
src/common/scenario_value.py（严格整数委托 policy_value）。

## 真缺陷与修复（探针先实证）
1. **条目文本 repr 落盘**：text 为 list/int 时 str() 化存
   "['evil']"/"123"，控制字符原样。现非字符串读空长走 TS
   空文本拒绝、零写入；控制字符剥除。
2. **存量垃圾行骑行+别名**：id/kind/text 容器原样进网关
   JSON、extra 嵌套浅拷贝可毒化、重复 id 双行。现读面清洗
   （id 单行身份、kind 三类、text 有界文字，只留三字段，
   重 id 首条胜）。
3. **空 id 删除+无界增长**：delete_entry("") 删掉空 id 存量
   行；条目可涨到 10001。现垃圾 id 读 False 不删；封顶
   1000 条拒绝再记。
4. **裁定形状照信**：ok="false" 真值照样落盘、裁定 None
   AttributeError 崩、deleted="false" 照删、summary
   total="x"/counts=[] 崩、consent_required="false" 读
   True、clear count 垃圾。现裁定信封/计数/kept_indices/
   clear_key 全判定，垃圾 fail-closed 不写不删不编造。
5. **space_id repr 身份**：list space_id 被 str() 化进
   envelope 与账本键不一致。现身份判定，垃圾拒绝。
6. **网关模型形状**：unit_cost=True 读 1.0、"nan"/inf 照收、
   方案名纯空白/换行、trials=True 读 1、trials/seed 无界
   （核心才拒）、deadline inf、twin text 十万字、consent=1
   读同意、未知字段（含 approval_id）静默忽略。现
   extra=forbid、真数值+有限数、StrictInt/StrictBool、
   trials 1..200000/seed 0..2^63-1 与核心同界、文本/空间
   形状判定。

## 登记残留
- 存量坏行读面清洗不回写；下一次写入时清洗后落盘（垃圾行
  被丢弃，删数据口径已登记，待 Hughes 批存量处置）。
- 推演仍只给对比风险不自动下单；孪生同意门不变。

## 未验
CI 终态、全量 conftest（高载 --noconftest 如实标注）、
常驻旧树未含修复、真账号/Windows。
