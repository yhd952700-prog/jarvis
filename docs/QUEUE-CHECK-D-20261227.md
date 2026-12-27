# QUEUE-CHECK 20261227 续批 d

范围：丢最旧队列残留面——BoundedDropOldestQueue（桌面/修复
面板事件）+ 语音收件 `_put_drop_oldest` + 头像监听队列
`_publish_avatar_change`。queue a/b/c、dispatch/semaphore/
pool 已判定面未重做，探针只临时目录先实证。

判定扩唯一权威 `src/common/queue_value.py`：
`judged_queue_maxsize` 改 exact int（bool/float/字符串/evil
int 子类绝不 int() 强转）+ 新增 `drop_oldest_put`（篡改
maxsize 修复、有界重试、生产者永不崩/永不挂），不建第二权威。

真缺陷与修复：
1. BoundedDropOldestQueue maxsize int() 强转：True->1、
   "5"->5、5.9->5、10^9 无界、evil __int__ 崩且 secret
   外抛。现 exact int 钳 [1,10000]，垃圾读默认 256。
2. 篡改 maxsize=0 stdlib 读无界（桌面事件无限攒积）、
   maxsize="x" put 崩生产者。现 put 时修复回判定上限。
3. 语音 _put_drop_oldest 同病：篡改 maxsize=0 无界攒音频；
   坏队列 Full+Empty 永久自旋挂死采集泵；evil 队列崩。
   现修复回收件上限 50、重试封顶、失败丢块不崩。
4. 头像 _publish_avatar_change 垃圾 item 崩（{} KeyError、
   非 dict TypeError）、容器 bot_id、evil 监听 put_nowait
   崩发布者且 secret 外抛、篡改监听条目。现 item 身份/seq
   判定、只投真 queue.Queue 且可见集判定、单监听失败只丢
   该份。

验证：守卫 tests/test_queue_check_d_20261227.py 先红 4 后
绿 4；窄回归 queue 四批+pool-check 25 passed、pool_sweep
voice/desktop/queue 3 passed、avatar_state_api 11 passed（--noconftest 高载标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真麦克风/桌面事件流。
