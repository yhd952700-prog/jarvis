# egress-check-d 20261227

范围：出口残留 exact/secret/无界/影子/一致性形状；egress 首批
（net_guard assert/resolve/pin/local-target+ResearchToggle）、b
（percent-host/bad-port/classify/allowlist）、c（embedded IPv4/
internal hostname/pin record）已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/admin_value.py`，net_guard 消费。

真缺陷与修复：
1. ISATAP 接口标识嵌入回环读 C 类、SIIT translated 与 Teredo
   （服务器+外部端点）嵌入元数据/私网读 B 类（可信 DNS 可骑行）；
   现 `embedded_ipv4_addresses` 同判，分类按最严一枚，discovery
   经 `embedded_ipv4_or_none` 同源。
2. 组合标记拆分 secret 绕 admin label/reason exact 脱敏、纯组合
   标记/纯标点照作标签；现 NFKC+去标记 compact 同判、须字母数字实质。
3. pin getaddrinfo 拒绝 `socket.SOCK_STREAM`（SocketKind 枚举，
   create_connection 实参）、服务名端口回字符串 sockaddr、evil/天文
   flags 照忽略；现枚举判定、服务名转数值端口、None 端口读 0、
   flags exact 有界。
4. 主机/URL 天文填充先 strip 拷贝扫描、extra_hosts 容器全物化后
   才截断；现原始长度先判、islice 有界迭代。
5. `ftp://` 回环读本地推理、空 userinfo（`https://@host`）走代理
   放行；现 scheme 只认 http/https、netloc 含 @ 即凭据拒绝。

验证：守卫 `tests/test_egress_check_d_20261227.py` 先红 5 后绿 5；
窄回归 egress 首批/b/c/d+admin+net_guard_residual+discovery d/e
53 passed / 2 红（一为 c 批旧字符串端口断言同步数值端口后绿，
一为 discovery-d stash 基线同红），`--noconftest` 高载标注，
终态以 CI 为准；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真代理/网络/账号。
