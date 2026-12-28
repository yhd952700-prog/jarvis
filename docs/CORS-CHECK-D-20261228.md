# CORS 核查续批 d（2026-12-28）

范围：CORS 残留影子/一致性新形状；cors 首批/b/c、
origin 首批/b/c、csrf、websocket、referer 已判定面未
重做。探针只临时目录先实证全中。判定仍归唯一权威
`src/common/cors_value.py`，影子键委托 catalog
squashed-key 权威、secret 委托 discovery 权威，main
只消费 explicit 判定。24 家嘲讽常开到变态真狠，本批
还账点：影子配置键显式限制反被放宽成默认。

## 真缺陷与修复

1. **exact bool 旗标靠 TS 核**：`enabled: true` 路由
   bool 核判定，核不可用时反读关、缺席却读默认开。
   现 exact bool 是 typed fact 直接读，字符串垃圾仍
   fail-closed；camel 影子旗标（allowCredentials）
   与 exact 并存同口径关。
2. **影子配置键/节被无视放宽**：allow-origins/
   allowMethods/allow_headers 尾空格/max-age 与影子
   CORS/Server 节的显式限制被无视，回退 localhost
   来源、默认方法、令牌头、max_age 600；exact+影子
   冲突影子限制同样被无视。现 `cors_config_entry`
   判定 explicit，影子/冲突 fail-closed 空名单、
   max_age 0，影子节整段 explicit-empty 关。
3. **星号形与垃圾前缀藏通配**：`**`、`*://host`、
   `https://*example.com`、exam*ple 不算 wildcard_seen，
   生产启动拒绝被绕；1000 条垃圾前缀藏掉其后的 `*`
   与真 origin/method/header（string_items 1000 封顶）。
   现任一星号拼写即通配意图，扫描封顶 10000 收集
   判定上限，env origins 切分同扩 10000。
4. **编码拆分 secret 头入名单**：百分编码拼写
   `%73k-…` 照入 allow_headers 下发预检响应。现
   secret 判定委托 discovery 权威（exact+拆分+解码
   副本）。
5. **边缘标点/影子空白 token**：`.GET`/`-POST`/`PUT.`/
   `.Authorization` 照入名单永不命中，影子空白填充
   被 Python strip 吞掉照收。现只剥 OWS，token 首尾
   须字母数字、无 `..`；M-SEARCH/X-Custom 保留。
   main origins 条目同改只剥 OWS，影子填充到达
   origin 权威不被吞。
6. **max_age 影子零**：全角０显式零读默认 600 放宽
   预检缓存。现影子数字折叠判定，非规范拼写
   （+600/0600/6_00）不猜读默认。

## 验证

守卫 `tests/test_cors_check_d_20261228.py` 先红 6 后绿
6；窄回归 cors 首批/b/c/d + origin 首批/b/c + csrf +
websocket + referer **43 passed**（`--noconftest` 高载
标注，终态以 CI 为准；origin-c 记录的 cors 旗标 4 红
随 exact bool 修复清零）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：影子
allow-*/max-age 键与影子 CORS/Server 节今后
fail-closed 空/关，须改 exact 拼写；任一星号 origin
今后生产启动拒绝；边缘标点 method/header 今后拒绝。
未验：CI 终态、全量 conftest、常驻旧树、真浏览器、
Windows 真机、真账号。
