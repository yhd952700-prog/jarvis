# QUEUE-CHECK 20261227 续批 b

范围：队列残留面——PushHub 订阅队列与推送受众
（subscribe/publish/event_visible/_push_audience）。
20261226 queue-check（FileWriteQueue/Ingest）与
push-check（Web Push/VAPID/台账）已覆盖面未重做，
探针先实证。

判定扩唯一权威 `src/common/queue_value.py`：
`judged_queue_maxsize` / `judged_queue_space_ids` /
`clean_queue_audience`，不建第二权威。

真缺陷与修复：
1. PushHub maxsize 垃圾崩构造（字符串/None/容器/NaN）、
   bool/float 冒充、10^9 无界积压。现只认真整数钳
   [1,10000]，垃圾读默认 100，订阅时复判篡改值。
2. 受众身份 repr 骑行：容器 owner/bot_id str() 成身份
   （含 secret 字段）、space_ids 裸串逐字拆成单字
   Space、容器条目 repr、非 dict data 崩。现清洗判定，
   裸串读单个 Space，名单去重封顶 64。
3. event_visible 篡改受众/非 dict 事件、`is_root="false"`
   真值读 root。现清洗后 fail-closed，root 只认真 True。
4. _to_push_event metadata 非 dict 崩、容器 push_type/
   push_at repr 进队列、受众原样骑行。现判定，垃圾读
   None 不投递。
5. publish 容器 event_type/data/audience repr 进总线与
   快照槽 pin 键、非 dict audience 崩。现判定清洗，
   垃圾 type 读中性事件名，data 非 dict 读空。
6. subscribe 快照重放 put_nowait 满队列崩订阅；
   unsubscribe 篡改条目崩。现重放丢最旧保最新有界，
   退订 best-effort。

验证：守卫 tests/test_queue_check_b_20261227.py 先红 6
后绿 6；回归 backend-five21 空间负测 5 passed，
mascot-producers2 9 passed 2 红为本地缺 fastmcp 既有
环境（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真 WS 订阅、
Windows 真机。
