# CSRF 核查续批 b（2026-12-28）

范围：CSRF 残留新形状。csrf 首批（无 Origin Referer、
Sec-Fetch same-site/影子、重复 Referer、WS）、origin/cors/
referer/websocket 已判定面未重做。探针只临时目录先实证。
判定仍归唯一权威 `src/common/csrf_value.py`（中继面
`relay_value.origin_is_own`、WS 面 `websocket_value`、
头解析 `http_headers`，不另立副本）。24 家嘲讽按 Hughes
令常开到变态真狠。

## 真缺陷与修复

1. **中继漏读 referrer 拼写**：网关/WS/旧服务 referer-check
   已同判两拼写，中继写闸只读 `referer` 且把 `referrer`
   照转发上游；配对 POST 是中继本地面、没有网关兜底，
   外站 Referrer 照读自家。现 `origin_is_own` 同判
   `referrer_values`，`lan_relay` 传入，`referrer` 上游剥离
   与 `referer` 同口径。
2. **本机会话换令牌漏读跨站信号**：`local_session_allowed`
   只判 Origin，无 Origin + 外站 Referer/Referrer 或
   Sec-Fetch-Site cross/same-site 照换主人令牌（网关写闸
   同口径已拒，本面纵深第二道）。现无 Origin 时委托
   `csrf_write_rejected` 同判，重复 referer/referrer/
   sec-fetch-site 冲突同查。
3. **a2a WS 握手漏读信号**：`_ws_viewer` 只判 Origin 同源，
   无 Origin + 外站 Referer/Sec-Fetch cross-site 照握手。
   现委托 `websocket_handshake_allowed` 唯一权威同判。
4. **旧服务闸畸形头崩面**：手写解包 ASGI 头对，畸形条目
   直接 ValueError 崩 500、头数无界扫描。现头解析/冲突
   委托 `http_headers` 权威（有界、异值冲突 fail-closed、
   同值重复与网关同口径折叠），垃圾 scope 不崩。
5. **非规范安全方法拼写读安全**：`" GET"`/`"get"`/NBSP
   填充此前 strip/upper 后读安全方法、带外站信号照放行，
   下游路由却 exact 匹配。现安全方法只认规范
   GET/HEAD/OPTIONS，非规范拼写按写请求判信号；
   无信号本机客户端不受影响。

## 验证

守卫 `tests/test_csrf_check_b_20261228.py` 先红 5 后绿 5。
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）。

## 部署注意

- 非规范安全方法拼写（小写/填充）带跨站信号今后拒绝；
  规范 GET/HEAD/OPTIONS 与无信号本机客户端不变。
- 中继写请求带外站 `Referrer` 今后拒绝，`referrer` 不再
  转发上游。
- 本机会话无 Origin 带外站 Referer/Referrer/Sec-Fetch
  今后拒绝；同源/无信号不变。
- 旧服务同值重复安全头今后折叠放行（与网关同口径），
  异值冲突仍 400。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。Sec-Fetch-Mode/Dest/User 单独
不能区分同源/跨站，未作判定信号。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号/浏览器。
