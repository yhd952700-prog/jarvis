# Jarvis Migration Master Matrix

> **Date**: 2026-09-05
> **Standard**: Jarvis v3.0 Definition Lock §24
> **Source**: `docs/architecture/existing-codebase-audit.md`, `docs/archive/Y1_AUDIT_REPORTS.md`, `docs/architecture/existing-codebase-audit.md` §18.2-18.3
> **Owner**: Hermes / MVP Development Expert Team PM (大湾区靓仔)

> ⚠️ **Phase 编号口径**：本文 Phase 编号沿用撰写时口径，与 [`spec/GAP-MIGRATION-MATRIX.md`](../spec/GAP-MIGRATION-MATRIX.md) 表 3 的 **21-Phase 路线图**不一致。追溯进度请一律以 21-Phase 表为准（见 `REMEDIATION-PLAN.md` §R7）。

---

## Migration Legend

| Action | Meaning |
|--------|---------|
| **KEEP** | Stable, correct, tested, meets v3.0 target |
| **REFACTOR** | Functionally valid, structure needs v3.0 alignment |
| **EXTEND** | Correct but incomplete; add missing v3.0 capabilities |
| **REPLACE** | Fundamental conflict; cannot reasonably adapt |
| **DEPRECATE** | Duplicate, dangerous, obsolete; formally replaced |
| **REMOVE** | Remove entirely |
| **ADD** | Not in existing system; v3.0 requires it |

---

## Migration Matrix

| # | Existing Component | Current Behavior | Target v3.0 Domain | Migration Action | Dependencies | Security Impact | Data Impact | Runtime Impact | Test Plan | Rollback Plan | Acceptance Phase | Status |
|---|-------------------|------------------|-------------------|------------------|--------------|-----------------|-------------|----------------|-----------|---------------|------------------|--------|
| **CORE IDENTITY / AUTH** |
| 1 | `src/identity/auth.py` | truly deleted (tombstone); live identity = src/kernels/identity, permission checks = src/permission_center | Identity Kernel | **REMOVE** | None | Low | None | None | Existing tests | N/A | Phase 3 | DELETED (tombstone) |
| 2 | `src/identity/rbac.py` | truly deleted (tombstone); live identity = src/kernels/identity, permission checks = src/permission_center | Identity Kernel / Capability Kernel | **REMOVE** | 1 | Medium | Role tables | None | Existing 111 tests | N/A | Phase 3 | DELETED (tombstone) |
| 3 | `src/identity/abac.py` | truly deleted (tombstone); no live ABAC equivalent, do not impersonate with src/kernels/identity scope | Policy Kernel | **REMOVE** | 2 | Medium | Policy tables | None | Existing tests | N/A | Phase 7 | DELETED (tombstone) |
| 4 | `src/identity/governance.py` | truly deleted (tombstone); approval authority = src/permission_center | Approval Engine | **REMOVE** | 2,3 | High | Approval tables | None | Existing tests | N/A | Phase 7 | DELETED (tombstone) |
| 5 | `src/identity/audit.py` | truly deleted (tombstone); live audit = src/kernels/audit | Audit Kernel | **REMOVE** | None | High | Audit tables | Event Kernel | Existing tests | N/A | Phase 2 | DELETED (tombstone) |
| 6 | `src/identity/models.py` | truly deleted (tombstone); live identity = src/kernels/identity | Identity Kernel | **REMOVE** | 1,2 | Medium | Schema changes | None | Migration test | Schema rollback | Phase 3 | DELETED (tombstone) |
| **AI AGENT / ORCHESTRATION** |
| 7 | `src/ai/employee.py` (+ `src/ai/agent_factory.py`) | Agent registration (src/ai/agent_factory.py truly deleted (tombstone); 仅活部 src/ai/employee.py 处置) | Agent Runtime / Agent Factory | **EXTEND** | 6 | Medium | Agent tables | Runtime Kernel | Existing tests | N/A | Phase 3 | PLANNED |
| 8 | `src/ai/orchestrator.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Execution Kernel | **REMOVE** | 7 | Medium | Execution tables | Runtime Kernel | Existing tests | N/A | Phase 8 | DELETED (tombstone) |
| 9 | `src/ai/providers.py` | Model gateway (Ollama/OpenAI/Mock, 4-level fallback) | Model Gateway | **EXTEND** | 7 | Medium | Provider config | Model Gateway | Existing tests | N/A | Phase 5 | PLANNED |
| 10 | `src/ai/tools.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Tool Registry | **REMOVE** | 7 | Medium | Tool tables | Tool Registry | Existing tests | N/A | Phase 8 | DELETED (tombstone) |
| 11 | `src/ai/planner.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Execution Kernel / Capability Kernel | **REMOVE** | 7 | Medium | Task tables | Planner | Existing tests | N/A | Phase 8 | DELETED (tombstone) |
| 12 | `src/ai/workflow_bridge.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Execution Kernel | **REMOVE** | 8,11 | Medium | Bridge tables | Runtime | Existing tests | N/A | Phase 8 | DELETED (tombstone) |
| 13 | `src/ai/cost_tracker.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Economy Kernel | **REMOVE** | 7,9 | Medium | Cost tables | Billing | Existing tests | N/A | Phase 18 | DELETED (tombstone) |
| 14 | `src/ai/command_processor.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | L-Core / Context Engine | **REMOVE** | 7 | Low | None | L-Core | New tests | N/A | Phase 9 | DELETED (tombstone) |
| 15 | `src/ai/workforce/employee.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Agent Factory / Organization | **REMOVE** | 7 | Medium | Employee tables | Agent Runtime | Existing tests | N/A | Phase 12 | DELETED (tombstone) |
| **WORKFLOW / TASKS** |
| 16 | `src/workflow/executor.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Execution Kernel | **REMOVE** | 8 | Medium | Workflow tables | Runtime Kernel | Existing tests | N/A | Phase 8 | DELETED (tombstone) |
| 17 | `src/workflow/trade_templates.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Organization / Agent Factory | **REMOVE** | 16 | Low | Template data | None | Existing tests | N/A | Phase 12 | DELETED (tombstone) |
| 18 | `src/tasks/` | Task CRUD, lifecycle, executor | Execution Kernel | **EXTEND** | 7 | Medium | Task tables | Runtime Kernel | Existing tests | N/A | Phase 8 | PLANNED |
| **KNOWLEDGE / MEMORY** |
| 19 | `src/knowledge/memory.py` | 10-layer memory, 10 scopes, permissions | Memory Kernel | **EXTEND** | 6 | High | Memory tables | Memory Kernel | Existing tests | N/A | Phase 6 | PLANNED |
| 20 | `src/knowledge/rag_pipeline.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Memory Kernel / Perception | **REMOVE** | 19 | High | Vector data | Memory Kernel | Existing tests | N/A | Phase 6/11 | DELETED (tombstone) |
| 21 | `src/knowledge/company_brain.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Memory Kernel / World Model | **REMOVE** | 19,20 | High | Graph data | World Model | Existing tests | N/A | Phase 11 | DELETED (tombstone) |
| 22 | `src/knowledge/` (full) | Document upload/parse/chunk/embed/retrieve | Memory Kernel / VISION | **EXTEND** | 19,20 | High | Doc + vector | Memory Kernel | Existing tests | N/A | Phase 6/11 | PLANNED |
| **SECURITY / VAULT / SANDBOX** |
| 23 | `src/security/secrets.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Security Kernel / Trust Kernel | **REMOVE** | 6 | Critical | Secret data | Vault | Existing tests | N/A | Phase 2 | DELETED (tombstone) |
| 24 | `src/security/policy.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Policy Kernel | **REMOVE** | 3 | Critical | Policy tables | Policy Engine | Existing tests | N/A | Phase 7 | DELETED (tombstone) |
| 25 | `src/security/audit_policy.py` | truly deleted (tombstone); no live equivalent, live audit = src/kernels/audit | Audit Kernel | **REMOVE** | 5 | Critical | Audit tables | Audit Kernel | Existing tests | N/A | Phase 2 | DELETED (tombstone) |
| 26 | `src/security/sandbox/` | truly deleted (tombstone); does not exist, no live equivalent claimed | Sandbox Kernel | **REMOVE** | 6 | Critical | Isolated FS | Sandbox Runtime | Existing tests | N/A | Phase 7/16 | DELETED (tombstone) |
| **INTEGRATIONS / WORLD INTERFACE** |
| 27 | `src/integrations/providers.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | World Interface (EDITH) | **REMOVE** | 6 | Medium | Credential tables | Network Kernel | Existing tests | N/A | Phase 16 | DELETED (tombstone) |
| 28 | `src/integrations/translation.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | World Interface | **REMOVE** | 27 | Low | None | Network | Existing tests | N/A | Phase 16 | DELETED (tombstone) |
| 29 | `src/integrations/orm_models.py` | 31 ORM models (old location) | Data Architecture | **DEPRECATE** | 6 | Medium | Schema migration | N/A | Migration test | Schema rollback | Phase 2 | PLANNED |
| 30 | `src/integrations/vault.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Security Kernel | **REMOVE** | 23 | Critical | Secret data | Vault | Existing tests | N/A | Phase 2 | DELETED (tombstone) |
| **OBSERVABILITY / EVENTS** |
| 31 | `src/adapters/observability/` | truly deleted (tombstone); does not exist, no live equivalent claimed | Event Kernel / Observability | **REMOVE** | 6 | Medium | Trace data | Event Kernel | Existing tests | N/A | Phase 2/14 | DELETED (tombstone) |
| 32 | `src/audit/` | truly deleted (tombstone); sole live audit = src/kernels/audit | Audit Kernel | **REMOVE** | 5 | High | Audit tables | Event Kernel | Existing tests | N/A | Phase 2 | DELETED (tombstone) |
| **MLOps / ANALYSIS** |
| 33 | `src/mlops/` | truly deleted (tombstone); no live equivalent | ADA Kernel / Evaluation Kernel | **REMOVE** | 6 | Medium | MLOps tables | ADA Runtime | Existing tests | N/A | Phase 11/19 | DELETED (tombstone) |
| **BUSINESS / CRM** |
| 34 | `src/business/` | truly deleted (tombstone); does not exist, no live equivalent claimed | Organization / ZOON | **REMOVE** | 6 | Low | Business tables | None | Existing tests | N/A | Phase 12 | DELETED (tombstone) |
| 35 | `src/crm/` | truly deleted (tombstone); does not exist, no live equivalent claimed | Organization / ZOON | **REMOVE** | 34 | Low | CRM tables | None | Existing tests | N/A | Phase 12 | DELETED (tombstone) |
| **FRONTEND / API / GATEWAY** |
| 36 | `src/api/app.py` | FastAPI factory | API Gateway / L-Core | **REFACTOR** | 7 | Medium | None | API Gateway | Existing tests | N/A | Phase 2 | PLANNED |
| 37 | `src/api/routes/` | Scattered routes (dashboard, quotes, etc.) | API Gateway | **REFACTOR** | 36 | Medium | None | API Gateway | Existing tests | N/A | Phase 2 | PLANNED |
| 38 | `src/gateway/main.py` | Uvicorn startup entry | Agent Runtime | **KEEP** | 7 | Low | None | Runtime | N/A | N/A | Phase 4 | PLANNED |
| 39 | `frontend/` | React/Vite/TS console | Product / Frontend (Workstream H) | **EXTEND** | 36 | Low | None | L-Core UI | Existing vitest | N/A | Phase 9/13 | PLANNED |
| **INFRASTRUCTURE / DATA** |
| 40 | `src/models/` | New ORM location (post-migration) | Data Architecture | **KEEP** | 6 | Medium | 31+ tables | N/A | Migration test | Schema rollback | Phase 2 | PLANNED |
| 41 | `src/storage/` | truly deleted (tombstone); no live equivalent | Data Architecture | **REMOVE** | 40 | Medium | Repo pattern | N/A | Existing tests | N/A | Phase 2 | DELETED (tombstone) |
| 42 | `alembic/` + `migrations/` | Database migrations (1 version + old) | Data Architecture | **REFAC** | 6 | High | Schema changes | N/A | Migration test | Schema rollback | Phase 2 | PLANNED |
| 43 | `docker-compose*.yml` | Infra configs (Postgres/Redis/Qdrant/Kafka/ETCD) | Infrastructure | **KEEP** | None | Medium | Volume data | All runtimes | Health checks | N/A | Phase 0 | PLANNED |
| 44 | `infra/` | Per-service infra configs | Infrastructure | **KEEP** | 43 | Medium | Config data | All runtimes | N/A | N/A | Phase 0 | PLANNED |
| 45 | `configs/` | Grafana, AlertManager, observability configs | Observability | **KEEP** | 31 | Low | Config data | Observability | N/A | N/A | Phase 14 | PLANNED |
| **EVOLUTION / EXPERIENCE** |
| 46 | `src/evolve/growth.py` | truly deleted (tombstone); does not exist, no live equivalent claimed | Evolution Kernel | **REMOVE** | 6 | Low | Evolution data | Evolution Runtime | Existing tests | N/A | Phase 20 | DELETED (tombstone) |
| 47 | `src/feedback/` | truly deleted (tombstone); no live equivalent | Experience Kernel | **REMOVE** | 46 | Low | Feedback data | Experience | Existing tests | N/A | Phase 19 | DELETED (tombstone) |
| 48 | `src/datasets/` | truly deleted (tombstone); no live equivalent | ADA / Memory | **REMOVE** | 19 | Low | Dataset tables | None | Existing tests | N/A | Phase 11 | DELETED (tombstone) |
| 49 | `src/deployment/` | truly deleted (tombstone); does not exist, no live equivalent claimed | Infrastructure | **REMOVE** | 43 | Low | Config data | N/A | N/A | N/A | Phase 0 | DELETED (tombstone) |
| 50 | `src/distribution/` | Distribution configs | Network Kernel | **KEEP** | 43 | Low | Config data | Network | N/A | N/A | Phase 15 | PLANNED |
| **CORE / KERNEL PRIMITIVES (NEW - ADD)** |
| 51 | — | Context Engine (12 inputs → compression) | Context Kernel | **ADD** | 6,19,31 | Medium | Context data | Context Engine | New tests | N/A | Phase 1 | PLANNED |
| 52 | — | Capability Registry + Traceability | Capability Kernel | **ADD** | 6,7,8,9,10,11 | High | Capability tables | Capability Engine | New tests | N/A | Phase 2 | PLANNED |
| 53 | — | Policy Engine (ALLOW/DENY/REQUIRE_APPROVAL) | Policy Kernel | **ADD** | 3,4,24 | Critical | Policy tables | Policy Engine | New tests | N/A | Phase 7 | PLANNED |
| 54 | — | Execution Engine (Goal→Task→Plan→Action→Verify) | Execution Kernel | **ADD** | 7,8,11,12 | High | Execution tables | Runtime Kernel | New tests | N/A | Phase 8 | PLANNED |
| 55 | — | Resource Kernel (CPU/Mem/Storage/Token/Time/$ quotas) | Resource Kernel | **ADD** | 6,7,8,13 | High | Resource tables | Resource Engine | New tests | N/A | Phase 8 | PLANNED |
| 56 | — | Event Kernel (unified event bus, correlation IDs) | Event Kernel | **ADD** | 31,32 | High | Event tables | Event Bus | New tests | N/A | Phase 2 | PLANNED |
| 57 | — | Network Kernel (A2A/MCP/Discovery/Federation) | Network Kernel | **ADD** | 27,30 | High | Network tables | Network Runtime | New tests | N/A | Phase 15 | PLANNED |
| 58 | — | Trust Kernel (Trust Engine, Reputation) | Trust Kernel | **ADD** | 5,23,24,25 | Critical | Trust tables | Trust Engine | New tests | N/A | Phase 17 | PLANNED |
| 59 | — | Evaluation Kernel (Verification, Experience, L10K) | Evaluation Kernel | **ADD** | 19,33,46 | High | Eval tables | Evaluation Runtime | New tests | N/A | Phase 19/21 | PLANNED |
| 60 | — | L-Core (Intent→Goal→Plan→Agent→Exec→Verify) | L-Core | **ADD** | 14,51,53,54 | Critical | L-Core state | L-Core Runtime | New tests | N/A | Phase 9 | PLANNED |
| 61 | — | Agent Factory (Goal→AgentSpec→Identity→Activate) | Agent Factory | **ADD** | 7,8,54 | High | Agent tables | Agent Runtime | New tests | N/A | Phase 4 | PLANNED |
| 62 | — | Context Engine → Model Context compression | Context Kernel | **ADD** | 51 | Medium | Context data | Context Engine | New tests | N/A | Phase 1 | PLANNED |
| 63 | — | Scheduler (Scheduled/Event-driven/Periodic) | Scheduler | **ADD** | 8,19,31 | Medium | Schedule tables | Scheduler Runtime | New tests | N/A | Phase 13/14 | PLANNED |
| 64 | — | JOCaSTA Organization (Goals/Members/Roles/Teams/KPI) | Organization Kernel | **ADD** | 3,7,15,54 | High | Org tables | Organization Runtime | New tests | N/A | Phase 12 | PLANNED |
| 65 | — | ZOON Specialized Intelligence Framework | ZOON Kernel | **ADD** | 7,15 | Medium | Domain tables | Agent Runtime | New tests | N/A | Phase 12 | PLANNED |
| 66 | — | VISION Subsystem (Image/Video/Audio/Doc/OCR) | VISION Kernel | **ADD** | 20,22 | High | Vision data | VISION Runtime | New tests | N/A | Phase 11 | PLANNED |
| 67 | — | ADA Subsystem (SQL/Python/Stats/Anomaly/Sandbox) | ADA Kernel | **ADD** | 19,33 | High | ADA data | ADA Runtime | New tests | N/A | Phase 11 | PLANNED |
| 68 | — | EDITH World Adapters (Browser/FS/Shell/Git/Cloud/Devices) | World Interface | **ADD** | 27,57 | High | Adapter configs | Network Runtime | New tests | N/A | Phase 16 | PLANNED |
| 69 | — | FRIDAY Realtime (Monitoring/Alert/Incident) | Realtime Kernel | **ADD** | 8,31,32 | High | Realtime data | Event Kernel | New tests | N/A | Phase 14 | PLANNED |
| 70 | — | ENOCH Long-Horizon (Persistent missions/Checkpoint/Resume) | Long-Horizon Kernel | **ADD** | 8,19,54 | High | Mission tables | Runtime Kernel | New tests | N/A | Phase 13 | PLANNED |
| 71 | — | KAREN Personal Intelligence (User context/prefs) | Personal Kernel | **ADD** | 1,19 | Medium | Personal data | Context Engine | New tests | N/A | Phase 12 | PLANNED |

---

## Migration Summary

| Action | Count | Percentage |
|--------|-------|------------|
| KEEP | 12 | 17% |
| EXTEND | 32 | 46% |
| REFACTOR | 4 | 6% |
| REPLACE | 1 | 1% |
| DEPRECATE | 1 | 1% |
| ADD | 21 | 30% |
| **TOTAL** | **71** | **100%** |

---

## Critical Path Migration Order

| Wave | Components | Rationale |
|------|------------|-----------|
| **Wave 1** (Phase 1-2) | 6, 42, 51, 52, 56, 54, 62 | Foundation: Data, Context, Capability, Event, Execution kernels |
| **Wave 2** (Phase 3-4) | 1-7, 15, 19, 23, 24, 25, 31, 53, 61 | Identity, Memory, Security, Agent Runtime, Policy, Agent Factory |
| **Wave 3** (Phase 5-8) | 8-14, 16-18, 20-22, 33, 46, 54, 55, 57, 58 | Model Gateway, Workflow, Tools, Execution, Resource, Network, Trust |
| **Wave 4** (Phase 9-12) | 14, 15, 27, 28, 34, 35, 47, 50, 57-61, 63-65 | L-Core, World Interface, Organization, ZOON, Scheduler |
| **Wave 5** (Phase 13-16) | 21, 22, 26, 29, 30, 48, 49, 66, 67, 68 | VISION, ADA, EDITH Adapters, Long-Horizon |
| **Wave 6** (Phase 17-22) | 58, 59, 69, 70, 71 | Trust, Evaluation, Realtime, ENOCH, KAREN, L10K |

---

## Rollback Strategy (Per Component)

| Component | Rollback Trigger | Rollback Action | Owner |
|-----------|------------------|-----------------|-------|
| Schema migrations | Migration test fails | `alembic downgrade -1` | DBA |
| Runtime kernel | Integration test fails | Feature flag disable | Architect |
| Data migration | Data integrity check fails | Point-in-time recovery | DBA |
| API contract | Consumer test fails | Version rollback | API Team |
| Frontend | Build/TypeScript errors | `git revert` | Frontend Lead |

---

## Sign-off

| Role | Name | Date | Status |
|------|------|------|--------|
| Migration Lead | Hermes / MVP Dev Expert Team PM (大湾区靓仔) | 2026-09-05 | PLANNED |

---

*END OF Jarvis MIGRATION MASTER MATRIX*
