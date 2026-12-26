# 限额核查 2026-12-26

范围：花费限额判定面（主账号月上限 a3s、Bot 月上限
a2a、例程费用上限 routines、员工高级设置月 Token
软上限 advanced_config）。已查安全未重做：员工预算
policy 归一与存量坏值 fail-closed（ratelimit 扫查）、
Bot 存量坏上限 capped（a2a）、voice TTS 环境上限
非法回落默认、cost_tracker/cost_manager 构造校验、
team 动态帽引擎不可用 cap=1。

## 核查结论（真缺陷）

- 主账号存量坏上限（NaN/负/垃圾，手改或旧数据）在
  本月费用算不全（未定价模型）时被费用不全面先行
  返回 capped=False，聊天门禁放行——坏限额被洗成
  不限（fail-open）。费用完整时本已 fail-closed，
  两面口径不一致。
- 两处上限 setter 存规范化值、回显却返回 raw 输入
  （字符串 "5.50" 存 5.5、回 "5.50"），回显与落盘
  不是同一份。
- 例程存量坏费用上限：inf 永不触发（不限）、垃圾
  字符串 float() 崩调度 tick、bool 当 1 美元。
- 月 Token 软上限 int() 直转：bool 变 1、1.5 截成
  1、inf 崩、巨值无界；判定面存量坏值静默变不限，
  软提醒永不响。

## 修复

- a3s `_owner_cap_evaluation`：存量坏上限先于费用
  不全面 fail-closed capped，门禁不放行，消息明说
  重新设或取消。合法上限 + 费用不全口径不变（诚实
  enforceable=False 放行并警告，既有设计）。
- a3s/a2a setter 回显落盘规范化值。
- routines `routine_spend`：存量坏上限
  `limit_invalid=True` + exceeded=True 跳过本次，
  note 明说；未设（None）仍不限；调度跳过理由用
  note，不再拼 None/None。
- `src/common/limit_value.token_limit_or_none` 严格
  token 上限判定（bool/非整浮点/浮点串拒绝，范围
  判定委托 size 权威，界 1e12 与员工预算同口径）；
  advanced_config 写面拒绝、判定面存量坏值读 0
  （有用量即超软限浮现，不静默不限）。

登记残留：合法上限 + 未定价费用仍放行（诚实标
enforceable=False，既有口径，未改）；软上限只提醒
不中断（Hughes 边界）；cost_tracker Budget 构造后
改字段绕过校验属内部调用方自律，未加冻结。

## 验证

新测 `tests/test_limit_check_20261226.py` 先红 4
后绿 4；advanced_config 回归通过；v10 limits 8 红
为 tools venv 缺 croniter 的 --noconftest 环境面，
与本批无关。主机高载轻测，终态以 CI 为准。
