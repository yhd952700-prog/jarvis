# API-CHECK-C 2026-12-28

范围：接口观察计数残留新形状；api-check 首批/b、openapi/
schema/server/gateway/router 已判定面不重做。探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/api_usage_value.py`，
填充字形委托 `principal_names`、影子/拆分 secret 委托
`org_value`，不另立副本；消费面重复的 caller 类别副本已删，
只认权威 `CALLER_CLASSES`。
24 家对手嘲讽一直开到他们嘲我们变态真狠，本批还账点：
原始 id 段照进删除证据账本、远古起点读成有效零调用门。

真缺陷与修复：

1. **数据段模板进证据**：UUID、邮箱、32+ 长十六进制、
   12+ 长数字段、`users;foo=bar` 矩阵参数照作模板并被
   classify 计入 candidate196。现逐段拒绝；`{notice_id}`/
   café/console/v2 保留。
2. **secret 形 method + 巨 int timeout 崩**：`SK-<token>`
   照作 method 落盘；`timeout=10**400` 在 flush 崩
   OverflowError。现 method 走拆分 secret 判定，timeout
   int 先夹再转 float。
3. **远古 epoch + 零计数行读有效门**：存量起点 `1.0`
   读 observation_days 20816、count=0 行读 called_ops 1
   total 0，legacy gate 仍 valid。现 epoch 下限
   2020-01-01、计数须 >=1，存量坏行读面 fail-closed；
   observation_days 不再为负。
4. **db_path 填充字形/:memory:**：braille blank/Khmer
   填充路径照建库，`:memory:`/`file:` URI 击败持久证据。
   现拒绝，café 路径保留。
5. **evil kind 崩 + 头快照无界物化**：evil str 子类
   `__eq__` 在 record_legacy_space_read 的 try 外崩读路径；
   headers.items() 先 list() 全物化再切 256，巨大/无穷
   迭代挂事件循环。现 kind exact 类型，头快照走权威
   `header_pairs_or_empty` islice 有界。snapshot 账本行
   读取加 LIMIT 封顶，超限 fail-closed 不全物化。

验证：守卫 `tests/test_api_check_c_20261228.py` 先红 6 后绿 6；
窄回归 api-check 首批/b/c + api_usage observation
34 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：数据段模板/secret 形
method 今后不计数，远古起点/零计数存量行读面 fail-closed，
`:memory:` 观察库今后拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
