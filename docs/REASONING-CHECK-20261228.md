# 推理核查 2026-12-28

范围：CoT / 演绎 / ReAct 残留新形状；reflect/critique/score/reason
已判定面未重做，探针只临时目录先实证全中。判定归唯一权威
`src/common/reasoning_value.py`（trace/path 判定委托，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **ReAct 未授权工具照执行**：decision 选 `available_tools` 外工具
   照跑 act_fn。现工具名判定+名单执法，未授权不执行记观察+
   no-progress；裸字符串 tools 拒绝不拆字符。
2. **空/垃圾 final 假成功**：空答案、`is_final="false"`、None 答案、
   secret 答案、垃圾 decision（dict/None）照 success 或崩。现
   exact True+判定非空答案才成功，垃圾 decision 读 ERROR。
3. **垃圾 result/循环 input 崩**：非 str output 崩、success="false"
   读真、循环 action_input 递归 hash 崩。现 result 判定 fail-closed，
   action_key 有界循环安全类型标记（1/"1"/True distinct）。
4. **演绎影子身份/垃圾事实**：全角/尾随空格前提与规则条件两身份
   不触发；空/填充/secret 事实照触发；conclusion 原样进 to_dict；
   context 裸字符串拆字符；provider dict 结论照骑。现 fact_key
   NFKC+空白折叠一身份，垃圾事实拒绝，conclusion 判定，
   context list/tuple 判定，provider 垃圾读 invalid+confidence 0。
   premises/rules/conditions 帽 1000。
5. **CoT finalize/矛盾子串**：未知/重复 premises 照骑、二次
   finalize 两 final 且默认前提含旧 final；矛盾子串 all∈small、
   no∈know 误判。现 finalize 校验+去重+已 finalize 拒绝，
   默认前提排除 correction/final，矛盾词界探针。
   step content 判定必填（secret/填充拒绝），justification/
   metadata 判定，步数帽 1000，min_confidence 真门。
6. **repr 泄 secret**：ReasoningStep/Contradiction/Result/
   ReActStep/Result/Decision/ToolResult 默认 repr 泄内容。
   现安全 repr 只报判定字段。

## 验证

守卫 `tests/test_reasoning_check_20261228.py` 先红 6 后绿 6；
窄回归 comprehensive+reasoning/reflect/critique/score/reason
**96 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）；action_timeout 仍未真执行超时（同步回调无安全
中断口径，未自创）；overall 无维度分数待 Hughes 定（score-c）。
部署注意：未授权工具今后不执行，空 final 读 ERROR，影子事实
读同一身份，垃圾事实/内容今后拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型/真工具。
