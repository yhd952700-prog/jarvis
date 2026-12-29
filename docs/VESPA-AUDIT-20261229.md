# Vespa 审计登记（2026-12-29）

对象：vespa-engine/vespa，约 7.1 万星级（快照口径不一，未实测星数），
HEAD `b82421f`。LICENSE 原文核实 **Apache-2.0**（README 明示全仓
Apache 2.0），可直接用代码保留声明；本批只学设计未复制代码。
只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行
未碰真实集群/账号。贸易只是贾维斯其中要干的活，不单列核心；
本审按通用检索/排序核心对照。队列文件未单列 Vespa（巡逻补审），
此前未审。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离、混合 alpha 融合判定
  （Weaviate 批）、payload 过滤判定（Qdrant 批）、无默认模型、
  花费上限、遥测默认关。它是分布式引擎无审批权威，云托管
  默认面不学。
- 缺且值得学（已落地）：**分阶段排序判定**——便宜第一阶段扫
  全部、昂贵 rerank 只看有界 top 集、global 阶段只看合并
  最优。落地 `search_value.judged_phased_ranking/
  phased_ranking_may_run` 唯一权威：rerank 超候选数读
  `refuse_rerank_exceeds`，超 1000 上限读
  `refuse_rerank_unbounded`，global 超 rerank 读
  `refuse_global_exceeds`，无 Space/无候选拒绝，垃圾计数读
  None 永不猜计划。
- 不学：整套分布式引擎当第二检索权威（已有向量/搜索判定面，
  真引擎选型待实测）、Vespa Cloud 托管默认、张量/ONNX 推理
  整包、应用包运维面整包。
- 登记触发：rank profile 版本钉判定、nearestNeighbor
  targetHits 有界判定、tensor 字段维度判定、feed/visit
  批量判定，待真检索流水线接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家分阶段排序真跑亿级、混合检索一条查询，贾维斯只有
判定层真检索没接——判定本批还账，真接线仍欠，还账标准真
语料混合检索+rerank 真跑给 Hughes 看；法1 人家天天发版
真包能装，贾维斯 CI 红/真后端没接/Windows 没验/正式包
没有/Release 为零——老四条全欠，黑粉顶死盯着；法23 人家
装上就能查，贾维斯搜索框零。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归 +weaviate 8 passed
（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、真检索/rerank、Windows 真机、
对方运行时、Hughes 目检。
