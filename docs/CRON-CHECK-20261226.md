# CRON-CHECK 2026-12-26（定时核查）

范围：例程 cron 表达式/时区判定、创建/更新/导入写面、存量坏行、
到期 tick（`run_due`/`fire_scheduled_routine`/`next_routine_fire`/
`enqueue_routine_fire`）、LocalScheduler `enqueue` 形状。
croniter 仍是 cron 表达式校验/匹配/到点计算的唯一权威，本批不建
第二套 cron 计算；新唯一权威 `src/common/cron_value.py` 只判形状
（表达式长度、存量 epoch、存量旗标、时区名界），规范存量形状
口径与 `tray_value` 一致：非规范值读无效/关，绝不 `bool()`/`float()`
强转。

## 已查安全未重做

- croniter 校验/匹配/到点、DST fold 去重、闰日、不可能日期
  （2 月 30 日）映射 `bad_cron`、L/#/?/W/@daily/6 段式不进契约。
- 错过规则/执行窗口判定归 TS 核心 fail-closed；窗口/费用上限/
  触发器配置判定归 TS routine-config 核心。
- TickTrigger 间隔 finite>0 构造期拒绝、APScheduler 只唤醒不存真相。
- LocalScheduler 重试/退避/max_attempts/delay 界（retry sweep）、
  job_key 幂等与跨 Space 冲突、队列上限、宿主租约。
- 例程同名确认门、webhook 密钥哈希/常时比较、Space 成员门。

## 真缺陷与修复

1. **cron 表达式无界**：网关创建 cap 100 字，更新/导入/内部
   store 写面无界——4000 字列表表达式落盘、每轮 tick 重解析，
   错误文案整段回显。现 `cron_expr_or_none` 统一 100 字界
   （`CronSchedule` 形状门），更新请求模型界与创建一致，
   错误回显截断。
2. **内部 update 写面全无判定**：`update_routine(enabled="false")`
   落盘后读回 `bool("false")=True`（关读成开）、
   `next_run_at="garbage"/inf`、垃圾 schedule/timezone/trigger、
   负失败计数全落盘。现定时字段逐项判定拒绝（旗标只认
   bool/0/1、时刻只认有限 epoch、schedule 过 croniter 并存
   规范式、时区判定存规范名、trigger 只认四种、失败计数
   非负整数）；合法内部写面（启用/推进/计数）不变。
3. **存量坏行崩整轮 tick**：`next_run_at='garbage'` 让
   `run_due` 抛 ValueError，一条坏行饿死其余全部例程；
   `enabled/auto_run='false'` 存量行读成开。现读面旗标走
   `flag_or_none`（非规范读关，fail-closed），tick 对坏
   `next_run_at` 只跳过本条；`now` 垃圾整轮不跑不崩。
4. **fire/next/enqueue 垃圾时刻崩**：`fire_scheduled_routine`
   occurrence 为字符串/None 抛错、bool 当 1.0；`next_routine_fire`
   after 为 NaN/inf/巨值/字符串抛错（docstring 承诺不抛错）。
   现统一 `epoch_or_none`（有限、1970–2100、bool 不是时刻），
   坏 occurrence 回 `bad_occurrence`、坏 after 回 None。
5. **非定时例程存垃圾 schedule/时区**：webhook 例程创建把任意
   schedule/时区原样落盘，分享导出再带出去。现时区所有触发
   类型都判定存规范名，非定时 schedule 存空。
6. **时区名无界未 trim**：`" Asia/Shanghai "` 被拒、200 字/
   非字符串进 ZoneInfo 与错误文案。现 `timezone_name_or_none`
   trim+100 字+无空白控制字符，存在性仍归 ZoneInfo。
7. **LocalScheduler enqueue 形状崩**：`run_at=123/[...]` 抛
   TypeError（非承诺的 ValueError）、job_name 空/None/int
   落盘或 AttributeError、concurrency_key/payload 非法形状崩、
   `timeout_seconds=True` 当 1 秒、`reentrant="false"` 读成
   True、job_key int 落盘。现逐项 ValueError 拒绝；delay/
   timeout 数值字符串既有契约保留（bounded_duration 判定）。
8. **分享导入假值旗标与强转**：`auto_run="false"` 经 `bool()`
   导入成自动执行；list/dict 字段 `str()` 化落盘；cost_limit
   垃圾让 pydantic ValidationError 未捕获成 500。现字段只认
   文字、auto_run 只认 bool、校验失败回 422 `bad_share`。

## 登记残留

- 存量坏行不回写清洗：坏 `next_run_at` 例程 tick 跳过、读面
  旗标读关，须主人改时间/重开才恢复（不自动猜时刻）。
- LocalScheduler payload 值仍 `default=str` 落盘（既有设计，
  非 JSON 值读回为 repr 字符串）；绝对 `run_at` 远未来
  （9999 年）仍接受（delay 有界、绝对时刻是主人显式排期）。
- cron 表达式 100 字界与网关创建契约一致：存量超长表达式
  例程推进时 `CronSchedule` 拒绝、记 warning 不推进，须改短。

## 验证

新测 `tests/test_cron_check_20261226.py` 先红 6 后绿 6；
回归见 journal（`--noconftest` 主机高载如实标注，终态以 CI 为准）。

## 续批 b（2026-12-27，cron-check-b）

范围：双引擎 `routines.schedule` Python 调用契约残留面
（`src/dual_engine/routines.py` envelope/build/unwrap/
transport/sidecar/typed facades）；cron 首批写面/tick/enqueue、
routine/scheduler 已判定面未重做，TS 判定核心不动。
判定扩唯一权威 `src/common/cron_value.py`
（judged_cron_space/method/params、cron_error_parts、
cron_verdict_text、judged_epoch_ms，委托 `failure_value`
不另立副本）。

真缺陷与修复：容器 space_id repr（含 secret）进 IPC 信封、
非映射行崩、十万字 space 照收，现垃圾读 global_legacy；
unhashable method 崩、未知 method 回吐、裸串 params 崩、
secret 键 params 原样进请求、巨型 space 照收，现全判定
fail-closed 中性报错（缺/垃圾 Space 仍 MissingSpaceError）；
非映射 response/error 崩、容器 error repr 回吐，现判定
中性兜底、真 TS 拒绝仍 typed 带 reason；sidecar 垃圾信封
骑行 IPC、非映射 outcome 崩、异常原文回吐，现垃圾零触达
sidecar、异常只留类型名；typed facades 容器 verdict str()
回吐、非映射崩、classify 裸串逐字拆、next_ms bool 读 1
（推进到 1970）/inf 崩、allowed="false" 读 True、垃圾
anchor/now/moment 崩 int()，现 verdict 全判定、next_ms
垃圾抛 unavailable 不推进不回落错相位、allowed 只认真
True、时刻只认判定 epoch-ms。

验证：守卫 `tests/test_cron_check_b_20261227.py` 先红 6
后绿 6；双引擎 adapter 真 TS 核心 3 passed；cron 首批
5 红 stash 前后同红为稀疏树缺模块既有环境
（`--noconftest` 高载标注，终态以 CI 为准）。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
