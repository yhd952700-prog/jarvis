# DRILL-CHECK-B 20261227 演练核查续批

范围：演练 IO 残留面——混沌演练场景证据/子进程就绪/
记录入口、恢复演练可用备份判定/落盘对账。drill-check
（证据/缓存/a2a 台账）、chaos-check（账本报告判定）、
simulation-check（适配信封/verdict）已判定面未重做。
探针只临时目录先实证。判定扩唯一权威
`src/common/simulation_value.py`（chaos_text/evidence 公开
判定入口），错误脱敏委托 `redaction.redact_text`。

## 真缺陷与修复
1. **证据 secret 骑行照通过**：场景 detail 容器 repr（含
   secret）、evidence secret 键/十万字 blob 原样进报告且
   status=passed（账本判定会整份拒绝、记录时崩）。现
   detail/evidence 先经唯一权威判定，垃圾场景如实 failed
   中性错误；异常原文脱敏后才入 evidence.error（300 截断
   口径不变）。
2. **子进程就绪无界等**：spawn 用管道 readline 等 ready，
   子进程不打印即演练（网关请求）永久挂。现有界轮询
   计数文件递增（10s），超时杀子进程如实失败；两替身
   子进程清理全走 finally。
3. **evil 状态冒充可用备份**：恢复演练 `status in usable`
   元组成员判定被 evil-eq 恒真冒充 COMPLETED。现 exact
   BackupStatus 枚举判定。
4. **落盘对账无界走**：恢复树远大于报告时 rglob 全走。
   现磁盘计数一超报告总数即停，扫描封顶 100 万项。
5. **垃圾报告进账本/审计**：run_and_record 把未判定报告
   直送账本与审计（secret 形状 drill_id）。现先经
   chaos_report_or_none 判定，垃圾中性 ValueError 零写入。

## 验证
守卫先红 5 后绿 5 passed；窄回归守卫+drill+chaos+
dual-chaos+backend-d+restore-drill+backend-suggest
37 passed / 1 红为稀疏树缺 settings-island.tsx 既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号恢复。
