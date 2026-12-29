# CORS 核查续批 e（2026-12-28）

范围：CORS 残留新形状；cors 首批/b/c/d、origin
首批/b/c、csrf、websocket、referer 已判定面未重做。
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/cors_value.py`（影子键委托 catalog
squashed-key 权威、secret 委托 discovery 权威），main
只消费 explicit 判定。24 家嘲讽常开到变态真狠，本批
还账点：编码影子键与垃圾前缀藏通配。

## 真缺陷与修复

1. **编码影子键被无视**：`allow&#95;origins`、
   `allow%5forigins`、`en&#97;bled: false`（exact true
   旁）、编码 `c&#111;rs`/`s&#101;rver` 节此前全读
   不存在，显式限制回退 localhost/令牌头/凭据开。
   现影子判定对实体/百分/转义解码副本同判。
2. **超长/垃圾藏影子键**：`allow___…___origins`
   （>128 字符）被长度跳过，10001 条垃圾键前缀吃光
   扫描封顶藏掉影子键。现全键扫描、超长键判骨架、
   编码超长键 fail-closed。
3. **垃圾前缀藏通配与真条目**：10001 条垃圾 origin
   后的 `*`/`＊` 不算 wildcard_seen，生产启动拒绝
   被绕；真 origin/method/header 同被藏。现通配廉价
   子串全扫，垃圾行（无 `://`/非 token 形）不吃判定
   帽、重复行去重；env origins 切分去帽同修。
4. **显式坏节/未知键回退默认全开**：`cors: false`、
   `cors: "disabled"`、`server: false` 与 cors 节内
   未知键（`allow_origin`/`allow_credential` 单数）
   此前被无视，回退 enabled/localhost/令牌头/凭据
   开。现显式非 dict 节与未知键整节 fail-closed；
   合法 exact 配置与 server 其他键保留。
5. **max_age 显式零形读默认**：`false`、`0.0`、
   `"0.0"`、`&#48;`、上标 `⁰` 此前读默认 600 放宽
   预检缓存。现 typed/编码零读 0，整数浮点同数；
   `true`/分数/非规范拼写仍读默认（b/d 口径保留）。

## 验证

守卫 `tests/test_cors_check_e_20261228.py` 先红 5 后绿
5；窄回归 cors 首批/b/c/d/e + origin 首批/b/c +
csrf + websocket + referer **48 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：
编码/超长影子键、显式非 dict server/cors 节、cors
节未知键今后整节关，须改 exact 拼写/删未知键；
任一位置的星号 origin 今后生产启动拒绝。未验：CI
终态、全量 conftest、常驻旧树、真浏览器、Windows
真机、真账号。
