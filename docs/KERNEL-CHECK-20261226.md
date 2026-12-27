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

## 续批 20261227 内核残留面（risk/enforcement/decorator）

判定扩唯一权威 `src/common/kernel_value.py`
（action_name/risk_tier/judged_risk_row/spec_tokens/exact_bool）；
kernel 首批 lifecycle/registry、lifecycle a/b/c 已判定面未重做，
探针只临时目录实证。

真缺陷与修复：
1. risk 查询容器/evil 子类 unhashable 崩；篡改行 tier 字符串
   崩且 tier 展开静默丢弃（enforcement 悄悄解除）、dict 行崩。
   现 exact 判定，字符串 tier 归一同枚举，已知动作垃圾行读
   CRITICAL/authority/destructive fail-closed，未知动作读 LOW。
2. parse_spec evil str 子类钩子崩 secret 外抛、未知 token 原样
   回吐、五万 token 无界解析。现有界 exact 字符串、token 封顶、
   未知 token 不回吐（已判定分类名豁免/低 tier 错误仍具名）。
3. kernel_action 容器/evil action 装饰期崩；enforce/audit/
   policy="false" 真值照武装/照跑、risk_level 容器/垃圾照骑行
   进 policy。现装饰期判定：action exact 名、五开关 exact bool、
   risk_level 只认 tier，垃圾 ValueError。

验证：守卫先红 4 后绿 4；窄回归守卫+首批+enforcement
policy/c2+risk+crosscutting 77 passed（--noconftest 高载标注，
AUDIT_DB_PATH 临时隔离，终态以 CI 为准）。
残留：存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
