# QUEUE-CHECK 20261228 续批 e

范围：舱壁等待队列残留面——Bulkhead acquire 等待队列
（bulk-check 20261226 明记「queue 公平性口径未动」）。
queue a/b/c/d、dispatch/semaphore/pool 已判定面未重做，
探针只临时目录先实证。

判定扩唯一权威 `src/common/queue_value.py`：FIFO 票据
`fifo_issue/fifo_is_head/fifo_remove/fifo_len/
fifo_queue_or_new` + `judged_queue_active`，不建第二权威；
配置仍归 bulk_value、锁仍归 halt_value。

真缺陷与修复：
1. **乱序入场**：release `notify_all` 后任意等待者偷槽，
   探针入场序 w1,w0,w3,w2,w4。现票据 FIFO，只有队头
   可入场，多槽唤醒后下一队头续入。
2. **插队**：槽刚释放、队头未醒时新调用 fast-path 插队。
   现队列非空绝不 fast-path，新调用排队尾。
3. **摘错票**：入场/超时无条件 `popleft` 摘队头别人的
   条目，超时者条目残留计数。现只摘自己票据。
4. **reset 清票**：reset 清队列让等待者隐形、绕
   max_queue_size 继续收人，且 active 清零而持有者还在
   持有超额放行。现世代 bump，等待者明确拒绝（False），
   持有者槽位保留，指标照重置。
5. **篡改内部**：config max_concurrent=10^9 超额放行、
   =0/max_queue=-2/NaN timeout 照收，`_active="x"`/
   `_queue=None`/`_metrics=None` 崩 acquire/读面。现
   acquire/读面重判定：配置垃圾 ValueError fail-closed，
   active 垃圾读满，queue/metrics 重建；release 不重判
   配置，篡改配置不困死已持槽位。

验证：守卫 `tests/test_queue_check_e_20261228.py` 先红 6
后绿 6；窄回归 queue 五批+bulk 30 passed、resilience
舱壁子集 6 + comprehensive 舱壁 8 passed（`--noconftest`
高载标注，tools-venv + 系统 tenacity 路径追加，终态以
CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。max_queue_size=-1 无限队列与
queue_timeout=None 无限等待为既有文档化契约，未动。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
