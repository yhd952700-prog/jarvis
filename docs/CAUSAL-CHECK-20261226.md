# CAUSAL-CHECK 2026-12-26 因果核查登记

worldmodel-check 已覆盖的因果旗标/节点身份/沙盘守卫不重做。
本批查因果/沙盘裁定形状残留与登记残留 `scenario_sim` 本体。
判定仍归 TS 核心（causal-world / scenario-validation），抽样
归 numpy；形状判定新唯一权威 `src/common/causal_value.py`
（身份委托 worldmodel_value、有界文字委托 policy_value）。

## 真缺陷与修复（探针先实证）
1. **裁定形状照信**：`identifiable="false"` 经 bool() 读
   True、`reasons="oops"` 逐字拆、library_trigger 容器
   原样、未知 action 落穿各 phase 读 proceed、state_bits
   短表渲染 IndexError、sandbox kind/is_world_model
   `"false"` 照信。现裁定信封/终裁/状态位全判定，垃圾
   IntelError fail-closed 不编造；identifiable 与 reasons
   一致性同判。space 身份此前带空格原样回显，现归一。
2. **方案名 repr 身份**：`ScenarioOption(['evil'],10)` 名
   读 `"['evil']"`、数字/换行/五千字名照收。现身份判定
   （单行 ≤128，strip），垃圾 ScenarioError。
3. **defect_rate=1 崩、溢出冒泡 500**：次品率 1 时 Beta
   b=0 ValueError；volatility=1e308 sigma OverflowError；
   成本溢出 PercentileError——网关只接 ScenarioError，
   全冒泡 500。现 defect=1 确定性全次品、sigma 稳定式、
   成本/交期样本有限性判定，溢出 ScenarioError（422）。
   交期 1e308±1e308 此前 inf 钳 0 读达标率 0.3，现拒绝。
4. **方案数/seed 无界**：5000 方案撞 sidecar body 上限
   SidecarUnavailable 冒泡；seed 2^100000 照收。现方案
   ≤64、seed ≤2^63-1，网关模型同界（name ≤128）。
5. **并列最便宜 100/0**：两方案同价 argmin 给首个
   prob_cheapest=1.0、次个 0。现并列均分。
6. **result_to_dict 垃圾原样**：name 容器、NaN/inf 成本、
   prob=5、p10>p90 全进网关 JSON。现结果行判定
   （有限非负、p10≤p50≤p90、概率 [0,1]），垃圾拒绝。

## 登记残留
- 存量坏行不回写（删数据待 Hughes 批）。
- 因果仍只守卫不估效应，DoWhy 等触发位不变；沙盘
  is_world_model=False 不变。
- 成本/交期极端有限大值（不溢出）照常推演，口径不变。

## 未验
CI 终态、全量 conftest（高载 --noconftest 如实标注）、
常驻旧树未含修复、真账号/Windows。
