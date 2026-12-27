# EVENT-CHECK 20261227

范围：事件残留面——内核 EventBus/Event/Subscription、
signal_envelope 跨进程信封、网关 events 归属/摘要面。
dual-engine event-json-safe/signal-coalesce（TS 判定核心）、
heartbeat stream 判定、queue/push/notify 已覆盖面未重做，
探针先实证。

新唯一权威 `src/common/event_value.py`，kernels/event、
signal_envelope、gateway/events 委托，不建第二权威。

真缺陷与修复：
1. history limit 0/负数返回全量、垃圾崩；max_history 垃圾
   崩/10^12 无界。现 limit 只认真 int 钳 [0,100000] 垃圾读
   0，max_history 垃圾读默认 10000 钳上限；垃圾
   correlation/type/since 过滤读空不崩不全量。
2. 容器归属 str() repr 骑行 space 身份（含 secret）、容器
   type 崩 is_approval、裸串 metadata/tags 崩、垃圾 scope
   读最宽。现 Event 构造+publish 复判清洗，垃圾 scope 读
   L7 最严，归属只认真文本/int。
3. `approval_authority="false"` 真值放行审批事件、
   `active="false"` 照投递、垃圾 scope 崩 matches、垃圾
   space 绑定清洗成 None 会扩宽系统面。现旗标只认真
   True，垃圾绑定/过滤停用订阅，订阅 scope 垃圾读 L0。
4. publish 非 Event/容器 type 半路崩留 seq/history 部分
   状态；subscribe 非 callable/容器 type 假成功或崩。现
   入口判定中性 ValueError，状态不动。
5. cursor 收 `+5`/Unicode 数字；pin 容器 key repr 且槽
   无界；retry 浮点下标崩、bool 冒充。现 cursor 只认
   ASCII 数字，pin 判定+1024 槽封顶，retry 只认真 int。
6. 信封 priority 容器崩 TypeError、correlation 容器骑行、
   NaN/Infinity 载荷照收、source/topic 无界。现
   SignalRejected fail-closed，载荷 allow_nan=False。
7. 网关空主体归属全真（无 principal 事件全可见）、容器
   sub/scope/priority/correlation 以 repr 上屏、sovereign
   真值字符串放行。现归属只认真标签，摘要清洗，
   sovereign 只认真 True。

验证：守卫 tests/test_event_check_20261227.py 先红 7 后绿
7；回归 kernels/event + gateway events surface + tier1-e
notify 43 passed，rakazo signal envelope 4 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真 SSE 长连、
Windows 真机。
