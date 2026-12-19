"""Knowledge / 文件 / RAG 单一权威登记（收敛基准，2026-12-17）。

每种知识实体只有一个权威数据源与一个写入负责人；派生副本只读
重建、旧路径只读 Adapter 或登记待退役，禁止多系统无规则双写。
Space 隔离口径统一：带 Space 上下文（服务端校验）时精确相等
fail-closed，``space_id=""`` = global_legacy（归属不明，不猜），
不进任何 Space；未带 Space 上下文的旧账号口径仅作兼容保留。

本模块是登记表（数据），不是新存储层：不持有数据、不转发读写，
避免再造一个权威。人类可读版见 ``docs/knowledge/AUTHORITY.md``。
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

#: role: authoritative（唯一权威）/ derived_replica（派生副本，只读
#: 重建）/ legacy_readonly（旧路径，只读 Adapter，待退役）/
#: ephemeral（进程内瞬态，非权威）/ account_partitioned（账号分区，
#: Space 收敛待排期）。
KNOWLEDGE_STORES: Tuple[Dict[str, Any], ...] = (
    {
        "id": "enterprise_kb",
        "entity": "企业知识文档（分类/版本/正文/分块）",
        "role": "authoritative",
        "storage": "knowledge_enterprise.sqlite3: kb_categories/kb_documents/kb_document_versions/kb_chunks + kb_chunk_fts",
        "code": "src/ai/knowledge/{store,service}.py",
        "write_owner": "src.ai.knowledge.service（HTTP /v1/knowledge/enterprise）",
        "owner_field": "kb_documents.owner",
        "space_field": "kb_documents.space_id / kb_categories.space_id",
        "retrieval": "FTS5 BM25（service.search），Viewer 账号+可见性+Space 交集",
    },
    {
        "id": "vector_index",
        "entity": "语义检索向量索引（含企业文档镜像 enterprise:<id>）",
        "role": "derived_replica",
        "storage": "knowledge_vectors.sqlite3: knowledge_vectors/knowledge_fts/knowledge_document_hashes，或 Qdrant collection",
        "code": "src/knowledge/{documents,vector_store,qdrant_store}.py",
        "write_owner": "KnowledgeDocumentService.ingest（HTTP /v1/knowledge、chat 工具、企业镜像）",
        "owner_field": "chunk metadata.owner_account_id",
        "space_field": "chunk metadata.space_id",
        "retrieval": "hybrid vector+FTS（documents.search），KnowledgeScope 账号+Space 交集；企业镜像以 enterprise_kb 为准、可重建",
    },
    {
        "id": "enterprise_lt_memory",
        "entity": "企业长期记忆（personal/project/employee/enterprise scope）",
        "role": "authoritative",
        "storage": "knowledge_memory.sqlite3: lt_memories/lt_memory_revisions",
        "code": "src/ai/knowledge/memory.py",
        "write_owner": "src.ai.knowledge.memory（HTTP /v1/knowledge/enterprise/memory）",
        "owner_field": "lt_memories.owner",
        "space_field": "lt_memories.space_id",
        "retrieval": "列表/视图按 Viewer 账号+scope+Space 交集；global_legacy 登记满 30 天未认领旧口径默认不可见",
    },
    {
        "id": "account_memory",
        "entity": "工作台员工记忆与决定",
        "role": "authoritative",
        "storage": "account_memory_entries / account_memory_decisions（space_id 列，P0 已收敛）",
        "code": "src/gateway/account_memory.py",
        "write_owner": "gateway account_memory",
        "owner_field": "owner / bot tag",
        "space_field": "space_id",
        "retrieval": "Space 列精确过滤，global_legacy 不进 Space；登记满 30 天未认领旧口径默认不可见，认领清单可查可认",
    },
    {
        "id": "mem0_adapter",
        "entity": "mem0 记忆适配（可选外部后端）",
        "role": "derived_replica",
        "storage": "mem0 配置的向量库（默认 Qdrant）/ InMemory",
        "code": "src/knowledge/memory.py",
        "write_owner": "MemoryManager（space_id 透传+后过滤 fail-closed）",
        "owner_field": "user_id",
        "space_field": "metadata.space_id",
        "retrieval": "user_id + space_id 后过滤",
    },
    {
        "id": "memory_system_legacy",
        "entity": "旧 Memory System（memories 表）",
        "role": "legacy_readonly",
        "storage": "SQLAlchemy memories 表（user_id only，无 Space）",
        "code": "src/knowledge/{memory_system,db,contracts}.py",
        "write_owner": "无生产写入方（仅 memory.py re-export 与测试）；新写入禁止",
        "owner_field": "user_id",
        "space_field": None,
        "retrieval": "Legacy Adapter：只读兼容，归属不明按 global_legacy 对待",
    },
    {
        # B-11 定版（2026-12-19，工程内定）：kernel 是 agent 运行
        # 记忆（episodic/learning/turn/experience）的唯一权威，
        # 不是用户长期记忆权威（那是 account_memory）也不是企业
        # 长期记忆权威（enterprise_lt_memory）；三者实体不同、
        # 无双写同步。画像条目是 personal_context 的派生副本。
        "id": "kernel_memory",
        "entity": "Memory Kernel tiers（agent 运行记忆）",
        "role": "authoritative",
        "storage": "memory_store.db: memory_entries（space_id 列，B-11 已隔离）",
        "code": "src/kernels/memory/{__init__,store,backends}.py",
        "write_owner": "MemoryKernel（agent runtime 内部，非知识库权威）",
        "owner_field": "key/tag 内 principal 标记（profile:/turn:/agent:）",
        "space_field": "space_id（''=global_legacy，30 天认领窗口）",
        "retrieval": "Space 精确相等 fail-closed；无 Space 上下文只看 global_legacy 桶，跨 Space 读不到",
    },
    {
        "id": "ai_memory_structures",
        "entity": "episodic/semantic/working/meta 记忆结构",
        "role": "ephemeral",
        "storage": "进程内数据结构",
        "code": "src/ai/memory/*.py",
        "write_owner": "调用方进程",
        "owner_field": None,
        "space_field": None,
        "retrieval": "进程内；非持久权威",
    },
    {
        "id": "knowledge_api_scaffold",
        "entity": "旧 KB/Collection 脚手架",
        "role": "legacy_readonly",
        "storage": "进程内 dict（未挂载网关，重启即失）",
        "code": "src/api/knowledge_api.py",
        "write_owner": "无（deprecated，只留旧测试回归）",
        "owner_field": None,
        "space_field": None,
        "retrieval": "无语义搜索（空壳已删）；走 /v1/knowledge/search",
    },
    {
        "id": "rag_pipeline_legacy",
        "entity": "旧 RAG pipeline/retriever",
        "role": "legacy_readonly",
        "storage": "无自有存储（读 vector_index）",
        "code": "src/knowledge/{rag_pipeline,retriever}.py",
        "write_owner": "无生产调用方；新检索走 KnowledgeDocumentService.search",
        "owner_field": "透传 owners 过滤",
        "space_field": "透传 space_id 过滤",
        "retrieval": "Adapter：必须带 owners/space_id 过滤，默认 fail-closed",
    },
    {
        "id": "workspace_files",
        "entity": "工作区文件面",
        "role": "account_partitioned",
        "storage": "<workspace>/accounts/<owner>/…（账号分区）",
        "code": "src/gateway/files.py",
        "write_owner": "gateway files（上传只写自己账号空间）",
        "owner_field": "路径账号分区",
        "space_field": None,
        "retrieval": "账号分区 404 隔离；Space 维度收敛待排期（登记未完成）",
    },
    {
        "id": "ingest_jobs",
        "entity": "异步入库任务台账",
        "role": "ephemeral",
        "storage": "进程内（重启失任务记录，数据本身已落 vector_index 或不存在）",
        "code": "src/knowledge/ingest_jobs.py",
        "write_owner": "IngestJobManager",
        "owner_field": "owner_account_id",
        "space_field": "space_id",
        "retrieval": "get/cancel 按 KnowledgeScope 账号+Space 交集",
    },
)


def stores_by_role(role: str) -> Tuple[Dict[str, Any], ...]:
    return tuple(store for store in KNOWLEDGE_STORES if store["role"] == role)


def authoritative_store(store_id: str) -> Dict[str, Any]:
    for store in KNOWLEDGE_STORES:
        if store["id"] == store_id:
            return store
    raise KeyError(store_id)


__all__ = ["KNOWLEDGE_STORES", "stores_by_role", "authoritative_store"]
