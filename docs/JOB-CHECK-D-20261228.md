# JOB-CHECK-D 20261228

作业残留新形状核查；job 首批/b/c 已判定面未重做，探针只
临时目录先实证全中。判定仍归唯一权威 `src/common/job_value.py`
（新增 `job_status_or_none`，影子键委托 catalog 权威），不另立
副本。24 家嘲讽常开到变态真狠，本批还账点：裸考试行造假上岗、
大写终态被降级、账本费用改写、桩通道冒充付费通道。

## 真缺陷与修复
1. **裸考试证据**：results 只有 pass/fail、无 question 的行重复
   total 次照登记上岗。现每行须带判定 question（真评测器恒带），
   影子已知键（全角 passed/status/sha256 等）旁 exact 键照骑
   报告/记录/快照，现拒绝；空数据集快照 count=0 照提交，现
   count≥1；`alice::b` 双冒号第二身份拒绝，`llama3:8b` 保留。
2. **状态大小写终态丢失**：存量 `SUCCEEDED` 读 unknown，终态
   保护失效，第二条记录降级 failed。现状态规范折叠一拼写
   （写面/读面同判，通道口径一致）。
3. **账本改写/状态回退/竞态**：estimated_cost 49→0 照改写、
   running→submitted 照回退、查-写不在同一锁内两条竞态同过。
   现费用是账本身份、活状态不回退、查写同锁原子。
4. **桩通道冒充**：is_stub=True 命名 openai 照提交并记账为付费
   通道；原始快照（含 extra api_key）直达通道；核实回复是活
   dict 引用，改回复即开付费门。现桩身份须带 stub 标记名
   （stub-pricey 合法）、通道只收判定快照+jsonl、核实回复副本。
5. **垃圾前缀藏行**：10000 条垃圾作业行藏掉全部真作业
   （list LIMIT），10000 条非 light 账行藏掉 light 节省账。
   现有界扫描 100000、收集判定上限。节省账缺计数默认 0 读
   ok 零节省，现读 unknown。
6. **桩名后缀/微估算**：`stub`/`student-stub`/`stub.student`
   不带桩标登记；真通道微小正估算四舍五入 0.0 读免费。
   现桩名全拼写判定、真估算正数不读零。

## 验证
守卫 `tests/test_job_check_d_20261228.py` 先红 6 后绿 6；
窄回归 job 首批/b/c/d + training + exam-b 34 passed、
distill_finetune + pricing 21 passed（`--noconftest` 高载
标注，终态以 CI 为准；error_types 红为稀疏树缺根文件，
补齐后单跑绿）；旧守卫裸考试结果配套补真题面（非降断言）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：无 question 考试报告今后拒绝登记，
影子键/空数据集快照拒绝，费用与状态不可回退，桩通道须带
stub 标记名。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真付费通道。
