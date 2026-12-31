# DAG-CHECK-B 2026-12-28

范围：GoalTaskGraph DAG 残留新形状；dag 首批已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/goal_value.py`（`dag_scan_rows`/`dag_state_loads` 新增于此），不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：重跑毁终态、ready 后永不就绪、影子执行不到、垃圾前缀藏真行、崩溃恢复不了、重复键换账本。

## 真缺陷与修复
1. **重跑毁终态**：已完成图再 execute_graph，终态任务全进 remaining、永不就绪，被 _fail_blocked 判 failed，完成成果一夜清零。现终态任务直接计结果（completed/failed/skipped 原样保留、不重跑），running 残留复位 pending。
2. **ready 后永不就绪**：get_ready_tasks 把 pending 改 ready，_is_ready 只认 pending——查一次就绪，图就再也执行不了且被判 blocked；第二次查 ready 读空。现 pending/ready 同判就绪，查就绪幂等。
3. **影子执行不到/外部 ready 空**：execute_task("ALICE") 在 Alice 旁 读 Task not found；外部行 completed 依赖不计就绪。现影子拼写解析到存储节点（返回规范 id、完成集记规范名，篡改字段先重判定），外部行按自身 completed 行判就绪。
4. **垃圾前缀藏真行**：order/deps/load/merge 先切原始行帽，10000 垃圾行（deps 800）藏掉真行全读空。现扫描窗宽于收集帽（`dag_scan_rows` 100k 扫、10k 收；deps 10k 扫、200 收），垃圾不吃收集帽。
5. **崩溃恢复不了/重复键换账本**：磁盘 running/ready 任务加载原样，首跑即 blocked-failed；executing 目标原样。现 running/ready 恢复为 pending、executing/decomposing 目标恢复为 decomposed（无任务 pending）。状态文件重复 JSON 键后账本静默换掉前账本，现整份拒绝（load 抛 PlannerStateError、save 合并拒绝且原文件不动）；存量 NaN 常量仍加载由字段判定清洗，不砖恢复。
6. **异目标盖章/goal None 崩/汇总读集**：执行 g2 给常驻 g1 盖 executing/completed 章，goal=None 直接 AttributeError，完成集全清抹掉他目标账本；汇总 completed/failed 读完成集，影子集/清集后已完成读 0。现只盖常驻同目标、完成集只同步本目标任务、汇总按 status 计数（新增 skipped 计数）。

## 验证
守卫 `tests/test_dag_check_b_20261228.py` 先红 6 后绿 6；窄回归 dag 首批+b+goal_task_graph 19 passed、goal-check 守卫（含存量 NaN 加载口径）复跑通过（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：终态任务重跑图不再重跑也不再判失败；ready 任务可直接执行；状态文件含重复键今后拒绝加载/合并。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
