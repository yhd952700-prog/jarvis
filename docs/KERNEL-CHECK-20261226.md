# KERNEL-CHECK 20261226 内核核查残留面

判定归新唯一权威 `src/common/kernel_value.py`。policy/audit/
identity 等内核已覆盖面不重做，本批查生命周期门禁
（`src/kernels/_base.py`）、注册表 lookup/snapshot/drive/gap
（`src/kernels/_registry.py`）、网关内核驱动
（`src/gateway/kernels.py`）残留形状。探针先实证。

真缺陷与修复：
1. **字符串 paused/stopped 照开门**：lifecycle 变异成
   `"paused"`/`"stopped"` 时 `is_servable` 读 True，security/
   policy/event/network 门禁 fail-open。现字符串归一同枚举关门，
   ready/uninitialized/initializing 照开，缺失/None 保持既有
   UNINITIALIZED 放行语义，垃圾 lifecycle（容器/数字/未知词/
   属性爆炸）关门不崩。
2. **pause/resume 字符串状态误拒/垃圾崩面**：现按判定状态探针
   喂 TS 核心（合法集/is_paused），`"ready"` 可 pause、
   `"paused"` 可 resume，垃圾拒绝且错误文案不骑行 repr。
3. **get_entry 容器名崩**：`get_entry(["security"])` unhashable
   崩。现容器/垃圾名读 missing，精确名不变（dual lookup 旧
   「崩传播」断言同轮改 fail-closed）。
4. **KernelEntry 直构垃圾照存**：容器名/非类 target/垃圾
   var_name/accessor/reason 全存，snapshot 才崩。现直构同判定
   ValueError。
5. **注册表垃圾行崩全表**：KERNEL_ENTRIES 混入 junk 行或
   accessor 爆炸、lifecycle 属性爆炸，snapshot/gap/drive 全崩。
   现垃圾行跳过、accessor 爆炸 snapshot 如实 reason/drive 进
   errors 桶/gap 跳过、lifecycle 爆炸读 None，正常行不变
   （snapshot 垃圾 lifecycle 文本既有口径保留）。
6. **网关驱动崩面**：accessor 爆炸 500、动作后 lifecycle
   垃圾 `.value` 崩。现 accessor 读 409、current/lifecycle
   判定文本或 None、异常文案有界单行。

验证：守卫先红 8 后绿 8（见 journal）；回归见 journal。
残留：存量坏行不回写（删数据待 Hughes 批）；ERROR 状态既有
放行语义未改。未验：CI 终态、全量 conftest、常驻旧树。
