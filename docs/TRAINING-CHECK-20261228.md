# TRAINING-CHECK 20261228

训练残留新形状（job a/b/c、estimate、pricing、export、data/dataset、mlops 已判定面未重做）。
判定：考试证据归 `src/common/job_value.py::exam_report_or_none` 唯一权威；其余接线在
`src/ai/distill_finetune.py`，影子/拆分 secret 委托 grant 权威，不另立副本。

真缺陷与修复：
1. 考试裁定造假残留：passed=True 配 not_implemented 状态、total=0、学生不便宜、
   results 与声称通过率矛盾/缺失，照样登记上岗。现裁定须与自身证据一致
   （evaluated、total>0、学生成本<老师、results 逐题复算通过率）。
2. 重复 example_id 跨训练/考试两边（考试泄漏）且导出重复计数；全角/大写
   exclude id 排除不掉。现 id 折叠去重（首写胜）、exclude 同折叠判定。
3. 跨通道 poll 把别人的任务状态/产出模型写进账本；重放 job id 让 submit 崩。
   现 poll 只写同通道任务，重放读中性拒绝。
4. exam_items 接受 evil list 子类崩、分隔拆分 secret 进 expected_keywords；
   现 exact list/tuple 封顶、拆分 secret 短语剔除。
5. distill_savings 全角 light 漏算；StubChannel 篡改 _jobs 崩 poll、垃圾 epochs
   照收。现 route_grade 折叠判定、_jobs exact dict、epochs 判定。

验证：守卫 tests/test_training_check_20261228.py 先红 5 后绿 5；窄回归
distill_finetune+distill/job a/b/c/estimate+本批 87 passed（--noconftest 高载标注，
终态以 CI 为准）；既有三处正例报告配套补全考试证据（契约收紧，不降断言）；
ruff F,E9 本批文件净（既有 test_distill_finetune 旧 F401/F841 未动）；tests 零删除。
premerge 脚本不在稀疏树未跑如实。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
部署注意：极简考试报告（无 status/total/cost/results）今后不登记，须评测器完整报告。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
