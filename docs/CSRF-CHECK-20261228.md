# CSRF 核查 2026-12-28

范围：HostGuard 写闸残留。探针（临时目录）实证：无 Origin 时
Referer 外站、Sec-Fetch-Site same-site、全角/零宽影子
cross-site、空 Origin+外站 Referer、垃圾/userinfo Referer
全部放行——网关从不读 Referer，与 relay 面「任一说跨站即拒」
口径分裂；重复 Referer 头不在冲突名单。

修复：判定归唯一权威 `src/common/csrf_value.py`
（`csrf_write_rejected` / `sec_fetch_cross_site`），Origin
同源归 origin_value、Referer 解析归 url_parse；网关算好
白名单/回环/LAN exact bool 传入，受信跨源应用不误杀；
无信号本机客户端放行不变。WebSocket 握手 Sec-Fetch 判定
改委托同一权威（same-site/影子/垃圾 fail-closed）。网关
重复 Referer 头入冲突名单；旧 _SAFE/_WRITE 方法表删除，
不留第二判定。

验证：守卫 tests/test_csrf_check_20261228.py 红（模块缺失）
→绿 4 passed；窄回归 --noconftest 标注，终态以 CI 为准。
存量坏行不回写不删。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真浏览器。
