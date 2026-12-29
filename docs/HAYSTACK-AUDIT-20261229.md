# Haystack 审计登记（2026-12-29）

对象：deepset-ai/haystack，约 2.73 万星（27,347 快照），258 releases，AI 编排/RAG 管线框架。
许可证：GitHub 仓库页核实 Apache-2.0，可直接用代码保留声明；本批只学设计未复制代码。只静态审计公开仓库页/README，未安装未运行未碰真实账号/模型。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离、无默认模型（它示例默认云模型）、花费上限、记忆溯源、遥测默认关（它匿名统计默认开须 opt-out，贾维斯反着）。
- 缺且值得学（已落地）：RAG 管线连接判定。Haystack 组件带类型、connect 时校验；贾维斯此前管线接线靠猜，生成器喂原始文档、写入器喂提示词都没判定拦。落地 `knowledge_value.judged_rag_connection/rag_connection_may_wire` 唯一权威：索引 converter→splitter→embedder→writer、查询 retriever→ranker→prompt_builder→generator 才 connect，类型对不上 refuse_type_mismatch，垃圾组件名读 None 永不接线。
- 不学：整套框架当第二 RAG 权威、企业版/云默认面、遥测默认开、组件目录整包、基准分当可靠性。
- 登记触发：管线 YAML 序列化版本判定、混合检索 joiner 权重判定、条件路由判定、管线运行追踪判定，待真 RAG 接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家真 RAG 管线真检索真生成，贾维斯连接判定本批还账、真检索没接主人日常仍欠；法1 约2.7万星 258 个 release 对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零全欠；法23 人家 pip 装上能跑，贾维斯下载点空气。贸易只是其中要干的活，不单列核心。

## 验证
守卫先红 ImportError 后绿，ruff F,E9 净，--noconftest 标注终态以 CI 为准。未验：CI 终态、全量 conftest、真 RAG/真模型、Windows 真机、对方运行时、Hughes 目检。
