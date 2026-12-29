# Meilisearch 审计登记 2026-12-29

对象：meilisearch/meilisearch（队列 121，约 6 万星），即时混合搜索 Rust 引擎，静态审计。
许可证：LICENSE 原文 `SPDX-License-Identifier: MIT AND OpenLDAP AND BUSL-1.1`——核心 MIT 可直接用保留声明，LMDB 连接（heed）OpenLDAP，标记 Enterprise Edition 的文件 BUSL-1.1（非生产可用、生产须商业许可、四年后转 MIT）只学不拿不绕。临时克隆已清理，未安装未运行未碰真实账号/数据。贸易只是贾维斯其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离、无默认模型、花费上限、记忆溯源、遥测默认关、混合检索 alpha 判定（Weaviate 批）、集合绑定判定（Chroma 批）。它云托管默认面、EE 分片不学。
- 缺且值得学（已落地）：错别字容忍预算判定唯一权威 `search_value.judged_typo_expansion/typo_expansion_may_run`——一错从 5 字符起、两错从 9 字符起、永不超两错；短词不扩（一错命中半本词典）；禁用词不扩；带数字词（型号/SKU）默认不扩、须显式允许（一错是另一个产品不是纠正）；精确命中永远排在纠正命中前；垃圾读 None。
- 不学：整套 Rust 引擎当第二搜索权威（待真搜索选型实测）、EE 分片/复制/S3 快照（BUSL）、云账号默认、searchandising 付费置顶默认面、基准分当相关性证据。
- 登记触发：排序规则桶序判定（words/typo/proximity/attributeRank/sort/wordPosition/exactness 只破平局）、前缀搜索判定、filterable/sortable 属性声明判定、主键判定、hybrid semanticRatio 判定，待真搜索接通。

## 嘲讽还账（60 法，每完成必带）
- 法2 他们有的：打错字即时出结果、排序规则可解释、单二进制装上就能搜；贾维斯判定堆山，真搜索没接主人日常——判定本批还账，真接线仍欠，还账标准真索引真查打错字出对结果给 Hughes 看。
- 法1 旧毫米：约 6 万星真发布 vs CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——全欠，黑粉顶死盯着。
- 法23 下载点：人家一个二进制下载就跑，贾维斯下载点空气。
- 法29 任一活抽查：搜文件与订机票管日程陪聊天同级，贸易只是其中要干的活，哪件都没真接通。

## 验证
守卫先红 ImportError 后绿 3；窄回归 meilisearch+pgvector+lancedb+weaviate 15 passed（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、真搜索引擎/真索引、Windows 真机、对方运行时、Hughes 目检。
