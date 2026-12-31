# 协议核查登记（2026-12-27）

范围：协议残留面 ACP JSON-RPC stdio 帧编解码 + jcode NDJSON
事件解析/成败判定/argv 形状；双引擎 protocol/client 已覆盖面
（DUAL-ENGINE-CHECK）未重做，TS 判定核心不动。探针先实证。

真缺陷与修复（新唯一权威 `src/common/protocol_value.py`，
acp_driver/jcode_tool 委托）：

1. ACP encode 无大小上限（2MB 帧照出、peer 必拒）、孤代理
   UnicodeEncodeError 裸崩、无 jsonrpc/method 容器照编码、
   嵌套 int/bool 键静默碰撞改名。现信封判定+1MB 上限，
   垃圾 ValueError 不回吐。
2. ACP decode 垃圾信封照收：method 数字/id 容器、result 与
   error 并存、error 裸串、params 标量、重复键后者胜、
   id=true。现 JSON-RPC 2.0 信封判定（请求/通知/响应三形），
   重复键与 NaN/Infinity 常量拒绝。
3. 深嵌套帧 decode/NDJSON RecursionError 裸崩。现深度/节点
   有界判定，垃圾读 None/unparsed 不崩。
4. NDJSON 非 dict JSON（数字/串/数组）冒充事件、超大行无界
   保留。现只收 dict 事件，其余诚实进 unparsed 有界截断。
5. judge_outcome 容器 message 以 repr 骑行（含敏感字段）、
   裸串/dict events 假成功、stderr 容器崩、rc bool/字符串
   读退出码。现全判定 fail-closed，错误文案只认真文本。
6. build_argv provider=None/prompt 容器/binary 容器照进 argv
   待子进程崩，json_events="false" 真值开 ndjson。现入口
   判定，只有真 True 开 ndjson。

验证：守卫先红 5 后绿 7 passed；回归 acp+jcode+session-b2
+守卫 66 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真 ACP 子进程（开关关）、真 jcode
二进制、Windows 真机。
