# Opik 审计登记（2026-12-29）

对象：comet-ml/opik，约 2.37 万星（2026-12-29 快照 23,743），
731 releases，HEAD 4ecc437。Comet 的 LLM 可观测/评测平台：
trace/span 树、数据集与实验、LLM-as-judge 指标、在线评测规则、
提示词管理与优化、生产监控。许可证原文核实：根 LICENSE 为
Apache-2.0，全平台（含后端/UI/SDK）可自托管、无 ee/ 目录——
可直接用保留声明；本批只学设计未复制代码。只静态审计公开
README/许可证信息，未安装未运行未碰真实账号/数据，无外部克隆。

## 三堆

- 已有更强：审批门/硬底线、Space 隔离、trace 导出默认关、
  记忆溯源、无默认模型、花费上限、遥测默认关。它自托管默认
  无登录（auth 外部、单租户）且服务器每日匿名统计默认开，
  贾维斯反着关、审批常开更强。
- 缺且值得学（已落地）：在线评测采样判定。此前贾维斯无此
  权威，在线规则抽样打分若用随机数，同一 trace 重入可能翻转
  是否被打分（上游随机采样正是此损耗边）。落地
  `eval_value.judged_online_sample/online_sample_may_score`
  唯一权威：采样决定是 (rule_id, trace_id) 的纯函数
  （sha256 分桶），重入永不翻转、调高采样率永不取消已抽中；
  精确有界 id（无首尾空白）与 [0,1] 精确采样率才判，
  垃圾读 None 永不猜抽。
- 不学：整套 Java/ClickHouse/MySQL/Redis 平台当第二观测权威、
  云托管默认、匿名统计默认开、无登录自托管默认面、基准
  吞吐数字当可靠性、提示词优化器整包。
- 登记触发：feedback score 出处判定（人/代码/judge 三源不混）、
  实验与生产同一 trace 模型接线、数据集版本判定、在线规则
  成本上限判定，待真后端/真 trace 面接通。

## 逐点嘲讽还账（无禁区）

1. 人家在线评测抽样打分、贾维斯连采样判定都没有——本批还账，
   且反着上游随机边做确定性。
2. 人家实验与生产同一 trace 模型可比、贾维斯判定堆山真运行
   没接——登记未还。
3. 人家 2.37 万星 731 个 release 全平台能自托管 vs 贾维斯
   CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——
   全欠，黑粉顶死盯着。
4. 人家统计默认开、无登录自托管是软肋，贾维斯默认关——
   立场更强。

## 验证

守卫 tests/test_opik_audit_20261229.py 先红 ImportError 后绿
4 passed；窄回归 opik+lightpanda 8 passed（--noconftest 标注，
eval_check 收集红为稀疏树缺 src.evaluation 基线，diff 仅追加）；
ruff F,E9 净。未验：CI 终态、全量 conftest、Windows 真机、
对方运行时、真 trace/真在线评测接线、Hughes 目检。
