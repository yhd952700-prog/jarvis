# CONTEXT-CHECK 2026-12-27

新唯一权威 `src/common/context_value.py`（嵌套清洗委托
`log_value.judged_jsonable`）。范围：请求来源上下文
（`request_context`，origin-check 查的是 HTTP Origin 不是此面）+
个人画像上下文（`personal_context`）；knowledge/budget/memory
既有判定面未重做。探针先实证，守卫
`tests/test_context_check_20261227.py` 先红 6 后绿。

## 真缺陷与修复

1. **IP 掩码假/崩**：容器/int IP 崩 `mask_ip`，
   `999.999.999.999`/`a.b.c.d`/`1.2.3.-4` 掩成假网段进审计。
   现只认真 IPv4（stdlib ipaddress）才掩码，余读空。
2. **来源垃圾骑行审计**：未知 channel、容器 device_id（含
   secret）、5000 字 device 原样进审计 details；垃圾 origin
   对象崩 `origin_details`；垃圾 token 崩 reset。现 channel
   只认 local/lan、device 有界文本、垃圾 origin 读本机默认、
   垃圾 token 不崩。
3. **画像写崩/骑行**：容器 principal/key ProgrammingError，
   空 principal/key 照收，secret dict 值与 10 万字值原样落盘
   并经 `summarize` 骑行进 system prompt，容器兴趣崩、
   10 万字/空兴趣照存。现 principal/key 有界文本拒绝垃圾、
   值有界清洗（secret 键丢弃）、兴趣截断有界。
4. **坏存量行崩整表**：一条坏 JSON 偏好/事实/显示名崩整个
   画像。现坏行跳过、好行保留，不回写。
5. **摘要/建议垃圾**：`max_items` 串崩、负数反向切片，
   suggest 容器 query 崩、空 query 全匹配、limit 串崩。
   现 limit 真 int 钳制、空/垃圾 query 读空、渲染只出判定
   标量/紧凑 JSON 不出容器 repr。
6. **篡改 dataclass 骑行**：Preference/UserProfile 容器字段、
   NaN 时刻、`kernel_synced="false"` 原样 to_dict。现全判定。

## 验证

守卫 6 passed；回归 personal_context 全套同跑 **32 passed**
（`--noconftest` 高载标注，AUDIT_DB_PATH 补 env 后绿，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只跳过不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
