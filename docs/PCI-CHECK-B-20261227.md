# PCI-CHECK-B 20261227

支付核查续批 b：PCI 残留一致性面（首批假控件/篡改容器/failed
扫描季度/审查计数/SAQ 假需求/巨 epoch/无界 store/属性篡改、
compliance-b、hipaa a/b 已判定面不重做）。探针只临时目录先实证
全中，判定仍归唯一权威 `src/common/compliance_value.py`，本批修
`src/compliance/pci_dss.py` 消费一致性，无第二判定。

## 真缺陷与修复

1. **删控件缩分母虚增合规率**：删掉 11 个未实施控件只留 1 个
   已实施，报告 total 1、合规率 100%；篡改标题为 secret 形使行
   被跳过同样缩分母。现报告分母固定 PCI DSS 12 需求、by_goal
   固定映射总数（2/2/2/3/2/1），缺失/篡改行只算未实施。
2. **非季度审查算季度现行**：termination/on_change/banana 审查
   使 `is_quarterly_review_current` 为真。现写面只认
   periodic/quarterly/on_change/termination，季度现行只认
   periodic/quarterly 且 90 天内，篡改类型读 unknown。
3. **干净复扫不清开放漏洞**：同组件多次扫描 findings 全量求和，
   复扫为 0 后开放数仍是旧值（重复计数）。现每组件以最新
   completed 扫描为准（干净复扫清零、报告同口径）；无 completed
   扫描时未修复扫描 fail-closed 计数，failed 复扫不清零。
4. **过期渗透算年度 + 无日期复测**：5 年前渗透仍是「年度」
   渗透；retest_complete 无日期/日期早于测试照读完成。现年度
   窗口 365 天，复测完成须有判定日期且不早于测试日期。
5. **SAQ 补偿控制无依据**：compensation_control=True 无 notes
   无 evidence 照收。现写面拒绝、篡改行读面清 False，须留
   补偿控制工作表引用。
6. **CDE 自相矛盾 + 日期字段骑行**：in_cde=True/in_scope=False
   照存照汇总；scan/pen/review 日期字段与控件评估/CDE 扫描补丁
   日期可为 secret 容器或未来日期原样回调用方。现在 CDE 即
   在范围内（写/读面），日期全走判定 epoch（未来读 None）。

## 验证

- 守卫 `tests/test_pci_check_b_20261227.py` 先红 6 后绿 6。
- 窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

## 残留/未验

存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。SAQ 问题集为调用方自建、无规范题集，
删题缩分母不在本批口径。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号/真 QSA 评估。
