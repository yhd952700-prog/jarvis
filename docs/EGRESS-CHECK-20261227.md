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

## 续批 b
范围: 出站残留面 percent-host/坏端口/classify/白名单条目与文件; 首批 net_guard 本体、network/proxy/lan/redirect/rss 已判定未重做. 探针临时目录先实证全中.
判定扩唯一权威 src/common/admin_value.py (judged_address/percent_host/port_shape, admin_text bidi+secret 形委托 redaction, 严格 JSON 委托 atomic_value).
真缺陷:
1. 百分号编码主机 %31%32%37.0.0.1 / 127.0.0.1%09 非字面量, 走代理跳 DNS 层放行, 代理解码直连回环. 现形状层拒百分号主机, request_uses_proxy 读不走代理.
2. 坏端口 :99999/:443abc/:0 走代理跳过端口读取放行. 现形状层判定书面端口 1..65535.
3. classify_address 垃圾/evil 子类崩且回吐 property 异常. 现 exact 地址判定, 垃圾读 A/invalid fail-closed.
4. 白名单条目 evil dict/str 崩回吐, secret 形/bidi label/reason 照进文件与审计, _entry_expired evil dict 崩. 现 exact dict/str + admin_text 判定.
5. 白名单文件重复 JSON 键 last-wins 翻 entries/host. 现严格 JSON 重复键/NaN 拒, 空名单 fail-closed.
验证: 守卫先红5后绿5; 窄回归 egress b+首批+admin+net_guard_residual 35 passed (--noconftest 高载标注, 终态 CI); ruff F,E9 净.
残留: 存量坏行不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮). 未验 CI 终态/全量 conftest/常驻旧树/Windows/真代理网络账号.
