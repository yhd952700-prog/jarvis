# EGRESS-CHECK 20261227
范围: 出站残留面 net_guard assert/resolve/pin/local-target/request_uses_proxy + ResearchToggle; registry-f/preview/admin allowlist/proxy 已判定未重做. 探针临时目录假 DNS 先实证.
判定唯一权威 src/common/admin_value.py (url/context/permit/credential/pin/info 形状), exact str 钩子不跑.
真缺陷:
1. allow_loopback/allow_private_service="false"/1 真值放行回环非推理端口与 LAN Ollama RFC1918. 现 permit 只有真 True; has_credential 垃圾 fail-closed 读带凭据.
2. container/int/evil base_url 崩且 secret 外抛; container/newline context secret repr 进错误与日志. 现 URL/context 判定中性拒绝零回吐, exact 空/None 既有 no-op.
3. local-target container 崩; foo.localhost/数字回环 2130706433 不认回环, request_uses_proxy 读走代理跳 DNS 层. 现判定 + *.localhost + literal_ip 数字形.
4. pin 垃圾地址崩、container host repr 作 pin 键、篡改 pin 记录崩 live 读. 现地址/host/记录全判定, 垃圾不 pin 读 None.
5. getaddrinfo 垃圾 infos IndexError、空 infos 假放行. 现 infos 判定, 垃圾/空 address_invalid fail-closed.
6. ResearchToggle enabled=1/"yes"/"on" pydantic 强转开启联网检索. 现 StrictBool 只认 JSON true/false.
验证: 守卫先红6后绿6; 窄回归 egress+admin+net_guard_residual+guarded_pinning+research_toggle+egress_registry+registry-f 56 passed/3 红缺 openai stash 对照同红 (--noconftest 高载标注); ruff F,E9 净.
残留: 存量坏行不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮). 未验 CI 终态/全量 conftest/常驻旧树/Windows/真网络账号.
