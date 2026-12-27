# RELAY-CHECK-B 2026-12-27

中继残留面续批；首批 relay-check 20261226 已判定面未重做。
判定扩唯一权威 `src/common/relay_value.py`
（`judged_upstream_status`/`clean_health`/`parse_device_cookie`/
`origin_is_own`），lan_relay 本体消费。探针先实证。

## 真缺陷与修复
1. **健康假成功**：上游 503 被中继改报 200，`timestamp=inf`
   发出非法 JSON `Infinity`。现上游状态如实转发（垃圾/1xx
   读 502），状态单行有界、时间戳只认有限数。
2. **首页缓存歧义与 body 脱节**：上游 `Cache-Control: public`
   与中继 `no-store` 双发（令牌页）；首页/健康带 body 的 GET
   未消费 body 也不关连接，残留字节当下一请求。现上游缓存头
   剥掉只发 no-store，未消费 body 一律 Connection: close。
3. **Cookie 歧义**：重复设备 Cookie 先错后对逐条试放行；
   had_cookie 子串匹配把 `xjarvis_relay_device` 算带 Cookie
   误计限流。现精确名、只认一条、重复 fail-closed。
4. **跨站写无 Origin 放行**：Sec-Fetch-Site cross-site/same-site
   或外站 Referer、无 Origin 时照写。现三信号任一跨站即拒，
   同源/无信号（非浏览器）仍放行。
5. **方法与升级假转发**：管理面 PUT/DELETE 等落默认 501 HTML；
   上游 101 被当普通响应分块写回假装升级。现管理面全方法走
   鉴权+404 JSON，中继 TRACE/CONNECT 405，上游 1xx/垃圾
   状态 502 不转发。
6. **篡改形状崩/骑行**：连接表垃圾对象/非集合桶崩
   close_all；撤销名单缓存未来时刻永不失效；status 的
   started_at/lan_port/admin_port 篡改原样骑行。现全判定
   fail-closed，未来缓存重拉。

残留：请求体整段读入封顶 256MB 真流式另批（首批登记）；
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。如实未验：CI 终态、全量 conftest、常驻
旧树、真手机中继、Windows 真机。
