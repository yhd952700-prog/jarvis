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
