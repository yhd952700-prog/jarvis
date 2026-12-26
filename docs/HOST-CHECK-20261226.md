# HOST-CHECK 2026-12-26 主机守卫核查

范围：主机守卫本体判定（HostGuardMiddleware、Host 头解析、白名单条目、trusted hosts 推导、CORS 配置形状）。remote-check-b 已覆盖的裸字符串容器/旗标真值/端口判定、loopback/LAN 地址权威、header-sweep 的畸形 Host 与转发身份头未重做。新唯一权威 `src/common/host_value.py`（白名单条目归一/IP 字面量放行），Host 解析仍归 `common.http_headers.parse_host_header`、IDN 归一归 `common.idna_host`。探针先实证。

## 真缺陷与修复
1. **WS 重复冲突头不查**：HTTP 查重复安全头冲突、WebSocket 不查，`Host: localhost` 在前 + `Host: evil.example` 在后的 WS 握手放行进内层（Starlette Headers.get 先写胜出）。现 HTTP/WS 同口径冲突 fail-closed（WS close 1008），冲突名单含转发身份头与 X-Forwarded-Host/Proto/Port（Docker 网关同源路一并认转发头，不再只认 XFF/Forwarded/身份头）。
2. **白名单条目不归一**：构造只 strip+lower，`LocalHost:8080` / `[::1]:8080` / `localhost.` 配置了却永不命中请求 Host 规范形，`*` / `http://…` 垃圾原样入集冒充已配置。现条目归一归 host_value（与请求面同规范形，封顶 1000），垃圾不入集；`JARVIS_TRUSTED_HOSTS` 裸 `::1` 此前被丢、现可用。
3. **Host 解析不规范化**：`[0:0:…:1]` 不等于 `::1` 白名单、`[::ffff:127.0.0.1]` 与 Origin 的 `::ffff:7f00:1` 两形；`127.1` / `0177.0.0.1` / `0x7f000001` 非规范数字主机照收（解析器口径与白名单口径不一致）；IDN Unicode 主机解析回空、配置静默丢弃。现 IPv6 返回规范压缩形、数字形须规范 IPv4、IDN 归 A-label（下划线内网名保留）。
4. **scope 形状崩守卫**：畸形 headers 对 / method 非字符串裸异常逃逸 500；method 带空白绕过写 Origin 校验；client 字典形状在拒绝日志崩。现头解析走 http_headers 权威畸形 400/1008、method 非字符串/空白带 Origin 按写 fail-closed、client 只认序列首项字符串。
5. **trusted 推导形状**：production 垃圾值（None/0）加 `testserver`，现只有真 False 加；本机 hostname 未归一原样入集，现归一后入集；`HOST=[::]` 时 IP 字面量放行旗标漏开（与通配口径不一致），现同口径。LAN IPv6 同源写请求重拼 Origin 漏方括号恒误杀，现还原。
6. **CORS 配置形状**：allow_origins 非字符串项 str() 化 repr 入名单；allow_methods/headers 与 rate_limit paths 裸字符串逐字拆；max_age 垃圾 int() 崩启动。现只收字符串项、裸串一个条目、max_age 有界判定垃圾回 600。allow_ip_literals 放行 `0.0.0.0`/`[::]`/组播 Host，现未指定/组播不放行。

已查安全未重做：Origin 完整来源精确比对与 yarl 权威、回环同端口/Docker 网关口径、生产 CORS `*` 启动拒绝、TRUSTED_HOSTS 通配滤空。

## 登记残留
- 存量坏配置读面判定不回写清洗（删/改数据待 Hughes 批）。
- LAN/回环同源只认 http（https 同源靠显式 allowed_origins），既有口径未动。
- CI 终态、全量 conftest、常驻旧树、Windows 真机未验。
