# SOC-CHECK-B 20261227

SOC2 残留一致性面核查续批 b。soc-check 首批、compliance a/b/c、（HUMAN DECISION REQUIRED：未认证，非合规声明）
hipaa a/b、pci a/b 已判定面未重做。探针只临时目录先实证全中，
判定仍归唯一权威 `src/common/compliance_value.py`，本批修
`src/compliance/soc2.py` 消费一致性，无第二判定。（HUMAN DECISION REQUIRED：未认证，非合规声明）

## 真缺陷与修复

1. **删控件缩分母虚增分数**：删到只剩 1 个 operating 控件，报告
   total 32→1、分数 100%。现分母固定 canonical 控件集，删除/篡改
   行读 not_started；写面重建 canonical 行，控件永不消失卡死。
2. **篡改 canonical 造假控件**：往实例 `_canonical` 塞假控件即计数；
   篡改 title/points_of_focus 原样呈现。现 canonical 为模块模板
   （建一次、实例篡改不认），title/description/points 恒恢复 canonical。
3. **测试异常与结论不一致**：异常 10/10 仍完成 operating_effectively
   并升级控件，sample=0 异常 999 照收。现异常超样本拒绝、全样本
   异常不得完成 implemented/operating（无状态变化），存量异常钳样本。
4. **自动 gap 永不解决 + 报告跨原则计数**：控件全 operating 后
   34 个自动 gap 仍报 open；privacy 报告 total 1 却报 34 open gaps。
   现自动 gap（`auto=True`）随控件 implemented/operating/NA 解决，
   手工 gap 保留至手动关闭；报告 gap 只计所报原则的控件。
5. **空原则列表读默认**：`generate_report([])` 静默变三原则报告。
   现显式空选即空报告，原则走 exact enum list 判定。
6. **NA 压分数分母**：1 operating 其余 NA 分数 3.125%。现 NA 出
   分母（全 NA 分数 0，fail-closed）。
7. **管理器绑他框架**：篡改 `_evidence` 为绑其他框架的 manager，
   证据写他处、本框架无链接。现 evidence/testing 须绑本框架，
   否则重建绑定本框架的 manager。
8. **未来日期照收**：未来审计期、篡改未来 collected_at/tested_at/
   last_tested_at 照呈现；closed_at 无 closed 照呈现。现过去时判定
   （300s 容差），未来审计开始读未设，closed_at 只随 closed 呈现。

## 契约变更（旧守卫断言同步）

- `tests/test_soc_check_20261227.py`：篡改行 total 不再 -1（分母
  canonical）；异常 999/全样本不得 operating（原钳制后 operating）；
  报告 open_gaps 按所报原则计数（原全量）。tests 零删除。

## 验证

守卫 `tests/test_soc_check_b_20261227.py` 先红 6 后绿 6；窄回归
守卫+首批+compliance a/b/c+hipaa-b+pci-b 41 passed，
security-compliance Soc2 子集 6 passed（`--noconftest` 高载标注，（HUMAN DECISION REQUIRED：未认证，非合规声明）
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；控件 evidence 链接只判形状、假
evidence_id 链接框架层无注册表可对账；手工 gap severity 垃圾钳
medium 为既有契约。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号/真审计。
