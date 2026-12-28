# DECISION-CHECK-C 20261227

范围：决策残留 exact/secret/无界与 verdict 对账形状；
decision-check（twin 信封/verdict）、decision-check-b
（intel 信封/verdict）已判定面未重做，探针只临时目录
先实证全中。判定仍归唯一权威
`src/common/decision_value.py`，secret 形委托
`session_value.secret_shaped_text`，TS 核心仍是判定权威。

## 真缺陷与修复

1. **secret/不安全 space 与 kind**：secret 形、bidi、
   surrogate space 照成信封身份，巨空白/填充 strip 无界
   扫描；secret/bidi kind 文本照进 IPC。现原始长度先判、
   secret 与 Cc/Cf/Cs/Zl/Zp 拒绝，kind 垃圾读 other。
2. **params secret 值骑行**：只删 secret 命名键，无辜键下
   secret 形值（嵌套行内）照进 IPC。现清洗后全树扫描，
   任一 secret/不安全字符串整 params fail-closed；
   合法事实（布尔/数字/枚举文）不变。
3. **delete verdict 不对账/别名**：clear_key=True 却有
   kept、未删却 clear、kept 乱序照收，浅拷贝把调用方
   list 别名回 verdict。现 kept 严格递增、clear 只随
   删空、返回独立拷贝。
4. **巨 int 崩 intel verdict**：confidence/weights/age
   为 10**400 时 float() OverflowError 裸崩。现 bit_length
   先判读 None。
5. **intel verdict 编造**：raise source 任意小写/secret
   形照回；score breakdown 与 score 不对账、order 不按
   分数降序照推荐错方案；opportunity stale 与 age
   矛盾照收。现 source 只认适配层真探针集、breakdown
   求和对账（6dp 容差）、order 分数非增、stale 与
   age>30 对账（30.0 边界双读、未来负 age 合法）。
6. **error params 骑行**：decision error parts 的 params
   带 secret 值原样返回。现恒空（与 intel 同口径）。

## 验证

守卫 `tests/test_decision_check_c_20261227.py` 先红 5
后绿 5；窄回归守卫+decision-check a/b 13 passed、
双引擎 decision twin/intel decision 8 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
