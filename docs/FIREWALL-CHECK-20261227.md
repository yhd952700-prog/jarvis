# FIREWALL-CHECK 2026-12-27

范围：防火残留面——列表查询 parse 错误传播、allow 答复、
监听行/回环判定、网络类别文本、CLI firewall 无效端口、
诊断包 firewall.json 块、双引擎适配信封形状。
desktop-check-c 已判定面（verdict 回填、PS 行清洗、
truthy/category 整数、端口/脚本判定）未重做，探针只
临时目录先实证全中。判定扩唯一权威
`src/common/desktop_value.py`（judged_network_category_text、
judged_allow_answer、judged_listener_rows、
listener_is_loopback；IP 判定委托 stdlib ipaddress），
TS 核心仍是 risk/reason 判定权威，语义未改。

真缺陷与修复：
1. parse 错误被吞：`_query_list` 丢弃 parse err，JSON
   解析失败读成空结果零错误假安心。现 err or parse_err
   传播，errors 如实列出。
2. allow 垃圾读 False：答复 banana/多行/空读成「无放行
   规则」。现只认 exact true/false，垃圾读未知 None +
   中性错误，原文不回吐。
3. 监听行不核：错端口行、垃圾地址照计正在监听；
   127.0.0.2、::ffff:127.0.0.1 误读非回环。现行须
   LocalPort exact 等于目标端口且地址为合法 IP，
   丢弃行如实报错；回环判定走 ipaddress
   （127.0.0.0/8、::1、IPv4-mapped 回环）。
4. 类别文本漏判：` Public ` 带空格读不出公用网络，
   任意/secret 形字符串照回类别。现 strip+大小写
   规范化只认 Public/Private/DomainAuthenticated，
   其余 Unknown。
5. CLI 无效端口 traceback：`_cmd_firewall` 99999/容器
   端口裸崩。现 judged_port 先判，诚实 emit error
   返回 2，不回吐输入。
6. 诊断包防火块崩包：inspect RuntimeError 不在捕获
   元组，base_url 端口垃圾可崩整个诊断包，错误原文
   回吐。现端口先判定、异常全接、错误只留类型名。
7. 适配信封垃圾：envelope 容器 repr 成 space、method
   容器崩、secret params 进 IPC、unwrap 垃圾崩/
   error 原文回吐、transport/sidecar 异常原文骑行、
   sidecar 垃圾 outcome 崩。现 exact 形状判定，
   params 只认 typed facts，错误中性零回吐。

验证：守卫先红 5 后绿 5 passed；窄回归守卫+
desktop-check-c+dual firewall 15 passed、diagnostics
leak/summary 20 passed（--noconftest 高载标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。PowerShell 脚本内
放行规则范围段/协议 Any/Profile 匹配未改（无 Windows
真机不可验，不冒充）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机 PowerShell、真账号。
