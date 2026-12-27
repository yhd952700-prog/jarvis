# PROFILE-CHECK 2026-12-27 画像核查续批登记

范围：用户画像 HTTP 面（gateway/profile）+ personal_context
pending/delete/clear/stats 残留；Bot 档案（profile-sweep/check）、
头像（avatar-check）、个人画像存储判定（context-check）已覆盖
不重做。判定委托既有唯一权威 `context_value`
（judged_text_or_none/MAX_*_CHARS）与 `ratio_value.unit_ratio`，
不新建第二权威。探针先实证，守卫
`tests/test_profile_check_20261227.py` 先红 6 后绿 6。

## 真缺陷与修复
1. **容器 key str() 化落盘**：preference/fact 的 key 是容器时
   网关 `str()` 化，`{'api_key': 'SECRET'}` repr 成 key 存进
   画像并回吐 written。现写前全字段判定，容器/垃圾 key 中性
   422 零写入、不回吐。
2. **存储 ValueError 变 500**：display_name 超界、interest
   空白、fact key 超界、relationship 空 relation、confidence
   垃圾此前未捕获（或部分写入后抛）。现全字段写前判定
   （confidence 走 unit_ratio），存储 ValueError 统一中性 422。
3. **空/无 key 条目假成功**：`preference={}`、无 key、空 fact
   key、空 who 此前静默跳过回 200 written=[]。现 present 但
   无效即 422。
4. **written 标签无界回吐**：10 万字 interest 原样进响应
   written（存储只截 512）。现标签用判定后有界文本。
5. **坏 pending 行先消费后判**：value_json 坏行 approve 时
   先标 approved 再读 None，事实没记、pending 没了、回执说
   不存在。现先验 id/key/value 再消费，坏行留 pending 不回写。
6. **垃圾 delete/pending id 崩**：容器 key 崩 sqlite 绑定、
   超长 delete key 原样回吐。现存储判定读 False/None，网关
   delete key 判定 422，pending id 判定读不存在。
   clear/stats/list_pending 主体垃圾同口径判定不崩。

## 验证
守卫 6 passed；回归 profile+context+personal_context
**38 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只跳过不回写（Hughes 已批删坏行，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机。
