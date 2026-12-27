# Origin 核查登记（origin-check，2026-12-26）

新唯一权威 `src/common/origin_value.py`（解析归 url_parse/yarl、
回环归 loopback）；cors-check 配置面、host-check Host 白名单面
未重做。探针先实证，守卫 `tests/test_origin_check_20261226.py`
先红 5 后绿。

## 真缺陷与修复

1. **回环判定两份手写**：auth `_loopback_host_value` 与
   owner_data `_is_loopback_client` 各切方括号，
   `[::1]evil` / `[localhost]evil` / `[127.0.0.1]junk`
   读回环（X-Forwarded-For 跳可伪造本机）；owner_data 还把
   合成对端 `testclient` 读本机（auth 明确拒绝）；反之
   `localhost.` / IPv4-mapped 误拒。现两面委托
   `origin_value.loopback_client_value`。
2. **Origin 解析三处同形手写**（main/a2a/auth）：收敛为
   `parse_origin_or_none`，RFC 6454 序列化形，userinfo/
   path（含 yarl 归一的 `/.`）/query/fragment/`null`/
   非 http(s) fail-closed，配置尾随 `/` 兼容保留。
3. **回环 Origin 只认三字面量**：mapped / 127.0.0.2 /
   `localhost.` 同端口同源写被误杀，与 auth 本机会话
   口径分裂。现 `loopback_origin_or_none` 归 loopback 权威。
4. **重定向升级跨端口带凭据**：http→https 只比主机，
   `http://h:8080` → `https://h:8443` 跨源保留凭据、
   `same_origin_only` 放行。现 `urls_same_origin(
   allow_upgrade=True)` 须默认端口对或同端口。
5. **适配器 scheme 形直通**：`_build_url` 只拦 `://`，
   `file:/etc/passwd` / `ftp:evil` / `http:evil` 经
   urljoin 原样返回，带凭据请求打非 http(s) 目标。
   现拼接结果须与 base 同源。
6. **写守卫未知方法/跨站无 Origin**：未知/垃圾方法带
   跨站 Origin 不校验直达内层；无 Origin 但
   `Sec-Fetch-Site: cross-site` 不拦。现已知安全方法
   （GET/HEAD/OPTIONS）外一律校验，sec-fetch-site 入
   重复头冲突名单。

## 残留

- 存量坏配置读面丢弃不回写（删数据待 Hughes 批）。
- CORS 配置面（cors_value，默认端口省略形）与请求面
  （origin_value，缺省端口显式化）口径不同、刻意不合并。
- https 回环 Origin 写请求仍不放行（既有口径未动）。

未验：CI 终态、全量 conftest、常驻旧树、真浏览器。
