# LIFECYCLE-CHECK 20261226
Agent 生命周期残留面（kernel-check 已覆盖内核门禁/注册表/网关，未重做）。
唯一权威 `src/common/lifecycle_value.py`（通用清洗委托 memory_value/count_value/money_amount）。

真缺陷与修复（探针先实证，守卫先红5后绿5）：
1. PAUSED/STOPPED（含字符串形）execute 照跑调 provider。现只有 idle/busy/completed/failed 可执行，暂停/终态/进行中/垃圾状态拒绝且不调 provider、不计成败。
2. 字符串 status 直构照存：checkpoint `.value` 崩、pause/resume 假。现直构归一枚举、垃圾 ValueError；变异字符串同判定。
3. recover 垃圾 checkpoint_state（list/str/int）崩、容器 current_task 与 metadata token 骑行。现非 dict 回 False，字段判定、敏感键剥离。
4. checkpoint metadata token 照存、浅拷贝别名、NaN/inf 计数照存。现清洗深拷贝、计数有限判定。
5. execute 非文本 task 崩、kwargs approval_id/token 骑行进 provider。现拒绝不崩、敏感键剥离。

既有契约保留：checkpoint->stop->recover 离线恢复路径（avatar 状态源测试），STOPPED 只拒 execute/resume。
验证：守卫5 + employee/correction/empty/avatar 回归合计46 passed（--noconftest 高载标注，CI终局）。

## 续批 b 20261227
Agent/Employee/AgentPool/终端会话生命周期残留面（首批 execute 门/checkpoint/recover、retention lifecycle、terminal 首批已判定面未重做）。判定扩唯一权威 `src/common/lifecycle_value.py`（employment_status_value/text_or_empty/outcome_value）。
真缺陷与修复（探针先实证，守卫先红5后绿5）：
1. execute 异常原文（含 secret）进 result/error；变异计数/延迟使成功执行误报失败；容器 system_prompt repr 进 prompt。现只留异常类型名、计数判定后递增、非文本 prompt 读空。
2. 变异 metadata（list/str）使 pause/resume/stop/recover 崩；checkpoint 返回与存量别名，调用方改返回污染状态。现判定读空、深拷贝隔离。
3. 变异 employment_status「disabled 」/垃圾：is_active 与 current_status 口径不一致（读 idle）；字符串 agent status 不计 running、mark busy/idle 不动；变异 last_activity 崩 current_status。现统一判定，垃圾 fail-closed 读 disabled。
4. AgentPool 垃圾 add/remove/get 崩、裸串 tasks 逐字拆分派。现判定拒绝/读空，只分派 dict 任务。
5. 终端 transition 不可哈希 status 崩 TypeError。现中性 LifecycleError 不回吐。
验证见 JOURNAL-lifecycle-check-b-20261227.md（--noconftest 高载标注，CI 终态为准）。存量坏行不回写不删。

## 续批 c 20261227
kernels 生命周期双引擎适配残留面（envelope/build/unwrap/client/sidecar/judge + gateway verdict 回填；lifecycle a/b、session-e Hermes verdict、kernel 首批已判定面未重做）。判定扩唯一权威 `src/common/lifecycle_value.py`（judged_kernels_*/kernels_error_parts 委托 failure_value，kernels_verdict_or_none 只认 TS 核真发形状）。
真缺陷与修复（探针先实证，守卫先红5后绿5）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字 space 照收。现有界单 token，垃圾信封读 `global_legacy`，垃圾 build Space 仍拒。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、secret 键 params 原样进请求。现全判定 fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message repr 回吐、拒绝 params secret 骑行。现中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾零触达 sidecar，malformed fail-closed。
5. 篡改 verdict 原样回填：非映射/缺 outcome 崩、垃圾 status/error 骑行、reason_code=-1 回绕另一动作原因、reason_code 与动作不一致照收、容器 done_key 崩。现只认 TS 核每 phase/facts/action 真发形状（精确键值、bool 不冒充 int），垃圾中性 contract 拒绝、动作前 fail-closed。
验证见 JOURNAL-lifecycle-check-c-20261227.md（--noconftest 高载标注，CI 终态为准）。存量坏行不回写不删。

## 续批 d 20261228
生命周期残留新形状（lifecycle a/b/c、startup a/b、kernel/session/terminal/retention 已判定面未重做，探针只临时目录先实证全中）。判定扩唯一权威 `src/common/lifecycle_value.py`（影子折叠委托 principal_names、secret 形委托 distill `secret_shaped`、通用清洗委托 memory_value，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：停用拼写变在职、影子 paused 读 idle、secret 任务照发 provider、字符串任务状态藏工作。
真缺陷与修复（守卫先红 6、store 面探针实证后补守卫，后绿 7）：
1. 停用第二拼写变在职：Employee 直构 `" disabled "`/全角/垃圾/None 照存 active，evil str 子类 `strip/lower` 钩子把 disabled 读 active。现影子词汇同判、exact 类型、垃圾 fail-closed disabled（缺字段老行 store 面显式传 active）；store 序列化/能力面、builtin 名册、gateway 更新同判，错误不回吐输入。
2. 影子状态第二身份：全角/同形 `paused` 判定垃圾、checkpoint 快照读 idle、outcome 影子 completed 读 idle 藏结果。现 agent/task/employment/outcome 影子词汇一身份，垃圾 checkpoint 状态读 failed 不造 idle。
3. 任务状态藏工作：字符串/shadow `pending/assigned/completed` 分派/执行/依赖面看不见、KPI 却计数。现 EmployeeTask 直构归一枚举（垃圾拒绝）、分派/执行/依赖/KPI 同判 `task_status_value`；store 反序列化影子状态不再崩整册、priority/depends_on/result 判定。
4. evil 容器崩清洗：dict 子类 metadata/kwargs 使 checkpoint/execute 崩 ValueError，1000 条 secret 值键吃光清洗帽藏 bot_key/temperature。现 exact dict 读空、有界扫描跳过敏感/secret 行收集判定行。
5. secret 文字照骑：拆分 secret 任务照发 provider 并回吐、checkpoint current_task 明文/拆分 secret 与百万字照存、Agent 直构 secret id/name/metadata/checkpoint 照存、bot_key secret 进通知。现 secret 任务零调用拒绝不回吐，任务文本判定有界 20000，身份/metadata/checkpoint 直构判定清洗断别名。
6. recover 影子字段假恢复：全角 `current_task/completed_tasks` 被无视却 recover True 清零，exact+影子冲突照收，dict 子类照读；evil agent status 属性崩 current_status/mark/分派。现影子字段同判、冲突/子类 fail-closed，属性读不崩。
验证：守卫 `tests/test_lifecycle_check_d_guards.py` 先红 6+store 探针实证后绿 7；lifecycle a/b/c+d 22 passed（b 池键期望配套 pool-check-c 规范小写，非降断言）；窄回归 employee-check+kpi b/c+pool-c 28 passed，employee-entities 7 passed/3 红（基线同红，稀疏树环境），ai-employee+agent-check 9 passed（`--noconftest`+临时 AUDIT_DB_PATH 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：垃圾/影子 employment_status 今后 disabled（缺字段老行仍 active），secret 形任务拒绝执行，任务文本截断 20000，垃圾 Agent/EmployeeTask 直构拒绝，checkpoint 垃圾状态读 failed。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/provider。

## 续批 e 20261228
生命周期残留新形状（lifecycle a/b/c/d 已判定面未重做，探针只临时目录先实证全中）。判定仍归唯一权威 `src/common/lifecycle_value.py`（影子词委托 retention `shadow_word`、命名空间尾委托 compliance `_namespace_rest`、入口身份委托 agent_value `_entry_refused`，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：包裹/leet 状态读垃圾、影子 checkpoint 键造 idle、空格第二身份照骑、影子 metadata 键照骑。
真缺陷与修复（守卫先红 4 后绿 4）：
1. 包裹/leet/点斜杠词表读垃圾：`【paused】`/`pau5ed`/`p.aused`/`【disabled】`/`act1ve`/`pend1ng`/`compl3ted` 读空，停用/暂停身份丢失。现读真词；`superuser`/`pau sed`/`paused member` 仍垃圾。
2. 影子 checkpoint/outcome 键被忽略：`account:status=paused` 被无视、判定 checkpoint 造 `idle` 可执行，`【status】`/`st4tus`/`curr3nt_task` 同忽略，exact+影子冲突照收。现同字段判定、冲突整份拒绝；outcome 影子键同判。
3. 空格/包裹/变体第二身份照骑：`teacher account:alice`/`team nu11`/`【alice】`/`alice•bob` 照作 agent 身份与裸名并存。现拒绝；`Alice Smith`/裸邮箱/`café ★` 保留。
4. 影子 metadata/kwargs 键照骑：`4uthor` 旁 `author`、`temper4ture` 旁 `temperature` 双键照骑。现影子重复键丢弃、首拼写胜。
验证：守卫 `tests/test_lifecycle_check_e_guards.py` 先红 4 后绿 4；窄回归 lifecycle a/b/d+e 21 passed（`--noconftest` 高载标注，终态以 CI 为准）；c 批守卫在新头收集期 `kernel_action` 报错（旧 d 树同文件可收集、本批未触 kernels 面，如实标注待 CI/上游核）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：上述拼写今后读真词/同字段判定/拒绝/丢弃。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/provider。
