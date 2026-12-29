# CORS 核查续批 f（2026-12-28）

范围：CORS 残留新形状；cors 首批/b/c/d/e、origin
首批/b/c/e、csrf a/b、websocket、referer 已判定面未
重做。探针只临时目录先实证全中。判定仍归唯一权威
`src/common/cors_value.py`。24 家嘲讽常开到变态真狠，
本批还账点：max_age 崩面、编码通配漏检、垃圾判定行
藏真条目。

## 真缺陷与修复

1. **max_age 分数字符崩面**：`½`/`⅓`/`¼` 是 No 类
   无 digit 值，`unicodedata.digit` 抛 ValueError 崩
   配置加载。现安全折叠读默认。显式零形 `000`/`+0`/
   `-0`/`00.0`/换行与不可见填充/`Decimal(0)`/
   `Fraction(0)` 此前读默认 600 放宽预检缓存，现读 0；
   负数/分数垃圾仍读默认（b/e 口径保留）。
2. **编码/星形通配漏检**：`%2a`/`%252a`/`&#42;`/
   `&ast;`/`\u002a`/`https://%2a.example.com` 与
   `⁎`/`✳`/`✴`/`❋`/`⁂` 不算 wildcard_seen，生产
   启动拒绝被绕、静默丢弃。现解码副本与星形字符同判
   通配意图，env 编码通配生产仍被看见。
3. **legacy 无分号实体影子键不认**：
   `allow&lowbarorigins`/`max&lowbarage`/
   `allow&lowbarcredentials` 权威 entry/flag 判定不认
   （unknown 整节关只在 main）。现分隔实体名序列同判
   影子拼写。
4. **百分编码 token 照入名单**：`G%45T`/`X-%41`
   method/header 照入名单永不命中浏览器预检、骑预检
   响应。现含 `%` 的 token 拒绝，M-SEARCH/
   X-Custom_Thing 保留。
5. **垃圾判定行藏真条目**：10001 条无效 origin
   （空标签/坏端口/path/userinfo/secret 主机）吃光
   判定帽藏真 origin；secret 形 method/header 垃圾
   同藏 GET/Authorization。现 origin 廉价预筛（完整
   判定仍归 origin_value）、method/header secret 先判，
   垃圾不吃判定帽。

## 验证

守卫 `tests/test_cors_check_f_20261228.py` 先红 5 后绿
5；窄回归 cors 首批/b/c/d/e/f + origin 首批/b/c/e +
csrf a/b + websocket + referer **60 passed / 1 红**
（csrf-b 稀疏树缺 `scripts/ops/lan_relay.py` 基线，
与本批无关；`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑
如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：
编码/星形通配 origin 今后生产启动拒绝；含 `%` 的
method/header 名今后拒绝；legacy 实体影子键今后
fail-closed。未验：CI 终态、全量 conftest、常驻
旧树、真浏览器、Windows 真机、真账号。
