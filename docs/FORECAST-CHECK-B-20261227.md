# FORECAST-CHECK-B 20261227

范围：forecast 残留面——`forecast_series` 步数/样本事实走、`ForecastResult` 直构、presentation 步骤事实副本与序列走；首批双引擎适配/verdict、presentation 信封/verdict、cost/decision/usage 已判定面未重做，探针只临时目录先实证全中。

真缺陷与修复（判定唯一权威 `src/common/forecast_value.py`）：
1. **步数 int 路径无上限**：`steps=2_000_000_000` 照送 sidecar 分配巨投影，实证 `get_forecast(days=10**9)` sidecar 超时挂死（bigint 路径有 cap、int 没有）。现步数封顶 1,000,000（与 verdict projected cap 一致），超限读非 int 事实、TS 核心 `forecast_invalid` 拒绝，零分配。
2. **presentation 重复步骤事实**：自有编码无 cap、巨 int `str()` 骑行。删副本，委托 `forecast_steps_fact` 唯一权威。
3. **样本走无界 + evil 迭代原样抛**：无限生成器挂死、2M 样本建 2M IPC 事实、evil 迭代器 secret 原文上抛。现有界走（封顶 1,000,000 样本）、exact 类型元素事实（子类钩子不跑、内容不骑行）、垃圾中性 `ForecastError` 零回吐；非序列 kind 保 TS 拒绝文案。
4. **巨 int 样本裸崩**：`10**100000` 在 `str()` 转换限裸崩 ValueError。现超 float 范围读 overflow 事实，TS 以溢出文案拒绝。
5. **ForecastResult 直构照收垃圾**：裸串 projected、容器 trend（含 secret）、NaN confidence、bool basis、basis 0 编造全照收。现 `__post_init__` 经 verdict 唯一权威判定，只认 TS 发射形状，垃圾中性拒绝。
6. **presentation 序列走无界**：无限生成器挂死。现封顶 1,000,000 并以 error 事实收尾，核心拒绝。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
