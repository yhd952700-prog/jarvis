# 预算核查续批 f 2026-12-27

范围：预算残留面——并发结算/设置/放行读-改-写、
放行满额、存量行额外键写回、花费总览读表、
迁键回滚路径。已查安全未重做：首批 policy/放行、
a 身份/容量/迁键、b context、c economy 预留、
d judgement 适配、e 表文件/快照/放行行、TS 判定核心。

## 核查结论（真缺陷，探针实证）

- 并发丢账：200 次并行员工结算只记 23 次调用，
  200 次并行任务结算只记 68 次——读-改-写在写锁外，
  上限被静默放宽。
- 放行假成功：已有 1000 条有效放行时再放行，
  返回成功但新放行被截断丢弃，额度没生效。
- 存量额外键骑行：员工/任务行 api_key 等额外键
  （含 policy/usage 内层）经放行/结算写回原样保留。
- 总览逐行重读：spend_gate_summary 每名员工重读
  重解析整表（50 人 54 次读），行数无界。
- 回滚任意文件：rollback 把任意路径文件整份覆写
  预算表（探针 /etc/passwd 内容进预算表）。

## 修复

判定扩唯一权威 `src/common/budget_value.py`
（`backup_path_or_none`/`MAX_SUMMARY_ROWS`）：
设置/结算/放行（员工+任务）整段读-改-写进进程
写锁（RLock）；放行满额诚实 BudgetError 零写入；
写面员工/任务行只留已知字段、policy/usage/releases
重判定，原始文档仍须严格 JSON（NaN 行拒绝不清洗）；
总览单次读表逐行评估、行数封顶带 truncated 标记；
回滚只认同目录 `<预算表>.bak-*` 普通文件（拒符号
链接/超界/非预算表内容），垃圾中性拒绝零覆写；
forget 清理日志不回吐名字原文。

## 验证

守卫先红 5 后绿 5；窄回归 budget 首批+a/b/c/d/e
+spend_gate 52 passed/1 红（e 批 NaN 写面口径，
修后 e+f 13 passed）、identity-converge budget
2 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

存量坏行只清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真模型结算、
跨进程并发（进程内锁口径不变）。
