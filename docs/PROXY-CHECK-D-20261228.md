# PROXY-CHECK-D 2026-12-28

代理残留新形状核查。判定仍归唯一权威 `src/common/proxy_value.py`，
不另立副本。proxy 首批/b/c、cert、xff 已判定面未重做，探针只
临时目录先实证全中（httpx 0.29 实测挂载/匹配）。

## 真缺陷与修复

1. **IDNA 崩代理主机**：行首组合标记、64 字标签、超 253 总长、
   IPvFuture `[v1.fe80::]` 照作代理主机，httpx 构建即崩；未编码
   第二 `@` 与坏 `%` 转义的 userinfo 各解析器读法不一。现拒绝；
   café/下划线内网名/`%40` 编码保留。
2. **NO_PROXY 条目崩/永不匹配**：IDN 条目原样交 httpx 崩客户端
   构建，`host:port:port` 崩，端口条目（443/99999/0/080）、
   `*.`/前导点/尾点/zone 形永不匹配绕过静默失效，`**` 无意义。
   现归一：IDN 转 punycode、去端口、去星点尾点 zone、CIDR
   归一网络地址保留（子进程客户端用）、scheme+userinfo 条目
   取主机保绕过本意。
3. **NO_PROXY 数值/IDN 身份**：`2130706433` 与 `127.0.0.1`、
   café 与 punycode 互不认，绕过失效。现 inet_aton 拼写与
   IDN/punycode 一身份。
4. **trusted 两半拼全信任**：`0.0.0.0/1`+`128.0.0.0/1`（或四
   个 /2、IPv6 两半）绕过 /0 拒绝拼回信任所有人，XFF 可伪造。
   现并集覆盖全空间的版本整组丢弃；单半/LAN 信任保留。
5. **数值未指定地址走代理**：`https://0/`、`0x0`、`00`、
   `0.0.0`、`0.`、`127.0.0.1.` 照挂环境代理。现直连。

## 验证

守卫 `tests/test_proxy_check_d_20261228.py` 先红 5 后绿 5；
窄回归 proxy 首批/b/c/d 20 passed，cert 两批+xff+throttle
两批 29 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏配置不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：IDNA 崩形代理主机今后
拒绝（读无代理），NO_PROXY 条目归一后生效面变宽至操作员
本意（去端口保主机绕过），拼全信任的 trusted 配置读不信任。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真代理/真账号。
