# SHARE-CHECK 2026-12-27

范围：分享残留面——共享话题路由（`src/gateway/shared_threads.py`）
与 store 共享话题面（`src/ai/conversation_store.py`）。skill_share
分享包面 market-check 已判定，不重做。探针只临时目录先实证。

## 真缺陷与修复（判定扩唯一权威 `src/common/chat_value.py`）

1. **隔离区假值串暴露**：`include_unassigned="false"`/`1`/容器真值
   向任意成员暴露 `__unassigned__` 老话题（list/get 实证）。现只有
   exact True 开隔离区；路由 `_visibility` 的 `is_root` 同只认真
   True，subtree 走 `principals_or_empty` 判定。
2. **principals 拆字/拆键**：裸串 `"alice"` 逐字拆见单字 owner
   话题、dict 拆键。现委托 `principals_or_empty`（裸串是一个主体，
   dict/容器条目 fail-closed）。
3. **篡改存量行照回**：title 换行+5000 字、participants 103 项含
   换行/5000 字、ghost active_bot 换行伪造进交接事件。现标题/
   参与者/active_bot 全判定（参与者 exact list、单行有界、去重
   封顶 20，active 须为参与者否则读空）。
4. **篡改消息照回**：content 100000 字、kind/role 任意、bot_name
   换行。现消息读面判定（content 封顶 8000、kind/role 白名单、
   bot_name 单行有界），读取封顶最新 1000 条。
5. **thread_id 垃圾回吐**：容器 repr（含 secret 形状）/5000 字/
   None 原样进错误。现 id 判定，错误只带判定后 id 或空；写入面
   用判定后 view id。
6. **dict 参与者拆键照建、裸串逐字过 Space 门**：create 只认
   exact list/tuple（原始封顶 1000）；Space 门参与者判定（裸串是
   一个名字，dict/容器条目 fail-closed）。

## 验证

守卫先红 6 后绿 6 passed；窄回归守卫+v10 shared+e11 isolation+
principal sweep3 **24 passed**（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧
树、Windows 真机、真账号。
