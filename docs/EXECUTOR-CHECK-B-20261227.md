# EXECUTOR-CHECK-B 20261227

范围：ActionExecutor 残留面——注入的执行器/账本/解析器形状、账本 claim 判定、执行器 raw 输出判定、回放判定、产物证明。executor 首批（Action/ActionResult）、execution-check（账本门/归属/Goal-Task-Plan）已判定面未重做。探针只临时目录先实证全中。判定扩唯一权威 `src/common/executor_value.py`（callable_or_none/journal_or_none/claim_verdict/judged_output_or_empty/reconcile_output_status/artifact_path_or_none），清洗委托既有 judged_jsonable。

## 真缺陷与修复
1. **假账本放行硬副作用**：`journal=object()`/`"false"` 满足账本门；无 execution_id 时无 claim 调用可崩，硬副作用（network_bus）照执行且无账本。现账本须四方法（claim/idempotent_result/remember/release）全 callable 才算接上，构造/setter/使用时（篡改属性）全判定，垃圾读无账本 fail-closed。
2. **claim 垃圾真值照执行**：账本 claim 返回 `"false"`/1/列表被真值读成已占坑。现只认真 True 执行、真 False 回放、垃圾中性拒绝零执行。
3. **非 callable 假接通**：`capability_executor="x"` 时 has_capability_executor=True。现注入/使用时判定，非 callable 读未接通；resolver 同判。
4. **raw 输出 secret/无界/状态伪造**：执行器返回 dict 原样进结果——api_key 明文、20 万字 blob、success=True 配 status=failed/executed=False、容器键骑行；非 dict 结果 secret/无界骑行；失败 error 里 secret 原文。现输出经 judged 清洗（secret 键丢、secret 文本脱敏、封顶、非 token 键丢），status/executed 与判定对账，error 脱敏。
5. **evil dict 伪造 success**：dict 子类覆写 get() 把 success=False 读成 True 照成功。现判定读清洗后 exact bool，清洗用 unbound 基类访问钩子不跑；回放/结清的 prior/raw 读取同改 unbound。
6. **回放假成功**：账本回放 output `success="false"` 被 bool() 读成成功（缺失默认成功）。现只认真 True 成功。
7. **目录冒充产物**：artifact_currently_exists 对目录返回 True（getsize>0）；声明路径无界/控制字符照收、evil dict get 伪造路径。现只认普通非空文件，路径 exact 有界无控制字符，unbound 读取。

## 验证
守卫 `tests/test_executor_check_b_guards.py` 先红 7 后绿 7。窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）。ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
