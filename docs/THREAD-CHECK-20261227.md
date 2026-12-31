# THREAD-CHECK 2026-12-27

范围：话题残留面——共享话题写面（create/append/handoff/get）、
存量消息读面、路由 404/请求模型、列表与 stats。share-check
（隔离区/principals/存量行清洗）已判定面未重做，探针只临时
目录先实证全中。判定仍唯一权威 `src/common/chat_value.py`。

## 真缺陷与修复

1. **evil str 子类崩写面且 secret 外抛**：标题/参与者/发言
   Bot/交接目标/thread_id 的 strip 钩子抛带 secret 异常；
   存量消息 kind/role `__eq__` 钩子照跑。现 chat_value
   role/status/turn/content/label/epoch/limit 全 exact 类型，
   kind/role exact 后才比对，子类一律中性拒绝/清洗，钩子不跑。
2. **路由原始 thread_id 回吐**：404 detail、审计、日志、消息
   响应原样带无界/换行路径 id。现只带判定后 id。
3. **create 名单无界**：请求模型收 100000 个 bot_names、单名
   无界，先过 Space 门逐个迭代。现名单封顶 1000（与 store
   原始封顶同口径）、单名 120 字。
4. **列表无界**：list 返回全部话题且逐行 COUNT（实证 3001
   行）。现最新 1000 封顶。
5. **stats 垃圾键照回**：存量 principal_id 换行/5000 字/
   3001 项原样进响应。现判定后键、封顶 1000、计数 exact。

## 验证

守卫先红 6 后绿 6 passed；窄回归守卫+share-check 12 passed、
chat-check-20261227 4 passed（`--noconftest` 高载标注，终态
以 CI 为准；v10/e11 组合高载 OOM 未终态，如实未验）；
ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
