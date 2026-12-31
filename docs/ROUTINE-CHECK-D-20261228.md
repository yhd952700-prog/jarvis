# ROUTINE-CHECK-D 2026-12-28

例程残留新形状；routine 首批/b/c 已判定面未重做。探针只临时目录先实证。
判定仍归唯一权威 `src/common/routine_value.py`（填充字形委托
`path_value.filler_or_noncharacter`、命名实体委托
`grant_value._named_entity_shadow`、secret 键委托
`payload_value.secret_key` + protocol 解码，本地 secret 键表删除）。

## 真缺陷与修复
1. 填充字形标签照存：Hangul/Braille filler 名字存成全隐形例程，
   plan 标题/trigger 关键词/artifacts/claim 键同。现拒绝；
   café/中文/Fish & Chips/AT&T 保留。
2. 实体旧拼写第二身份：`alice&ampbob`/`alice&copybob`/`caf&eacute;`
   照作 owner/created_by/space/source 与裸名并存。现拒绝。
3. plan 同义词/编码 secret 键照骑：`jwt`/`database_url`/
   `&#97;pi_key` 照进 plan_steps。现解码后同判拒绝。
4. artifacts 垃圾前缀藏真：clean_artifacts 只扫前 100 行，
   垃圾行藏掉真 artifact。现有界宽扫收集至帽。
5. 存量行原样回吐：cost_period secret、run trigger/plan_id
   secret、inf 开始时刻、巨 duration 照读。现读面清洗，
   存量行不回写不删。
6. update 跨字段漂移：create 判整行、update 逐字段——
   schedule 触发无表达式（永不触发）、create_plan 无标题/步骤、
   chat 无内容照存 enabled。现合并行同 create 判定；
   存量已漂移行只在触碰漂移面时拒绝，tick 记账照落。
7. 全角名字第二拼写：`Ｒｅｐｏｒｔ` 与 `Report` 同名确认
   互不见。现标签 NFKC 折叠为一个名字。

## 验证
守卫 `tests/test_routine_check_d_20261228.py` 先红 3 后绿 3；
窄回归 routine 首批/b/c/d 19 passed，e6 4 红为 tools venv
缺 croniter 环境基线（c 批已登记，`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

## 残留/部署注意
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。填充/实体标签、schedule 无表达式、create_plan
无步骤、chat 无内容今后拒绝。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
