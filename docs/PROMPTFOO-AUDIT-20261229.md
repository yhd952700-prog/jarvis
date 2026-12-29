# Promptfoo 审计（2026-12-29，队列49 评测红队）

对象 promptfoo/promptfoo 约2.9万星（队列快照），v0.128.0，
HEAD 15b41af。LICENSE 原文核实 MIT，Copyright (c) Promptfoo
2025，可直接用保留声明；本批只学设计未复制代码。README 明示
已并入 OpenAI、仍 MIT 开源。只静态审计公开 LICENSE/README，
未安装未运行未碰真实账号/模型，临时克隆已清理。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离、无默认模型、花费
  上限、红队 findings 判定、记忆溯源、遥测默认关。它红队
  探针与 model-graded 断言默认花模型钱，贾维斯花费判定更严。
- 缺且值得学（已落地）：断言集判定
  eval_value.judged_assertion_set/assertion_set_may_pass
  唯一权威：确定性断言（contains/is-json/cost/latency 等，
  免费精确）与 model-graded（llm-rubric/g-eval，每查花
  grader token）分开判；model-graded 须明确选定 grader
  模型（无默认模型），确定性集带 grader 拒绝（静默花费）；
  权重精确有界、threshold 在 (0,1]、outcomes 须精确 bool
  对齐，加权达标才 pass，垃圾永不 pass。
- 不学：整套 Node CLI 当第二评测权威、红队探针默认对真实
  目标跑、云/付费版默认面、基准分当可靠性、默认 grader。
- 登记触发：矩阵结果（prompt×provider×case）判定面、红队
  插件/策略清单判定、cost/latency 断言上限判定、CI 退出码
  门，待真评测接线。

## 逐点嘲讽还账（无禁区）
1. 人家确定性/model-graded 分明、加权阈值有判定，贾维斯
   连断言集判定都没有——本批还账，真评测接线仍欠。
2. 人家被 OpenAI 收购还保持 MIT 真发布，贾维斯 CI 红/
   真后端没接/Windows 没验/正式包没有/Release 为零——
   全欠，黑粉顶死盯着。
3. 人家 eval 进 CI 失败即拦，贾维斯全绿链接欠几周——欠着。

## 验证
守卫先红 ImportError 后绿4，窄回归见 journal（--noconftest
标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、真评测/真 grader、Windows
真机、对方运行时、Hughes 目检。
