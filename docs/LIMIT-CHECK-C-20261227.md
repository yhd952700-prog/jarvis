# LIMIT-CHECK-C 20261227 限额核查续批 c

范围：load_shed / http_limits 限额残留面；key-limit store、spend verdict、
ratelimit/throttle 已判定面未重做。探针只临时目录先实证。判定唯一权威
`src/common/gateway_value.py`（exact 类型 + `limit_or_default`）。

## 真缺陷与修复
1. **queue cap 0 永久 shed**：`max_queue_depth=0` 时深度 0 也超阈且永不恢复。
   现 0 关闭该信号（与 rss 口径一致）。
2. **篡改 shedder 属性**：`enabled="false"` 读开、容器 cap 崩比较、status
   回吐容器 secret。现配置/状态每次使用时判定，status 只回判定值。
3. **分类前缀无边界**：`/v1/chatroom` 被当聊天降载。现前缀须整段匹配。
4. **信号函数锁内调用死锁**：queue/rss fn 重入 set_in_flight 死锁。
   现信号锁外读、判定锁内落。
5. **篡改 body limit 崩**：`max_body_bytes="false"`/容器在比较处 TypeError。
   现使用时 `limit_or_default` 判定，垃圾读出厂默认，0 仍为不限。
6. **JSON guard 预置旗标绕过 + 非标准 JSON**：scope 预置
   `jarvis_json_guard_done=True` 跳过深嵌套守卫；NaN/Infinity/重复键
   照过 guard 与下游看到不同 body。现不可伪造令牌对象 + 严格解析
   （重复键/NaN/Infinity 400）。

## 验证
守卫先红 6 后绿 6；窄回归 load_shed+gateway-check 三批+middleware+本守卫
60 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
