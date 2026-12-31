# QUEUE-CHECK 20261226

范围：队列残留面——FileWriteQueue（a2a）+ 知识入库队列
（IngestJobManager/_Job）。DispatchQueue/TaskDispatchStore
已 dispatch-check 覆盖，social_queue 已 TS 判定，未重做。

判定唯一权威 `src/common/queue_value.py`，委托
dispatch_value/duration_value/memory_value。

真缺陷（探针先实证）：
1. FileWriteQueue 超时 NaN/inf/字符串/容器崩、inf 挂死、
   负数/bool 照收；容器 path str() repr 成锁身份。
   现超时判定钳 (0,3600] 垃圾读默认 60，坏 path/不可调用
   writer 显性 ok=False，waiting_count 垃圾读 0。
2. Ingest 上限 NaN/字符串崩、bool 读 1、10^9 无界。
   现只认真整数钳 [1,10000]，垃圾读默认 32。
3. get/cancel/wait 容器 job_id unhashable 崩，wait inf 挂死。
   现 id 判定读 None，超时判定封顶。
4. submit 容器 owner/space str() repr 成身份（隔离面）、
   容器 filename 照存、metadata 列表对转 dict 骑行、
   allow_low_quality="false" 真值照存。
   现文本/旗标判定，metadata 只认 dict 且剥敏感键。
5. _Job snapshot 变异垃圾骑行：容器 id/owner、负/NaN 计数、
   quality/result 内 token。现读面清洗剥敏感键。

验证：守卫先红 4 后绿 4；回归 ingest-queue-limit +
dispatch 守卫 9 passed（1 error 为 --noconftest 缺
auth_headers fixture）；ruff F,E9 净。--noconftest 高载
标注，CI 终态为准。存量坏行不回写。
