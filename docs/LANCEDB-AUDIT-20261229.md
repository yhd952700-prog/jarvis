# LanceDB 审计登记（2026-12-29）

对象：lancedb/lancedb，队列第 74，约 1.1 万星（队列快照），嵌入式向量/全文/混合检索，Lance 列式格式版本化表，Enterprise 商业面。
许可证：LICENSE 原文核实 Apache-2.0，可直接用代码保留声明；本批只学设计未复制代码。只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行未碰真实账号/数据。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload must 精确钉 space_id）、集合绑定判定（Chroma 批）、索引判定（FAISS 批）、无默认模型、花费上限、记忆溯源、遥测默认关。它是数据库引擎无审批权威；Enterprise/云默认面不学。
- 缺且值得学（已落地）：表版本钉判定。它每次写产生新版本、旧版本可 checkout/tag 时间旅行；贾维斯此前可复现读没有版本钉权威，读 latest 会在读者脚下移动、实验不可复现。落地 `vector_value.judged_table_version/table_version_may_read` 唯一权威：可复现读必须钉确切版本或已解析 tag 版本，latest 永不算钉，未来版本/tag 未解析/垃圾读 None 永不读，旧版本读只读。
- 不学：整套 Rust 引擎当第二向量权威（待真检索选型实测）、Enterprise 分布式/云默认、对象存储默认外发、optimize 自动清理旧版本默认（删历史须主人裁定）、基准分当可靠性。
- 登记触发：merge_insert upsert 键判定、schema 加列演进判定、optimize 保留期/清理审批判定、restore 回滚审批判定，待真向量检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家版本化表真跑、tag 时间旅行可复现，贾维斯判定本批还账、真向量检索没接主人日常仍欠；法1 约1.1万星嵌入式装上就能存能搜，对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零全欠；法23 人家 pip 装上真包，贾维斯下载点空气；法52 人家旧版本可查可恢复，贾维斯数据住浏览器、迁移回滚没演练。贸易只是其中要干的活，不单列核心。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归 lancedb+faiss+chroma 12 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。未验：CI 终态、全量 conftest、真向量库/真检索、Windows 真机、对方运行时、Hughes 目检。
