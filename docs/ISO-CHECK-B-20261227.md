# ISO-CHECK-B 20261227（国际标准核查续批）

范围：ISO27001 残留一致性面；iso-check 首批、compliance a/b/c、（HUMAN DECISION REQUIRED：未认证，非合规声明）
hipaa a/b、pci a/b、soc a/b 已判定面未重做，探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/compliance_value.py`，
本批修 `src/compliance/iso27001.py` 消费一致性，无第二判定。（HUMAN DECISION REQUIRED：未认证，非合规声明）

## 真缺陷与修复
1. **删控件缩分母 + 篡改 canonical**：删到只剩 1 个 fully，SoA
   total 1；实例 `_canonical` 塞假控件 total 39、篡改标题骑行。
   现 canonical 为模块模板（实例篡改不认），分母固定 38，
   删除/篡改行读 not_started applicable，写面重建 canonical 行；
   无 justification 排除读 applicable + not_started，不藏控件。
2. **状态绕过**：`update_status(NOT_APPLICABLE)` 无 justification
   照排除（绕 set_applicability 门），not_started 直跳 CERTIFIED。
   现排除须 method 作 justification，CERTIFIED 须先 FULLY。
3. **SoA 假对账/过期**：篡改计数内部自洽（total 2 fully 2）照读，
   控件变更后旧 SoA 照呈 current。现 get_soa 与当前判定控件
   逐项对账，不符/过期读 None。
4. **风险一致性**：ACCEPT 无 justification 照收且 status 不变、
   假控件 id（A.99.9/banana）照骑行、residual 高于 inherent
   照收、accepted 风险可 reassess 改级而 justification 残留。
   现 ACCEPT 须 justification 且 status=accepted（终态，
   reassess/treatment/residual 拒绝），controls 只认 canonical
   id（全假拒绝不覆写），residual 不得高于 inherent（存量
   篡改读 None），无 justification 的 accepted 存量读 open。
5. **评估/审计**：评估 risks 假 id 骑行、空 summary 照关闭；
   审计 observations 与 major 合计超 findings、未来审计照
   complete、存量 reversed 日期照呈、存量计数超 findings、
   未来 end 的 completed 照呈。现 risks 只认存量判定风险、
   关闭须 summary、计数钳 findings（写面+存量）、未来审计
   拒绝 complete、reversed 钳 end=start、未来 completed 读
   in_progress。
6. **评审/纠正**：空 attendees/全垃圾 topics 照建、空
   decisions+items 照 complete、next_review_date 过去照收；
   纠正 identified 态 effectiveness/verified_at/completed_at
   篡改照呈。现建评审须判定 attendees+topics，complete 须
   decisions 或 items 且 next 日期在未来，纠正三字段只随
   verified/closed 呈现。
7. **未来日期**：identified_at/last_reviewed_at/approved_at 等
   未来日期照呈。现过去时判定（300s 容差）。

## 验证
- 守卫 `tests/test_iso_check_b_20261227.py` 先红 6 后绿 6 passed。
- 窄回归守卫+iso 首批+compliance 首批 ISO 两测+soc-b+pci-b
  26 passed；security-compliance Iso 子集 7 passed
  （`--noconftest` 高载标注，终态以 CI 为准）。
- compliance 首批一处旧断言同步新契约（假控件/无 justification
  accept 拒绝），tests 零删除。gdpr/hipaa-b 既有红 stash 基线
  同红已核（非本批）。
- ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；纠正直跳 closed/verified 既有
契约保留（effectiveness 呈现已一致化）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真审计。
