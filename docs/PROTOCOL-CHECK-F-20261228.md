# protocol-check-f 2026-12-28

协议残留新形状；protocol 首批/c/e、envelope 已判定面未
重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/protocol_value.py`（命名实体委托 grant 权威、
形状/边缘委托 principal、secret 委托 distill）。24 家嘲讽
按 Hughes 令常开到变态真狠。

真缺陷与修复：

1. legacy 无分号实体（`alice&ampbob`/`alice&copybob`）照作
   method/id 第二身份；现委托 grant `_named_entity_shadow`
   拒绝，裸 &（`AT&T`）保留。
2. 编码重复键（`space%5fid`/`space&#95;id`/
   `space&lowbar;id`/`%2561` 旁裸名）照骑 params/事件作
   第二身份；现键身份先解码（实体/百分/转义，有界三轮）
   再影子折叠判重，孤编码键与裸百分保留。
3. 保留行 Cc 控制符（ESC/BEL/C1 CSI）照骑终端转义注入；
   现整段 Cc 与 Cf 等同剥。
4. NDJSON `splitlines` 在 JSON 字符串内 U+2028/U+0085/VT/FF
   处断帧丢事件；现只按 LF 分帧、CRLF 容忍。
5. 巨整数不计帧文本帽，数千个 2400 位整数先 dumps 数 MB
   才被尺寸拒；现位数计入文本预算判定期拒绝。
6. `rpc.` 保留系统扩展命名空间照作应用 method；现拒绝
   （大小写/全角同判）。

验证：守卫 `tests/test_protocol_check_f_20261228.py` 先红
6 后绿 6 passed；protocol f/e/c/首批 25 passed，acp+
envelope-b+jcode 58 passed（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。params/result/事件正文是载荷
内容，secret/bidi 正文不拒（error message/保留行早已
判定）。部署注意：legacy 实体 method/id、编码重复键、
`rpc.` method 今后拒绝。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 ACP 子进程/jcode
二进制。
