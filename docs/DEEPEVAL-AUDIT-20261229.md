# DeepEval 审计登记 2026-12-29（队列 51）

对象：confident-ai/deepeval，约 2.05 万星（20,541 快照），HEAD `faddf9f`，v4.3.7，64 releases。
LICENSE.md 原文核实：Apache License Version 2.0（January 2004），可直接用代码保留声明；本批只学设计未复制代码。只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行未碰真实账号/模型。贸易只是贾维斯其中一个功能，本审计按通用验证交付核心对照。

它是什么：LLM 评测框架，pytest 形状的 LLM 单元测试——LLMTestCase + 指标（G-Eval/DAG 自定义、Agent 任务完成/工具正确、RAG 相关性/忠实度、多轮/语音/MCP/多模态指标），每指标 0–1 分带解释，阈值不过 CI 红；LLM-as-judge 或本地 NLP 模型；Confident AI 云平台（追踪/数据集/生产监控）另收费可选。

## 三堆
- 已有更强：审批门/硬底线常开、Space 隔离、无默认模型（它 judge 默认面反着）、花费上限、记忆溯源、trace 导出默认关、拒绝永不读成功。它云账号 highly recommended 默认面，贾维斯本地优先反着。
- 缺且值得学（已落地）：**指标方向+阈值+解释判定**——贾维斯此前只有 unit 分数，没有方向权威，lower-is-better 指标（幻觉/毒性类）读反会把最差输出判过，没解释的 judge 分也能当门。落地 `eval_value.judged_metric_verdict/metric_case_may_pass` 唯一权威：方向精确拼写 higher_is_better/lower_is_better，分数阈值精确 unit（bool/字符串/NaN/越界读 None 永不猜过），边界包含，无有界解释读 refuse_no_explanation 永不放行。
- 不学：云托管默认/账号默认面、judge 默认模型预选、整框架当第二评测权威、合成数据集默认生成面、基准分当可靠性、指标目录整包。
- 登记触发：指标必填字段判定（faithfulness 须 retrieval_context 等）、DAG 确定性 judge 图判定、工具正确性参数判定、合成数据出处标注判定，待真评测面接通。

## 逐点嘲讽还账（无禁区）
1. 人家指标方向阈值解释三件套，贾维斯连方向判定都没有、读反能放行最差输出——本批还账，真评测接线仍欠。
2. 人家 pytest 形状一条命令 CI 门，贾维斯 CI 还红、全绿链接欠几周——欠着。
3. 约 2 万星 64 releases 能 pip 装真跑 vs 真后端没接/Windows 没验/正式包没有/Release 为零——全欠，黑粉顶死盯着。
4. 人家云平台收费划界清楚，贾维斯连正式包都没有——欠着。

## 验证
守卫先红 ImportError 后绿 4 passed；窄回归 deepeval+langfuse 8 passed（eval_check 收集红为稀疏树缺 `src.dual_engine` 基线，diff 纯追加）；ruff F,E9 净；`--noconftest` 标注，终态以 CI 为准。未验：CI 终态、全量 conftest、真评测/judge 模型、Windows 真机、对方运行时、Hughes 目检。
