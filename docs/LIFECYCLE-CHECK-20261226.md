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
