# RECORD-CHECK-C 2026-12-28 记录核查续批 c

范围：记录残留同形/保留占位/joiner/读面键形状。record 首批
（kind 注入/绑参崩/blob 崩/无界）与 b 批（全角影子/secret/隐形/
evil/epoch）不重做；探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/record_value.py`（同形判定委托
`path_value.mixed_homoglyph`，影子折叠委托
`principal_names.shadow_fold_text`），store 只消费。

## 真缺陷与修复
1. **同形第二身份**：西里尔同形 kind/id（如 `spаce_task`、
   `аlice`）与真身份并存。现混合脚本同形拒绝；café/中文/
   纯西里尔合法面保留。
2. **保留占位照骑**：`null`/`none`/`undefined`/`n/a`（含全角/
   大小写）照作 kind/id。现拒绝（与 session 权威同口径）。
3. **joiner 分裂身份**：`chat‍`/`sp‍-abc`/`sp-abc‌` 的 ZWJ/ZWNJ
   后缀/内嵌造第二 token。现 token 内 joiner 拒绝（payload
   正文 joiner 不受影响）。
4. **读面影子键**：同形/填充/joiner 拼写的已知字段键与真字段
   并存、全角未知键重复骑行。现影子键丢弃、影子重复只留一。
5. **读面键无界**：十万字键、secret 形键、5000 键整段骑
   JSON 面。现键长 ≤128、secret 形键丢弃、输出 ≤128 键，
   已知字段先读不被垃圾键洪流挤出。

## 验证
- 守卫 `tests/test_record_check_c_20261228.py` 先红 4 后绿 4。
- 窄回归 record 首批+b+c、member-g、space-c、company-c
  24 passed（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：同形/保留占位/
joiner kind 与 id 今后拒绝，存量此类行读面 kind/id 读 ""。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
