# DEADLETTER-CHECK 20261227

范围：事件核死信条目/retry 残留面 + 提醒死信归属面。hook 注册/触发
（hook-check）、调度死信落盘/重投、event a/b 已判定面未重做。
探针只临时目录，先实证全中。判定扩唯一权威 `src/common/event_value.py`
（dead_letter_attempt/dead_letter_index），提醒归属用既有 reminder 判定。

## 真缺陷与修复
1. 已解决死信 retry 照重投：重复副作用。现幂等 True 不重投。
2. retry 广播重发：已成功 handler 副作用重复。现只重试失败的
   subscription；订阅消失/停用/不匹配诚实 False 不广播。
3. 满额假成功：1000 条上限时新死信淘汰旧条，切片比较看不见
   再失败，retry 假报 True 且未解决数下降。现身份集合判定。
4. evil int 下标钩子照触发。现 exact int。
5. 篡改条目字段骑行：attempt/subscription/error/timestamp/resolved
   容器 secret 原样进 get_dead_letters。现 exact 条目 + 全字段复判定；
   直接构造垃圾 event 读 None 不骑行。
6. 暂停期 retry 追加重复死信并涨 attempt。现不 servable 诚实
   False，零追加零涨。
7. 提醒死信跨用户：payload user 与提醒行不一致照记 missed/完成
   别人提醒。现 user+space 归属与行一致才处理（同 handle_fire）。

## 验证
守卫先红 8 后绿 8 passed。窄回归守卫+event 核+event a/b+reminder
46 passed / 1 红为 --noconftest 缺 AUDIT_DB_PATH 既有环境
（stash 基线同红），终态以 CI 为准。ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
