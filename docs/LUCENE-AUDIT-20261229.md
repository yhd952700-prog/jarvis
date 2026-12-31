# Lucene 审计登记（2026-12-29）

对象：apache/lucene，队列 146 编号内未单列、此前未审，巡逻
补审（Elasticsearch/OpenSearch/Solr 的底层库）。LICENSE.txt
原文核实 **Apache-2.0**（Copyright 2001-2025 The Apache
Software Foundation，NOTICE.txt 同步核），可直接用代码保留
声明；本批只学设计未复制代码。只静态读公开 LICENSE/NOTICE
纯文本，临时克隆已清理，未安装未运行未碰真实索引/账号。
贸易只是贾维斯其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload
  must 精确钉 space_id）、混合 alpha（Weaviate）、分阶段排序
  （Vespa）、错字容忍（Typesense/Meilisearch）、搜索可见性
  （Elasticsearch）、深分页（OpenSearch）、无默认模型、花费
  上限、遥测默认关。它是 Java 库无审批权威，JVM 运行时面
  不学。
- 缺且值得学（已落地）：**分析器配对判定**——分析是索引与
  查询之间的契约，两边分词不一致词项永远对不上：中文用
  smartcn/CJK 建索引、用 standard 查（或反过来）静默返回
  空，keyword 精确 id 用分析文本查也漏。落地
  `search_value.judged_analyzer_pair/analyzer_pair_may_search`
  唯一权威：同名 `matched`；已知有意不对称（索引 edge_ngram
  前缀、查询 synonym 扩展）须逐字声明该确切配对才
  `declared_asymmetry`；其余不一致读
  `refuse_analyzer_mismatch`，Space 未精确钉读
  `refuse_no_space`，垃圾读 None 永不猜。
- 不学：整套 Java 引擎当第二检索权威、JVM sidecar 默认面、
  codec/segment 格式整包、基准分当可靠性。
- 登记触发：BM25 参数判定（k1/b 界）、maxClauseCount 有界
  判定、commit/NRT reader 重开判定、stored vs doc-values
  字段判定，待真检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家分析链/BM25/segment 合并真跑几十年、半个搜索世界
的底座，贾维斯只有判定真检索没接——判定本批还账，真接线
仍欠，还账标准真中文语料建索引真查给 Hughes 看；法1 人家
真发布能装，对 CI 红/真后端没接/Windows 没验/正式包没有/
Release 为零老四条全欠，黑粉顶死盯着；法23 人家库拿来
就能建索引，贾维斯搜索框零、下载点空气；法29 任一活抽查：
搜自己的中文文件与订机票陪聊天同级，不是核心，哪件都没
真接通。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归
lucene+opensearch+meilisearch+typesense 15 passed
（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、真 Lucene/真索引、Windows
真机、对方运行时、Hughes 目检。
