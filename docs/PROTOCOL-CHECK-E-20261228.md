# 协议核查续批 e 登记（2026-12-28）

范围：协议残留新形状；首批、c 批（影子信封/method/id 标签/
NDJSON 有界）、envelope-check 已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威
`src/common/protocol_value.py`，形状/边缘委托
`principal_names`、secret 形委托 `distill_value.secret_shaped`、
保留行脱敏委托 `redaction.redact_text`，不另立副本。24 家
嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：

1. **未知字段第二载荷**：信封未知字段与 error 未知字段照骑
   （含 secret 形值）。现信封只认六字段、error 只认
   code/message/data，未知字段整帧拒绝。
2. **null id 假成功**：null id result 照收（匹配不到任何
   请求）、null id 请求照收。现 null id 只许 error（解析
   失败），通知仍省略 id，null result 配真 id 保留。
3. **method/id 边缘/编码/注入第二身份**：`.ping`/`(ping)`/
   `ping;rm`/`../ping`/`%70ing`/`&#112;ing`/`ping:ads.txt`/
   `conin$`/`session//prompt` 与 id 同病照作第二身份。现
   委托 principal 形状+边缘判定加注入字符拒绝；
   `session/prompt`/`fs/read_text_file`/`café` 保留。
4. **隐形键+巨文本**：PUA/未分配键 `a<PUA>` 与 `a` 并存；
   5MB 字符串参数判定照收、encode 巨 dumps 后才拒。现
   Co/Cn 键拒绝，帧总文本字符有界（1M）判定即拒。
5. **evil bytes 钩子崩**：evil bytes/bytearray 子类
   `__len__` 钩子崩 decode。现 exact 类型才过。
6. **NDJSON 空白/垃圾前缀**：空白行不计扫描帽无界扫；
   垃圾前缀吃光扫描帽藏掉后真事件；保留行拆分/编码
   secret 照骑。现有界扫描 100000 行含空白、判定事件
   收集至帽、超限诚实截断标记，保留行 secret 形整行
   打码（`100% coverage` 散文保留）。
7. **error message 照骑**：控制符/终端转义/PUA/明文拆分
   secret 照进展示文本。现拒绝（换行/制表保留）。

验证：守卫 `tests/test_protocol_check_e_20261228.py` 先红 7
后绿 7 passed；窄回归 protocol e/c/首批+acp+jcode+envelope
76 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：未知信封/error 字段今后
拒绝，null id 只许 error，边缘/编码/注入 method/id 拒绝，
NDJSON 扫描超 100000 行截断标记。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 ACP 子进程/jcode
二进制。
