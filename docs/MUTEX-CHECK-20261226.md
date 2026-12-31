# MUTEX-CHECK 2026-12-26 互斥核查

范围：lock-check-b（锁文件/InstanceLock/桌面 acquire 形状）、fence/lease/election
已覆盖面未重做；本批查互斥本体残留面，探针先实证。判定归新唯一权威
`src/common/mutex_value.py`（文本/根委托 lock_value）。

## 真缺陷与修复
1. 桌面互斥未持有 release 删他人 holder 元数据；嵌套 enter 退出释放外层 OS 锁。
   现 release 只认本实例持有、acquire 重入引用计数。
2. 桌面 root 容器/空串崩或照收、actor 假值垃圾（[]/0/False）静默读空。
   现 root/actor 判定 ValueError。
3. 租约名长名截断把哈希截掉，两长名同前缀撞同一互斥文件；容器/代理字符名
   repr/崩。现哈希恒保留、垃圾名拒绝；FileLockLease 用判定后名（空白拼写不再双锁）。
4. _OsMutex stem `../` 穿越、容器 stem repr 成文件名、容器目录崩；同线程嵌套
   locked() 第二把 portalocker 自竞争。现目录/stem 判定、嵌套引用计数。
5. FileWriteQueue 键控锁/等待表按路径无界累积。现空闲淘汰（等待者持引用保互斥）。
6. 编排 _bot_lock 容器键崩、None/bool==1/空键共享一把锁、空白拼写分裂双锁。
   现键判定、拼写归一。
7. knowledge_prompt 容器 context repr 注入 system prompt、knowledge 非 dict 崩、
   不可弱引用 assistant 崩。现 context 只认文本、非 dict 直通、回落共享锁。
8. goal 状态锁被塞垃圾字符串照当锁用。现只认真 Lock/RLock、垃圾重建。
9. 会话复合键 NUL 注入：无主体 session `alice\0x` 与 alice 的 `x` 同键串话；
   容器 session_id repr 成键。现键部件剥 NUL、非文本拒绝。

守卫 tests/test_mutex_check_guards.py 先红 5 后绿 5；回归 lock-b+portalocker
等价+queue+knowledge 29 passed（--noconftest 高载，CI 终态为准）。
残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机互斥。

## 续批 2026-12-27
范围：mutex 本体残留面 + workflow 键控锁 + 工具缓存主体锁 + 会话空键 + MCP server 锁表；lock a-d、mutex 首批已判定面未重做，探针只临时目录实证。
1. mutex_key 256 截断：两长 id 同前缀撞同一把锁。现超长拒绝不截断；evil str 子类钩子崩且 secret 外抛，现 exact 类型；stem 保留名 CON/尾点照收，现拒绝；name/clean 无界，现封顶。
2. workflow _lock_for 容器 run_id 崩、None/True==1/空共享、空白拼写分裂、表无界、篡改行照当锁。现判定键+引用计数上下文，用完删条目，等待者持引用不分裂。
3. _shared_tools 容器主体崩、None/空/空白共享或分裂工具缓存与构建锁。现主体判定，垃圾 ValueError。
4. 会话空 session_id 共享空键。现拒绝。MCP server 锁表无界，现 512 封顶淘汰空闲锁。
守卫 tests/test_mutex_check_20261227.py 先红 4 后绿 4；窄回归 mutex 两批+portalocker+workflow-d 23 passed、lock c/d 16 passed（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
