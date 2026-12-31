# AGREEMENT-CHECK-A 20261228

范围：agreement 残留新形状；metrics/presentation/forecast/evaluator
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威
`sidecar/src/agreement-metrics.ts`（kappa/alpha/majority）+
`src/evaluation/human_eval.py` adapter（标签编码/评分事实），
不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 影子 Space 声明绕过：`【space_id】`/`space_id#`/`@space_id`/
   `tenant_id`/`org_id`/`workspace_id`/`【agreement_space_id】`
   声明其他 Space 照判，exact 声明早已拒绝。现 TS 折叠判定
   拒绝；exact 匹配声明与无关键保留。
2. 影子数据键被忽略：`【annotations_a】`/`annotations#` 旁
   exact 字段第二数据集静默忽略。现拒绝。
3. alpha 溢出造假：有限 1e308 评分平方溢出，value 读
   NaN/null。现按最大绝对值缩放（alpha 尺度不变）判真值
   （[[1e308,-1e308]]x2 = -3）。
4. 超大 code 混同：>2^53 的不同 code 在 JSON/Map 混同，
   majority 造假。现拒绝 >MAX_SAFE_INTEGER。
5. adapter 评分崩/误收：巨整数评分 OverflowError 原样崩，
   bool 评分照收。现 ValueError/TypeError fail-closed。

验证：守卫 tests/test_agreement_check_a_20261228.py 先红 5
后绿 5；与 dual_engine agreement 同跑 11 passed；窄回归
evaluator+forecast-e+metric-d 17 passed（--noconftest 高载
标注，终态以 CI 为准）；tests 零删除。

残留：存量坏行不回写不删。部署注意：上述拼写今后拒绝，
huge 评分今后判真值。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
