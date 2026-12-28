# API-CHECK-B 2026-12-28

范围：接口观察计数残留新形状；api-check 20261226（api_usage
观察计数首批）、server/gateway/router 已判定面不重做。探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/api_usage_value.py`，影子/拆分 secret 委托
`org_value`、Windows 茎委托 `path_value`，不另立副本。
24 家对手嘲讽一直开到他们嘲我们变态真狠，本批还账点：
模板换个拼写就把 secret 写进删除证据账本。

真缺陷与修复：

1. **模板 secret/影子/编码段进证据**：`/v1/auth/sk-<token>`、
   分隔拆分 `s.k-<token>`、PUA/bidi/段首组合标记、
   `%2e%2e` 编码穿越、`CON`/`x:ads`/`x::$DATA`、内部 `//`、
   全角拼写照作模板并被 classify 计入 candidate196。现逐段
   判定拒绝；`{notice_id}`/café/中文/`console` 保留。大小写
   影子 ops 去重保首形，不再两份零调用行。
2. **远未来/影子数字 epoch 读新鲜**：+10 年、`１７００…`
   全角数字、`1e308` 照读，存量未来行 snapshot 不报错、
   observation_days 可负。现 exact 数字或规范 meta 文本
   （`repr(time.time())` 保留）、未来封顶 7 天 skew，垃圾
   fail-closed。
3. **evil 子类崩纯判定**：evil str `strip/upper`、evil int
   比较、evil tuple `__getitem__` 崩 method/count/ops。现
   exact 类型判定；count 巨值拒绝；timeout `-0.0` 归一 `0.0`。
4. **无界迭代先物化后封顶**：ops/routes 对 30 万生成器全
   消费再截。现 islice 有界扫描（ops/routes 100000、
   methods 256）。
5. **db_path secret/影子**：secret 形/PUA 路径照建库。现逐段
   判定拒绝，café 路径保留。

验证：守卫 `tests/test_api_check_b_20261228.py` 先红 6 后绿 6；
窄回归 api_usage observation + api-check 首批 + 本批
28 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：secret/影子/编码模板
今后不计数，未来 epoch 存量行读面 fail-closed。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
