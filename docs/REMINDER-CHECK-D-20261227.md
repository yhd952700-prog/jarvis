# REMINDER-CHECK-D 20261227

提醒核查续批 d：提醒设置调用方 verdict 回填 + 输入形状
（`src/tasks/reminders.py` settings/update_settings/_truthy/
_hhmm/_setting_minutes/_parse_hhmm）。reminder 首批
gateway/store、b reminder-time、c reminders-cli、
settings-check-b 信封已判定面未重做，TS 判定核心不动，
探针只临时目录、假 judge 先实证全中。

判定扩唯一权威 `src/common/reminder_value.py`
（`judged_settings_verdict`：exact 形状 + 与 staged facts
精确对账，垃圾中性 RuntimeError fail-closed 零回吐）。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

## 真缺陷与修复

1. **假勿扰开关**：truthy verdict `value="false"` 被 bool()
   读真，quiet_enabled verdict 容器值原样落盘+进审计。
   现 verdict 精确对账，旗标只认真 bool、存值只认 "0"/"1"。
2. **越界/容器分钟照收**：setting_minutes verdict 99999/
   容器、parse_hhmm 99999、hhmm 容器 text、missed_hours
   999999 全照收照存。现与 staged facts 对账（范围/计算
   结果/来源），垃圾零写入。
3. **shape 垃圾骑行**：quiet_start 容器 secret、99:99、
   分钟 99999/-1、阈值 0、hours NaN、额外 secret 键全回
   调用方。现 shape exact 键集 + staged 值对账。
4. **unknown 索引回绕/崩**：unknown=[-1] 回绕末键、
   allowed_sorted 999 崩 IndexError，未知键原文（含
   secret 形）回吐。现索引与 allowed_index 精确对账，
   未知键只回有界标识形、其余占位。
5. **bogus outcome 照写**：outcome action 垃圾仍
   set_settings + 审计 success。现 outcome 与 updates
   计数对账，垃圾在写前拒绝。
6. **容器输入 repr secret**：quiet_enabled/parse_hhmm/
   missed_hours 错误回吐 raw repr，_normalized 把容器
   str() 进判定事实，changes 非 dict 崩、evil 键 eq。
   现 exact 标量判定、错误零回吐、非 dict 中性 error。

## 验证

守卫先红 6 后绿 6 passed；窄回归 reminder a/b/c/d +
settings-check-b 25 passed（`--noconftest` 高载标注，
终态以 CI 为准）；双引擎 reminder-settings 整套
conftest 稀疏树缺 error_types 环境红 6 errors（未碰面，
如实未验）；ruff F,E9 净；premerge 见 journal。

未验如实：CI 终态、全量 conftest、常驻旧树、真 TS
settings 全程、Windows 真机、真账号。
