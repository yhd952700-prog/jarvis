# Knowledge / 文件 / RAG 单一权威登记

建立：2026-12-17（分片1 knowledge 收敛，基线 integration/jarvis-2.0 @f8714d42）。
代码登记表：`src/knowledge/authority.py`（`KNOWLEDGE_STORES`，与本文件同口径）。
原则（最高指令第5/6章）：每种实体一个权威数据源、一个写入负责人；派生副本只读
重建；旧路径转 Legacy 只读 Adapter；一公司一 Space，SpaceContext 全层隔离；
归属不明标 global_legacy（`space_id=""`），未归属前不宣称已隔离。

## Space 隔离口径（全层统一）

- 带 Space 上下文（服务端 `require_space_context` 校验 membership，根账号子树
  等效 owner，非成员中性 404）：条目 `space_id` 精确相等才可见，与账号/可见性
  维度取交集；`enterprise` 可见性不跨 Space；global_legacy 不进任何 Space。
- `?space_id=` 省略 = 旧账号口径（兼容既有客户端）；显式 `?space_id=`（空）=
  只看 global_legacy；非空 = 上条精确过滤。客户端自报 Space 不构成上下文。
- 无身份的工具/chat 注入 fail-closed：只看 global_legacy，绝不全局检索。
- 同一账号同名文档跨 Space 是独立文档：向量 doc_id/去重哈希、企业 doc_key
  存储键均收进 Space 命名空间，互不覆盖。

## 存储与检索路径盘点

| 存储 | 角色 | 归属字段 | Space 字段 | 写入负责人 |
|---|---|---|---|---|
| 企业知识库 kb_*（knowledge_enterprise.sqlite3） | 权威（文档/版本/正文） | owner | space_id 列 | ai.knowledge.service |
| 向量索引 knowledge_vectors / Qdrant | 派生副本（语义检索；企业镜像 enterprise:<id> 以企业库为准） | metadata.owner_account_id | metadata.space_id | KnowledgeDocumentService.ingest |
| 企业长期记忆 lt_memories（knowledge_memory.sqlite3） | 权威 | owner | space_id 列 | ai.knowledge.memory |
| 工作台记忆 account_memory_* | 权威（P0 已收敛） | owner/bot tag | space_id 列 | gateway account_memory |
| mem0 适配 | 派生/可选后端 | user_id | metadata.space_id 后过滤 | MemoryManager |
| memory_system memories 表 | Legacy 只读（无生产写入） | user_id | 无（global_legacy 对待） | 无，新写入禁止 |
| kernels/memory memory_entries | Legacy 内部（agent 运行记忆） | 无 | 无 | MemoryKernel；不得作跨 Space 知识源 |
| ai/memory 结构 | 进程内瞬态 | 无 | 无 | 调用方进程 |
| api/knowledge_api 脚手架 | Legacy 只读（未挂载） | 无 | 无 | 无 |
| rag_pipeline/retriever | Legacy 只读 Adapter | 透传 owners | 透传 space_id，默认 fail-closed | 无生产调用方 |
| 工作区文件 accounts/<owner>/ | 账号分区（Space 收敛待排期） | 路径分区 | 无 | gateway files |
| ingest_jobs 台账 | 进程内瞬态 | owner_account_id | space_id | IngestJobManager |

## 回填与迁移

- 三表 `space_id` 列幂等 ALTER（新库建表含列），默认 `''`。
- `scripts/backfill_knowledge_space.py`：dry-run 默认；`--apply` 先整文件备份；
  owner 恰好拥有一家公司才回填其 Space，歧义/未知保持 global_legacy 并计数；
  向量镜像 metadata 同步企业库权威值；重复运行幂等。Qdrant payload 需重镜像，
  脚本明确告警不假装同步。

## 未完成（登记，不宣称完成）

- 工作区文件面 Space 维度（现账号分区）。
- kernels/memory 与 memory_system 的物理退役（现 Legacy 只读登记）。
- Qdrant 镜像 payload 的批量重镜像工具。
- 未带 Space 上下文的旧账号口径仍可读本账号全部 Space 文档（兼容期）；
  前端全量带 Space 后再收紧为必填。
