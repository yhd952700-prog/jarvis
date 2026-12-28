# SERIES-CHECK 20261227

范围：序列残留面——描述统计 series 适配/信封/verdict 回填（`src/common/descriptive_stats.py`、`src/dual_engine/descriptive_stats.py`）；forecast/radar/signal/aggregation 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/series_value.py`，信封委托 failure_value，TS 核心仍是统计权威。

真缺陷与修复：
1. **evil 子类 secret 骑行 + 巨 int 裸崩**：evil int repr（含 secret）进 IPC 事实，`10**100000` str() 转换限裸崩。现 exact 类型事实，超 float 范围读 overflow，TS 以溢出文案拒绝。
2. **序列走无界 + evil 迭代原样抛**：无限生成器挂死、evil 迭代器 secret 原文上抛。现有界走封顶 1,000,000，垃圾中性 DescriptiveStatsError 零回吐。
3. **信封垃圾**：容器 space 字符串化（含 secret）、不可哈希 method 裸崩、secret params 骑行、非 mapping response/error 裸崩、容器 error repr 骑行。现全判定，垃圾 fail-closed。
4. **transport/sidecar 原文回吐 + 垃圾信封触 sidecar**：现只留异常类型名，垃圾信封判定后拒绝、零触碰，outcome 形状判定。
5. **verdict 回填未判定**：NaN mean、负 std、bool/999 count、-1/999/bool/重复 outlier 下标照收。现只认 TS 发射形状并与 staged 样本数对账（count/空单点一致性、min≤median/mean≤max、sum≈mean×count、下标严格递增界内），垃圾中性拒绝。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
