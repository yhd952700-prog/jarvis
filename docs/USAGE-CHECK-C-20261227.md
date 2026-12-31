# 用量核查续批 c 2026-12-27

范围：用量残留面——`/v1/usage` 汇总呈现适配
（`src/gateway/usage_summary.py` 窗口天数/明细分页/汇总
总量/按模型行，及 analytics/spend-gate/llm-eval 三个
侧视图）。用量账本/BillingEngine（usage-check）、双引擎
usage_report 回填（usage-check-b）、spend/metering 已判定
面未重做，探针只临时目录实证。

真缺陷与修复（判定扩唯一权威 `src/common/usage_value.py`）：
1. 窗口天数 bool/float/负数照读真窗口、huge/container
   裸崩。现只认 exact int 1–365，垃圾中性 ValueError。
2. **篡改明细页无限循环**：裸串 events 逐字拆、
   `has_more="false"` 真值读继续翻页，分页器永不结束；
   非 dict 页裸崩、垃圾行骑行。现页形状全判定
   （has_more 只认真 bool 且为真时行非空、行只认 dict、
   总量封顶），垃圾 fail-closed。
3. 汇总总量原样信任：`cost_complete="false"` 读真、
   NaN/负成本骑行、容器 calls 裸崩、负数/bool token
   照收、裸串 unknown_models 逐字拆、容器
   cost_message/budget_note repr（含 secret）回吐、
   by_model 裸串/垃圾行 500。现总量/成本/完整标志与
   unknown 一致性/消息/按模型行全判定，垃圾中性 502
   零回吐；TS 解码的整数浮点 token 腿保活。
4. 侧视图骑行：analytics 非 dict 裸崩、secret 键/NaN
   原样进响应；spend-gate 异常原文（含 secret）回吐、
   裸串 employees/secret 键骑行；llm-eval secret 键/
   `"false"` total 骑行、非 dict 原样返回。现三视图
   只认真实形状并清洗未知键，垃圾/异常读诚实
   unavailable，异常原文绝不回吐。

验证：守卫先红 4 后绿 4；窄回归守卫+usage-check+
usage-check-b+gateway usage_summary/metrics **48 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
