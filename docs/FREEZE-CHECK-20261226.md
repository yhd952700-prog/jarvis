# FREEZE-CHECK 20261226

冻结面核查：`scripts/release/freeze_checks.py`（冻结打包硬门，独立脚本不 import src，判定 helper 为该门唯一权威）+ `src/automation/sessions.py` freeze 残面（estop-check/session-check-b 已覆盖面未重做，探针先实证）。

## 真缺陷与修复
1. **必需导入子串假绿**：`import openai` 子串匹配，注释/字符串/`import openaix` 都算数。现 AST 真导入判定（`_measure_imports`，含 from-import 展开），注释/字符串/形近名不算。
2. **measure 模板崩**：`_MEASURE_CODE=123` 照收、`"100% done"` 展开 TypeError 崩。现非字符串不认、展开失败硬失败 SystemExit；RESULT 非对象/坏 JSON 硬失败；stage 元组只收字符串。
3. **deps 载荷形状崩**：dists 列表、unmapped 含数字崩面。现形状判定，垃圾 FAIL 退出 2。
4. **基线形状**：基线 JSON 非对象崩 `.get`；`module_count=true` 读成 1 与实测 1 相等假绿。现非对象读空、计数只认正整数（`_valid_count`），模块数参数非法硬失败。
5. **payload 签章形状**：签章列表崩、版本数字 1 冒充 "1"、`ui2_files="abc"` 崩。现签章须对象、版本须字符串逐字、指纹/文件数形状判定。
6. **log-leak 假绿/崩**：扫描器退出 0 却报告命中 5 处照样 PASS；输出列表/坏行崩。现形状判定，退出 0 带命中按命中 FAIL。
7. **会话冻结重复计数**：`freeze_all` 对已冻结会话重复计数（estop 报告虚高），已关闭会话 freeze 改写 freeze_reason。现 `freeze()` 只新冻返回 True、已关闭/已冻结不可变，`freeze_all` 只数新冻。

## 验证
守卫先红 7 后绿（见 journal）；`--noconftest` 高载如实标注，终态以 CI 为准。父树同红：automation groundwork estop 一例 sidecar 环境红（stash 父树实证，每次死法不同）。

## 残留
签章缺 ui2_fingerprint 时仍只靠逐文件同源（既有 present-only 口径，未改）；存量坏基线读面清洗不回写。
