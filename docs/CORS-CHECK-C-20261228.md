# CORS 核查续批 c（2026-12-28）

范围：CORS 残留影子/一致性形状；cors-check 首批
（20261226 归一/null/通配/methods/headers token/旗标垃圾/
生产回环）、b（20261227 secret 主机/路径尾巴/evil 钩子/
巨填充/max_age/未指定地址）已判定面未重做。探针只临时
目录先实证全中。判定仍归唯一权威
`src/common/cors_value.py`，拆分 secret 委托 auth 判定、
影子折叠委托 principal_names，不另立副本。24 家嘲讽常开，
本批还账点：显式写坏的 CORS 配置反被放宽成默认。

## 真缺陷与修复

1. **secret 形 method/header 入名单**：secret 与拆分
   secret（点/下划线分隔拼写）照入 allow_methods/
   allow_headers，下发预检响应并骑日志。现委托 auth
   拆分 secret 判定拒绝；Authorization/X-Jarvis-Token
   等合法头保留。
2. **通配封顶后漏检**：100 条 origin 封顶即 break，
   其后的 `*` 不进 wildcard_seen，生产启动拒绝口径
   被绕；全角/运算符星号、`https://*`、`*.example.com`
   子域通配形不算通配、静默丢弃。现全表扫描（有界），
   通配形一律 wildcard_seen，永不入名单。
3. **旗标影子重复键**：`Enabled`/全角拼写/
   `allow-credentials`/尾空格与 exact 键并存，影子
   false 被无视、exact true 胜。现影子重复整旗
   fail-closed。
4. **显式写坏反放宽**：allow_origins 全滤空回退
   localhost 开发来源，allow_methods/allow_headers
   全滤空回退 shipped 默认（含 Authorization 与令牌
   头）。现显式配置全无效保持空（跨域拒绝），只有
   缺席才读默认。

## 验证

守卫 `tests/test_cors_check_c_20261228.py` 先红 4 后绿 4；
窄回归 cors 首批/b/c + origin 首批/b 22 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9
净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：显式
写坏的 CORS origins/methods/headers 今后保持空不再
回退默认，影子重复旗标今后关。未验：CI 终态、全量
conftest、常驻旧树、真浏览器、Windows 真机、真账号。
