# REFERER-CHECK 2026-12-28

来源页（Referer）残留核查。csrf/origin-b/cors-c 已判定面不重做
（https 同主机同端口 Referer 放行已判定保留）。

## 真缺陷（探针只临时目录先实证）

1. WS 握手不读 Referer：无 Origin + 外站 Referer 照握手，
   HTTP 写却拒绝，两面分裂。
2. 影子空信号读缺席：NBSP/表意空格/图空格 Referer/Origin/
   Sec-Fetch-Site 读不在场（BOM/ZWSP 却拒绝），relay 同病。
3. 同源 Referer 路径/查询骑 Cf、secret、分隔拆分 secret
   （`s.k-`）照放行——只判主机 secret；csrf 面另写一份
   Referer 解析与 origin 权威分裂。
4. 网关重复头冲突名单只有 `referer`，`referrer` 拼写不查
   不判（redirect_guard 早已两拼写同剥）。

## 修复（唯一权威，不另立副本）

- `origin_value.referer_same_origin_as_host` 为 Referer 解析
  唯一权威：影子空/Cf/Cs/Co/Cn/Zl/Zp/非 ASCII 空格、
  secret（contains_secret + auth 分隔拆分判定委托）、
  userinfo/fragment 一律不读同源；café/中文路径保留。
  `http_same_origin_as_host(allow_path=True)` 与 csrf 面
  删重复解析改委托。
- csrf/WS 两拼写同判；WS 握手新增 referer/referrer 信号，
  网关 HTTP/WS 均传入，冲突名单补 `referrer`。
- Sec-Fetch 影子空 fail-closed；relay Sec-Fetch 改委托
  csrf 权威，`_one_header` 只剥 OWS。

## 验证

守卫 `tests/test_referer_check_20261228.py` 先红 4 后绿 4；
窄回归 referer+csrf+origin 首批/b+websocket+cors-c+relay-c
33 passed（`--noconftest`，补稀疏树缺失 error_types/
lan_relay 后全绿，高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

存量坏行不回写不删。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真浏览器/真账号。24 家嘲讽按 Hughes 令一直开，
直到他们嘲我们变态真狠。
