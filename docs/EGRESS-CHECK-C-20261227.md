# EGRESS-CHECK-C 20261227

出口核查续批 c。首批 net_guard assert/resolve/pin/local-target +
ResearchToggle、b 百分号主机/坏端口/classify/allowlist 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威 `src/common/admin_value.py`，
net_guard 消费；discovery 嵌入判定改委托同一权威，不再第二份。

## 真缺陷与修复

1. **嵌入 IPv4 读 B 类**：NAT64（well-known + local-use）/6to4/
   compatible 嵌入元数据/回环/RFC1918 此前 classify 读 B，可信域名
   DNS 翻到嵌入形即放行并 pin。现 `embedded_ipv4_or_none` 唯一判定
   （mapped/6to4/NAT64/compatible），classify/coerce/loopback/RFC1918
   例外全按嵌入地址；NAT64 公网嵌入读 C、CGNAT 嵌入读 B。
2. **畸形/内网主机名走代理跳 DNS**：`example..com`/`-bad-.example.com`/
   `exa_mple.com` 与 `metadata.google.internal`/`instance-data`/
   `foo.local`/单标签内网名 proxied 整层放行。现形状层判标签字符与
   边缘；未被 Owner/调用方显式信任（及本地推理/LAN Ollama 例外）的
   内网名不得借代理跳层。
3. **空 pin 覆盖好 pin**：空地址集照 pin 覆盖已校验 pin，建连查不到
   pin 回落真实 DNS。现空集拒绝 pin；篡改 pin 记录远未来到期
   （永不过期）拒绝、evil int 子类 family 钩子崩拒绝、重复条目去重；
   `_pinned_getaddrinfo` family/port/type/proto exact 判定，
   secret port 不进 sockaddr，服务名 port 合法保留。
4. **影子/拆分 secret 文本**：ZWSP/WJ/CGJ/变体选择符/tag/非字符进
   主机与 label/reason，空格/NBSP 拆分 secret 绕 exact 脱敏进
   allowlist 文件与审计。现隐形影子拒绝（ZWNJ/ZWJ 合法人名、
   emoji 变体选择符正文保留），compact 拼写同判 secret。

## 验证

守卫 `tests/test_egress_check_c_20261227.py` 先红 5 后绿 5 passed；
窄回归 egress 首批/b/c + admin + net_guard_residual 40 passed
（`--noconftest` 高载标注，终态以 CI 为准）；discovery-e/d +
network-c + proxy-b 19 passed / 2 红为 stash 基线同红（router_value
面，与本批无关）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真代理/真网络/真账号。
