# OpenSearch 审计登记（2026-12-29）

对象：opensearch-project/OpenSearch，队列第 122（约 1.4 万星，
队列快照），HEAD `02a625d`。LICENSE.txt 原文核实 **Apache-2.0**
（README 明示 Apache v2.0，含部分 Apache 许可的 Elasticsearch
代码），可直接用代码保留声明；本批只学设计未复制代码。只静态
审计公开 LICENSE/README 纯文本，临时克隆已清理，未安装未运行
未碰真实集群/账号。贸易只是贾维斯其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload must
  精确钉 space_id）、混合 alpha 融合判定（Weaviate 批）、分阶段
  排序判定（Vespa 批）、错字容忍判定（Typesense 批）、无默认
  模型、花费上限、遥测默认关。它是分布式引擎无审批权威，
  托管服务默认面不学。
- 缺且值得学（已落地）：**深分页判定**——from+size 超结果窗
  （10000）每分片全量收集排序，scroll 钉 segment 已弃用，
  活索引 offset 分页会重复/漏条。落地
  `search_value.judged_deep_paging/deep_paging_may_run` 唯一
  权威：浅页 `window`，深页须 PIT + 有界 keep-alive（≤86400s）
  + 唯一排序 tiebreaker 才 `pit_search_after`，超窗无 PIT 读
  `refuse_deep_window`，scroll 读 `refuse_scroll_deprecated`，
  Space 未精确钉读 `refuse_no_space`，垃圾读 None 永不猜计划。
- 不学：整套 Java 分布式引擎当第二检索权威、托管 OpenSearch
  Service 默认、ISM/安全插件整包、基准分当可靠性。
- 登记触发：refresh 可见性判定（近实时刷新间隔与写后读）、
  replica 晋升判定、search pipeline 处理器顺序判定、k-NN
  ef_search 有界判定，待真检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家 PIT+search_after 深翻亿级真跑、混合检索一条查询，
贾维斯只有判定真检索没接——判定本批还账，真接线仍欠，还账
标准真语料深翻页不重不漏给 Hughes 看；法1 约 1.4 万星真
发布能装，对 CI 红/真后端没接/Windows 没验/正式包没有/
Release 为零老四条全欠，黑粉顶死盯着；法23 人家装上就能
查，贾维斯搜索框零、下载点空气；法29 任一活抽查：查旧
文件深翻页与订机票陪聊天同级，不是核心，哪件都没真接通。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归
opensearch+vespa+typesense 12 passed（--noconftest 标注，
终态以 CI 为准），ruff F,E9 净。未验：CI 终态、全量
conftest、真检索/真集群、Windows 真机、对方运行时、
Hughes 目检。
