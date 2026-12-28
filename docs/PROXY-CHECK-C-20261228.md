# PROXY-CHECK-C 2026-12-28

代理残留影子形状核查。判定仍归唯一权威 `src/common/proxy_value.py`，
同形判定委托 `path_value.mixed_homoglyph`、保留段委托
`path_value._RESERVED_STEMS`，不另立副本。proxy 首批/b、cert
已判定面未重做，探针只临时目录先实证全中。

## 真缺陷与修复

1. **数值 IP 影子主机**：`0x7f000001` / `2130706433` /
   `0177.0.0.1` / `127.1` 照作代理主机——解析器读成 IP，
   身份检查读成名字。现非规范数值拼写拒绝，规范点分四段保留。
2. **同形/全角/隐形主机**：西里尔同形、全角主机（httpx IDNA
   崩）、包围标记（U+20D0–20F0/FE20–FE2F/Me）、变体选择符、
   私用区/未分配码点照骑主机与用户名。现拒绝；café/中文保留。
3. **保留占位/设备标签主机**：`null`/`none`/`undefined`/
   `CON` 照作代理主机。现拒绝，`localhost` 保留。
4. **NO_PROXY 全角失配+整表作废**：全角条目不匹配主机且原样
   交 httpx 崩客户端构建；一条垃圾条目作废整表绕过。现全角
   折叠一身份、逐条隔离、同形条目丢弃（是另一域名）。
5. **scheme/path 绕过条目静默失效**：`http://foo.com` /
   `bar.com/path` 在 httpx 挂成永不匹配的模式。现改写为
   操作员本意的主机，CIDR 条目保留。
6. **`*.localhost` 走代理**：RFC 6761 回环名照挂环境代理。
   现直连。

## 验证

守卫 `tests/test_proxy_check_c_20261228.py` 先红 4 后绿 4；
窄回归 proxy 首批/b/c + cert + xff 27 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏配置不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：数值/同形/全角代理
主机今后拒绝（读无代理），NO_PROXY 全角条目折叠生效。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真代理/真账号。
