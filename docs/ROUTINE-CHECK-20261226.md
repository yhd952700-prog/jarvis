# ROUTINE-CHECK 2026-12-26（例程核查）

范围：例程本体判定面——`RoutineStore` 创建/读/列表/更新/
详情更新/删除、webhook 密钥面、运行记录、全局暂停。
定时字段判定归 cron-check（`cron_value`），窗口/费用/触发
配置/计划步骤内容判定归 TS routine-config 核心，本批不重做；
新唯一权威 `src/common/routine_value.py` 只判本体形状，文本
安全委托 `draft_value`，界与网关创建契约一致。规范形状口径：
非字符串/控制格式字符/超界拒绝，绝不 `str()` 化、截断或
`bool()` 强转成合法。

## 已查安全未重做

- cron 表达式/时区/旗标/时刻判定与存量坏行 tick 跳过
  （cron-check）；错过规则/执行窗口/费用上限/触发器配置/
  计划步骤内容判定归 TS 核心 fail-closed。
- 同名确认门、webhook 密钥只存哈希/常时比较/吊销轮换、
  Space 成员门与实体 Space 可见门（网关面）。
- 触发去重原子认领、连续失败自动暂停、运行记录挂统一台账。

## 真缺陷与修复

1. **创建面本体全无判定**：网关 cap 是唯一门，内部写面
   空/换行/5000 字名、无主例程（owner 空）、未知
   `action_kind`（永不执行、永不浮现）、空 action_text、
   `auto_run="false"`/`first_run_pending="false"` 读回开、
   字符串 `plan_steps` 存成字符列表、垃圾步骤行、list
   `space_id` 存成 repr（无人归属的假 Space）、list
   `agent_bot` 存成 repr、换行 source、create_plan 无
   标题无步骤全落盘；list 名/int webhook 密钥崩
   ProgrammingError/AttributeError。现逐字段判定拒绝，
   合法值存规范形（去空白、space 空读全局）。
2. **更新面其余字段无判定**：`update_routine` 定时字段
   cron-check 已判，但 name 空、action_kind 未知、window
   `99:99`、cost 垃圾、plan_steps_json 非 JSON、e6_json
   `[1]`（读回当 dict 用）全落盘，list space/source 崩
   绑参。现同创建口径逐项判定，坏 JSON 列拒绝。
3. **详情更新面强转**：name/action_text `str()` 化、
   agent_bot 静默截断 200、`auto_run="false"` 落盘成开、
   list space_id 存 repr、schedule/timezone 非字符串崩
   `.strip()`。现判定拒绝不截断。
4. **坏 id 崩绑参**：get/find/list/delete/密钥面传 list/
   None 崩 ProgrammingError，或 owners 裸字符串逐字拆成
   单字符 owner。现坏 id 读缺失/空集（删除/更新/密钥
   写面 404），owners 非名单读空集不退回全表，坏 space
   读空集不退回全局。
5. **运行记录无判定**：未知 status、tokens 垃圾崩
   `int()`、负 tokens、inf 时刻、字符串 artifacts 全
   落盘或崩。现 status 只认五态、tokens 严格非负整数、
   时刻走 epoch 判定、artifacts 有界标签列表；结果/错误
   文本清洗有界（失败记录不能因文本形状记不上），
   duration 不为负。
6. **全局暂停 bool() 化**：`set_paused_all("false")` 把
   全部例程暂停。现只认规范旗标。

## 登记残留

- 存量坏行不回写清洗：无主/未知动作/假 Space 例程读面
  如实呈现，须主人改或删（删数据待 Hughes 批）。
- plan_steps 内容判定仍只在网关 create_plan 路径走 TS
  核心；store 只判容器形状，内部调用方（teach/草稿确认）
  已先过 `validate_plan_steps`。
- trigger_config 形状归 `validate_trigger_config`/TS 核心，
  本批未动。

## 验证

新测 `tests/test_routine_check_20261226.py` 先红 5 后绿 5；
回归见 journal（`--noconftest` 主机高载如实标注，终态以
CI 为准）。
