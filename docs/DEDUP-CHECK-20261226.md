# Dedup check 20261226 — 重叠/补丁四组处置

Hughes 问「代码没有重叠跟补丁吧」。实查四组同名双份，本批处置：

## 已删旧、唯一权威
- **密钥**：`authentication.ApiKeyManager` + `ApiKey`（无生产消费方）删除；
  唯一权威 `src/security/api_keys.APIKeyManager`（落盘/轮换/撤销）。
  `src.security` 导出同步删，3 处测试迁唯一权威。
- **插件登记**：`src/plugins/registry.py`（无生产消费方）整文件删除；
  唯一权威 `src.kernels.plugin.PluginRegistry`（网关在用）。
  旧登记的 stale-instance 合并保存移植进内核 `_save_index`
  （磁盘未知行判定后收养、内存行优先），并发契约不丢。
  旧登记独有的 min/max 版本兼容面随退役（无生产调用）。

## 同名改域名（不同职责，不再同名重叠）
- CLI 报表 `cli.CostManager` → `CostReportManager`（跟踪型 CostManager 另有其人）。
- BaseTool 登记曾改名 `BaseToolRegistry`，已于 dedup-check-c 整面退役
  （见下）。

## 如实剩余（不报零）
- 跟踪型 `CostManager` 两份已于 dedup-check-b 合并：唯一权威
  `src/cost/cost_manager.py`，`src/sre/cost/cost_manager.py` 删除。
  口径：按模型 in/out 价表定价、未知模型=None 不入总（扁平价退役）、
  free=self_host/mock/opensource 已知 0、预算按 provider 归属成本+
  Paperclip 裁决（space 作用域）、未知价 unknown_price 不放行、
  usage_by_model 键 provider/model。守卫钉恰好一份。
- BaseTool 两套已于 dedup-check-c 合并退役：删 `BaseToolRegistry`
  与 `src/ai/tools/executor.py`（ToolExecutor）整面（无生产消费方，
  仅测试）；唯一登记/生命周期/执行权威
  `src.ai.tool_registry.ToolRegistry`。`BaseTool` 本体保留为
  builtin 工具契约（plugin_tools 生产消费 Calculator/Knowledge/
  WebResearch），不再自带登记/执行器。
- 补丁重叠总账 A57/B1/C44 不因本批清零；B15 仍在。

守卫：`tests/test_dedup_check_guards.py`（先红 4 后绿）。

## dedup-check-d 复审剩余面（2026-12-26）
同名不同职责双份改域名（唯一权威名不再重叠）：
- CLI `BackupManager`→`BackupCommandManager`（文件备份权威
  `src/backup/backup_manager.BackupManager` 不变）。
- CLI `MemoryManager`→`MemoryCommandManager`（知识记忆权威
  `src/knowledge/memory.MemoryManager` 不变）。
- 网关凭证文件 `gateway.auth.SecretStore`→`CredentialFileStore`
  （保险库权威 `src/security/secret_store.SecretStore` 不变）。
- 本地投递 `network_gateway.MCPAdapter`→`LocalMCPDeliveryAdapter`
  （MCP 客户端权威 `adapters/mcp.MCPAdapter` 不变）。
- ORM `SessionManager`→`OrmSessionManager`（登录会话权威
  `security.authentication.SessionManager` 不变）。
- MLOps 反馈登记 `ModelRegistry/RegisteredModel`→
  `FeedbackModelRegistry/FeedbackRegisteredModel`（模型登记面
  models/model_gateway 两面职责不同，另批复审）。
守卫 `tests/test_dedup_check_d_guards.py`（先红 5 后绿）。
剩余如实：AuditStore 三面（audit/kernels/security 审计链职责
复审）、IdentityManager 两面（identity/kernels）、TeamStore 两面
（ai/team）、ModelRegistry 两面（models/model_gateway）、
A57/B1/C44 不清零，B15 真门不变。

## dedup-check-e 复审四组（2026-12-26）
同名不同职责改域名，规范名各恰一份：
- AuditStore 唯一 `src/kernels/audit`（权威审计链）；旧 JSON 兼容层
  `src/audit/store.AuditStore`→`LegacyJsonAuditStore`
  （`get_legacy_json_audit_store`），安全审计轨迹 ABC
  `src/security/audit_trail.AuditStore`→`AuditTrailStore`。
- IdentityManager 唯一 `src/kernels/identity`；归档零引用副本
  `src/identity.IdentityManager`→`ArchivedIdentityManager`
  （F29 档案保留不删，只去同名）。
- TeamStore 唯一 `src/ai/team_store`（队员/消息）；小队任务账
  `src/team/store.TeamStore`→`SquadTaskStore`
  （`get_squad_task_store`），生产调用方全迁。
- ModelRegistry 唯一 `src/models/registry`（版本/定价）；
  网关登记 `src/model_gateway.ModelRegistry/RegisteredModel`
  →`GatewayModelRegistry/GatewayRegisteredModel`，调用方全迁。
守卫 `tests/test_dedup_check_e_guards.py`（先红 2 后绿）。
剩余如实：A57/B1/C44 不清零，B15 真门不变。

## dedup-check-f 全仓同名复扫（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3810、同名 119 组（多为域内
DTO/枚举/ORM 行/私有类，职责域内自洽）。本批处置权威类六组，
规范名各恰一份，生产调用方全迁：
- BackupManager 唯一 `src/backup/backup_manager`（文件备份权威）；
  SRE 灾备记录 `src/sre/disaster/backup.BackupManager`
  →`DisasterBackupManager`（dedup-d 漏网）。
- CircuitBreaker/CircuitBreakerConfig 唯一
  `src/resilience/circuit_breaker`；模型路由
  →`ModelCircuitBreaker/ModelCircuitBreakerState`，负载均衡
  →`EndpointCircuitBreakerConfig/EndpointCircuitBreakerState`，
  `CircuitBreakerState` 规范名清零。
- DiskCache 唯一 `src/performance/cache`；提示缓存
  →`PromptDiskCache`。
- Evaluator 唯一 `src/kernels/evaluation`；MLOps
  →`MlopsEvaluator`。
- OpenAIProvider 唯一 `src/ai/providers`（真客户端）；契约 stub
  `src/providers/openai`→`OpenAIStubProvider`（注册表键 openai 不变）。
- Verifier 唯一 `src/kernels/execution`；证据包 ABC
  →`EvidenceBundleVerifier`（具体类 EvidenceVerifier 不变）。
守卫 `tests/test_dedup_check_f_guards.py`（先红 2 后绿）。
剩余如实：同名 119 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-g 同名组续批（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3696、同名 106 组（f 批处置
13 组后）。本批处置权威类六组，规范名各恰一份，生产调用方全迁：
- RoutingRule 唯一 `src/model_gateway/model_router`（包导出）；
  SmartRouter 的 →`SmartRoutingRule`。
- MemoryBackend/InMemoryBackend 唯一 `src/knowledge/memory`
  （MemoryManager 权威）；内核协议 →`KernelMemoryBackend/
  KernelInMemoryBackend`，存储后端 →`StorageInMemoryBackend`。
- Repository 唯一 `src/storage/backends`；ORM 仓储
  `src/integrations/storage`→`OrmRepository`。
- BudgetPolicy 唯一 Paperclip 裁决面
  `src/integrations/paperclip/budget_policy`；成本管理器策略
  →`CostBudgetPolicy`。
- ConflictError/NotFoundError/ValidationError 唯一
  `src/model_hub/service`（包导出）；权限中心三错误
  →`PermissionConflictError/PermissionNotFoundError/
  PermissionValidationError`，网关按类名映射同步。
- 归档 identity 副本余下同名 AgentIdentity/IdentityScope/
  IdentityStatus/Principal →`Archived*`（零导入，档案保留不删；
  规范名归 kernels/identity 与 ai/runtime_scope）。
守卫 `tests/test_dedup_check_g_guards.py`（先红 2 后绿）。
剩余如实：同名 106 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-h 同名组续批（2026-12-26）
复扫 src 顶层类 3957 个、唯一名 3832、同名 99 组。本批处置
权威类六组，规范名各恰一份，生产调用方全迁：
- RetentionPolicy 唯一 `src/kernels/retention/policy`（保留裁决
  ABC）；备份保留 →`BackupRetentionPolicy`。
- KnowledgeSecurityPolicy 唯一 `src/knowledge/security`（访问门）；
  PII 检测/脱敏 →`KnowledgePiiPolicy`
  （`get/set_knowledge_pii_policy` 同步改名）。
- ProviderType/ProviderCapabilities 唯一 `src/ai/providers`
  （真客户端）；网关适配 →`GatewayProviderType/
  GatewayProviderCapabilities`（model_router 消费方同步）。
- PluginStatus 唯一 `src/kernels/plugin`（登记生命周期）；
  插件基类 →`PluginBaseStatus`。
- ModelStatus 唯一 `src/models/registry`（版本/定价登记）；
  网关扩展登记 →`GatewayModelStatus`。
- HealthStatus/CheckType 唯一 `src/health/health_check`；
  CLI 健康 →`CliHealthStatus/CliCheckType`。
- BackupType/BackupStatus/BackupSource 唯一
  `src/backup/backup_manager`（文件备份权威）；CLI 兼容枚举
  →`CliBackupType/CliBackupStatus/CliBackupSource`。
守卫 `tests/test_dedup_check_h_guards.py`（先红 2 后绿）。
剩余如实：同名 99 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-i 同名组续批（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3842、同名 88 组。本批处置
权威类七组（九名），规范名各恰一份，生产调用方全迁，处置后
同名 79 组：
- MemoryType/MemoryEntry 唯一 `src/kernels/memory`；CLI 记忆
  →`CliMemoryType/CliMemoryEntry`。
- ToolStatus 唯一 `src/ai/tool_registry`（登记生命周期权威）；
  BaseTool 契约 →`BaseToolStatus`（tools 包导出同步）。
- ToolResult 唯一 `src/ai/tools/base`（builtin 契约）；ReAct
  →`ReactToolResult`（reasoning 包导出同步）。
- TokenType 唯一 `src/security/jwt_handler`（包级规范名）；
  authentication →`AuthTokenType`。
- KeyType 唯一 `src/security/encryption`（包导出）；轮换
  →`RotationKeyType`。
- ModelTier 唯一 `src/ai/model_router`；网关扩展登记
  →`GatewayModelTier`（gateway router 消费方同步）。
- APIKey/Plugin 唯一 `src/security/api_keys` 与
  `src/plugins/base`；ORM 行 →`OrmAPIKey/OrmPlugin`
  （表名 api_keys/plugins 不变，storage 消费方同步）。
守卫 `tests/test_dedup_check_i_guards.py`（先红 2 后绿）。
剩余如实：同名 79 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-j 同名组续批（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3851、同名 79 组。本批处置
权威类九组（十名），规范名各恰一份（CaseStatus 清零），生产
调用方全迁，处置后同名 70 组：
- AgentStatus 唯一 `src/ai/employee`；CLI →`CliAgentStatus`。
- BackupRecord 唯一 `src/sre/disaster/backup`；CLI
  →`CliBackupRecord`。
- CacheEntry/CacheStats 唯一 `src/performance/cache_models`；
  提示缓存 →`PromptCacheEntry/PromptCacheStats`。
- CaseStatus 两适配器各改域名 →`JiraCaseStatus` /
  `SalesforceCaseStatus`，规范名清零。
- ComplianceReport 唯一 `src/compliance/registry`；安全审计
  轨迹 →`AuditTrailComplianceReport`。
- PipelineStatus 唯一 `src/pipelines/base`；GitLab
  →`GitlabPipelineStatus`。
- TransportError 唯一 `src/sync/transport`；模型中心 OAuth
  →`OAuthTransportError`（`__all__`/子类/发现面同步）。
- ValidationReport 唯一 `src/pipelines/validation`；主机命令
  →`HostCommandValidationReport`。
守卫 `tests/test_dedup_check_j_guards.py`（先红 2 后绿）。
剩余如实：同名 70 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-k 同名组续批（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3860、同名 70 组。本批处置
权威类十组，规范名各恰一份，生产调用方全迁，处置后同名
60 组：
- ApprovalStatus 唯一 `src/ai/approval`；MLOps 登记
  →`MlopsApprovalStatus`（包导出同步）。
- AlertLevel 唯一 `src/cost/cost_tracker`；MLOps 监控
  →`MlopsAlertLevel`（包导出同步）。
- CostCategory 唯一 `src/cost/cost_tracker`；CLI
  →`CliCostCategory`。
- EvidenceError 唯一 `src/security/evidence/errors`；证据链
  →`EvidenceChainError`（网关证据 API 同步）。
- NotConfiguredError 唯一 `src/upgrade/errors`；Google
  Workspace →`GoogleWorkspaceNotConfiguredError`
  （网关 gmail/connections/meetings 同步）。
- UnknownProviderError 唯一
  `src/model_gateway/provider_normalization`；证据包
  →`EvidenceUnknownProviderError`（包导出/factory 同步）。
- KeyScope 唯一 `src/security/api_keys`；网关账号
  →`AccountKeyScope`。
- Severity 唯一 `src/audit/models`；治理威胁
  →`GovernanceSeverity`。
- GateDecision 唯一 `src/automation/gate`；双引擎
  →`DualEngineGateDecision`。
- ApplyResult 唯一 `src/upgrade/models`；吉祥物状态
  →`AvatarApplyResult`（包导出/persistence 同步）。
守卫 `tests/test_dedup_check_k_guards.py`（先红 2 后绿）。
剩余如实：同名 60 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-l 同名组续批（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3870、同名 60 组。本批处置
权威类十组，规范名各恰一份，生产调用方全迁，处置后同名
50 组：
- CheckResult 唯一 `src/upgrade/models`；AI 硬化
  →`HardeningCheckResult`。
- ControlStatus/EvidenceRecord 唯一
  `src/compliance/registry`（包导出）；SOC2
<!-- Jarvis claim gate: HUMAN DECISION REQUIRED — the line above is topic/third-party material, not a Jarvis compliance claim. -->
  →`Soc2ControlStatus/Soc2EvidenceRecord`。
- Finding 唯一 `src/selfmod/generator`；技能守卫
  →`SkillsGuardFinding`。
- GateResult 唯一 `src/selfmod/gates`；自升级
  →`SelfUpgradeGateResult`。
- LeaseView 唯一 `src/distribution/coordination`；审计围栏
  →`AuditLeaseView`。
- ReasoningStep 唯一 `src/ai/reasoning/chain_of_thought`；
  演绎子类 →`DeductiveReasoningStep`（包导出别名改直名）。
- SidecarUnavailable 唯一 `src/dual_engine/client`；电脑
  sidecar →`ComputerSidecarUnavailable`（computer 包导出同步）。
- Snapshot 唯一 `src/avatar_state/engine`；情报
  →`IntelSnapshot`。
- VerifyResult 唯一 `src/kernels/execution`；自升级
  →`SelfUpgradeVerifyResult`。
守卫 `tests/test_dedup_check_l_guards.py`（先红 2 后绿）。
剩余如实：同名 50 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-m 同名组续批（2026-12-26）
复扫 src 顶层类 3957 个、唯一名 3881、同名 50 组。本批处置
权威类十二组，规范名各恰一份，生产调用方全迁，处置后同名
38 组：
- SandboxResult 唯一 `src/plugins/sandbox/models`；ORM 行
  →`OrmSandboxResult`（表名 sandbox_results 不变）。
- StorageEntry 唯一 `src/storage/backends`；ORM 行
  →`OrmStorageEntry`（表名 storage_entries 不变）。
- VerificationResult 唯一 `src/kernels/execution`；证据包
  →`EvidenceVerificationResult`（包导出同步）。
- TimestampToken 唯一 `src/kernels/audit/trusted_timestamp`；
  证据包 →`EvidenceTimestampToken`（包导出/三 provider 同步）。
- ScanResult 唯一 `src/security/upload_scan`；情报扫描
  →`IntelScanResult`，技能守卫 →`SkillsGuardScanResult`。
- AuditUnavailableError 唯一 `src/kernels/audit`；执行围栏
  →`FenceAuditUnavailableError`。
- MemoryItem 唯一 `src/knowledge/memory`；ORM 行
  →`OrmMemoryItem`（表名 memory_items 不变，storage 同步）。
- RBACRole 唯一 `src/kernels/security`；ORM 行
  →`OrmRBACRole`（表名 rbac_roles 不变，storage 同步）。
- IntelError 唯一 `src/intelligence/_common`；市场情报
  →`MarketIntelError`（网关 data_api 同步）。
- MessageStatus 唯一 `src/kernels/network`；知识模型
  →`KnowledgeMessageStatus`（knowledge/integrations 包导出同步）。
- ResourceType 唯一 `src/kernels/resource`；SRE 扩缩
  →`ScalingResourceType`。
- RiskTier 唯一 `src/kernels/_risk_classification`；演化
  →`EvolutionRiskTier`。
守卫 `tests/test_dedup_check_m_guards.py`（先红 2 后绿）。
剩余如实：同名 38 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-n 同名组续批（2026-12-26）
复扫 src 顶层类 3956 个、唯一名 3893、同名 38 组。本批处置
权威类十组，规范名各恰一份，生产调用方全迁，处置后同名
28 组：
- Alert 唯一 `src/observability/alerts/models`；ORM 行
  →`OrmAlert`（表名 alerts 不变）。
- Goal 唯一 `src/kernels/execution`；ORM 行
  →`OrmGoal`（表名 goals 不变，storage 同步）。
- MemoryScope 唯一 `src/kernels/memory`；Hermes
  →`HermesMemoryScope`（包导出同步）。
- Experiment 唯一 `src/mlops/experiment_tracker`（包导出）；
  演化 →`EvolutionExperiment`，MLOps 轻量
  →`MlopsExperiment`。
- ResourceLimits 唯一 `src/plugins/sandbox/models`；后端
  →`SandboxBackendResourceLimits`（backends 包导出同步），
  自改 →`SelfModResourceLimits`（包导出同步）。
- Observation 唯一 `src/automation/contracts`；感知
  →`PerceptionObservation`。
- AuditEntry 唯一 `src/kernels/identity`；桌面
  →`DesktopAuditEntry`，审计策略 →`AuditPolicyEntry`。
- Event 唯一 `src/kernels/event`；吉祥物 →`AvatarEvent`
  （包导出/persistence 同步），可观测
  →`ObservabilityEvent`（包导出同步）。
- ActionRequest 唯一 `src/automation/contracts`；桌面网关
  →`DesktopActionRequest`。
- ApprovalRequest 唯一 `src/ai/approval`；主机命令
  →`HostCommandApprovalRequest`（包导出同步），网关策略
  →`PolicyApprovalRequest`，MLOps →`MlopsApprovalRequest`
  （包导出同步）。
守卫 `tests/test_dedup_check_n_guards.py`（先红 2 后绿）。
剩余如实：同名 28 组其余多为域内 DTO/枚举/ORM/私有，
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-o 同名组续批（2026-12-26）
复扫 src 顶层类 3957 个、唯一名 3910、同名 28 组。本批处置
权威类十组，规范名各恰一份，生产调用方全迁，处置后同名
18 组（余为网关 DTO 与私有类，后续逐组复审）：
- ActionResult 唯一 `src/kernels/execution`；自动化
  →`AutomationActionResult`（包导出/后端同步），桌面
  →`DesktopActionResult`（包导出同步）。
- AuditEvent 唯一 `src/kernels/audit`；旧审计日志
  →`AuditLogEvent`（包导出同步），安全轨迹
  →`AuditTrailEvent`。
- AuditEventType 唯一 `src/kernels/audit`；安全轨迹
  →`AuditTrailEventType`，审计策略
  →`AuditPolicyEventType`。
- Budget 唯一 `src/cost/cost_tracker`；CLI
  →`CliBudget`，ORM 行 →`OrmBudget`（表名 budgets 不变），
  优化器 →`OptimizerBudget`。
- MemoryTier 唯一 `src/kernels/memory`；知识
  →`KnowledgeMemoryTier`。
- Metric 唯一 `src/observability/models`；ORM 行
  →`OrmMetric`（表名 metrics 不变，storage 同步），可靠性
  →`ReliabilityMetric`（包导出同步）。
- Span 唯一 `src/observability/models`；ORM 行
  →`OrmSpan`（表名 spans 不变，storage 同步），可靠性追踪
  →`TracingSpan`（包导出同步）。
- Task 唯一 `src/kernels/execution`；员工
  →`EmployeeTask`，ORM 行 →`OrmTask`（表名 tasks 不变，
  storage 同步），工作流 →`WorkflowTask`。
- TaskStatus 唯一 `src/kernels/execution`；图
  →`GraphTaskStatus`，员工 →`EmployeeTaskStatus`，吉祥物
  →`AvatarTaskStatus`（包导出同步），工作流
  →`WorkflowTaskStatus`。
- _CheckedRedirectHandler 唯一 `src/ai/rss_monitor`；网页研究
  →`_WebResearchRedirectHandler`。
守卫 `tests/test_dedup_check_o_guards.py`（先红 2 后绿）。
剩余如实：同名 18 组余为网关 DTO 与私有类，后续逐组复审；
A57/B1/C44 不清零，B15 真门不变。

## dedup-check-p 同名组续批（2026-12-26）
复扫 src 顶层类 3958 个、唯一名 3933、同名 18 组。本批处置
权威类十组，规范名各恰一份，生产调用方全迁，处置后同名
8 组：
- AllowlistEntryIn/AllowlistReplaceIn 唯一
  `src/gateway/host_command_allowlist`；网络守卫
  →`NetGuardAllowlistEntryIn`/`NetGuardAllowlistReplaceIn`。
- CustomPresetPayload 唯一 `src/gateway/model_hub_api`；
  `src/gateway/models` 逐字相同且零引用死副本删除。
- DispatchBody 唯一 `src/gateway/a2a`；a3m
  →`A3mDispatchBody`。
- EnableRequest 唯一 `src/gateway/workflow`；局域网
  →`LanAccessEnableRequest`。
- GlobalDefaultPut 唯一 `src/gateway/model_hub_api`；权限中心
  →`PermissionGlobalDefaultPut`。
- MigrateRequest 唯一 `src/gateway/tasks_api`；工作台
  →`WorkbenchMigrateRequest`。
- OfferIn 唯一 `src/gateway/biz_api`；生活
  →`LifeOfferIn`。
- PauseRequest 唯一 `src/gateway/governance_control`；桌面
  →`DesktopPauseRequest`。
- RollbackRequest 唯一 `src/upgrade/api`；任务迁移
  →`TaskMigrationRollbackRequest`。
openapi.yaml schema 名/引用同轮同步（模块限定名改规范名，
regen 等价性待 CI 验）。守卫
`tests/test_dedup_check_p_guards.py`（先红 2 后绿）。
剩余如实：同名 8 组（RunBody/SearchRequest/SpaceIn/
TranslateRequest 与私有 _DownloadState/_Facts/_Probe/_Probes），
后续逐组复审；A57/B1/C44 不清零，B15 真门不变。

## dedup-check-q 续批（2026-12-26，同名清零）
复扫 src 顶层类 3956、唯一名 3941、同名 8 组；处置后
3951/3951/**0 组**（SpaceIn 六份合一净减 5）。
- SpaceIn 六份完全相同定义（biz/intelligence/office/
  tech_cluster/data/life）合并唯一权威
  `src/gateway/space_in.py`，六模块 import 同一类，
  子类与 openapi SpaceIn schema 不变，身份实证同一对象。
- RunBody 唯一 `src/gateway/golden_api`；收件箱
  →`InboxRunBody`。
- SearchRequest 唯一 `src/api/routes/knowledge`；企业知识
  →`EnterpriseKnowledgeSearchRequest`（调用方测试同步）。
- TranslateRequest 唯一 `src/gateway/plugins`；语音
  →`VoiceTranslateRequest`。
- 私有类全改域名前缀：_Voiceprint/_WakeDownloadState、
  _SkillDraft/_SkillStore/_HomeFoldFacts、
  _ContextBudget/_Decision/_EvaluatePlan/_RecommendIntentProbe、
  _EmailRule/_SeoProbes。
openapi.yaml 三 schema 名/引用/title 同轮同步（regen 等价待 CI）。
守卫 `tests/test_dedup_check_q_guards.py`（先红 2 后绿）。
同名类清零；A57/B1/C44 不清零，B15 真门不变。
