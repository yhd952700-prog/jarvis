# REDIRECT-CHECK-D 2026-12-28

重定向核查续批 d（探针只临时目录先实证，判定仍归唯一权威
`src/common/redirect_guard.py`，urllib/httpx 两面同判，
不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 跨源照带 Origin/Host：目标误认原源（CSRF 白名单绕过面）、
   虚拟主机混淆。现入原源头表跨源剥，同源保留。
2. 跨源照带 Forwarded/X-Forwarded-Host/For/Proto/Port、
   X-Real-IP、Via：转发身份冒充，目标若信 XFF 即被骗。
   现跨源剥。
3. 跨源照带逐跳头 Connection/Proxy-Connection/TE/Trailer/
   Transfer-Encoding/Upgrade/Keep-Alive：属原连接，照带可
   干扰目标代理判定。现跨源剥。
4. 凭据头词表漏 pass/sig/cred/authenticate 段：X-Pass、
   X-Login-Pass、X-Sig、X-Cred、Www-Authenticate 跨源照带。
   现入段表；复数归一不再剥 ss 结尾（pass 不变 pas）。
   X-Signing/X-Signal 仍非凭据（既有口径保留）。
5. urllib 面降级判定未传 has_body：307/308 带 body 降级
   https->http 不按契约拒绝（httpx 面早已传）。现同传。

## 验证
守卫 tests/test_redirect_check_d_20261228.py 先红 3 后绿 4；
窄回归 redirect d/c/b/sweep + guard-check 22 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署
存量坏行不回写不删。部署注意：跨源重定向今后剥
Origin/Host/转发/逐跳头，依赖照带这些头的厂商跳转需改
同源或显式重发。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真平台重定向。
