# CORS-CHECK 2026-12-26

新唯一判定权威 `src/common/cors_value.py`（origin 解析归
`url_parse`、回环归 `loopback`、旗标归 `bool_value`，未重做；
host-check 已覆盖容器形状/max_age/Host 白名单）。

真缺陷与修复（探针先实证）：
1. 非浏览器序列化形 origin（`https://EXAMPLE.com:443/`、IDN
   Unicode、IPv6 长形）原样进 Starlette 字面比对，配置了却
   永不命中浏览器 Origin，写守卫规范化放行与 CORS 预检拒绝
   口径分裂。现归一 `scheme://host[:非默认端口]`、去重封顶 100。
2. `null` 入名单：沙箱 iframe/file:// 不透明来源带凭据可读
   响应（Starlette 实测 ACAO null + credentials true）。
   path/query/fragment/userinfo/非 http(s) 同不入名单。
3. `*` 只在 production 启动拒绝；非生产（含 APP_ENV 未设默认
   development）Starlette 反射任意 Origin 带凭据。现通配永不
   入名单，非生产丢弃记警告（回落 localhost 开发名单），
   production 保留标记维持启动拒绝口径。
4. `allow_methods/allow_headers=["*"]` 反射任意方法/请求头；
   小写 `get` 预检永不命中；CRLF 垃圾进响应头拼接。现只收
   HTTP token（methods 大写归一、headers 大小写去重、封顶）。
5. `enabled/allow_credentials` 显式垃圾值经 parse_bool 默认
   True 读开启。现缺席读默认、垃圾 fail-closed 关。
6. 生产回环过滤只认 localhost/127.0.0.1/::1 三字面量，
   mapped `::ffff:7f00:1`、127.0.0.2 残留并进 trusted_hosts。
   现走 loopback 唯一权威同滤。

已查安全未重做：预检 Vary/Private-Network 由 Starlette 处理
（allow_private_network 默认关）、expose_headers 固定两项、
写 Origin 精确比对归 HostGuard、max_age 形状 host-check 已判。

登记残留：存量坏配置读面丢弃不回写；allow_origin_regex 未
配置面不引入。未验：CI 终态、全量 conftest、常驻旧树、真浏览器。
