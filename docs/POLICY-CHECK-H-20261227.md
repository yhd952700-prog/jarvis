# POLICY-CHECK-H 2026-12-27

范围: policy 残留 exact/secret/无界形状; a-g 已判定面未重做, 探针只临时目录先实证。判定仍归唯一权威 `src/common/policy_value.py`, secret 形委托 `session_value.secret_shaped_text`。

真缺陷与修复:
1. wire_int 上标数字/5000 位数字串裸崩 ValueError, 阿拉伯数字冒充, evil str/int 子类造形, 天文 int 照收。现 exact 类型、ASCII 数字、长度先判、封 1e18; strict_int/pending exact int; strict_bool/judged_policy_int 垃圾 default 不再原样回吐 ("false" 真值)。
2. str_entries/claim_set/scope_set evil list `__iter__` 造 admin、evil str 条目、20 万条无界、secret 形 claim/scope 骑行。现 exact 容器/条目封顶 1000, claim/scope 拒 secret/unsafe; str_entries 保留 secret 值 (scrub 调用方传的正是要擦的值)。
3. text_or_empty/single_line_text/exact_text_or_none evil str 子类、secret/bidi 文本骑行审计/身份、evil cap。现 exact 文本、cap 判定、secret/unsafe 拒绝或读空, single_line 工作量窗口有界。
4. bounded_value_ok evil dict/list 钩子造形、secret 键/值照注册、evil max_string。现 exact 类型、secret/unsafe 拒、cap 判定; mapping_or_empty exact dict (evil get 不再造 admin)。
5. canonical_rel_path evil str replace 造 src/security、secret/bidi 段、20 万字无界; prefix_entries 5 万条无界; path_key evil lower 造 admin。现 exact 有界、secret/unsafe 拒、prefix 封顶 1000。
6. finite_number/judged_policy_usd_text evil float `__float__` 造 999。现 exact 数值类型先判再委托。

验证: 守卫先红 5 后绿 5; 窄回归 policy h/g/f/e/d/c/b2/guards/dot-path 69 passed (--noconftest 高载标注, 终态以 CI 为准); policy b 5 红为稀疏树缺 sidecar, stash 基线同红; ruff F,E9 净; tests 零删除。

残留: 存量坏行读面清洗不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮, 本线未删数据)。未验: CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
