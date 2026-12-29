# JARVIS — 文档索引

> **本文件是`docs/` 树的地图**：它回答两个问题 —— **按什么顺序读**，以及
> **每篇文档是"现状"还是"目标态/历史"**。
>
> **覆盖状态（2026-11-08 实测）**：活跃文档 **363** 篇（不含 `archive/` 与
> `spec/incoming/`，也不含本索引自身），本索引**逐一列全 363 篇**。该数字由
> [`scripts/verify_docs_index_coverage.py`](../scripts/verify_docs_index_coverage.py)
> 在 CI 中机械校验：漏列、虚列、目录结构块与真实目录不一致，都会让CI 变红。
>
> **⚠️ 阅读前必读**：本项目里有三类文档，混读会得出相反结论。**先看下面的
> 「文档类别」一节**，再开始读。

---

## 0. 先认清三类文档（最重要的一节）

本仓库的文档不是同质的。把「目标态契约」当成「现状」，或把「历史快照」当成
「当前事实」，会得到与代码相反的结论 —— 这类误读本项目已反复发生。

| 类别 | 标记 | 是什么 | 能不能当作现状引用 |
|---|---|---|---|
| **现状规格** |无标记 | 与代码逐条核对过，含诚实状态头 | ✅ 可以，但要看它的证据日期 |
| **目标态契约** | 文首「设计意图 / 目标态」 | 规定应该是什么，**不是**现在是什么 | ❌ 不能。缺口清单才是现状 |
| **历史快照** | ⚠️ 快照 / 已过时 / DEPRECATED | 某一时刻的观测，保留作演进对照 | ❌ 不能。文首通常已自我否定 |
| **治理/登记册** | LIVING / 持续维护 | 活文档，随项目滚动更新 | ✅ 可以，但要认它的更新时间 |

**判定纪律（项目宪法，仲裁优先级）**：
**代码事实 > KERNEL-CANON > 其余一切**。docstring、同名方法、registry 字段
都**不是**证据。文档与代码冲突时，以代码为准，并回去修文档。

---

## 1. 按角色与目的的阅读顺序

### 我是 AI 编码代理 / 要改这个仓库的

1. **[`CODEX-CONTRACT.md`](CODEX-CONTRACT.md)** — 执行契约，**必读第一站**（25 条硬规则）
2. **[`spec/UNIFIED-BLUEPRINT.md`](spec/UNIFIED-BLUEPRINT.md)** — 宪法层单一入口（冲突裁决 C1–C12）
3. **[`spec/KERNEL-CANON.md`](spec/KERNEL-CANON.md)** — Kernel 唯一权威清单
   ⚠️ 计数必须用运行时 `len(KERNEL_ENTRIES)`，**不能数目录**（`retention/` 是非注册子系统）
4. **[`autonomous/GOVERNANCE.md`](autonomous/GOVERNANCE.md)** — 授权范围、硬边界、人类保留项
5. 按需查 [`spec/`](spec/) 下的权威规格与DoD 审计

> ⚠️ `lint_audit_claims.py` **只扫 markdown**，看不见 `.py` docstring。
> 本项目最严重的一类文档缺陷恰恰在 docstring 里（「描述了一个从未存在的功能」）。

### 我是新成员 / 第一次接触

1. **[`quickstart.md`](quickstart.md)** — 快速上手
2. **[`RUN.md`](RUN.md)** — 把后端网关 + 前端驾驶舱真跑起来（**已实测跑通**，含必需环境变量）
   · 5 分钟版：[`QUICKSTART-RUN.md`](QUICKSTART-RUN.md)
3. **[`ARCHITECTURE.md`](ARCHITECTURE.md)** — 架构导航门户
4. **[`product/PRODUCT-READINESS.md`](product/PRODUCT-READINESS.md)** — 产品门禁 P1–P10 真实状态
5. **[`MASTER_PROJECT_READINESS.md`](../MASTER_PROJECT_READINESS.md)**（仓库根）— 工程状态与已知风险全集

### 我是架构师

1. [`ARCHITECTURE.md`](ARCHITECTURE.md) → [`architecture/Architect-Architecture-v3.0.md`](architecture/Architect-Architecture-v3.0.md)
2. [`architecture/kernels-interface.md`](architecture/kernels-interface.md) · [`architecture/dependency-map.md`](architecture/dependency-map.md)
3. [`architecture/gap-analysis.md`](architecture/gap-analysis.md) · [`architecture/existing-codebase-audit.md`](architecture/existing-codebase-audit.md)
4. **现状规格**：[`kernel-spec/README.md`](kernel-spec/README.md) 及其 14 篇
5. **目标态规格**：[`spec/MASTER-SPEC-v3.0.md`](spec/MASTER-SPEC-v3.0.md) · [`spec/UNIFIED-BLUEPRINT.md`](spec/UNIFIED-BLUEPRINT.md)
6. [`autonomous/ROADMAP.md`](autonomous/ROADMAP.md) — 演进方向（LIVING）

### 我要上线 / 运维

1. **[`operations/LAUNCH-CRITERIA.md`](operations/LAUNCH-CRITERIA.md)** — **「上线」到底意味着什么**（先读这个，它专治「代码有了就算完成」）
2. [`operations/production-runbook.md`](operations/production-runbook.md) · [`operations/runbook.md`](operations/runbook.md)
3. [`operations/health-check-spec.md`](operations/health-check-spec.md) · [`operations/scenario-chatbot.md`](operations/scenario-chatbot.md)
4. [`autonomous/G9-deployment-contract.md`](autonomous/G9-deployment-contract.md) · [`autonomous/G9-image-build-runbook.md`](autonomous/G9-image-build-runbook.md)

### 我要做安全 / 审计 / 治理判断

1. **[`autonomous/GOVERNANCE.md`](autonomous/GOVERNANCE.md)** — 什么必须升给人
2. **[`autonomous/HUMAN-DECISION-BACKLOG.md`](autonomous/HUMAN-DECISION-BACKLOG.md)** — 已隔离的人类主权项
3. [`security/shell-adapter-threat-model.md`](security/shell-adapter-threat-model.md)
4. **登记册**：[`autonomous/UNKNOWN-TO-OWNER.md`](autonomous/UNKNOWN-TO-OWNER.md)（盲点）·
   [`autonomous/RISK-REGISTER.md`](autonomous/RISK-REGISTER.md)（风险）·
   [`autonomous/IDENTIFIER-POLICY.md`](autonomous/IDENTIFIER-POLICY.md)（标识符，DRAFT）
5. [`adr/`](adr/) 的架构决策记录 · [`autonomous/ADR-*`](autonomous/) 的审计存储 ADR

### 我要评估「这项目到底能不能用」

1. [`product/PRODUCT-READINESS.md`](product/PRODUCT-READINESS.md) — 产品门禁，「有代码」≠「可用」
2. [`product/KERNEL-PRODUCT-CAPABILITY.md`](product/KERNEL-PRODUCT-CAPABILITY.md) — 14 内核逐个的产品成熟度
3. [`product/capability-traceability.md`](product/capability-traceability.md) · [`product/PM-PRD-v3.0.md`](product/PM-PRD-v3.0.md)
4. [`spec/CAPABILITY-REGISTRY.md`](spec/CAPABILITY-REGISTRY.md) · [`spec/KERNEL-DOD-AUDIT.md`](spec/KERNEL-DOD-AUDIT.md) · [`spec/AI-LAYER-DOD-AUDIT.md`](spec/AI-LAYER-DOD-AUDIT.md)

---

## 2. 目录结构（30 个目录，实测）

```text
docs/
├── README.md                    ← 本文件（索引）
├── CODEX-CONTRACT.md            ← AI 编码代理执行契约（必读）
├── quickstart.md / QUICKSTART-RUN.md / RUN.md / HUMAN-DECISIONS.md
├── ARCHITECTURE.md              ← 架构导航门户
├── GLOSSARY.md / SIDENAV.md     ← 术语表 / 站点导航
├── *-DESIGN.md 等其余根级文档（设计/指南/清单，详见 §4.2）
├── a11y-keyboard-audit-20261108/ (1)  键盘可达性审计报告 + 证据截图
├── a11y-sr-hc-keyboard-20261108/ (1)   读屏 / 高对比 / 键盘验收报告 + 截图
├── acceptance/                  (—)    验收脚本的原始证据 JSON
├── adr/                (3)     架构决策记录
├── architecture/       (8)     架构
├── audit-30min-real-work-20261108/ (—) 30 分钟办公走查证据截图
├── audit-first-journey-20261108/ (—)   首次使用走查证据（截图 + 网关日志）
├── audit/              (7)     独立只读深度体检（架构 / 运维 / 依赖与许可 / 工具与自动化 / 记忆与知识 / 产品完整度 / 测试与工程质量）
├── autonomous/         (24)    治理章程 · ADR · 风险/盲点登记册 · 部署契约 · 基准
├── best-practices/     (6)     编码/Agent/记忆/多 AI 员工/测试最佳实践
├── blueprint-upgrades/ (29)    UBX 蓝图自动升级机制（6 个包 + 模板）
├── ci/                 (2)     CI 门禁豁免登记册 · 执行记录
├── compliance/         (—)     SBOM · 第三方许可证原文 · 通告
├── decisions/          (1)     悬而未决决策登记
├── evidence/           (9)     实测证据快照（可复现的基线/差量记录）
├── governance/         (1)     控制声明裁决登记册（control-claim）
├── knowledge/          (1)     知识权威
├── memory/             (1)     记忆层级
├── plugins/            (1)     插件 SDK
├── kernel-spec/        (15)    14 内核规范（现状 + 诚实状态头）
├── knowledge_base/     (45)    知识库：概念 · API · 部署 · 性能 · 安全 · 集成 · FAQ
├── l10k/               (1)     L10K 基准设计
├── legal/              (1)     法务草稿（EULA，待法务确认，不随产品发布）
├── operations/         (8)     运维与上线 · 两轮 soak 报告（11-07 / 11-08）
├── oss-radar/          (8)     开源技术雷达（按路分工的选型与风险记录）
├── product/            (7)     产品需求 · UI/UX · 产品就绪门禁
├── roadmap/            (1)     百万行路线图
├── security/           (3)     安全威胁模型 · 依赖漏洞报告 · 发布包签名
├── spec/               (13)    权威规格 / 宪法蓝图 / DoD 审计 / 迁移矩阵
│   └── incoming/       (6)     ⚠️ 已被取代的合并草案（由 MERGE-LEDGER.md 登记）
├── tutorials/          (7)     从零构建 Agent / 多 AI 员工 / 代码审查 / 数据流水线教程
├── ui-audit-20261106/  (1)     控制台全页巡检与多账号验收报告
└── archive/            (7)     ⚠️ 历史归档，**保持原貌**，路径为整理前原路径
```

> 括号里是该目录的 markdown 篇数；`(—)` 表示该目录只有截图 / JSON 证据，没有
> 独立 markdown（报告本体在根级，见 §4.19）。

---

## 3. 权威层级（冲突时从上往下）

```text
第 0 层  宪法单一入口   spec/UNIFIED-BLUEPRINT.md（索引 + 冲突裁决 C1–C12）
第 1 层  权威规格       spec/KERNEL-CANON.md · spec/CAPABILITY-REGISTRY.md · spec/MASTER-SPEC-v3.0.md
第 2 层  治理与宪法位   autonomous/GOVERNANCE.md（授权与硬边界）· docs/HUMAN-DECISIONS.md
第 3 层  架构导航       ARCHITECTURE.md（门户，非权威）
第 4 层  现状规格       kernel-spec/ · product/PRODUCT-READINESS.md · 根级 MASTER_PROJECT_READINESS.md
第 5 层  支撑文档       spec/GAP-MIGRATION-MATRIX.md · architecture/gap-analysis.md · spec/REMEDIATION-PLAN.md
第 6 层  执行与决策     autonomous/ROADMAP.md · EXECUTION-QUEUE.md · adr/ · autonomous/ADR-* · decisions/
第 7 层  登记册（LIVING）autonomous/UNKNOWN-TO-OWNER.md · RISK-REGISTER.md · HUMAN-DECISION-BACKLOG.md
第 8 层  演进机制       blueprint-upgrades/（受 UNIFIED-BLUEPRINT §9.1 约束）
第 9 层  历史归档       archive/（保持原貌）
```

> ⚠️ `docs/archive/` **不参与**冲突裁决。它按自身声明「保持原貌」，正文里的
> 文件路径是整理前的原始路径，**不可**当作现行路径引用。

---

## 4. 全量清单（356 篇，逐一列出）

### 4.1 根级（6）

| 文件 | 说明 |
|---|---|
| [`README.md`](README.md) | 本文件（索引） |
| [`CODEX-CONTRACT.md`](CODEX-CONTRACT.md) | **AI 编码代理执行契约**：25 条硬规则 |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | 架构导航门户 · 读者顺序表 |
| [`quickstart.md`](quickstart.md) | 快速上手 |
| [`faq.md`](faq.md) | 常见问题（面向用户，Windows 安装版 0.1.1 实测行为） |
| [`test-isolation-gap.md`](test-isolation-gap.md) | 缺陷说明：`JARVIS_DATA_DIR` 不足以隔离测试数据（待打包线处理） |

### 4.2 根级设计与决策（62）

| 文件 | 说明 |
|---|---|
| [`RUN.md`](RUN.md) | 把网关 + 驾驶舱真跑起来（实测跑通，含环境变量与 fail-closed 语义） |
| [`QUICKSTART-RUN.md`](QUICKSTART-RUN.md) | 5 分钟快捷版（登录/门禁以 `RUN.md` 为准） |
| [`HUMAN-DECISIONS.md`](HUMAN-DECISIONS.md) | 人类已作出的决策记录 |
| [`GLOSSARY.md`](GLOSSARY.md) | 术语表：项目内高频但易混淆的术语 |
| [`SIDENAV.md`](SIDENAV.md) | 站点导航（按主题聚合的入口清单） |
| [`ORPHAN-AUDIT.md`](ORPHAN-AUDIT.md) | 孤儿资产审计 |
| [`REPO-LINE-CLOSURE.md`](REPO-LINE-CLOSURE.md) | 仓库线索收敛 |
| [`AGENT-RUNTIME-DESIGN.md`](AGENT-RUNTIME-DESIGN.md) | Agent 运行时设计 |
| [`ACCESS-CONTROL-CONVERGENCE-DESIGN.md`](ACCESS-CONTROL-CONVERGENCE-DESIGN.md) | 访问控制收敛设计 |
| [`CACHE-LAYER-DESIGN.md`](CACHE-LAYER-DESIGN.md) | 缓存层设计 |
| [`EVALUATION-KERNEL-DESIGN.md`](EVALUATION-KERNEL-DESIGN.md) | 评估内核设计 |
| [`MEMORY-SYSTEM-DESIGN.md`](MEMORY-SYSTEM-DESIGN.md) | 记忆系统设计 |
| [`MESSAGE-BUS-BACKEND-DESIGN.md`](MESSAGE-BUS-BACKEND-DESIGN.md) | 消息总线后端设计 |
| [`MODEL-ROUTER-DESIGN.md`](MODEL-ROUTER-DESIGN.md) | 模型路由设计 |
| [`POLICY-RULE-OBSERVABILITY-DESIGN.md`](POLICY-RULE-OBSERVABILITY-DESIGN.md) | 策略规则可观测性设计 |
| [`POSTGRES-BACKEND-DESIGN.md`](POSTGRES-BACKEND-DESIGN.md) | Postgres 后端设计 |
| [`PRODUCTION-READINESS-DESIGN.md`](PRODUCTION-READINESS-DESIGN.md) | 生产就绪探测设计 |
| [`QUOTA-ACCOUNTING-DESIGN.md`](QUOTA-ACCOUNTING-DESIGN.md) | 配额计费设计 |
| [`artifact-index-design.md`](artifact-index-design.md) | 产物索引与执行回溯 —— 设计说明 |
| [`automation-design.md`](automation-design.md) | 贾维斯自动化设计稿 |
| [`capability-map.md`](capability-map.md) | 能力地图（2026-11-06 复核） |
| [`startup-profile.md`](startup-profile.md) | 网关冷启动：测量、优化与前端契约 |
| [`self-upgrade.md`](self-upgrade.md) | 贾维斯自我升级与受控自改代码 |
| [`upgrade-api-contract.md`](upgrade-api-contract.md) | 升级 HTTP 接口契约（前端对接） |
| [`first-run-e2e.md`](first-run-e2e.md) | 首次安装端到端自检（可复现步骤记录） |
| [`hc01-status.md`](hc01-status.md) | HC-01 审计链状态（事实与缺口） |
| [`known-gaps.md`](known-gaps.md) | 已知缺口登记（Known gaps） |
| [`requirements-traceability.md`](requirements-traceability.md) | 需求追溯表（Requirements Traceability） |
| [`strategy-30-directions.md`](strategy-30-directions.md) | 30 个方向 × 五大中心的战略架构研究 |
| [`strategy-priority-matrix.md`](strategy-priority-matrix.md) | 30 个方向 × 落地优先级矩阵（可排期） |
| [`DELIVERY-CHECKLIST.md`](DELIVERY-CHECKLIST.md) | 交付清单（实测版） |
| [`END-USER-GUIDE.md`](END-USER-GUIDE.md) | Jarvis · 贾维斯 使用指南 |
| [`USER-GUIDE.md`](USER-GUIDE.md) | 使用指南（Windows 安装版） |
| [`INSTALL-WINDOWS.md`](INSTALL-WINDOWS.md) | Windows 安装与卸载 |
| [`mobile-access.md`](mobile-access.md) | 手机端访问与实测记录 |
| [`MASTER-TASK-LEDGER.md`](MASTER-TASK-LEDGER.md) | 总任务台账：用户历次要求的逐条状态与证据（**唯一不漏项的真相源**） |
| [`account-hierarchy.md`](account-hierarchy.md) | 账号层级体系规格（**规格已部分落地**：成员/权限矩阵/角色模板/Key 共享均已有接口与页面；以当前代码与 `/v1/accounts*` 接口为准，文档内状态行可能滞后） |
| [`account-ui-ia.md`](account-ui-ia.md) | 多账号界面信息架构与页面清单（依据 account-hierarchy §9） |
| [`ACCEPTANCE-BUTLER-REAL-MODEL.md`](ACCEPTANCE-BUTLER-REAL-MODEL.md) | 管家真实模型验收：一条命令跑完三类关键场景并给 PASS/FAIL/SKIP |
| [`release-announcement.md`](release-announcement.md) | 发布文案草稿（官网/网盘分享说明） |
| [`ui-scifi-direction.md`](ui-scifi-direction.md) | 控制台科幻未来风视觉规范（Y1.0） |
| [`ui-reference-terse.md`](ui-reference-terse.md) | 竞品 UI 参考规格：Terse |
| [`BRAND-CANON.md`](BRAND-CANON.md) | 品牌口径唯一来源（主名只认 `Jarvis · 贾维斯`；改名只改 `src/brand.json`） |
| [`RELEASE-PAGE-CONTENT.md`](RELEASE-PAGE-CONTENT.md) | 发布页 / 下载页文案源（数值字段由出包脚本写入，不手抄） |
| [`DIAGNOSTIC-BUNDLE-READING.md`](DIAGNOSTIC-BUNDLE-READING.md) | 诊断 zip 读包指南：30 秒说出结论（面向技术支持与用户） |
| [`TROUBLESHOOTING-USER-20261108.md`](TROUBLESHOOTING-USER-20261108.md) | 用户故障处置手册 v0.1.1（按撞上概率排序；推演项已标注） |
| [`SBOM-LICENSE-COMPLIANCE-REPORT.md`](SBOM-LICENSE-COMPLIANCE-REPORT.md) | SBOM 与许可证合规报告（0.1.1，附 `compliance/` 原始证据） |
| [`WINDOWS-COMPAT-DPI-AUDIT-2026-11-08.md`](WINDOWS-COMPAT-DPI-AUDIT-2026-11-08.md) | Windows 兼容性与高 DPI 只读审计（证据见 `dpi-evidence/`） |
| [`SCHEDULER.md`](SCHEDULER.md) | 真调度器：cron → 到时触发 → 执行例程/提醒 → 记录可查 → 失败重试/告警（能力阶段，宪章决定 ④；唯一调度器） |
| [`BROWSER.md`](BROWSER.md) | 真浏览器：打开/读文/点链接/填表直跑，提交表单须审批单 approved（能力阶段，宪章决定 ④；Playwright headless） |
| [`VOICE.md`](VOICE.md) | 语音：音频文件 -> 文字（faster-whisper 离线）、文字 -> wav（kokoro-onnx）；引擎缺失诚实报错（能力阶段，宪章决定 ④） |
| [`X.md`](X.md) | X 实时只读：未提供（须 X 官方 API 付费、无免费层，开户/充值待 Hughes 裁定；工具已撤注册、调用回 not_available；能力阶段，宪章决定 ④） |
| [`MEDIA.md`](MEDIA.md) | 媒体：提示词 -> 图（Pollinations 免费免 Key，离线 fallback 为 PIL 程序化渲染）、图 -> 推镜视频（本机 ffmpeg）；云端文生视频未提供（能力阶段，宪章决定 ④） |
| [`TRADE-SKILLS.md`](TRADE-SKILLS.md) | 外贸技能三件套：选品询价（全成本模型出报价表）、独立站（按 24 表核对出改动清单）、社媒获客（五平台文案 + 询盘回复要点）；只出结果不真发（能力阶段，宪章决定 ④） |
| [`DEEPSEARCH.md`](DEEPSEARCH.md) | DeepSearch 多轮研究：拆子问题 → 多轮搜 + 深读来源 → 带来源引用的报告（只读；X 实时未提供；能力阶段，宪章决定 ④） |
| [`audit/findings-architecture.md`](audit/findings-architecture.md) | 架构域只读深度体检（2026-11-08；证据强度与边界见文首） |
| [`audit/findings-ops.md`](audit/findings-ops.md) | 运维域只读深度体检（2026-11-08；含启动/停止/备份/升级链路核对） |
| [`audit/findings-deps-license.md`](audit/findings-deps-license.md) | 依赖与许可域只读体检（2026-11-08） |
| [`audit/findings-tools-automation.md`](audit/findings-tools-automation.md) | 工具与自动化域只读体检（2026-11-08） |
| [`audit/findings-memory-knowledge.md`](audit/findings-memory-knowledge.md) | 记忆与知识系统域只读体检（2026-11-08；记忆读写一致性 / 知识库 RAG 全链路 / 检索准确度） |
| [`audit/findings-product-completeness.md`](audit/findings-product-completeness.md) | 产品完整性审计（2026-11-08；隔离实例真跑 + UI 走查，只读） |
| [`audit/findings-testing.md`](audit/findings-testing.md) | 测试与工程质量域只读体检（2026-11-08；29 条 QA 条目 + 12 章证据索引，含 SKIP/CI 盲区判定） |

### 4.3 `adr/`（3）— 架构决策记录

| 文件 | 说明 |
|---|---|
| [`adr/ADR-HOLD-SCOPE.md`](adr/ADR-HOLD-SCOPE.md) | D27：HOLD 范围决策 |
| [`adr/ADR-root-of-trust-hd05.md`](adr/ADR-root-of-trust-hd05.md) | HD-05：预留根信任provider |
| [`adr/ADR-HC01-baseline-binding.md`](adr/ADR-HC01-baseline-binding.md) | HC-01：基线绑定、保管处置与迁移路径裁决 |

### 4.4 `architecture/`（8）— 架构

| 文件 | 说明 |
|---|---|
| [`architecture/Architect-Architecture-v3.0.md`](architecture/Architect-Architecture-v3.0.md) | 架构总纲（⚠️ §4 用 K01–K12 旧编号，以 KERNEL-CANON 为准） |
| [`architecture/kernels-interface.md`](architecture/kernels-interface.md) | 内核接口定义 |
| [`architecture/dependency-map.md`](architecture/dependency-map.md) | 模块依赖图 |
| [`architecture/existing-codebase-audit.md`](architecture/existing-codebase-audit.md) | 现有代码库全量审计 |
| [`architecture/gap-analysis.md`](architecture/gap-analysis.md) | 现状 ↔ Definition Lock 差距 |
| [`architecture/p7-baseline.md`](architecture/p7-baseline.md) | P7 架构基线 |
| [`architecture/migration-matrix.md`](architecture/migration-matrix.md) | 迁移矩阵 |
| [`architecture/phase-9-10-12-15-e2e-demo.md`](architecture/phase-9-10-12-15-e2e-demo.md) | Phase 9/10/12/15 端到端 demo |

### 4.5 `autonomous/`（24）— 治理 · 决策 · 登记册 · 部署 · 基准

> ⚠️ **本目录包含项目最高治理文件 [`GOVERNANCE.md`](autonomous/GOVERNANCE.md)
> （自主开发授权、硬边界、人类主权保留项）。旧版索引完全遗漏本目录。**

**治理与授权**

| 文件 | 说明 |
|---|---|
| [`autonomous/GOVERNANCE.md`](autonomous/GOVERNANCE.md) | 🔴 **治理章程**：授权范围 · 硬边界 · 人类决策保留项 |
| [`autonomous/HUMAN-DECISION-BACKLOG.md`](autonomous/HUMAN-DECISION-BACKLOG.md) | 已隔离的人类主权项（**是透明度，不是闸门**） |
| [`autonomous/HUMAN-DECISION-HD06-U37.md`](autonomous/HUMAN-DECISION-HD06-U37.md) | HD-06 / U37 决策记录 |
| [`autonomous/GOV-LEGAL-RETENTION-ERASURE-CONFLICT.md`](autonomous/GOV-LEGAL-RETENTION-ERASURE-CONFLICT.md) | 留存 / 删除义务 vs 证据保全冲突（分析已交付，**策略本身留给 HD-06 人类决策**，未自动实施） |

**活登记册（LIVING）**

| 文件 | 说明 |
|---|---|
| [`autonomous/UNKNOWN-TO-OWNER.md`](autonomous/UNKNOWN-TO-OWNER.md) | U-NNN 盲点登记册（只读发现） |
| [`autonomous/RISK-REGISTER.md`](autonomous/RISK-REGISTER.md) | R-G2/G3-* 风险登记册 |
| [`autonomous/ROADMAP.md`](autonomous/ROADMAP.md) | 演进路线图 |
| [`autonomous/EXECUTION-QUEUE.md`](autonomous/EXECUTION-QUEUE.md) | 执行队列 |
| [`autonomous/IDENTIFIER-POLICY.md`](autonomous/IDENTIFIER-POLICY.md) | 审计标识符策略（**DRAFT**） |

**ADR（审计存储与证据）**

| 文件 | 说明 |
|---|---|
| [`autonomous/ADR-audit-storage-generation-2.md`](autonomous/ADR-audit-storage-generation-2.md) | 审计存储 Gen2 |
| [`autonomous/ADR-audit-storage-C3.md`](autonomous/ADR-audit-storage-C3.md) | 百万级存储架构（C3） |
| [`autonomous/ADR-audit-single-writer-lease.md`](autonomous/ADR-audit-single-writer-lease.md) | 单写者租约 |
| [`autonomous/ADR-audit-writer-lease-identity.md`](autonomous/ADR-audit-writer-lease-identity.md) | 写者租约身份模型 |
| [`autonomous/ADR-audit-head-notary.md`](autonomous/ADR-audit-head-notary.md) | 链头公证 |
| [`autonomous/ADR-audit-transparency-anchor.md`](autonomous/ADR-audit-transparency-anchor.md) | 透明日志锚定 |
| [`autonomous/ADR-tsa-quorum-ha.md`](autonomous/ADR-tsa-quorum-ha.md) | TSA 多 quorum 高可用 |

**部署 · 性能 · 实验**

| 文件 | 说明 |
|---|---|
| [`autonomous/G9-deployment-contract.md`](autonomous/G9-deployment-contract.md) | G9 部署契约：证据表 + 诚实的缺口 + 人类决策清单 |
| [`autonomous/G9-image-build-runbook.md`](autonomous/G9-image-build-runbook.md) | G9 镜像构建运行手册 |
| [`autonomous/G7-perf-baseline-2026-10-01.md`](autonomous/G7-perf-baseline-2026-10-01.md) | G7 性能基线（实测 + 陈旧项标注） |
| [`autonomous/SCALE-HARNESS-RESULTS.md`](autonomous/SCALE-HARNESS-RESULTS.md) | 规模台实测结果（1M 事件） |
| [`autonomous/PERFORMANCE-BASELINE.md`](autonomous/PERFORMANCE-BASELINE.md) | 性能基线 |
| [`autonomous/EXPERIMENT-MATRIX-crash-powerloss.md`](autonomous/EXPERIMENT-MATRIX-crash-powerloss.md) | 崩溃/掉电实验矩阵 |
| [`autonomous/FIX-B-capability-register-exemption-design.md`](autonomous/FIX-B-capability-register-exemption-design.md) | 能力注册豁免设计 |

**批判性复核**

| 文件 | 说明 |
|---|---|
| [`autonomous/CRITIC-REVIEW-p36-honestization-2026-10-07.md`](autonomous/CRITIC-REVIEW-p36-honestization-2026-10-07.md) | 对 p36「诚实化」阶段的独立批判性复核（保留异议，不并入结论） |

### 4.6 `blueprint-upgrades/`（29）— 蓝图自动升级机制（UBX）

> 机制说明见 [`blueprint-upgrades/README.md`](blueprint-upgrades/README.md)。
> 受 [`spec/UNIFIED-BLUEPRINT.md`](spec/UNIFIED-BLUEPRINT.md) §9.1 约束，
> 授权来源 [`autonomous/GOVERNANCE.md`](autonomous/GOVERNANCE.md) §4。
> 每包四篇：`ADR.md` · `architecture-delta.md` · `migration-path.md` · `verification-plan.md`

| 包 | 主题 | 四篇文档 |
|---|---|---|
| **UBX-001** | executor fence | [`ADR`](blueprint-upgrades/UBX-001-executor-fence/ADR.md) · [`delta`](blueprint-upgrades/UBX-001-executor-fence/architecture-delta.md) · [`migration`](blueprint-upgrades/UBX-001-executor-fence/migration-path.md) · [`verification`](blueprint-upgrades/UBX-001-executor-fence/verification-plan.md) |
| **UBX-002** | sandbox fail-closed | [`ADR`](blueprint-upgrades/UBX-002-sandbox-fail-closed/ADR.md) · [`delta`](blueprint-upgrades/UBX-002-sandbox-fail-closed/architecture-delta.md) · [`migration`](blueprint-upgrades/UBX-002-sandbox-fail-closed/migration-path.md) · [`verification`](blueprint-upgrades/UBX-002-sandbox-fail-closed/verification-plan.md) |
| **UBX-003** | secrets fail-closed | [`ADR`](blueprint-upgrades/UBX-003-secrets-fail-closed/ADR.md) · [`delta`](blueprint-upgrades/UBX-003-secrets-fail-closed/architecture-delta.md) · [`migration`](blueprint-upgrades/UBX-003-secrets-fail-closed/migration-path.md) · [`verification`](blueprint-upgrades/UBX-003-secrets-fail-closed/verification-plan.md) |
| **UBX-004** | root-of-trust provider-neutral | [`ADR`](blueprint-upgrades/UBX-004-root-of-trust-provider-neutral/ADR.md) · [`delta`](blueprint-upgrades/UBX-004-root-of-trust-provider-neutral/architecture-delta.md) · [`migration`](blueprint-upgrades/UBX-004-root-of-trust-provider-neutral/migration-path.md) · [`verification`](blueprint-upgrades/UBX-004-root-of-trust-provider-neutral/verification-plan.md) |
| **UBX-005** | distributed real coordination | [`ADR`](blueprint-upgrades/UBX-005-distributed-real-coordination/ADR.md) · [`delta`](blueprint-upgrades/UBX-005-distributed-real-coordination/architecture-delta.md) · [`migration`](blueprint-upgrades/UBX-005-distributed-real-coordination/migration-path.md) · [`verification`](blueprint-upgrades/UBX-005-distributed-real-coordination/verification-plan.md) |
| **UBX-006** | perf gate normalization | [`ADR`](blueprint-upgrades/UBX-006-perf-gate-normalization/ADR.md) · [`delta`](blueprint-upgrades/UBX-006-perf-gate-normalization/architecture-delta.md) · [`migration`](blueprint-upgrades/UBX-006-perf-gate-normalization/migration-path.md) · [`verification`](blueprint-upgrades/UBX-006-perf-gate-normalization/verification-plan.md) |
| **TEMPLATE** | 新包模板 | [`ADR`](blueprint-upgrades/TEMPLATE/ADR.md) · [`delta`](blueprint-upgrades/TEMPLATE/architecture-delta.md) · [`migration`](blueprint-upgrades/TEMPLATE/migration-path.md) · [`verification`](blueprint-upgrades/TEMPLATE/verification-plan.md) |

### 4.7 `kernel-spec/`（15）— 14 内核规范

| 文件 | 说明 |
|---|---|
| [`kernel-spec/README.md`](kernel-spec/README.md) | 索引 + **诚实边界**：14 篇清单（真实实现类/行号）· 可观测入口 |
| [`kernel-spec/{audit,capability,context,evaluation,event,execution,identity,memory,network,plugin,policy,resource,security,trust}.md`](kernel-spec/) | 14 篇内核规范，各含统一「诚实状态头」 |

> ⚠️ **定位**：本目录是「**设计意图 / 目标态契约 + 已核对现状**」，**不是**现状规范。
> 各篇文首「诚实状态头」中的类名与行号已逐条对代码验证；未标注行号的段落
> （尤其缺口清单）须以代码实测为准。

### 4.8 `spec/`（13 + `incoming/` 6）— 权威规格

| 文件 | 说明 |
|---|---|
| [`spec/UNIFIED-BLUEPRINT.md`](spec/UNIFIED-BLUEPRINT.md) | 🔴 **宪法层单一入口**：索引 + 冲突裁决 C1–C12 |
| [`spec/KERNEL-CANON.md`](spec/KERNEL-CANON.md) | 🔴 **Kernel 唯一权威清单**（计数用运行时注册表，非目录数） |
| [`spec/CAPABILITY-REGISTRY.md`](spec/CAPABILITY-REGISTRY.md) | 能力注册表：LHX-C-NNN 体系与真实状态 |
| [`spec/MASTER-SPEC-v3.0.md`](spec/MASTER-SPEC-v3.0.md) | 目标规格（To-Be） |
| [`spec/DEFINITION-LOCK-STATUS.md`](spec/DEFINITION-LOCK-STATUS.md) | 宪法缺失声明与引用重定向 |
| [`spec/GAP-MIGRATION-MATRIX.md`](spec/GAP-MIGRATION-MATRIX.md) | As-Built → To-Be 对账 |
| [`spec/KERNEL-DOD-AUDIT.md`](spec/KERNEL-DOD-AUDIT.md) | 内核 DoD 七维审计 |
| [`spec/AI-LAYER-DOD-AUDIT.md`](spec/AI-LAYER-DOD-AUDIT.md) | 能力层 DoD 审计 |
| [`spec/AI-LAYER-OBSERVABILITY.md`](spec/AI-LAYER-OBSERVABILITY.md) | 能力层可观测性 |
| [`spec/POLICY-ENFORCEMENT-DESIGN.md`](spec/POLICY-ENFORCEMENT-DESIGN.md) | 策略执行设计 |
| [`spec/REMEDIATION-PLAN.md`](spec/REMEDIATION-PLAN.md) | 修复计划 |
| [`spec/REPO-LINE-CONVERGE.md`](spec/REPO-LINE-CONVERGE.md) | 仓库线索收敛计划 |
| [`spec/SELF-EVOLUTION.md`](spec/SELF-EVOLUTION.md) | 自进化目标规格：T0–T3 分级、永久禁区、G0–G14 门禁矩阵、回滚与证据契约 |
| [`spec/incoming/`](spec/incoming/) | ⚠️ **已被取代的合并草案**（6 篇，由同目录 `MERGE-LEDGER.md` 登记合并过程） |

### 4.9 `operations/`（8）· `product/`（7）· `l10k/`（1）· `security/`（3）· `decisions/`（1）

| 文件 | 说明 |
|---|---|
| [`operations/LAUNCH-CRITERIA.md`](operations/LAUNCH-CRITERIA.md) | 🔴 **「上线」的判据**（专治「代码有了就算完成」） |
| [`operations/production-runbook.md`](operations/production-runbook.md) | 生产运维手册 |
| [`operations/runbook.md`](operations/runbook.md) | 运行手册 |
| [`operations/health-check-spec.md`](operations/health-check-spec.md) | 健康检查规范 |
| [`operations/scenario-chatbot.md`](operations/scenario-chatbot.md) | 场景案例 |
| [`operations/WINDOWS-DESKTOP.md`](operations/WINDOWS-DESKTOP.md) | Windows 桌面集成：托盘 / 自启 / 防火墙指引 / 诊断包 / 关于页数据源 |
| [`operations/soak-report-2026-11-07.md`](operations/soak-report-2026-11-07.md) | 长稳与并发 2 小时 soak 报告（2026-11-07，隔离实例实测）：并发/审计/内存/DB 增长与修复清单 |
| [`operations/soak-report-2026-11-08.md`](operations/soak-report-2026-11-08.md) | 长稳与恢复能力复测（2026-11-08，承接前一日；修复与证据见 §12） |
| [`product/PRODUCT-READINESS.md`](product/PRODUCT-READINESS.md) | 🔴 **产品门禁 P1–P10**（有代码 ≠ 可用） |
| [`product/KERNEL-PRODUCT-CAPABILITY.md`](product/KERNEL-PRODUCT-CAPABILITY.md) | 14 内核逐个产品成熟度 |
| [`product/PM-PRD-v3.0.md`](product/PM-PRD-v3.0.md) | 产品需求 v3.0 |
| [`product/Designer-UIUX-v3.0.md`](product/Designer-UIUX-v3.0.md) | UI/UX 设计 v3.0 |
| [`product/capability-traceability.md`](product/capability-traceability.md) | 能力追溯矩阵 |
| [`product/LOCAL-RUN.md`](product/LOCAL-RUN.md) | 本地运行 |
| [`product/console-clickthrough-spec.md`](product/console-clickthrough-spec.md) | 控制台点击贯通规格（7 字段可追溯，EAP 01 的判据单一真相） |
| [`l10k/test-design.md`](l10k/test-design.md) | L10K 基准设计（基线数据在根 `l10k-baseline.yaml`） |
| [`security/shell-adapter-threat-model.md`](security/shell-adapter-threat-model.md) | Shell 适配器威胁模型 |
| [`security/dependency-vulnerability-report-2026-11-08.md`](security/dependency-vulnerability-report-2026-11-08.md) | 依赖漏洞扫描与升级建议（pip-audit + npm audit，只读） |
| [`security/release-signing.md`](security/release-signing.md) | 发布包 Ed25519 签名维护者手册：签发工具、公钥配置、强制签名原因、公钥轮换 |
| [`decisions/OPEN-DECISIONS.md`](decisions/OPEN-DECISIONS.md) | 悬而未决决策登记 |

### 4.10 `ci/`（2）— CI 门禁豁免登记 · 执行记录

| 文件 | 说明 |
|---|---|
| [`ci/gate-exemptions.md`](ci/gate-exemptions.md) | gate 豁免登记册：**为什么** 4 条 meta-guardrail 断言保持红色、各自归属、以及转绿条件（不伪装成"通过"） |
| [`ci/2026-11-04-execution-record.md`](ci/2026-11-04-execution-record.md) | 2026-11-04 收口执行记录：实际命令、关键输出、CI run 结论与未闭合阻塞 |

### 4.11 `governance/`（1）— 控制声明裁决登记

| 文件 | 说明 |
|---|---|
| [`governance/CONTROL-CLAIM-LEDGER.md`](governance/CONTROL-CLAIM-LEDGER.md) | control-claim 裁决登记册（三态判据 FALSIFIED/NOT VERIFIED/PASS + 更正规则，ratcheted，由 `lint_control_claims.py` 接线 CI） |

### 4.12 `archive/`（7）— ⚠️ 历史归档，**保持原貌**

| 文件 | 说明 |
|---|---|
| [`archive/Y1_AUDIT_REPORTS.md`](archive/Y1_AUDIT_REPORTS.md) | Y1 审计报告合集 |
| [`archive/PHASE_ACCEPTANCE_REPORTS.md`](archive/PHASE_ACCEPTANCE_REPORTS.md) | Phase 验收报告合集 |
| [`archive/EXECUTION_AND_DECISIONS.md`](archive/EXECUTION_AND_DECISIONS.md) | 执行与决策记录合集 |
| [`archive/PLANS_ROADMAP.md`](archive/PLANS_ROADMAP.md) | 规划与路线图合集 |
| [`archive/drafts/`](archive/drafts/) | ⚠️ **DEPRECATED** 草稿 3 篇（已被正式版取代） |

> **归档原则**（该目录自身声明）：`archive/` 内的历史文档**保持原貌**，正文中的
> 文件路径为整理前的原始路径，**不作改动**。其中的 `file:///d:/...` 绝对链接是
> "当时路径指向何处"的忠实记录 —— 为了让 linter 变绿而改写历史快照，是**更坏的谎**。
> 查现行路径请看本索引。

### 4.13 `best-practices/`（6）— 工程最佳实践

| 文件 | 说明 |
|---|---|
| [`best-practices/agent-design-patterns.md`](best-practices/agent-design-patterns.md) | Agent 设计模式 |
| [`best-practices/error-handling-patterns.md`](best-practices/error-handling-patterns.md) | 错误处理模式 |
| [`best-practices/memory-management-best-practices.md`](best-practices/memory-management-best-practices.md) | 记忆管理最佳实践 |
| [`best-practices/multi-agent-coordination.md`](best-practices/multi-agent-coordination.md) | 多 AI 员工协作 |
| [`best-practices/test-subset-mapping.md`](best-practices/test-subset-mapping.md) | 改动路径 → 必跑测试子集与 slow 用例策略 |
| [`best-practices/testing-strategies.md`](best-practices/testing-strategies.md) | 测试策略 |

### 4.14 `tutorials/`（7）— 从零构建教程

| 文件 | 说明 |
|---|---|
| [`tutorials/README.md`](tutorials/README.md) | 教程索引 |
| [`tutorials/build_your_first_agent.md`](tutorials/build_your_first_agent.md) | 第一个 Agent |
| [`tutorials/build_a_code_reviewer.md`](tutorials/build_a_code_reviewer.md) | 构建代码审查 Agent |
| [`tutorials/build_a_data_pipeline.md`](tutorials/build_a_data_pipeline.md) | 构建数据流水线 |
| [`tutorials/build_a_research_bot.md`](tutorials/build_a_research_bot.md) | 构建研究机器人 |
| [`tutorials/build_multi_agent_system.md`](tutorials/build_multi_agent_system.md) | 构建多 AI 员工系统 |
| [`tutorials/deploy_to_production.md`](tutorials/deploy_to_production.md) | 部署到生产 |

### 4.15 `roadmap/`（1）— 长期路线图

| 文件 | 说明 |
|---|---|
| [`roadmap/MILLION-CODE-ROADMAP.md`](roadmap/MILLION-CODE-ROADMAP.md) | 百万行规模路线图（目标态，不是现状） |

### 4.16 `knowledge_base/`（45）— 知识库

> ⚠️ 本目录是**面向使用者的知识库**（概念解释 · API 参考 · 部署 · 性能 · 安全 ·
> 集成 · FAQ），与 `spec/`、`kernel-spec/` 的权威规格不是同一层级：发生冲突时
> 仍以「代码事实 > KERNEL-CANON > 其余一切」裁决。入口见
> [`knowledge_base/README.md`](knowledge_base/README.md)。

**入门 · 概念**

| 文件 | 说明 |
|---|---|
| [`knowledge_base/README.md`](knowledge_base/README.md) | 知识库索引 |
| [`knowledge_base/getting-started/installation.md`](knowledge_base/getting-started/installation.md) | 安装指南 |
| [`knowledge_base/getting-started/quickstart.md`](knowledge_base/getting-started/quickstart.md) | 快速上手 |
| [`knowledge_base/core-concepts/agents.md`](knowledge_base/core-concepts/agents.md) | Agent 概念 |
| [`knowledge_base/core-concepts/memory.md`](knowledge_base/core-concepts/memory.md) | 记忆概念 |
| [`knowledge_base/core-concepts/multi_agent.md`](knowledge_base/core-concepts/multi_agent.md) | 多 AI 员工概念 |
| [`knowledge_base/core-concepts/planning.md`](knowledge_base/core-concepts/planning.md) | 规划概念 |
| [`knowledge_base/architecture/overview.md`](knowledge_base/architecture/overview.md) | 架构总览 |
| [`knowledge_base/architecture/kernels.md`](knowledge_base/architecture/kernels.md) | 内核说明（与 KERNEL-CANON 冲突时以 KERNEL-CANON 为准） |
| [`knowledge_base/architecture/security.md`](knowledge_base/architecture/security.md) | 架构安全 |

**使用指南 · API 参考**

| 文件 | 说明 |
|---|---|
| [`knowledge_base/user-guide/agent_guide.md`](knowledge_base/user-guide/agent_guide.md) | Agent 使用指南 |
| [`knowledge_base/user-guide/memory_guide.md`](knowledge_base/user-guide/memory_guide.md) | 记忆使用指南 |
| [`knowledge_base/user-guide/pipeline_guide.md`](knowledge_base/user-guide/pipeline_guide.md) | 流水线指南 |
| [`knowledge_base/user-guide/plugins_guide.md`](knowledge_base/user-guide/plugins_guide.md) | 插件指南 |
| [`knowledge_base/user-guide/sdk_guide.md`](knowledge_base/user-guide/sdk_guide.md) | SDK 指南 |
| [`knowledge_base/api-reference/agents_api.md`](knowledge_base/api-reference/agents_api.md) | Agent API |
| [`knowledge_base/api-reference/health_api.md`](knowledge_base/api-reference/health_api.md) | 健康检查 API |
| [`knowledge_base/api-reference/knowledge_api.md`](knowledge_base/api-reference/knowledge_api.md) | 知识 API |
| [`knowledge_base/api-reference/memory_api.md`](knowledge_base/api-reference/memory_api.md) | 记忆 API |
| [`knowledge_base/api-reference/tasks_api.md`](knowledge_base/api-reference/tasks_api.md) | 任务 API |

**进阶模式**

| 文件 | 说明 |
|---|---|
| [`knowledge_base/20-advanced-patterns/bulkhead-advanced.md`](knowledge_base/20-advanced-patterns/bulkhead-advanced.md) | 舱壁隔离进阶 |
| [`knowledge_base/20-advanced-patterns/circuit-breaker-advanced.md`](knowledge_base/20-advanced-patterns/circuit-breaker-advanced.md) | 熔断器进阶 |
| [`knowledge_base/20-advanced-patterns/cqrs-pattern.md`](knowledge_base/20-advanced-patterns/cqrs-pattern.md) | CQRS 模式 |
| [`knowledge_base/20-advanced-patterns/event-sourcing.md`](knowledge_base/20-advanced-patterns/event-sourcing.md) | 事件溯源 |
| [`knowledge_base/20-advanced-patterns/saga-pattern.md`](knowledge_base/20-advanced-patterns/saga-pattern.md) | Saga 模式 |

**部署 · 性能 · 安全**

| 文件 | 说明 |
|---|---|
| [`knowledge_base/21-deployment/ci-cd-pipeline.md`](knowledge_base/21-deployment/ci-cd-pipeline.md) | CI/CD 流水线 |
| [`knowledge_base/21-deployment/docker-compose-setup.md`](knowledge_base/21-deployment/docker-compose-setup.md) | Docker Compose 配置 |
| [`knowledge_base/21-deployment/helm-charts.md`](knowledge_base/21-deployment/helm-charts.md) | Helm Charts |
| [`knowledge_base/21-deployment/kubernetes-deployment.md`](knowledge_base/21-deployment/kubernetes-deployment.md) | Kubernetes 部署 |
| [`knowledge_base/21-deployment/monitoring-stack.md`](knowledge_base/21-deployment/monitoring-stack.md) | 监控栈 |
| [`knowledge_base/23-performance/api-rate-optimization.md`](knowledge_base/23-performance/api-rate-optimization.md) | API 吞吐优化 |
| [`knowledge_base/23-performance/caching-strategies.md`](knowledge_base/23-performance/caching-strategies.md) | 缓存策略 |
| [`knowledge_base/23-performance/database-optimization.md`](knowledge_base/23-performance/database-optimization.md) | 数据库优化 |
| [`knowledge_base/23-performance/performance-tuning.md`](knowledge_base/23-performance/performance-tuning.md) | 性能调优 |
| [`knowledge_base/24-security/audit-logging.md`](knowledge_base/24-security/audit-logging.md) | 审计日志 |
| [`knowledge_base/24-security/gdpr-compliance-guide.md`](knowledge_base/24-security/gdpr-compliance-guide.md) | 欧盟数据保护（GDPR）相关资料（资料本身不构成合规结论） |
| [`knowledge_base/24-security/secrets-management.md`](knowledge_base/24-security/secrets-management.md) | 密钥管理 |
| [`knowledge_base/24-security/security-hardening.md`](knowledge_base/24-security/security-hardening.md) | 安全加固 |

**集成 · 排障 · 变更**

| 文件 | 说明 |
|---|---|
| [`knowledge_base/22-integrations/custom-integration-guide.md`](knowledge_base/22-integrations/custom-integration-guide.md) | 自定义集成 |
| [`knowledge_base/22-integrations/github-integration-guide.md`](knowledge_base/22-integrations/github-integration-guide.md) | GitHub 集成 |
| [`knowledge_base/22-integrations/jira-integration-guide.md`](knowledge_base/22-integrations/jira-integration-guide.md) | Jira 集成 |
| [`knowledge_base/22-integrations/slack-integration-guide.md`](knowledge_base/22-integrations/slack-integration-guide.md) | Slack 集成 |
| [`knowledge_base/troubleshooting/common_issues.md`](knowledge_base/troubleshooting/common_issues.md) | 常见问题 |
| [`knowledge_base/faq/faq.md`](knowledge_base/faq/faq.md) | FAQ |
| [`knowledge_base/CHANGELOG.md`](knowledge_base/CHANGELOG.md) | 知识库变更记录 |

### 4.17 `evidence/`（9）与 `oss-radar/`（8）— 实测证据与开源技术雷达

| 文件 | 说明 |
|---|---|
| [`evidence/verify-full-416f7109-2026-11-08.md`](evidence/verify-full-416f7109-2026-11-08.md) | 新 tip `416f7109` 全量就绪判定（C1–C12 + C10，含 C7 并发干扰记录） |
| [`evidence/regression-baseline-coverage-2026-11-06.md`](evidence/regression-baseline-coverage-2026-11-06.md) | 全量回归基线覆盖（2026-11-06） |
| [`evidence/c7-performance-baseline-2026-11-06.md`](evidence/c7-performance-baseline-2026-11-06.md) | C7 性能基线：从「无基线只能 SKIP」到可判定 |
| [`evidence/c9-console-payload-2026-11-06.md`](evidence/c9-console-payload-2026-11-06.md) | C9 缺陷修复：升级载荷缺前端 `console/` |
| [`evidence/c9-installed-upgrade-2026-11-06.md`](evidence/c9-installed-upgrade-2026-11-06.md) | C9 部署/升级/回滚：两套口径并列的实测记录 |
| [`evidence/cross-verify-3fa88be0.md`](evidence/cross-verify-3fa88be0.md) | 交叉验证过程凭证 @`3fa88be0`（含 31 条失败归因） |
| [`evidence/fault-surfaces-2026-11-06.md`](evidence/fault-surfaces-2026-11-06.md) | 故障面实测：单实例/休眠断网/时间跳变/存储/并发 |
| [`evidence/hc01-pending-decisions-2026-11-06.md`](evidence/hc01-pending-decisions-2026-11-06.md) | HC-01 待裁决 5 项（附建议答案） |
| [`evidence/log-only-troubleshooting-drill.md`](evidence/log-only-troubleshooting-drill.md) | 只看日志能否排障：6 个真实故障演练（3 个可定位 / 2 个勉强 / 1 个看不出） |
| [`oss-radar/agent-orchestration.md`](oss-radar/agent-orchestration.md) | 开源技术雷达 · 第 1 路：AI 员工与编排 |
| [`oss-radar/memory-retrieval.md`](oss-radar/memory-retrieval.md) | 开源技术雷达 · 第 2 路：记忆与检索 |
| [`oss-radar/security-compliance.md`](oss-radar/security-compliance.md) | 开源技术雷达 · 第 3 路：安全、合规与隔离 |
| [`oss-radar/data-network.md`](oss-radar/data-network.md) | 开源技术雷达 · 第 4 路：数据、存储与网络 |
| [`oss-radar/ui-interaction.md`](oss-radar/ui-interaction.md) | 开源技术雷达 · 第 5 路：界面、交互与多模态 |
| [`oss-radar/engineering-quality.md`](oss-radar/engineering-quality.md) | 开源技术雷达 · 第 6 路：工程质量、成本与观测 |
| [`oss-radar/compliance-supplychain.md`](oss-radar/compliance-supplychain.md) | 开源技术雷达 · 第 7 路：合规、供应链与内容安全 |
| [`oss-radar/quality-cost.md`](oss-radar/quality-cost.md) | 开源技术雷达 · 第 8 路：质量、成本与可靠性 |

### 4.18 `ui-audit-20261106/`（1）— 控制台巡检

| 文件 | 说明 |
|---|---|
| [`ui-audit-20261106/report.md`](ui-audit-20261106/report.md) | 控制台全页巡检与多账号验收报告（2026-11-06） |

### 4.19 2026-11-08 一次性审计与走查（26）— ⚠️ 全部是历史快照

> ⚠️ **本批是 2026-11-08 同一天、对某个工作树快照的只读审计/走查记录，不是现状。**
> 它们保留「当时看到了什么」，用于追溯缺陷与交接；引用前必须回到代码复核。
> 其中多篇自述「工作区有并行未提交改动」，正文行号只对当时的快照成立。

| 文件 | 说明 |
|---|---|
| [`audit-account-matrix-20261108.md`](audit-account-matrix-20261108.md) | 多账号体系八项硬要求：真实 HTTP 正反例实测 |
| [`audit-api-contract-20261108.md`](audit-api-contract-20261108.md) | OpenAPI 契约 × 前端请求对账（只读快照） |
| [`audit-copywriting-20261108.md`](audit-copywriting-20261108.md) | 中文文案与术语一致性审计（以 `brand.json` / BRAND-CANON 为基准） |
| [`audit-data-egress-20261108.md`](audit-data-egress-20261108.md) | 数据出站审计：静态 + 隔离实例 + 日志代理 + 连接采样 |
| [`audit-data-layout-20261108.md`](audit-data-layout-20261108.md) | 安装版数据目录只读审计（SQLite 只读打开） |
| [`audit-docs-vs-ui-20261108.md`](audit-docs-vs-ui-20261108.md) | 文档 vs 控制台 UI 对账（14 项已收口，保留原文对照） |
| [`audit-error-copy-20261108.md`](audit-error-copy-20261108.md) | 错误码 / 提示语 / 响应体全表核对 |
| [`audit-first-journey-20261108.md`](audit-first-journey-20261108.md) | 首次使用走查（证据见 `audit-first-journey-20261108/`） |
| [`audit-first-run-disclosure-20261108.md`](audit-first-run-disclosure-20261108.md) | 首次使用信息披露审计（含 0.1.0 交付物核对） |
| [`audit-install-fallback-20261108.md`](audit-install-fallback-20261108.md) | 安装器 D 盘回退路径审计（临时目录探针，未编译安装包） |
| [`audit-local-attack-surface-20261108.md`](audit-local-attack-surface-20261108.md) | 本机攻击面：监听面与浏览器侧安全属性 |
| [`audit-log-leakage-20261108.md`](audit-log-leakage-20261108.md) | 日志与诊断包敏感信息泄漏审计 |
| [`audit-package-content-20261108.md`](audit-package-content-20261108.md) | 安装包 / 升级包内容核对（静默安装到审计目录） |
| [`audit-perf-baseline-20261108.md`](audit-perf-baseline-20261108.md) | 性能基线实测（已安装 0.1.0；冷启动中位 20.9s） |
| [`audit-provider-drift-20261108.md`](audit-provider-drift-20261108.md) | 模型厂商接口漂移韧性审计（假成功 / 静默截断 / 假失败） |
| [`audit-size-startup-20261108.md`](audit-size-startup-20261108.md) | 安装体积与启动耗时归因 |
| [`audit-user-journey-20261108.md`](audit-user-journey-20261108.md) | 陌生人真实旅程审计（静默安装 → 对话 → 派活 → 重启） |
| [`audit-windows-compat-20261108.md`](audit-windows-compat-20261108.md) | Windows 兼容性只读审计（换机安装/打开可行性） |
| [`audit-30min-real-work-20261108.md`](audit-30min-real-work-20261108.md) | 30 分钟真实办公走查（证据见同名目录 `shots/`） |
| [`build-freeze-readiness-20261108.md`](build-freeze-readiness-20261108.md) | 冻结前条件现况（未写 `dist\`、未构建、未打包） |
| [`handoff-account-line-33-failures-20261108.md`](handoff-account-line-33-failures-20261108.md) | 交接单：`tests/gateway` 33 个失败给账号线 |
| [`handoff-installer-data-loss-marker-20261108.md`](handoff-installer-data-loss-marker-20261108.md) | 交接单：区分「首次安装」与「数据目录被删」给安装器线 |
| [`log-drill-20261108-rerun.md`](log-drill-20261108-rerun.md) | 「8 类故障只看日志」重演（补丁后重跑，真实造故障） |
| [`openapi-7-paths-registration-20261108.md`](openapi-7-paths-registration-20261108.md) | `openapi.yaml` 增量补登清单（7 条运行时路径，只增不重排） |
| [`packaging-slimming-spec-20261108.md`](packaging-slimming-spec-20261108.md) | 打包瘦身规格：零风险排除清单（交给打包线落地） |
| [`requirements-reconciliation-20261108.md`](requirements-reconciliation-20261108.md) | 用户要求逐条对账（已做到 / 部分 / 未做到 + 证据版本） |

### 4.20 `a11y-*` 无障碍审计（2）— 报告 + 截图证据

| 文件 | 说明 |
|---|---|
| [`a11y-keyboard-audit-20261108/report.md`](a11y-keyboard-audit-20261108/report.md) | 键盘可达性审计报告（证据见同目录 `evidence/` `shots/`） |
| [`a11y-sr-hc-keyboard-20261108/report.md`](a11y-sr-hc-keyboard-20261108/report.md) | 读屏 / 高对比 / 键盘验收报告（14 张验收截图） |

### 4.21 `legal/`（1）— ⚠️ 法务草稿，不随产品发布

| 文件 | 说明 |
|---|---|
| [`legal/EULA-DRAFT-pending-review.md`](legal/EULA-DRAFT-pending-review.md) | EULA 草稿（**AI 起草，未经法务确认，不得对外发布**；登记于 DELIVERY-CHECKLIST） |

### 4.22 2026-12-24 补列（68）

| 文件 | 说明 |
|---|---|
| [`ARMOR-MASCOT.md`](ARMOR-MASCOT.md) | 贾维斯 AI OS · 装甲形象资产说明（无角纯机甲版） |
| [`B28-ADAPTER-CONTRACT-20261223.md`](B28-ADAPTER-CONTRACT-20261223.md) | B28 连接器适配器契约核销 + 前端迁账号面队列（2026-12-23，B5 分片 B） |
| [`B28-FRONTEND-MIGRATION-20261223.md`](B28-FRONTEND-MIGRATION-20261223.md) | B28 前端迁移就绪清单 + 旧 16 路由观察（2026-12-23，B5 续轮分片 B28） |
| [`CANDIDATE-UI-QUEUE-20261223.md`](CANDIDATE-UI-QUEUE-20261223.md) | Candidate UI Queue — 2026-12-23 |
| [`DELIVERY-0.1.2-SMOKE.md`](DELIVERY-0.1.2-SMOKE.md) | 贾维斯 AI OS 0.1.2 · 发布冒烟交付说明（定稿） |
| [`DUAL-ENGINE-REGISTRY.md`](DUAL-ENGINE-REGISTRY.md) | 双引擎唯一权威登记（Hughes 2026-12-19 改裁「要带双引擎」） |
| [`FINAL-PACKAGING-CHECKLIST-20261217.md`](FINAL-PACKAGING-CHECKLIST-20261217.md) | JARVIS 2.0 最终打包清单（2026-12-17，分片4/4） |
| [`FORMAL-PACKAGE-CHECKLIST-20261217.md`](FORMAL-PACKAGE-CHECKLIST-20261217.md) | JARVIS 正式包交付核对清单（门 4/4，2026-12-17） |
| [`GOVERNANCE-102-SURFACE-RECOUNT-20261221.md`](GOVERNANCE-102-SURFACE-RECOUNT-20261221.md) | 102 面 A/B/C 重数登记（2026-12-21，补丁清零分片3） |
| [`GOVERNANCE-ANTI-INJECTION.md`](GOVERNANCE-ANTI-INJECTION.md) | 治理文书一 · 防注入规则 |
| [`GOVERNANCE-COLLISION-ARBITRATION.md`](GOVERNANCE-COLLISION-ARBITRATION.md) | 治理文书三 · 撞车仲裁规则 |
| [`GOVERNANCE-DATA-CLASSIFICATION.md`](GOVERNANCE-DATA-CLASSIFICATION.md) | 治理文书二 · 数据分级派活规则 |
| [`GOVERNANCE-PAUSE-ESTOP.md`](GOVERNANCE-PAUSE-ESTOP.md) | 治理文书四 · 正式暂停与总紧急停止 |
| [`JARVIS-CHANGELOG.md`](JARVIS-CHANGELOG.md) | Jarvis 0.4.0 改动说明（分支 jarvis-0.4.0） |
| [`RESIDENT-GATEWAY-OBSERVATION-20261223.md`](RESIDENT-GATEWAY-OBSERVATION-20261223.md) | 常驻网关观察读数 2026-12-23 |
| [`S3-4-CACHE-ASSESSMENT.md`](S3-4-CACHE-ASSESSMENT.md) | Jarvis S3-4 模型调用缓存接线评估 |
| [`STRATEGY-MATRIX-POLICY.md`](STRATEGY-MATRIX-POLICY.md) | Strategy Matrix Policy — V1.0 Policy Baseline |
| [`API196-DELETE-LIST-20261225.md`](API196-DELETE-LIST-20261225.md) | 旧 API 196 删除清单（2026-12-25） |
| [`API196-DEPRECATE13-EVIDENCE-20261225.md`](API196-DEPRECATE13-EVIDENCE-20261225.md) | 旧 API 弃用 13 项证据（2026-12-25） |
| [`API196-RETAIN50-RECHECK-20261225.md`](API196-RETAIN50-RECHECK-20261225.md) | 旧 API 保留 50 项复核（2026-12-25） |
| [`OSS-QUEUE-B-20261225.md`](OSS-QUEUE-B-20261225.md) | 开源队列 B 记录（2026-12-25） |
| [`OSS-WHITEHAT-CI-20261225.md`](OSS-WHITEHAT-CI-20261225.md) | 白帽/CI 开源队列记录（2026-12-25） |
| [`TASK-RESIDUAL-A-20261225.md`](TASK-RESIDUAL-A-20261225.md) | 任务合一残余 A 记录（2026-12-25） |
| [`TASK-UNIFY-DESTRUCTIVE-APPROVAL-PACK-20261225.md`](TASK-UNIFY-DESTRUCTIVE-APPROVAL-PACK-20261225.md) | 任务合一破坏性操作审批包（2026-12-25） |
| [`TASK-UNIFY-PHASE2-INVENTORY-20261223.md`](TASK-UNIFY-PHASE2-INVENTORY-20261223.md) | 任务合一第二期盘点：团队双存储（2026-12-23） |
| [`TASK-UNIFY-PLAN-20261223.md`](TASK-UNIFY-PLAN-20261223.md) | 两套任务合一方案（2026-12-23） |
| [`UPGRADE-MIGRATION-ROLLBACK.md`](UPGRADE-MIGRATION-ROLLBACK.md) | 升级迁移与回滚规约（S3-1 立规，第三季起每期执行） |
| [`UPGRADE-SYSTEM-MIGRATION-COMPAT.md`](UPGRADE-SYSTEM-MIGRATION-COMPAT.md) | 升级制度线B：迁移 / 备份恢复 / 兼容矩阵（2026-12-18） |
| [`WINDOWS-SIGNING-ACCEPTANCE.md`](WINDOWS-SIGNING-ACCEPTANCE.md) | Windows 签名验收方案（内部验证版自签名） |
| [`backend-five5-d-verify-20261219.md`](backend-five5-d-verify-20261219.md) | 后端五家融合第五批分片 A：D 核销实盘登记（2026-12-19） |
| [`backup-restore-runbook.md`](backup-restore-runbook.md) | JARVIS 备份与恢复 Runbook（2026-12-17 演练定版） |
| [`benchmark-batch-plan.md`](benchmark-batch-plan.md) | 四家核心落地 — 后续批次计划 |
| [`channels-setup.md`](channels-setup.md) | 渠道接通步骤 |
| [`channels-whatsapp-decision.md`](channels-whatsapp-decision.md) | WhatsApp 接入决策（Twilio 路） |
| [`compliance/FIVE-UPSTREAM-COMPLIANCE.md`](compliance/FIVE-UPSTREAM-COMPLIANCE.md) | JARVIS 五家上游合规总清单（F 线移植） |
| [`compliance/GLOBAL-EXPANSION-BATCH2-A-20261219.md`](compliance/GLOBAL-EXPANSION-BATCH2-A-20261219.md) | 全球扩展第二批分片 A 登记（2026-12-19） |
| [`compliance/caldav-apache-2.0.md`](compliance/caldav-apache-2.0.md) | CalDAV 许可证选择记录（草稿，未写入仓库） |
| [`compliance/data-ownership-statement.md`](compliance/data-ownership-statement.md) | E11 数据归属与用户数据保护声明 |
| [`compliance/headroom-trim-audit-20261220.md`](compliance/headroom-trim-audit-20261220.md) | headroom 裁剪审（2026-12-20，headroom-ai==0.46.0） |
| [`connect-apps-backend.md`](connect-apps-backend.md) | 连接应用中心后端契约（2026-12-17 后端线） |
| [`connections-routes.md`](connections-routes.md) | 连接路线（文字版） |
| [`console-retirement-20261219.md`](console-retirement-20261219.md) | console / console-src 退役登记（2026-12-19，第四批片D） |
| [`dual-engine-five4-verify-20261219.md`](dual-engine-five4-verify-20261219.md) | 双引擎第三批核销：backend-five4 收敛 / Node 24.24 本机验证 / plugins 真 space_id / Windows 暂存登记 |
| [`evidence/failure-invalidkey-2026-11-09.md`](evidence/failure-invalidkey-2026-11-09.md) | invalid_key「测试连接」失败路径复现结论（CONCLUSION） |
| [`evidence/g10-ssrf-2026-11-09.md`](evidence/g10-ssrf-2026-11-09.md) | G-10 书面结论：自定义 Base URL 的 SSRF 风险评估 |
| [`frontend-a3-backlog.md`](frontend-a3-backlog.md) | A3 回植清单（前端对齐 A3 阶段的施工输入） |
| [`frontend-dom-contract.md`](frontend-dom-contract.md) | 前端 DOM 契约（wb 世代 dist ↔ 主题叠加层） |
| [`frontend-five-comparison-20261219.md`](frontend-five-comparison-20261219.md) | 五家前端逐模块比较表（2026-12-19） |
| [`frontend-libs-global2-20261219.md`](frontend-libs-global2-20261219.md) | 全球扩展第二批分片C：React Flow / Monaco / xterm.js 逐件裁定（2026-12-19） |
| [`jarvis-2.0-pages35-migration.md`](jarvis-2.0-pages35-migration.md) | JARVIS 2.0 · 35页迁移核销表（pages35 推进轮） |
| [`knowledge/AUTHORITY.md`](knowledge/AUTHORITY.md) | Knowledge / 文件 / RAG 单一权威登记 |
| [`langgraph-checkpoint-20261217.md`](langgraph-checkpoint-20261217.md) | LangGraph checkpoint 实测（2026-12-17 分片4） |
| [`langgraph-decision-20261217.md`](langgraph-decision-20261217.md) | LangGraph 决策 + Pydantic AI 试点（2026-12-17 分片2） |
| [`memory/MEMORY-LAYERS.md`](memory/MEMORY-LAYERS.md) | 记忆与知识体系化（E14） |
| [`openclaw-core-fusion-20261219.md`](openclaw-core-fusion-20261219.md) | OpenClaw 核心融合（2026-12-19） |
| [`ops-context-discipline.md`](ops-context-discipline.md) | Context discipline for Bots (S3-4 token efficiency) |
| [`org-fusion-mcporg-b-20261219.md`](org-fusion-mcporg-b-20261219.md) | 组织架构融合补强（mcporg B，2026-12-19） |
| [`peer-run-audit-20261219.md`](peer-run-audit-20261219.md) | Peer-run 过滤等价物审计（第三批分片 C，2026-12-19） |
| [`plugins/PLUGIN-SDK.md`](plugins/PLUGIN-SDK.md) | Jarvis 外部插件 SDK（开发者文档） |
| [`portable-export-format.md`](portable-export-format.md) | 数据导出包格式（jarvis.portable-export v1） |
| [`roadmap/IDEAS-LEDGER-618.md`](roadmap/IDEAS-LEDGER-618.md) | Jarvis 路线图 618 想法状态台账 |
| [`roadmap/SCHEDULE-601-618.md`](roadmap/SCHEDULE-601-618.md) | 601–618 排期表（v1.1 之后） |
| [`round2-d-group-status.md`](round2-d-group-status.md) | 第二轮完善 D 组状态说明（补测试 + 重功能评估） |
| [`skill-package-format.md`](skill-package-format.md) | 技能包格式与生命周期（大升级第二季 V7） |
| [`spec/SPEC-卡-手机端.md`](spec/SPEC-卡-手机端.md) | 规格卡 · 手机端（双主题，≤480px） |
| [`spec/SPEC-卡-未来主题工作台.md`](spec/SPEC-卡-未来主题工作台.md) | 规格卡 · 未来主题工作台（桌面） |
| [`spec/SPEC-卡-登录页.md`](spec/SPEC-卡-登录页.md) | 规格卡 · 登录页（含首次设置） |
| [`spec/SPEC-卡-经典主题工作台.md`](spec/SPEC-卡-经典主题工作台.md) | 规格卡 · 经典主题工作台（桌面） |
| [`spec/SPEC-卡-设置.md`](spec/SPEC-卡-设置.md) | 规格卡 · 设置（含关于） |
| [`spec/SPEC-卡-通用内容面.md`](spec/SPEC-卡-通用内容面.md) | SPEC-卡 · 通用内容面（第二季 V4 立卡） |
| [`spec/SPEC-总册.md`](spec/SPEC-总册.md) | 贾维斯规格总册（SPEC-总册） |
| [`spec/规格盘点清单-底稿.md`](spec/规格盘点清单-底稿.md) | 规格盘点清单（底稿，V4 落地补齐；2026-11-18 V1.5 期间先拉） |
| [`spec/规格盘点清单.md`](spec/规格盘点清单.md) | 规格盘点清单（正式版，第二季 V4 落地；代底稿） |
| [`visual-baseline-20261219.md`](visual-baseline-20261219.md) | JARVIS 工作台视觉基线清单 2026-12-19 |
| [`wechat-channels-research.md`](wechat-channels-research.md) | 微信渠道调研 |

---

## 5. 门禁：本文档的可核验性

本索引不是"写得好看就算"。以下机械检查在 CI `guardrails` job 中运行，
**任何一条变红都说明文档在骗读者**：

| 门禁 | 保证什么 | 抓过的真实缺陷 |
|---|---|---|
| [`verify_docs_index_coverage.py`](../scripts/verify_docs_index_coverage.py) | 本索引**逐一列全** 363 篇活跃文档；不虚列；目录结构块与真实目录一致 | 旧版只覆盖 **43/121（35.5%）**，且完全遗漏 `autonomous/`（含治理章程）与 `blueprint-upgrades/` |
| [`verify_doc_links.py`](../scripts/verify_doc_links.py) | 活跃文档面的**每条相对链接都可达** | `ARCHITECTURE.md` 的"读者应该先读"入口是死链 |
| [`verify_doc_count_claims.py`](../scripts/verify_doc_count_claims.py) | KERNEL-CANON 的**每个计数可从 HEAD 复算**，且合计与表格自洽 | KERNEL-CANON v1.0：14/14 行数全错，且合计与自身表格差 190 行 |
| [`verify_openapi_contract.py`](../scripts/verify_openapi_contract.py) | 公布的 API 契约 **等于运行时真实契约** | `openapi.yaml` 声明 6 条全不存在，漏掉全部 58 条真实路径 |
| `lint_audit_claims.py` | 审计/合规声明必须带 UNVERIFIED 等诚实限定 | HC-01/HC-09/HC-10 的无限定声明 |

> ⚠️ **已知覆盖缺口（不掩饰）**：`lint_audit_claims.py` **只扫 markdown**，
> **看不见 `.py` docstring**。本项目最严重的一类文档缺陷恰恰在 docstring 里
> —— 「描述了一个从未存在的功能」。补上这个面是待办。

---

## 6. 本索引的诚实边界

- **覆盖完整 ≠ 阅读顺序最优**。门禁保证「没有文档被遗漏、没有路径是虚构的」，
  **不保证** §1 的阅读顺序是唯一正确的顺序，也不保证各篇摘要准确。
- **本索引自身也可能过时**。它由门禁守的是「覆盖与链接」，不是「内容正确」。
  若发现某篇摘要与该文实际内容不符，请以**该文本身**为准并回报。
- **计数会漂移**。本索引中出现的数字只在标注了 commit / 日期时可复现。
  引用任何数字前，请回到 §5 的门禁复核。
- `NO-VISUAL-CHANGE-ci51915500964.md`
- `NO-VISUAL-CHANGE-dep14-1-20261226.md`
- `NO-VISUAL-CHANGE-gzip-budget-20261226.md`
- `NO-VISUAL-CHANGE-product-specs-20261225.md`
- `NO-VISUAL-CHANGE-ci51921715202.md`
- `NO-VISUAL-CHANGE-codeql-small53-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch5-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch6-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch7-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch8-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch9-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch10-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch11-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch12-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch13-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch14-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch15-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch16-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch17-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch18-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch19-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch20-20261226.md`
- `NO-VISUAL-CHANGE-beauty5-batch21-20261226.md`
- `visual-baseline-beauty5-batch22-20261226.md`
- `visual-baseline-beauty5-batch23-20261226.md`
- `visual-baseline-beauty5-batch24-20261226.md`
- `visual-baseline-beauty5-batch25-20261226.md`
- `visual-baseline-beauty5-batch26-20261226.md`
- `visual-baseline-beauty5-batch27-20261226.md`
- `visual-baseline-boot-swap-20261226.md`
- `NO-VISUAL-CHANGE-ci-repair-beauty-fe-20261226.md`
- `NO-VISUAL-CHANGE-ci8-frontend-20261226.md`

## 7. 全量文档清单（ci25-backend 2026-12-27 补齐索引覆盖）

以下为此前未被本索引命名的 live 文档（`docs/archive/` 与 `docs/spec/incoming/` 除外），
按路径列全，摘要以各文本身为准：

- `ABAC-CHECK-20261226.md`
- `ACCOUNT-CHECK-20261226.md`
- `ACCOUNT-CHECK-B-20261227.md`
- `ACTION-CHECK-20261226.md`
- `ACTOR-CHECK-20261227.md`
- `ADAPTER-CHECK-20261226.md`
- `ADAPTER-CHECK-20261227.md`
- `ADMIN-CHECK-20261227.md`
- `AGENT-CHECK-20261226.md`
- `AGGREGATE-CHECK-20261227.md`
- `AGGREGATION-CHECK-20261227.md`
- `AIRTABLE-CHECK-20261226.md`
- `ALERT-CHECK-20261227.md`
- `ALERT-CHECK-D-20261227.md`
- `ALL-REASONABLE-AUDIT-20261226.md`
- `ALLOWLIST-CHECK-20261227.md`
- `ANCESTOR-CHECK-20261226.md`
- `ANCHOR-CHECK-20261226.md`
- `ANOMALY-CHECK-20261227.md`
- `API-CHECK-20261226.md`
- `APPLE-CHECK-20261226.md`
- `APPROVAL-CHECK-20261227.md`
- `APPROVAL-CHECK-B2-20261226.md`
- `APPROVAL-CHECK-C-20261226.md`
- `APPROVAL-CHECK-D-20261227.md`
- `APPS-CONNECT-20261226.md`
- `ARCHIVE-CHECK-20261227.md`
- `ARGUMENT-CHECK-20261227.md`
- `ARGV-CHECK-20261227.md`
- `ASANA-CHECK-20261226.md`
- `ASSET-CHECK-20261226.md`
- `ASSIGN-FIX-20261226.md`
- `ATOMIC-CHECK-20261227.md`
- `AUDIO-CHECK-20261226.md`
- `AUDIT-CHAIN-CHECK-20261226.md`
- `AUDIT-CHECK-20261227.md`
- `AUDIT-CHECK-B-20261226.md`
- `AUDIT-CHECK-B-20261227.md`
- `AUDIT-CHECK-C-20261226.md`
- `AUTH-CHECK-20261227.md`
- `AUTH-CHECK-B-20261227.md`
- `AUTOMATION-CHECK-20261226.md`
- `AUTOMATION-CHECK-B-20261227.md`
- `AVATAR-CHECK-20261226.md`
- `AVATAR-CHECK-20261227.md`
- `BACKEND-FRONTEND-RECONCILE-20261226.md`
- `BACKOFF-CHECK-20261227.md`
- `BACKUP-CHECK-20261226.md`
- `BACKUP-CHECK-20261227.md`
- `BACKUP-CHECK-B-20261226.md`
- `BACKUP-CHECK-C-20261227.md`
- `BADROWS-DELETE-20261227.md`
- `BATCH-CHECK-20261226.md`
- `BATCH-CHECK-20261227.md`
- `BEAUTY-70-CHECKLIST-20261227.md`
- `BEAUTY-STAT-20261226.md`
- `BENCHMARK-CHECK-20261226.md`
- `BENCHMARK-CHECK-20261227.md`
- `BILLING-CHECK-20261227.md`
- `BILLING-CHECK-B-20261227.md`
- `BINDING-CHECK-20261227.md`
- `BOOT-CHECK-20261227.md`
- `BOT-CHAT-RIGHT-AUDIT-20261226.md`
- `BOT-CHECK-20261227.md`
- `BOX-CHECK-20261226.md`
- `BRANCH-CHECK-20261226.md`
- `BREAKER-CHECK-20261227.md`
- `BREVO-CHECK-20261226.md`
- `BRIEF-CHECK-20261227.md`
- `BROKER-CHECK-20261226.md`
- `BROWSER-CHECK-20261226.md`
- `BROWSER-CHECK-B-20261227.md`
- `BROWSER-CHECK-C-20261227.md`
- `BUDGET-CHECK-20261226.md`
- `BUDGET-CHECK-20261227.md`
- `BUDGET-CHECK-B-20261227.md`
- `BUDGET-CHECK-C-20261227.md`
- `BUDGET-CHECK-D-20261227.md`
- `BUDGET-CHECK-E-20261227.md`
- `BUILDER-CHECK-20261227.md`
- `BULK-CHECK-20261226.md`
- `BUTTON-BACKEND-AUDIT-20261227.md`
- `CACHE-CHECK-20261226.md`
- `CACHE-CHECK-20261227.md`
- `CALENDAR-CHECK-20261227.md`
- `CALLBACK-CHECK-20261226.md`
- `CANCEL-CHECK-20261227.md`
- `CANDIDATE-CHECK-20261226.md`
- `CAP-CHECK-20261226.md`
- `CAPABILITY-CHECK-20261226.md`
- `CAPACITY-CHECK-20261227.md`
- `CAPTION-CHECK-20261227.md`
- `CATALOG-CHECK-20261226.md`
- `CATALOG-CHECK-B-20261226.md`
- `CATALOG-CHECK-C-20261226.md`
- `CATALOG-CHECK-D-20261227.md`
- `CAUSAL-CHECK-20261226.md`
- `CHAIN-CHECK-20261226.md`
- `CHANNEL-CHECK-20261226.md`
- `CHAOS-CHECK-20261227.md`
- `CHAT-CHECK-20261226.md`
- `CHAT-CHECK-20261227.md`
- `CHAT-CHECK-C-20261227.md`
- `CHAT-CONNECT-20261226.md`
- `CHECKPOINT-CHECK-20261226.md`
- `CHECKSUM-CHECK-20261227.md`
- `CHUNK-CHECK-20261226.md`
- `CHUNK-CHECK-20261227.md`
- `CHUNKING-CHECK-20261226.md`
- `CIRCUIT-CHECK-20261226.md`
- `CIRCUIT-CHECK-B-20261227.md`
- `CLAIM-CHECK-20261227.md`
- `CLI-CHECK-20261226.md`
- `CLICK-AUDIT-B75-20261227.md`
- `CLICK-AUDIT-B76-20261227.md`
- `CLICK-AUDIT-B77-20261227.md`
- `CLICK-AUDIT-B78-20261227.md`
- `CLICK-AUDIT-B79-20261227.md`
- `CLICK-AUDIT-B80-20261227.md`
- `CLICK-AUDIT-B81-20261227.md`
- `CLICK-AUDIT-B82-20261227.md`
- `CLICK-AUDIT-B83-20261227.md`
- `CLICK-AUDIT-B84-20261227.md`
- `CLICK-AUDIT-B85-20261227.md`
- `CLICK-AUDIT-B86-20261227.md`
- `CLICK-AUDIT-B87-20261227.md`
- `CLICK-AUDIT-B88-20261227.md`
- `CLICK-AUDIT-B89-20261227.md`
- `CLICK-AUDIT-B90-20261227.md`
- `CLICK-AUDIT-B91-20261227.md`
- `CLICK-AUDIT-B92-20261227.md`
- `CLICK-AUDIT-B93-20261227.md`
- `CLICK-AUDIT-B94-20261227.md`
- `CLICK-AUDIT-B95-20261227.md`
- `CLICK-AUDIT-B96-20261227.md`
- `CLICK-AUDIT-B97-20261227.md`
- `CLICK-AUDIT-B98-20261227.md`
- `CLICK-AUDIT-B99-20261227.md`
- `CLICKUP-CHECK-20261227.md`
- `CLOCK-CHECK-20261227.md`
- `CLOSE-CHECK-20261227.md`
- `CLOUD-CHECK-20261226.md`
- `CLOUD-CHECK-B-20261227.md`
- `COMPAT-CHECK-20261227.md`
- `COMPLIANCE-CHECK-20261226.md`
- `COMPUTER-CHECK-20261226.md`
- `CONFIG-CHECK-B-20261226.md`
- `CONFIG-CHECK-C-20261227.md`
- `CONFIG-CHECK-D-20261227.md`
- `CONFIRM-CHECK-20261227.md`
- `CONFLUENCE-CHECK-20261226.md`
- `CONNECT-CHECK-20261227.md`
- `CONNECTED-AUDIT-20261226.md`
- `CONNECTION-CHECK-20261227.md`
- `CONSENT-CHECK-20261227.md`
- `CONSENT-CHECK-B-20261227.md`
- `CONTENT-CHECK-20261227.md`
- `CONTEXT-CHECK-20261227.md`
- `CONTRACT-CHECK-20261226.md`
- `CONTRACT-CHECK-B-20261227.md`
- `CONTRACT-CHECK-C-20261227.md`
- `COOKIE-CHECK-20261227.md`
- `CORRECTION-CHECK-20261227.md`
- `CORS-CHECK-20261226.md`
- `COST-CHECK-20261226.md`
- `COST-CHECK-20261227.md`
- `COUNTER-CHECK-20261227.md`
- `COVERAGE-CHECK-20261226.md`
- `CPU-CHECK-20261226.md`
- `CREATE-BOT-ADVANCED-AUDIT-20261226.md`
- `CREDENTIAL-CHECK-20261226.md`
- `CREDENTIAL-CHECK-B-20261227.md`
- `CRM-CHECK-20261226.md`
- `CRON-CHECK-20261226.md`
- `CRYPTO-CHECK-20261227.md`
- `CSV-CHECK-20261227.md`
- `CURATED-CHECK-20261226.md`
- `DAILY-CHECK-20261227.md`
- `DANGER-CHECK-20261227.md`
- `DATA-CHECK-20261227.md`
- `DATABASE-CHECK-20261227.md`
- `DATASET-CHECK-20261227.md`
- `DEADLINE-CHECK-20261227.md`
- `DECISION-CHECK-20261227.md`
- `DEDUP-CHECK-20261226.md`
- `DEDUPE-CHECK-20261227.md`
- `DEFINITION-CHECK-20261227.md`
- `DELEGATE-CHECK-20261226.md`
- `DELIVERABLE-CHECK-20261226.md`
- `DELIVERY-CHECK-20261226.md`
- `DEP-CHECK-20261226.md`
- `DEPENDENCY-CHECK-20261227.md`
- `DEPENDENCY-CHECK-B-20261227.md`
- `DESKTOP-CHECK-20261227.md`
- `DESKTOP-CHECK-B-20261227.md`
- `DEVICE-CHECK-20261227.md`
- `DICTIONARY-CHECK-20261226.md`
- `DICTIONARY-SWEEP-20261226.md`
- `DIGEST-CHECK-20261227.md`
- `DISCOVERY-CHECK-20261226.md`
- `DISK-CHECK-20261226.md`
- `DISPATCH-CHECK-20261226.md`
- `DISPATCH-CHECK-B-20261227.md`
- `DISPATCH-CHECK-C-20261227.md`
- `DISPATCH-CHECK-D-20261227.md`
- `DOC-CHECK-20261226.md`
- `DOCUMENT-CHECK-20261226.md`
- `DOCUMENT-CHECK-B-20261227.md`
- `DOWNLOAD-CHECK-20261226.md`
- `DRAFT-CHECK-20261226.md`
- `DRAFT-CHECK-B-20261227.md`
- `DRIFT-CHECK-20261226.md`
- `DRILL-CHECK-20261227.md`
- `DROPBOX-CHECK-20261226.md`
- `DUAL-CHECK-20261227.md`
- `DUAL-ENGINE-CHECK-20261227.md`
- `DURATION-CHECK-20261227.md`
- `ECONOMY-CHECK-20261227.md`
- `EGRESS-CHECK-20261227.md`
- `ELECTION-CHECK-20261226.md`
- `EMBEDDING-CHECK-20261226.md`
- `EMOTION-SWEEP-20261226.md`
- `EMPLOYEE-CHECK-20261227.md`
- `ENGINE-CHECK-20261227.md`
- `ENTERPRISE-CHECK-20261226.md`
- `ENTERPRISE-CHECK-B-20261226.md`
- `ENUM-CHECK-20261226.md`
- `EPISODE-CHECK-20261226.md`
- `ERROR-CHECK-20261227.md`
- `ERRORCODE-CHECK-20261227.md`
- `ESTIMATE-CHECK-20261227.md`
- `ESTOP-CHECK-20261226.md`
- `EVAL-CHECK-20261226.md`
- `EVAL-CHECK-20261227.md`
- `EVAL-CHECK-B-20261227.md`
- `EVALUATOR-CHECK-20261227.md`
- `EVENT-CHECK-20261227.md`
- `EVIDENCE-CHECK-20261226.md`
- `EVIDENCE-CHECK-20261227.md`
- `EVIDENCE-CHECK-B-20261226.md`
- `EVIDENCE-CHECK-C-20261226.md`
- `EVOLUTION-CHECK-20261226.md`
- `EXCERPT-CHECK-20261226.md`
- `EXCHANGE-SWEEP-20261226.md`
- `EXECUTOR-CHECK-20261226.md`
- `EXIT-CHECK-20261227.md`
- `EXPERIENCE-CHECK-20261227.md`
- `EXPERIMENT-CHECK-20261227.md`
- `EXPIRY-CHECK-20261226.md`
- `EXPORT-CHECK-20261226.md`
- `EXPORT-CHECK-B-20261226.md`
- `EXPORT-CHECK-C-20261227.md`
- `EXPORT-CHECK-D-20261227.md`
- `EXPORT-CHECK-E-20261227.md`
- `EXPORT-CHECK-F-20261227.md`
- `FAILOVER-CHECK-20261226.md`
- `FAILURE-CHECK-20261227.md`
- `FALLBACK-CHECK-20261226.md`
- `FALLBACK-CHECK-B-20261227.md`
- `FD-CHECK-20261226.md`
- `FEED-CHECK-20261227.md`
- `FEEDBACK-CHECK-20261227.md`
- `FENCE-CHECK-20261226.md`
- `FILE-CHECK-20261227.md`
- `FILENAME-CHECK-20261226.md`
- `FILTER-CHECK-B-20261226.md`
- `FIX-PLAN-MERGED-20261226.md`
- `FORECAST-CHECK-20261227.md`
- `FREEZE-CHECK-20261226.md`
- `FRONTMATTER-CHECK-20261227.md`
- `GATE-CHECK-20261226.md`
- `GATEWAY-CHECK-20261226.md`
- `GATEWAY-CHECK-D-20261227.md`
- `GAUGE-CHECK-20261227.md`
- `GDRIVE-CHECK-20261226.md`
- `GLOB-CHECK-20261227.md`
- `GOAL-CHECK-20261227.md`
- `GOAL-CHECK-F-20261228.md`
- `GOLDEN-CHECK-20261227.md`
- `GOOGLE-CHECK-20261226.md`
- `GOVERNANCE-CHECK-20261226.md`
- `GRANT-CHECK-20261226.md`
- `GRAPH-CHECK-20261227.md`
- `GREETING-CHECK-20261226.md`
- `GUARD-CHECK-20261226.md`
- `GUARD-CHECK-20261227.md`
- `GUARD-CHECK-B-20261226.md`
- `HALT-CHECK-20261227.md`
- `HASH-CHECK-20261227.md`
- `HEALTH-CHECK-20261227.md`
- `HEALTH-CHECK-B-20261227.md`
- `HEARTBEAT-CHECK-20261227.md`
- `HKUDS-AUDIT-20261226.md`
- `HOST-CHECK-20261226.md`
- `HOTKEY-CHECK-20261226.md`
- `HTTPX-CHECK-20261226.md`
- `HUB-CHECK-20261226.md`
- `HUBSPOT-CHECK-20261226.md`
- `HUGHES-TASTE-SPEC-20261227.md`
- `HUMAN-CHECK-20261227.md`
- `IBAN-CHECK-20261226.md`
- `ICON-CHECK-20261226.md`
- `ICON-CHECK-B-20261227.md`
- `IDENTITY-CHECK-20261226.md`
- `IMAGE-CHECK-20261226.md`
- `IMAGE-CHECK-20261227.md`
- `IMAGE-REF-CHECK-20261226.md`
- `IMPORT-CHECK-20261226.md`
- `INDEX-CHECK-20261226.md`
- `INGEST-CHECK-20261226.md`
- `INODE-CHECK-20261226.md`
- `INSTALL-CHECK-20261226.md`
- `INTEGRATION-CHECK-20261226.md`
- `INTEGRATION-CHECK-B-20261227.md`
- `INTERRUPT-CHECK-20261227.md`
- `INTERVAL-CHECK-20261227.md`
- `INVENTORY-CHECK-20261227.md`
- `INVITE-CHECK-20261226.md`
- `IO-CHECK-20261226.md`
- `JIRA-CHECK-20261226.md`
- `JIRA-CHECK-B-20261226.md`
- `JITTER-CHECK-20261227.md`
- `JOURNAL-CHECK-20261226.md`
- `KERNEL-CHECK-20261226.md`
- `KEY-CHECK-20261226.md`
- `KEY-CHECK-B-20261227.md`
- `KEYRING-CHECK-20261226.md`
- `KNOWLEDGE-CHECK-20261226.md`
- `KNOWLEDGE-CHECK-B-20261227.md`
- `KNOWLEDGE-CHECK-C-20261227.md`
- `KNOWLEDGE-CHECK-D-20261227.md`
- `KNOWLEDGE-CHECK-E-20261227.md`
- `LAN-CHECK-20261227.md`
- `LATENCY-CHECK-20261226.md`
- `LAUNCH-CHECK-20261227.md`
- `LEADER-CHECK-20261226.md`
- `LEAK-CHECK-20261226.md`
- `LEAK-CHECK-B-20261227.md`
- `LEASE-CHECK-20261226.md`
- `LEDGER-CHECK-20261226.md`
- `LEDGER-CHECK-B-20261226.md`
- `LEDGER-CHECK-C-20261227.md`
- `LEGALHOLD-CHECK-20261226.md`
- `LIBS-CHECK-20261227.md`
- `LICENSE-CHECK-20261226.md`
- `LIFECYCLE-CHECK-20261226.md`
- `LIMIT-CHECK-20261226.md`
- `LIMIT-CHECK-20261227.md`
- `LINUX-CHECK-20261226.md`
- `LOAD-CHECK-B-20261226.md`
- `LOADBALANCE-CHECK-20261226.md`
- `LOCALMODEL-CHECK-20261226.md`
- `LOCK-CHECK-20261226.md`
- `LOG-CHECK-20261227.md`
- `LOGIN-CHECK-20261227.md`
- `MAIL-CHECK-B-20261226.md`
- `MANIFEST-CHECK-20261226.md`
- `MARKET-CHECK-20261227.md`
- `MASCOT-3D-OSS-20261227.md`
- `MASCOT-CHECK-20261226.md`
- `MASCOT-CHECK-20261227.md`
- `MASCOT-MOTION-20261227.md`
- `MASCOT-MOTION-HOST-WIRE-20261227.md`
- `MASTER-186-CHECKLIST-20261227.md`
- `MCP-CHECK-20261226.md`
- `MCP-CHECK-B-20261227.md`
- `MEDIA-CHECK-20261226.md`
- `MEDIA-CHECK-20261227.md`
- `MEDIUM-CHECK-20261227.md`
- `MEM0-LETTA-AUDIT-20261226.md`
- `MEMBER-CHECK-20261227.md`
- `MEMBER-CHECK-B-20261226.md`
- `MEMO-CHECK-20261226.md`
- `MEMORY-CHECK-20261226.md`
- `MEMORY-CHECK-20261227.md`
- `META-CHECK-20261226.md`
- `METADATA-CHECK-20261227.md`
- `METERING-CHECK-20261227.md`
- `METRICS-CHECK-20261226.md`
- `METRICS-CHECK-20261227.md`
- `MICROSOFT-CHECK-20261226.md`
- `MIDDLEWARE-CHECK-20261227.md`
- `MIGRATION-CHECK-20261227.md`
- `MIGRATION-CHECK-B-20261227.md`
- `MIGRATION-CHECK-C-20261227.md`
- `MLOPS-CHECK-20261226.md`
- `MOCK-CHECK-20261226.md`
- `MODEL-CHECK-20261227.md`
- `MONITOR-CHECK-20261226.md`
- `MOOD-SWEEP-20261226.md`
- `MULTIMODAL-CHECK-20261226.md`
- `MUSIC-CHECK-20261226.md`
- `MUTEX-CHECK-20261226.md`
- `NAVIGATION-CHECK-20261227.md`
- `NET-CHECK-20261226.md`
- `NETWORK-CHECK-20261227.md`
- `NETWORK-CHECK-B-20261227.md`
- `NO-VISUAL-CHANGE-apps-ax-20261227.md`
- `NO-VISUAL-CHANGE-beauty6-b10-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b11-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b12-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b13-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b14-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b15-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b16-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b17-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b18-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b19-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b21-20261226.md`
- `NO-VISUAL-CHANGE-beauty6-b49.md`
- `NO-VISUAL-CHANGE-beauty6-b50.md`
- `NO-VISUAL-CHANGE-beauty6-b51.md`
- `NO-VISUAL-CHANGE-beauty6-b52.md`
- `NO-VISUAL-CHANGE-beauty6-b53.md`
- `NO-VISUAL-CHANGE-beauty6-b54.md`
- `NO-VISUAL-CHANGE-beauty6-b55.md`
- `NO-VISUAL-CHANGE-beauty6-b56.md`
- `NO-VISUAL-CHANGE-beauty6-b57.md`
- `NO-VISUAL-CHANGE-beauty6-b58.md`
- `NO-VISUAL-CHANGE-beauty6-b59.md`
- `NO-VISUAL-CHANGE-beauty6-b60.md`
- `NO-VISUAL-CHANGE-beauty6-b61.md`
- `NO-VISUAL-CHANGE-beauty6-b62.md`
- `NO-VISUAL-CHANGE-beauty6-b63.md`
- `NO-VISUAL-CHANGE-beauty6-b64.md`
- `NO-VISUAL-CHANGE-beauty6-b65.md`
- `NO-VISUAL-CHANGE-beauty6-b67.md`
- `NO-VISUAL-CHANGE-beauty6-b68-20261227.md`
- `NO-VISUAL-CHANGE-beauty6-b69-20261227.md`
- `NO-VISUAL-CHANGE-beauty6-b70-20261227.md`
- `NO-VISUAL-CHANGE-beauty6-b8.md`
- `NO-VISUAL-CHANGE-beauty6-b9.md`
- `NO-VISUAL-CHANGE-ci10-frontend-20261226.md`
- `NO-VISUAL-CHANGE-ci11-backend-20261226.md`
- `NO-VISUAL-CHANGE-ci12-gzip-20261226.md`
- `NO-VISUAL-CHANGE-ci15-gzip-20261226.md`
- `NO-VISUAL-CHANGE-ci17-frontend-20261226.md`
- `NO-VISUAL-CHANGE-ci18-frontend-20261226.md`
- `NO-VISUAL-CHANGE-ci2-frontend-20261226.md`
- `NO-VISUAL-CHANGE-ci21-frontend2-20261226.md`
- `NOTE-CHECK-20261226.md`
- `NOTICE-CHECK-20261226.md`
- `NOTIFY-CHECK-20261226.md`
- `NOTIFY-CHECK-B-20261227.md`
- `NOTION-CHECK-20261226.md`
- `OAUTH-CHECK-20261226.md`
- `OAUTH-CHECK-B-20261227.md`
- `OBSERVABILITY-CHECK-20261226.md`
- `OBSERVE-CHECK-20261227.md`
- `OCR-CHECK-20261226.md`
- `OFFLINE-CHECK-20261226.md`
- `OPEN-CHECK-20261227.md`
- `ORG-CHECK-20261226.md`
- `ORG-CHECK-20261227.md`
- `ORG-EXPORT-CHECK-20261227.md`
- `ORIGIN-CHECK-20261226.md`
- `OUTCOME-CHECK-20261227.md`
- `OUTPUT-CHECK-20261227.md`
- `OWNER-CHECK-20261226.md`
- `OWNER-CHECK-B-20261226.md`
- `OWNER-CHECK-C-20261227.md`
- `OWNER-CHECK-D-20261227.md`
- `OWNER-CHECK-E-20261227.md`
- `OWNER-EYE-AUDIT-20261227.md`
- `PAGE-CHECK-20261227.md`
- `PAGINATION-CHECK-20261227.md`
- `PAIRING-CHECK-20261226.md`
- `PARTICLE-BOOT-PREVIEW-20261226.md`
- `PATCH-CHECK-20261226.md`
- `PATH-CHECK-20261227.md`
- `PATROL-CHECK-20261227.md`
- `PAYLOAD-CHECK-20261226.md`
- `PDF-CHECK-20261227.md`
- `PERCEPTION-CHECK-20261226.md`
- `PERMISSION-CHECK-20261226.md`
- `PERMISSION-CHECK-20261227.md`
- `PERSISTENCE-CHECK-20261227.md`
- `PII-CHECK-20261226.md`
- `PII-CHECK-20261227.md`
- `PIPELINE-CHECK-20261227.md`
- `PIPELINE-CHECK-B-20261227.md`
- `PKCE-CHECK-20261226.md`
- `PLAN-CHECK-20261227.md`
- `PLANNER-CHECK-20261226.md`
- `PLUGIN-CHECK-20261226.md`
- `PLUGIN-CHECK-C-20261227.md`
- `PLUGIN-CHECK-D-20261227.md`
- `POLICY-CHECK-20261226.md`
- `POLICY-CHECK-B-20261226.md`
- `POLICY-CHECK-C-20261226.md`
- `POLICY-CHECK-D-20261227.md`
- `POLICY-CHECK-E-20261227.md`
- `POLICY-CHECK-F-20261227.md`
- `POLL-CHECK-20261227.md`
- `POOL-CHECK-20261227.md`
- `POOL-CHECK-B-20261227.md`
- `PORTABLE-CHECK-20261226.md`
- `PRESENTATION-CHECK-20261227.md`
- `PRESET-CHECK-20261226.md`
- `PRESET-CHECK-B-20261227.md`
- `PRESSURE-CHECK-20261226.md`
- `PREVIEW-CHECK-20261226.md`
- `PRICE-SWEEP-20261226.md`
- `PRICING-CHECK-20261227.md`
- `PRINCIPAL-CHECK-20261226.md`
- `PRINCIPAL-CHECK-C-20261227.md`
- `PRINCIPAL-CHECK-D-20261227.md`
- `PRINCIPAL-CHECK-E-20261227.md`
- `PRIVACY-CHECK-20261226.md`
- `PRIVACY-CHECK-B-20261227.md`
- `PRIVACY-CHECK-C-20261227.md`
- `PROBATION-CHECK-20261226.md`
- `PROBATION-CHECK-B-20261226.md`
- `PROBATION-CHECK-C-20261227.md`
- `PROBE-CHECK-20261227.md`
- `PROBE-CHECK-B-20261227.md`
- `PROC-CHECK-20261226.md`
- `PROFILE-CHECK-20261226.md`
- `PROFILE-CHECK-20261227.md`
- `PROFILE-SWEEP-20261226.md`
- `PROJECT-CHECK-20261227.md`
- `PROMPT-CHECK-20261227.md`
- `PROTOCOL-CHECK-20261227.md`
- `PROVIDER-CHECK-20261226.md`
- `PROVIDER-CHECK-20261227.md`
- `PROXY-CHECK-20261226.md`
- `PUBLISH-CHECK-20261227.md`
- `PURGE-CHECK-20261226.md`
- `PUSH-CHECK-20261226.md`
- `PUSH-CHECK-20261227.md`
- `QUALITY-CHECK-20261226.md`
- `QUERY-CHECK-B-20261226.md`
- `QUEUE-CHECK-20261226.md`
- `QUEUE-CHECK-20261227.md`
- `QUEUE-CHECK-C-20261227.md`
- `QUEUE-CHECK-D-20261227.md`
- `QUIT-CHECK-20261227.md`
- `RADAR-CHECK-20261227.md`
- `RATELIMIT-CHECK-20261227.md`
- `RBAC-CHECK-20261226.md`
- `REASON-CHECK-20261226.md`
- `REASONABLE-FIX-PLAN-20261226.md`
- `REASONABLE-FIX-PLAN-CHECK-20261226.md`
- `RECEIPT-CHECK-20261226.md`
- `RECORD-CHECK-20261226.md`
- `REDACTION-CHECK-20261226.md`
- `REDACTION-CHECK-B-20261227.md`
- `REDIRECT-CHECK-B-20261226.md`
- `REDTEAM-CHECK-20261227.md`
- `REFRESH-CHECK-20261227.md`
- `REGISTRY-CHECK-20261226.md`
- `REGRESSION-CHECK-20261227.md`
- `RELAY-CHECK-20261226.md`
- `RELAY-CHECK-B-20261227.md`
- `RELEASE-CHECK-20261226.md`
- `RELIABILITY-CHECK-20261226.md`
- `RELOAD-CHECK-20261227.md`
- `REMINDER-CHECK-20261227.md`
- `REMINDER-CHECK-B-20261227.md`
- `REMINDER-CHECK-C-20261227.md`
- `REMOTE-CHECK-20261226.md`
- `REMOTE-CHECK-20261227.md`
- `REMOTE-CHECK-B-20261226.md`
- `RENDER-CHECK-20261227.md`
- `RENEWAL-CHECK-20261227.md`
- `REPLAY-CHECK-20261226.md`
- `REPORT-CHECK-20261227.md`
- `RESEARCH-CHECK-20261226.md`
- `RESIDENT-CHECK-20261226.md`
- `RESILIENCE-CHECK-20261226.md`
- `RESILIENCE-CHECK-B-20261227.md`
- `RESTART-CHECK-20261227.md`
- `RESTORE-CHECK-20261226.md`
- `RESULT-CHECK-20261227.md`
- `RETENTION-CHECK-20261226.md`
- `RETRY-CHECK-20261227.md`
- `RISK-CHECK-20261227.md`
- `ROLE-SWEEP-20261226.md`
- `ROLLBACK-CHECK-20261227.md`
- `ROSTER-CHECK-20261227.md`
- `ROSTER-CHECK-B-20261227.md`
- `ROTATION-CHECK-20261226.md`
- `ROUTER-CHECK-20261226.md`
- `ROUTINE-CHECK-20261226.md`
- `ROUTINE-CHECK-B-20261227.md`
- `RPC-CHECK-20261227.md`
- `RSS-CHECK-20261227.md`
- `RULE-CHECK-20261226.md`
- `RULE-CHECK-20261227.md`
- `RUNNER-CHECK-20261227.md`
- `SALESFORCE-CHECK-20261226.md`
- `SAMPLE-CHECK-20261227.md`
- `SANDBOX-CHECK-20261226.md`
- `SANDBOX-CHECK-B-20261227.md`
- `SANITIZE-CHECK-20261226.md`
- `SAVINGS-CHECK-20261227.md`
- `SCAN-CHECK-20261226.md`
- `SCAN-CHECK-B-20261227.md`
- `SCENARIO-CHECK-20261226.md`
- `SCENARIO-CHECK-20261227.md`
- `SCHEDULER-CHECK-20261227.md`
- `SCHEMA-CHECK-20261226.md`
- `SCOPE-CHECK-20261227.md`
- `SCORE-CHECK-20261227.md`
- `SCREEN-CHECK-20261226.md`
- `SEARCH-CHECK-B-20261226.md`
- `SEARCH-CHECK-C-20261227.md`
- `SEARCH-CHECK-D-20261227.md`
- `SECRET-CHECK-20261227.md`
- `SECRET-CHECK-B-20261227.md`
- `SELF-APPROVE-CHECK-20261226.md`
- `SELFCHECK-CHECK-20261227.md`
- `SELFMOD-CHECK-20261226.md`
- `SEMAPHORE-CHECK-20261226.md`
- `SENTIMENT-SWEEP-20261226.md`
- `SENTINEL-CHECK-20261226.md`
- `SESSION-CHECK-20261227.md`
- `SESSION-CHECK-B-20261226.md`
- `SETTINGS-CHECK-20261227.md`
- `SHADOW-CHECK-20261227.md`
- `SHARE-CHECK-20261227.md`
- `SHELL-CHECK-20261226.md`
- `SHORTCUT-CHECK-20261227.md`
- `SHOW-CHECK-20261227.md`
- `SHUTDOWN-CHECK-20261227.md`
- `SIDECAR-CHECK-20261227.md`
- `SIGNAL-CHECK-20261227.md`
- `SIMULATION-CHECK-20261226.md`
- `SIMULATION-CHECK-20261227.md`
- `SINK-CHECK-20261227.md`
- `SIZING-CHECK-20261227.md`
- `SKILL-CHECK-20261227.md`
- `SKILL-CHECK-B-20261227.md`
- `SKILLS-CONNECT-20261226.md`
- `SKILLS-FULL-TRIAL-20261227.md`
- `SLA-CHECK-20261226.md`
- `SLACK-CHECK-20261226.md`
- `SMAT-WATCH-20261226.md`
- `SMS-CHECK-20261226.md`
- `SNAPSHOT-CHECK-20261226.md`
- `SOCIAL-CHECK-20261226.md`
- `SOCKET-CHECK-20261226.md`
- `SOURCE-CHECK-20261227.md`
- `SOURCE-CHECK-B-20261227.md`
- `SPAN-CHECK-20261227.md`
- `SPAWN-CHECK-20261227.md`
- `SPEECH-CHECK-20261227.md`
- `SPEECH-CHECK-B-20261227.md`
- `SPEND-CHECK-20261227.md`
- `SQLITE-CHECK-20261227.md`
- `SQUAD-CHECK-20261227.md`
- `STALE-CLAIMS-20261226.md`
- `STARTUP-CHECK-20261226.md`
- `STARTUP-CHECK-20261227.md`
- `STAT-CHECK-20261226.md`
- `STEP-CHECK-20261226.md`
- `STOP-CHECK-20261227.md`
- `STORAGE-CHECK-20261227.md`
- `STREAM-CHECK-20261227.md`
- `STRIPE-CHECK-20261226.md`
- `STRUCTURED-CHECK-20261227.md`
- `SUBSCRIPTION-LOGIN-20261226.md`
- `SUBTITLE-CHECK-20261226.md`
- `SUBTITLE-CHECK-20261227.md`
- `SUMMARY-CHECK-20261227.md`
- `SUMMARY-CHECK-B-20261227.md`
- `SUMMARY-CHECK-C-20261227.md`
- `SUPERVISOR-CHECK-20261227.md`
- `SUPPORT-CHECK-20261227.md`
- `SWAP-CHECK-20261226.md`
- `SYNC-CHECK-20261226.md`
- `TABLE-CHECK-20261227.md`
- `TAG-CHECK-20261226.md`
- `TAILSCALE-CHECK-20261227.md`
- `TALLY-CHECK-20261227.md`
- `TASK-CHECK-20261227.md`
- `TAX-CHECK-20261226.md`
- `TEAM-CHECK-20261227.md`
- `TELEMETRY-CHECK-20261227.md`
- `TEMPLATE-CHECK-20261227.md`
- `TERMINAL-CHECK-20261226.md`
- `THREAD-CHECK-20261226.md`
- `THREAD-CHECK-20261227.md`
- `THREAT-CHECK-20261226.md`
- `THREE-BOT-CHAT-AUDIT-20261226.md`
- `THREE-BOT-FIX-PLAN-20261226.md`
- `THRESHOLD-CHECK-20261227.md`
- `THROTTLE-CHECK-20261227.md`
- `TICKET-CHECK-20261227.md`
- `TIMEOUT-CHECK-20261227.md`
- `TIMESTAMP-CHECK-20261227.md`
- `TMP-CHECK-20261226.md`
- `TODO-CHECK-20261226.md`
- `TOKEN-CHECK-B-20261226.md`
- `TOKEN-CHECK-C-20261226.md`
- `TOKEN-CHECK-D-20261227.md`
- `TOKEN-CHECK-E-20261227.md`
- `TOKEN-CHECK-F-20261227.md`
- `TOOL-CHECK-20261226.md`
- `TOOL-CHECK-B-20261227.md`
- `TOOLS-CONNECT-20261226.md`
- `TOOLS-INSTALL-CLEAR-20261227.md`
- `TOTP-CHECK-20261226.md`
- `TRACE-CHECK-20261227.md`
- `TRACING-CHECK-20261226.md`
- `TRACKER-CHECK-20261227.md`
- `TRACKING-CHECK-20261226.md`
- `TRAIL-CHECK-20261226.md`
- `TRANSACTION-CHECK-20261227.md`
- `TRANSFORM-CHECK-20261227.md`
- `TRANSLATE-CHECK-20261226.md`
- `TRANSLATE-SWEEP-20261226.md`
- `TRASH-CHECK-20261226.md`
- `TRAY-CHECK-20261226.md`
- `TRIAL-CHECK-20261226.md`
- `TRIGGER-CHECK-20261226.md`
- `TTL-CHECK-20261227.md`
- `TTL-CHECK-B-20261227.md`
- `TTL-CHECK-C-20261227.md`
- `TUS-CHECK-20261227.md`
- `TWIN-CHECK-20261226.md`
- `TWIN-CHECK-B-20261227.md`
- `UI-COVERAGE-CHECKLIST-20261226.md`
- `UNINSTALL-CHECK-20261226.md`
- `UPGRADE-CHECK-20261226.md`
- `UPLOAD-CHECK-20261227.md`
- `UPLOAD-CHECK-B-20261227.md`
- `UPTIME-CHECK-20261226.md`
- `USAGE-CHECK-20261227.md`
- `USAGE-CHECK-B-20261227.md`
- `USAGE-LEDGER-CHECK-20261226.md`
- `VALIDATION-CHECK-20261226.md`
- `VALIDATOR-CHECK-20261226.md`
- `VAULT-CHECK-20261227.md`
- `VAULT-CHECK-B-20261226.md`
- `VAULT-CHECK-C-20261226.md`
- `VAULT-CHECK-C2-20261227.md`
- `VAULT-CHECK-D-20261227.md`
- `VECTOR-CHECK-20261226.md`
- `VERDICT-CHECK-20261227.md`
- `VERIFICATION-CHECK-20261227.md`
- `VERSION-CHECK-20261226.md`
- `VIDEO-CHECK-20261226.md`
- `VIDEO-CHECK-20261227.md`
- `VISION-CHECK-20261226.md`
- `VOCABULARY-CHECK-20261226.md`
- `VOICE-CHECK-20261226.md`
- `VOICE-CHECK-B-20261227.md`
- `VOICE-CHECK-C-20261227.md`
- `VOICE-CHECK-D-20261227.md`
- `VOICE-RECOVER-20261226.md`
- `WALL-CHECK-20261226.md`
- `WARNING-CHECK-20261226.md`
- `WATCH-CHECK-20261227.md`
- `WATCHDOG-CHECK-20261227.md`
- `WEB-CHECK-20261226.md`
- `WELCOME-CHECK-20261226.md`
- `WINDOW-CHECK-20261227.md`
- `WINDOWS-CHECK-20261226.md`
- `WORDPRESS-CHECK-20261226.md`
- `WORKER-CHECK-20261227.md`
- `WORKFLOW-CHECK-20261226.md`
- `WORKTREE-RECYCLE-CHECK-20261226.md`
- `WORKTREE-RECYCLE-EXEC-20261226.md`
- `WORLDMODEL-CHECK-20261226.md`
- `XFF-CHECK-20261226.md`
- `YAML-CHECK-20261227.md`
- `ZENDESK-CHECK-20261226.md`
- `visual-baseline-beauty5-batch28-20261226.md`
- `visual-baseline-beauty6-b1-20261226.md`
- `visual-baseline-beauty6-b2-20261226.md`
- `visual-baseline-beauty6-b22-20261226.md`
- `visual-baseline-beauty6-b23-20261226.md`
- `visual-baseline-beauty6-b24-20261226.md`
- `visual-baseline-beauty6-b25-20261226.md`
- `visual-baseline-beauty6-b26-20261226.md`
- `visual-baseline-beauty6-b27-20261226.md`
- `visual-baseline-beauty6-b28-20261226.md`
- `visual-baseline-beauty6-b29-20261226.md`
- `visual-baseline-beauty6-b3-20261226.md`
- `visual-baseline-beauty6-b30-20261226.md`
- `visual-baseline-beauty6-b31-20261226.md`
- `visual-baseline-beauty6-b32-20261226.md`
- `visual-baseline-beauty6-b33-20261226.md`
- `visual-baseline-beauty6-b34-20261226.md`
- `visual-baseline-beauty6-b35-20261226.md`
- `visual-baseline-beauty6-b36-20261226.md`
- `visual-baseline-beauty6-b37-20261226.md`
- `visual-baseline-beauty6-b38-20261226.md`
- `visual-baseline-beauty6-b39-20261226.md`
- `visual-baseline-beauty6-b4-20261226.md`
- `visual-baseline-beauty6-b40-20261226.md`
- `visual-baseline-beauty6-b41-20261226.md`
- `visual-baseline-beauty6-b42-20261226.md`
- `visual-baseline-beauty6-b46-20261226.md`
- `visual-baseline-beauty6-b5-20261226.md`
- `visual-baseline-beauty6-b6-20261226.md`
- `visual-baseline-beauty6-b71-20261227.md`
- `visual-baseline-beauty6-b72-20261227.md`
- `visual-baseline-beauty6-b73-20261227.md`
- `visual-baseline-beauty6-b74-20261227.md`
- `visual-baseline-beauty6-b75-20261227.md`
- `visual-baseline-beauty6-b76-20261227.md`
- `visual-baseline-beauty6-b77-20261227.md`
- `visual-baseline-beauty6-b78-20261227.md`
- `visual-baseline-beauty6-b79-20261227.md`
- `visual-baseline-beauty6-b80-20261227.md`
- `visual-baseline-beauty6-b81-20261227.md`
- `visual-baseline-beauty6-b82-20261227.md`
- `visual-baseline-beauty6-b83-20261227.md`
- `visual-baseline-beauty6-b84-20261227.md`
- `visual-baseline-beauty6-b85-20261227.md`
- `visual-baseline-beauty6-b86-20261227.md`
- `visual-baseline-beauty6-b87-20261227.md`
- `visual-baseline-beauty6-b88-20261227.md`
- `visual-baseline-beauty6-b89-20261227.md`
- `visual-baseline-beauty6-b90-20261227.md`
- `visual-baseline-beauty6-b91-20261227.md`
- `visual-baseline-beauty6-b92-20261227.md`
- `visual-baseline-beauty6-b93-20261227.md`
- `visual-baseline-beauty6-b94-20261227.md`
- `visual-baseline-beauty6-b95-20261227.md`
- `visual-baseline-beauty6-b96-20261227.md`
- `visual-baseline-beauty6-b97-20261227.md`
- `visual-baseline-beauty6-b98-20261227.md`
- `visual-baseline-beauty6-b99-20261227.md`
- `visual-baseline-create-bot-fix-20261226.md`
- `visual-baseline-fix-a1-20261226.md`
- `visual-baseline-fix-a2-20261226.md`
- `visual-baseline-fix-b-20261226.md`
- `visual-baseline-fix-c-20261226.md`
- `visual-baseline-fix-d-20261226.md`
- `visual-baseline-fix-e-20261226.md`
- `visual-baseline-fix-f-20261226.md`
- `visual-baseline-fix-g-20261226.md`
- `visual-baseline-fix-h-20261226.md`
- `visual-baseline-fix-i-20261226.md`
- `visual-baseline-fix-j-20261226.md`
- `visual-baseline-fix-k2-20261226.md`
- `visual-baseline-fix-k3-20261226.md`
- `visual-baseline-fix-k4-20261226.md`
- `visual-baseline-fix-t1-20261226.md`
- `visual-baseline-fix-t2-20261226.md`
- `visual-baseline-fix-t3-20261226.md`
- `visual-baseline-fix-t4-20261226.md`
- `visual-baseline-fix-t5-20261226.md`
- `visual-baseline-fix-u1-20261226.md`
- `visual-baseline-fix-u2-20261226.md`
- `visual-baseline-mascot-3d-20261227.md`
- `ACTIVATION-CHECK-20261227.md`
- `CANDIDATE-CHECK-20261227.md`
- `CLICK-AUDIT-B100-20261227.md`
- `CLICK-AUDIT-B101-20261227.md`
- `CODEC-CHECK-20261227.md`
- `COMPANY-CHECK-20261227.md`
- `DOWNLOAD-CHECK-B-20261227.md`
- `ENCODING-CHECK-20261227.md`
- `FILETYPE-CHECK-20261227.md`
- `GROUP-CHECK-20261227.md`
- `HANDOFF-CHECK-20261227.md`
- `HEALTH-CHECK-C-20261227.md`
- `INVITE-CHECK-C-20261227.md`
- `JSON-CHECK-20261227.md`
- `OBSERVATION-CHECK-20261227.md`
- `PARSE-CHECK-20261227.md`
- `PICK-CHECK-20261227.md`
- `PLAYWRIGHT-CHECK-20261227.md`
- `POLICY-CHECK-G-20261227.md`
- `RECOVERY-CHECK-20261227.md`
- `REMINDER-CHECK-D-20261227.md`
- `SPACE-CHECK-20261227.md`
- `TEXT-CHECK-20261227.md`
- `TOOLCALL-CHECK-20261227.md`
- `WINDOW-CHECK-B-20261227.md`
- `visual-baseline-beauty6-b100-20261227.md`
- `visual-baseline-beauty6-b101-20261227.md`
- `ATTACHMENT-CHECK-20261227.md`
- `BACKUP-CHECK-D-20261227.md`
- `BUDGET-CHECK-F-20261227.md`
- `CHAOS-CHECK-B-20261227.md`
- `CLICK-AUDIT-B102-20261227.md`
- `CLICK-AUDIT-B103-20261227.md`
- `CLICK-AUDIT-B104-20261227.md`
- `CLICK-AUDIT-B105-20261227.md`
- `CONTEXT-CHECK-B-20261227.md`
- `CRON-CHECK-C-20261227.md`
- `DOCUMENT-CHECK-C-20261227.md`
- `DRILL-CHECK-B-20261227.md`
- `EMAIL-CHECK-20261227.md`
- `ESIGN-CHECK-20261227.md`
- `FACTORY-CHECK-20261227.md`
- `GATEWAY-CHECK-E-20261227.md`
- `GITHUB-CHECK-20261227.md`
- `INBOX-CHECK-20261227.md`
- `INTEL-CHECK-20261227.md`
- `KEY-CHECK-C-20261227.md`
- `LIMIT-CHECK-C-20261227.md`
- `OFFICE-CHECK-20261227.md`
- `PRUNE-CHECK-20261227.md`
- `SPREADSHEET-CHECK-20261227.md`
- `STORE-CHECK-20261227.md`
- `TEMP-CHECK-20261227.md`
- `TICK-CHECK-20261227.md`
- `TRIAGE-CHECK-20261227.md`
- `ZIP-CHECK-20261227.md`
- `visual-baseline-beauty6-b102-20261227.md`
- `visual-baseline-beauty6-b103-20261227.md`
- `visual-baseline-beauty6-b104-20261227.md`
- `visual-baseline-beauty6-b105-20261227.md`
- `ADAPTER-CHECK-B-20261227.md`
- `CLICK-AUDIT-B106-20261227.md`
- `CONSOLE-CHECK-20261227.md`
- `DEBUG-CHECK-20261227.md`
- `DISTILL-CHECK-20261227.md`
- `EVAL-CHECK-C-20261227.md`
- `FIGMA-CHECK-20261227.md`
- `JOB-CHECK-20261227.md`
- `KNOWLEDGE-CHECK-F-20261227.md`
- `LOG-CHECK-B-20261227.md`
- `OPS-CHECK-20261227.md`
- `SIMULATION-CHECK-B-20261227.md`
- `WEBHOOK-CHECK-B-20261227.md`
- `visual-baseline-beauty6-b106-20261227.md`
- `CALLBACK-CHECK-B-20261227.md`
- `JOURNAL-CHECK-B-20261227.md`
- `CLICK-AUDIT-B107-20261227.md`
- `HOOK-CHECK-20261227.md`
- `visual-baseline-beauty6-b107-20261227.md`
- `DOCUMENT-CHECK-D-20261227.md`
- `SCENARIO-CHECK-B-20261227.md`
- `ACTION-CHECK-B-20261227.md`
- `ANALYTICS-CHECK-20261227.md`
- `APPROVAL-CHECK-E-20261227.md`
- `ARTIFACT-CHECK-20261227.md`
- `ATTACHMENT-CHECK-B-20261227.md`
- `AUDIT-CHECK-D-20261227.md`
- `AUTOMATION-CHECK-C-20261227.md`
- `BOX-CHECK-B-20261227.md`
- `CANDIDATE-CHECK-C-20261227.md`
- `CAPABILITY-CHECK-B-20261227.md`
- `CERT-CHECK-20261227.md`
- `CHAT-CHECK-D-20261227.md`
- `CI27-BACKEND-20261226.md`
- `CI28-BACKEND-20261226.md`
- `CLICK-AUDIT-B108-20261227.md`
- `CLICK-AUDIT-B109-20261227.md`
- `CLICK-AUDIT-B110-20261227.md`
- `CLICK-AUDIT-B111-20261227.md`
- `CLICK-AUDIT-B112-20261227.md`
- `CLICK-AUDIT-B113-20261227.md`
- `CLICK-AUDIT-B114-20261227.md`
- `CLICK-AUDIT-B115-20261227.md`
- `CLICK-AUDIT-B116-20261227.md`
- `CLICK-AUDIT-B117-20261227.md`
- `COMPLIANCE-CHECK-B-20261227.md`
- `CONNECT-CHECK-B-20261227.md`
- `CREDENTIAL-CHECK-C-20261227.md`
- `CRON-CHECK-D-20261227.md`
- `DASHBOARD-CHECK-20261227.md`
- `DEADLETTER-CHECK-20261227.md`
- `DECISION-CHECK-B-20261227.md`
- `DESKTOP-CHECK-C-20261227.md`
- `DEVICE-CHECK-C-20261227.md`
- `DIAGNOSTICS-CHECK-20261227.md`
- `DRIVE-CHECK-B-20261227.md`
- `DROPBOX-CHECK-B-20261227.md`
- `DUAL-CHECK-B-20261227.md`
- `EXECUTION-CHECK-20261227.md`
- `EXECUTOR-CHECK-B-20261227.md`
- `EXPORT-CHECK-G-20261227.md`
- `FIREWALL-CHECK-20261227.md`
- `FORECAST-CHECK-B-20261227.md`
- `GDPR-CHECK-20261227.md`
- `GMAIL-CHECK-20261227.md`
- `GOOGLE-CHECK-B-20261227.md`
- `GOVERNANCE-CHECK-B-20261227.md`
- `GRANT-CHECK-D-20261227.md`
- `HIPAA-CHECK-20261227.md`
- `HUMAN-CHECK-B-20261227.md`
- `INDEX-CHECK-B-20261227.md`
- `INSTALLER-CHECK-20261227.md`
- `INTEGRATION-CHECK-C-20261227.md`
- `INTEL-CHECK-B-20261227.md`
- `ISO-CHECK-20261227.md`
- `LEDGER-CHECK-D-20261227.md`
- `LICENSE-CHECK-B-20261227.md`
- `MAIL-CHECK-C-20261227.md`
- `MODEL-CHECK-D-20261227.md`
- `NETWORK-CHECK-C-20261227.md`
- `NOTICE-CHECK-B-20261227.md`
- `NOTIFICATION-CHECK-20261227.md`
- `OAUTH-CHECK-C-20261227.md`
- `OWNER-CHECK-F-20261227.md`
- `PACKAGING-CHECK-20261227.md`
- `PARTICIPANT-CHECK-20261227.md`
- `PCI-CHECK-20261227.md`
- `PICK-CHECK-B-20261227.md`
- `PRINCIPAL-CHECK-F-20261227.md`
- `PRIVACY-CHECK-D-20261227.md`
- `PROXY-CHECK-B-20261227.md`
- `PUSH-CHECK-B-20261227.md`
- `QUERY-CHECK-C-20261227.md`
- `RELAY-CHECK-C-20261227.md`
- `REPLAY-CHECK-B-20261227.md`
- `RISK-CHECK-B-20261227.md`
- `SBOM-CHECK-20261227.md`
- `SCREEN-CHECK-20261227.md`
- `SEARCH-CHECK-E-20261227.md`
- `SECRET-CHECK-C-20261227.md`
- `SERIES-CHECK-20261227.md`
- `SHELL-CHECK-G-20261227.md`
- `SIGNING-CHECK-20261227.md`
- `SKILLS-GUARD-CHECK-20261227.md`
- `SOC-CHECK-20261227.md`
- `SSE-CHECK-20261227.md`
- `STATS-CHECK-20261227.md`
- `SUPERVISOR-CHECK-B-20261227.md`
- `SUPPLY-CHECK-20261227.md`
- `THREAD-CHECK-B-20261227.md`
- `THREAT-CHECK-B-20261227.md`
- `TWIN-CHECK-C-20261227.md`
- `USAGE-CHECK-C-20261227.md`
- `VAPID-CHECK-20261227.md`
- `VAULT-CHECK-E-20261227.md`
- `XLSX-CHECK-20261227.md`
- `visual-baseline-beauty6-b108-20261227.md`
- `visual-baseline-beauty6-b109-20261227.md`
- `visual-baseline-beauty6-b110-20261227.md`
- `visual-baseline-beauty6-b111-20261227.md`
- `visual-baseline-beauty6-b112-20261227.md`
- `visual-baseline-beauty6-b113-20261227.md`
- `visual-baseline-beauty6-b114-20261227.md`
- `visual-baseline-beauty6-b115-20261227.md`
- `ACTIVATION-CHECK-B-20261227.md`
- `BEARER-CHECK-20261227.md`
- `CLICK-AUDIT-B118-20261227.md`
- `CLICK-AUDIT-B119-20261227.md`
- `CORS-CHECK-B-20261227.md`
- `ENDPOINT-CHECK-20261227.md`
- `EVOLUTION-CHECK-B-20261227.md`
- `EXPERIMENT-CHECK-B-20261227.md`
- `EXPIRY-CHECK-E-20261227.md`
- `INVITE-CHECK-D-20261227.md`
- `JWT-CHECK-20261227.md`
- `MLOPS-CHECK-B-20261227.md`
- `ORIGIN-CHECK-B-20261227.md`
- `PKCE-CHECK-B-20261227.md`
- `REGISTRY-CHECK-H-20261227.md`
- `RETURNURL-CHECK-20261227.md`
- `SUBSCRIPTION-CHECK-20261227.md`
- `FEATURE-CHECK-20261227.md`
- `HEADER-CHECK-20261227.md`
- `PLUGIN-CHECK-E-20261227.md`
- `PRESENTATION-CHECK-B-20261227.md`
- `RELOAD-CHECK-B-20261227.md`
- `AUDIO-CHECK-B-20261227.md`
- `BEARER-CHECK-B-20261227.md`
- `BILLING-CHECK-C-20261227.md`
- `BOOL-CHECK-B-20261227.md`
- `BUDGET-CHECK-G-20261227.md`
- `CACHE-CHECK-B-20261227.md`
- `CAPABILITY-CHECK-C-20261227.md`
- `COMPLIANCE-CHECK-C-20261227.md`
- `CONFIG-CHECK-E-20261227.md`
- `DASHBOARD-CHECK-B-20261227.md`
- `ENUM-CHECK-20261227.md`
- `ETCD-CHECK-20261227.md`
- `FLAG-CHECK-20261227.md`
- `FORECAST-CHECK-C-20261227.md`
- `GDPR-CHECK-B-20261227.md`
- `GRANT-CHECK-E-20261227.md`
- `HIPAA-CHECK-B-20261227.md`
- `HTTP-CHECK-20261227.md`
- `JWT-CHECK-B-20261227.md`
- `LEAK-CHECK-C-20261227.md`
- `LEASE-CHECK-D-20261227.md`
- `LIBRARY-CHECK-20261227.md`
- `METADATA-CHECK-B-20261227.md`
- `METERING-CHECK-B-20261227.md`
- `MONEY-CHECK-20261227.md`
- `OPENAPI-CHECK-20261227.md`
- `PCI-CHECK-B-20261227.md`
- `PLAYLIST-CHECK-20261227.md`
- `POLICY-CHECK-H-20261227.md`
- `REDACTION-CHECK-C-20261227.md`
- `REDIS-CHECK-20261227.md`
- `SCHEMA-CHECK-C-20261227.md`
- `SKILL-CHECK-C-20261227.md`
- `SKILLSTORE-CHECK-20261227.md`
- `SPEECH-CHECK-C-20261227.md`
- `SUBTITLE-CHECK-B-20261227.md`
- `TOKEN-CHECK-H-20261227.md`
- `TRACK-CHECK-20261227.md`
- `TRANSPORT-CHECK-20261227.md`
- `VERSION-CHECK-D-20261227.md`
- `VOICE-CHECK-E-20261227.md`
- `YAML-CHECK-B-20261227.md`
- `AUTH-CHECK-C-20261227.md`
- `APPROVAL-CHECK-F-20261227.md`
- `BINDING-CHECK-B-20261227.md`
- `DECISION-CHECK-C-20261227.md`
- `EXCHANGE-CHECK-20261227.md`
- `GDPR-CHECK-C-20261227.md`
- `GOVERNANCE-CHECK-C-20261227.md`
- `ISO-CHECK-B-20261227.md`
- `KNOWLEDGE-CHECK-G-20261227.md`
- `LICENSE-CHECK-C-20261227.md`
- `PII-CHECK-C-20261227.md`
- `PRIVACY-CHECK-E-20261227.md`
- `SBOM-CHECK-B-20261227.md`
- `SOC-CHECK-B-20261227.md`
- `THREAT-CHECK-C-20261227.md`
- `APPROVAL-CHECK-G-20261227.md`
- `ARTIFACT-CHECK-B-20261227.md`
- `AVATAR-CHECK-C-20261227.md`
- `BINDING-CHECK-C-20261227.md`
- `CAPABILITY-CHECK-D-20261227.md`
- `CATALOG-CHECK-E-20261227.md`
- `CONTEXT-CHECK-C-20261227.md`
- `CONTEXT-CHECK-D-20261227.md`
- `CRON-CHECK-E-20261227.md`
- `DISCOVERY-CHECK-D-20261227.md`
- `FAILOVER-CHECK-B-20261227.md`
- `GRANT-CHECK-F-20261227.md`
- `GRAPH-CHECK-B-20261227.md`
- `HEALTH-CHECK-D-20261227.md`
- `HUMAN-CHECK-C-20261227.md`
- `INDEX-CHECK-C-20261227.md`
- `INTEL-CHECK-C-20261227.md`
- `KNOWLEDGE-CHECK-H-20261227.md`
- `LEDGER-CHECK-E-20261227.md`
- `MASCOT-CHECK-B-20261227.md`
- `MCP-CHECK-C-20261227.md`
- `MODEL-CHECK-E-20261227.md`
- `PARTICIPANT-CHECK-B-20261227.md`
- `PICK-CHECK-C-20261227.md`
- `PLUGIN-CHECK-F-20261227.md`
- `PRESET-CHECK-C-20261227.md`
- `PRINCIPAL-CHECK-G-20261227.md`
- `PROVIDER-CHECK-G-20261227.md`
- `REMINDER-CHECK-F-20261227.md`
- `SEARCH-CHECK-F-20261227.md`
- `SUPPLY-CHECK-B-20261227.md`
- `VAULT-CHECK-F-20261227.md`

## ci34 index completion (2026-12-28)

- `ACP-CHECK-20261228.md`
- `ADMIN-CHECK-B-20261227.md`
- `ANALYTICS-CHECK-C-20261227.md`
- `APPROVAL-CHECK-I-20261228.md`
- `ARCHIVE-CHECK-B-20261227.md`
- `AUDIO-CHECK-C-20261228.md`
- `AUDIT-CHECK-E-20261227.md`
- `AUTH-CHECK-D-20261227.md`
- `AUTH-CHECK-E-20261227.md`
- `AVATAR-CHECK-D-20261227.md`
- `AVATAR-CHECK-E-20261227.md`
- `BEARER-CHECK-D-20261228.md`
- `BEARER-CHECK-E-20261228.md`
- `BILLING-CHECK-D-20261227.md`
- `BOOL-CHECK-C-20261227.md`
- `BOOL-CHECK-D-20261227.md`
- `BRIDGE-CHECK-C-20261227.md`
- `BUDGET-CHECK-H-20261227.md`
- `BUDGET-CHECK-I-20261228.md`
- `CALDAV-CHECK-B-20261227.md`
- `CALLBACK-CHECK-C-20261228.md`
- `CAP-CHECK-C-20261227.md`
- `CAPABILITY-CHECK-E-20261227.md`
- `CATALOG-CHECK-F-20261227.md`
- `CHAIN-CHECK-B-20261227.md`
- `CHAOS-CHECK-C-20261227.md`
- `CHAT-CHECK-E-20261227.md`
- `CLAIM-CHECK-B-20261227.md`
- `CLICK-AUDIT-B120-20261228.md`
- `CLICK-AUDIT-B121-20261228.md`
- `CLICK-AUDIT-B122-20261228.md`
- `CLICK-AUDIT-B123-20261228.md`
- `CLICK-AUDIT-B124-20261228.md`
- `CLICK-AUDIT-B125-20261228.md`
- `CLICK-AUDIT-B126-20261228.md`
- `CLOCK-CHECK-C-20261228.md`
- `COMPANY-CHECK-B-20261227.md`
- `COMPANY-CHECK-C-20261228.md`
- `CONSENT-CHECK-F-20261227.md`
- `CONSENT-CHECK-G-20261228.md`
- `CONTEXT-CHECK-E-20261227.md`
- `COST-CHECK-G-20261228.md`
- `CREDENTIAL-CHECK-D-20261227.md`
- `CREDENTIAL-CHECK-E-20261228.md`
- `CRON-CHECK-F-20261227.md`
- `CURRENCY-CHECK-20261228.md`
- `CURSOR-CHECK-20261228.md`
- `DASHBOARD-CHECK-C-20261227.md`
- `DEADLINE-CHECK-C-20261228.md`
- `DELEGATE-CHECK-D-20261227.md`
- `DISCOVERY-CHECK-E-20261227.md`
- `DISCOVERY-CHECK-F-20261227.md`
- `DISPATCH-CHECK-E-20261227.md`
- `DRILL-CHECK-C-20261227.md`
- `EGRESS-CHECK-C-20261227.md`
- `EGRESS-CHECK-D-20261227.md`
- `ENDPOINT-CHECK-B-20261227.md`
- `ENVELOPE-CHECK-20261228.md`
- `EVIDENCE-CHECK-D-20261227.md`
- `EXPENSE-CHECK-B-20261228.md`
- `EXPENSE-CHECK-D-20261228.md`
- `FAILOVER-CHECK-C-20261227.md`
- `FAILURE-CHECK-C-20261227.md`
- `FEATURE-CHECK-B-20261227.md`
- `FLAG-CHECK-B-20261227.md`
- `FLAG-CHECK-C-20261227.md`
- `FORECAST-CHECK-D-20261227.md`
- `GDPR-CHECK-D-20261227.md`
- `GLOB-CHECK-C-20261227.md`
- `GLOB-CHECK-D-20261228.md`
- `GRANT-CHECK-G-20261227.md`
- `GRANT-CHECK-H-20261228.md`
- `HUMAN-CHECK-D-20261227.md`
- `IDENTITY-CHECK-E-20261228.md`
- `IDENTITY-CHECK-F-20261228.md`
- `IMAGE-CHECK-B-20261228.md`
- `INDEX-CHECK-D-20261227.md`
- `INVOICE-CHECK-B-20261228.md`
- `JWT-CHECK-C-20261227.md`
- `JWT-CHECK-E-20261228.md`
- `KEY-CHECK-D-20261227.md`
- `KEY-CHECK-E-20261228.md`
- `KPI-CHECK-20261227.md`
- `LABEL-CHECK-20261227.md`
- `LANGUAGE-CHECK-20261228.md`
- `LEAK-CHECK-D-20261227.md`
- `LEDGER-CHECK-G-20261227.md`
- `LICENSE-CHECK-D-20261227.md`
- `LICENSE-CHECK-E-20261227.md`
- `LIMIT-CHECK-D-20261227.md`
- `LOCALE-CHECK-20261228.md`
- `MASCOT-CHECK-C-20261227.md`
- `MASCOT-CHECK-D-20261227.md`
- `MCP-CHECK-D-20261227.md`
- `METERING-CHECK-C-20261227.md`
- `MODEL-CHECK-F-20261227.md`
- `MODEL-CHECK-G-20261228.md`
- `MONITOR-CHECK-D-20261228.md`
- `NETWORK-CHECK-D-20261227.md`
- `NO-VISUAL-CHANGE-ci33-misc-20261228.md`
- `NOTICE-CHECK-D-20261227.md`
- `NOTICE-CHECK-E-20261227.md`
- `OAUTH-CHECK-D-20261227.md`
- `OAUTH-CHECK-E-20261228.md`
- `OAUTH-CHECK-F-20261228.md`
- `OWNER-CHECK-H-20261227.md`
- `OWNER-CHECK-J-20261228.md`
- `PARTICIPANT-CHECK-C-20261227.md`
- `PATROL-CHECK-B-20261228.md`
- `PAYMENT-CHECK-B-20261228.md`
- `PERSONAL-CHECK-20261227.md`
- `PII-CHECK-D-20261227.md`
- `PIPELINE-CHECK-C-20261227.md`
- `PKCE-CHECK-C-20261227.md`
- `PKCE-CHECK-D-20261228.md`
- `PKCE-CHECK-E-20261228.md`
- `PLUGIN-CHECK-G-20261227.md`
- `PRESENTATION-CHECK-C-20261227.md`
- `PRESSURE-CHECK-20261228.md`
- `PREVIEW-CHECK-B-20261227.md`
- `PRINCIPAL-CHECK-H-20261227.md`
- `PRINCIPAL-CHECK-J-20261228.md`
- `PRIVACY-CHECK-F-20261227.md`
- `PRIVACY-CHECK-G-20261228.md`
- `PROMPT-CHECK-B-20261228.md`
- `PROTOCOL-CHECK-C-20261228.md`
- `PROVIDER-CHECK-H-20261227.md`
- `PROVIDER-CHECK-I-20261228.md`
- `PUSH-CHECK-C-20261227.md`
- `QUOTA-CHECK-B-20261227.md`
- `RECEIPT-CHECK-B-20261228.md`
- `RECORD-CHECK-B-20261227.md`
- `RECORD-CHECK-C-20261228.md`
- `REDACTION-CHECK-D-20261227.md`
- `REDTEAM-CHECK-20261228.md`
- `REDTEAM-CHECK-B-20261228.md`
- `REDTEAM-CHECK-C-20261228.md`
- `REDTEAM-CHECK-D-20261228.md`
- `REDTEAM-CHECK-E-20261228.md`
- `REDTEAM-CHECK-F-20261228.md`
- `REDTEAM-CHECK-H-20261228.md`
- `REDTEAM-CHECK-I-20261228.md`
- `REFUSAL-CHECK-20261228.md`
- `REGISTRY-CHECK-I-20261227.md`
- `REGISTRY-CHECK-J-20261227.md`
- `REMINDER-CHECK-G-20261227.md`
- `RESOURCE-CHECK-20261228.md`
- `ROLE-CHECK-B-20261227.md`
- `ROUTING-CHECK-B-20261228.md`
- `RPC-CHECK-B-20261227.md`
- `SAVINGS-CHECK-B-20261227.md`
- `SBOM-CHECK-C-20261227.md`
- `SBOM-CHECK-D-20261227.md`
- `SCOPE-CHECK-B-20261227.md`
- `SEARCH-CHECK-G-20261227.md`
- `SECRET-CHECK-D-20261227.md`
- `SENSITIVITY-CHECK-B-20261228.md`
- `SEPARATION-CHECK-20261227.md`
- `SHARE-CHECK-C-20261227.md`
- `SIMULATION-CHECK-C-20261227.md`
- `SOURCE-CHECK-C-20261227.md`
- `SPACE-CHECK-B-20261227.md`
- `SPACE-CHECK-C-20261228.md`
- `SPACE-CHECK-D-20261228.md`
- `SPEECH-CHECK-D-20261228.md`
- `STRIPE-CHECK-B-20261228.md`
- `SUPPLY-CHECK-E-20261227.md`
- `TAG-CHECK-B-20261227.md`
- `TAX-CHECK-C-20261228.md`
- `THREAD-CHECK-C-20261227.md`
- `TIMESTAMP-CHECK-B-20261228.md`
- `TOKEN-CHECK-I-20261227.md`
- `TOOL-CHECK-D-20261227.md`
- `TRANSFORM-CHECK-B-20261227.md`
- `TRANSLATE-CHECK-C-20261228.md`
- `USAGE-CHECK-E-20261227.md`
- `VALIDATION-CHECK-B-20261228.md`
- `VISION-CHECK-D-20261228.md`
- `VOICE-CHECK-F-20261228.md`
- `WALL-CHECK-B-20261227.md`
- `WATCH-CHECK-C-20261228.md`
- `WATCHDOG-CHECK-C-20261228.md`
- `WEBHOOK-CHECK-C-20261228.md`
- `ZIP-CHECK-B-20261227.md`
- `visual-baseline-beauty6-b125-20261228.md`
- `visual-baseline-beauty6-b126-20261228.md`
- `AUTH-CHECK-F-20261228.md`
- `CLICK-AUDIT-B127-20261228.md`
- `CLICK-AUDIT-B128-20261228.md`
- `CREDENTIAL-CHECK-F-20261228.md`
- `CURRENCY-CHECK-B-20261228.md`
- `GRANT-CHECK-I-20261228.md`
- `KEY-CHECK-F-20261228.md`
- `LABEL-CHECK-D-20261228.md`
- `LANGUAGE-CHECK-B-20261228.md`
- `LEDGER-CHECK-H-20261228.md`
- `LOCALE-CHECK-B-20261228.md`
- `OWNER-CHECK-K-20261228.md`
- `PERMISSION-CHECK-E-20261228.md`
- `REDTEAM-CHECK-J-20261228.md`
- `REDTEAM-CHECK-L-20261228.md`
- `REDTEAM-CHECK-M-20261228.md`
- `VOICE-CHECK-G-20261228.md`
- `WALL-CHECK-C-20261228.md`
- `visual-baseline-beauty6-b127-20261228.md`
- `visual-baseline-beauty6-b128-20261228.md`
- `NO-VISUAL-CHANGE-ci34-misc-20261228.md`
- `APPROVAL-CHECK-K-20261228.md`
- `AUDIO-CHECK-D-20261228.md`
- `BUDGET-CHECK-J-20261228.md`
- `CERT-CHECK-B-20261228.md`
- `CLICK-AUDIT-B129-20261228.md`
- `CLICK-AUDIT-B130-20261228.md`
- `CLICK-AUDIT-B131-20261228.md`
- `CLICK-AUDIT-B132-20261228.md`
- `COMPLIANCE-CHECK-D-20261228.md`
- `CONSENT-CHECK-H-20261228.md`
- `COST-CHECK-H-20261228.md`
- `EGRESS-CHECK-E-20261228.md`
- `EXPENSE-CHECK-E-20261228.md`
- `GDPR-CHECK-F-20261228.md`
- `INVOICE-CHECK-C-20261228.md`
- `PII-CHECK-E-20261228.md`
- `PRIVACY-CHECK-H-20261228.md`
- `PROXY-CHECK-C-20261228.md`
- `QUOTA-CHECK-C-20261228.md`
- `REDTEAM-CHECK-N-20261228.md`
- `REDTEAM-CHECK-O-20261228.md`
- `REDTEAM-CHECK-P-20261228.md`
- `ROUTER-CHECK-F-20261228.md`
- `SENSITIVITY-CHECK-C-20261228.md`
- `SPEECH-CHECK-E-20261228.md`
- `TAX-CHECK-E-20261228.md`
- `visual-baseline-beauty6-b129-20261228.md`
- `visual-baseline-beauty6-b130-20261228.md`
- `visual-baseline-beauty6-b131-20261228.md`
- `visual-baseline-beauty6-b132-20261228.md`
- `ANALYTICS-CHECK-D-20261228.md`
- `AUTH-CHECK-G-20261228.md`
- `CLICK-AUDIT-B133-20261228.md`
- `CLICK-AUDIT-B134-20261228.md`
- `CONSENT-CHECK-I-20261228.md`
- `GRANT-CHECK-J-20261228.md`
- `MEMBER-CHECK-I-20261228.md`
- `OWNER-CHECK-L-20261228.md`
- `PRINCIPAL-CHECK-L-20261228.md`
- `RELIABILITY-CHECK-B-20261228.md`
- `REPORT-CHECK-G-20261228.md`
- `RESOURCE-CHECK-B-20261228.md`
- `ROLE-CHECK-C-20261228.md`
- `SECRET-CHECK-F-20261228.md`
- `WATCHDOG-CHECK-D-20261228.md`
- `visual-baseline-beauty6-b133-20261228.md`
- `visual-baseline-beauty6-b134-20261228.md`
- `CLICK-AUDIT-B135-20261228.md`
- `ORG-CHECK-B-20261228.md`
- `visual-baseline-beauty6-b135-20261228.md`
- `ASSIGNMENT-CHECK-20261228.md`
- `BIND-CHECK-20261228.md`
- `BOUNDARY-CHECK-20261228.md`
- `CALLBACK-CHECK-D-20261228.md`
- `CI35-IDENTITY-20261226.md`
- `CI36-BACKEND-20261226.md`
- `CLICK-AUDIT-B136-20261228.md`
- `CLICK-AUDIT-B137-20261228.md`
- `CLICK-AUDIT-B138-20261228.md`
- `CLICK-AUDIT-B139-20261228.md`
- `CLICK-AUDIT-B140-20261228.md`
- `COMPANY-CHECK-D-20261228.md`
- `CORS-CHECK-C-20261228.md`
- `CSRF-CHECK-20261228.md`
- `DEPARTMENT-CHECK-20261228.md`
- `DEVICE-CHECK-D-20261228.md`
- `ENFORCEMENT-CHECK-20261228.md`
- `GATEWAY-CHECK-F-20261228.md`
- `GRANT-CHECK-K-20261228.md`
- `ISOLATION-CHECK-20261228.md`
- `PERMISSION-CHECK-G-20261228.md`
- `REDIRECT-CHECK-C-20261228.md`
- `REFERER-CHECK-20261228.md`
- `RELAY-CHECK-D-20261228.md`
- `SUMMARY-CHECK-C-20261228.md`
- `TASK-CHECK-E-20261228.md`
- `TENANT-CHECK-20261228.md`
- `WEBSOCKET-CHECK-20261228.md`
- `visual-baseline-beauty6-b136-20261228.md`
- `visual-baseline-beauty6-b137-20261228.md`
- `visual-baseline-beauty6-b138-20261228.md`
- `visual-baseline-beauty6-b139-20261228.md`
- `visual-baseline-beauty6-b140-20261228.md`
- `AVATAR-CHECK-F-20261228.md`
- `BADGE-CHECK-20261228.md`
- `CLICK-AUDIT-B141-20261228.md`
- `JOB-CHECK-B-20261228.md`
- `MASCOT-CHECK-E-20261228.md`
- `RISK-CHECK-C-20261228.md`
- `SCORE-CHECK-B-20261228.md`
- `visual-baseline-beauty6-b141-20261228.md`

## 2026-12-28 补录（ci41-backend，CI 52421869174 doc-audit）

- `ACTOR-CHECK-B-20261228.md`
- `ADAPTER-CHECK-C-20261228.md`
- `ADAPTER-CHECK-D-20261228.md`
- `AGGREGATE-CHECK-E-20261228.md`
- `ALEMBIC-CHECK-20261228.md`
- `API-CHECK-B-20261228.md`
- `ARCHIVE-CHECK-D-20261228.md`
- `ARCHIVE-CHECK-E-20261228.md`
- `ASSIGNMENT-CHECK-B-20261228.md`
- `AUDIO-CHECK-E-20261228.md`
- `AUDIT-CHECK-G-20261228.md`
- `AVATAR-CHECK-G-20261228.md`
- `BACKUP-CHECK-F-20261228.md`
- `BACKUP-CHECK-G-20261228.md`
- `BILLING-CHECK-E-20261228.md`
- `BINDING-CHECK-D-20261228.md`
- `BROKER-CHECK-B-20261228.md`
- `BUDGET-CHECK-K-20261228.md`
- `BULK-CHECK-B-20261228.md`
- `CATALOG-CHECK-G-20261228.md`
- `CATALOG-CHECK-H-20261228.md`
- `CERTIFICATE-CHECK-20261228.md`
- `CHAIN-CHECK-D-20261228.md`
- `CHAIN-CHECK-E-20261228.md`
- `CHANNEL-CHECK-D-20261228.md`
- `CHAT-CHECK-F-20261228.md`
- `CHECKSUM-CHECK-C-20261228.md`
- `CLASSIFICATION-CHECK-20261228.md`
- `CLICK-AUDIT-B142-20261228.md`
- `CLICK-AUDIT-B143-20261228.md`
- `CLICK-AUDIT-B144-20261228.md`
- `CLICK-AUDIT-B145-20261228.md`
- `CLICK-AUDIT-B146-20261228.md`
- `CLICK-AUDIT-B147-20261228.md`
- `CLICK-AUDIT-B148-20261228.md`
- `CLICK-AUDIT-B149-20261228.md`
- `CLICK-AUDIT-B150-20261228.md`
- `CLICK-AUDIT-B151-20261228.md`
- `CLICK-AUDIT-B152-20261228.md`
- `CLICK-AUDIT-B153-20261228.md`
- `CLICK-AUDIT-B154-20261228.md`
- `CLICK-AUDIT-B155-20261228.md`
- `CLICK-AUDIT-B156-20261228.md`
- `CLICK-AUDIT-B157-20261228.md`
- `CLICK-AUDIT-B158-20261228.md`
- `CLICK-AUDIT-B159-20261228.md`
- `CLICK-AUDIT-B160-20261228.md`
- `CLICK-AUDIT-B161-20261228.md`
- `CLICK-AUDIT-B162-20261228.md`
- `CLICK-AUDIT-B163-20261228.md`
- `CLICK-AUDIT-B164-20261228.md`
- `CLICK-AUDIT-B165-20261228.md`
- `CLICK-AUDIT-B166-20261228.md`
- `CLICK-AUDIT-B167-20261228.md`
- `CLICK-AUDIT-B168-20261228.md`
- `CLICK-AUDIT-B169-20261228.md`
- `CLICK-AUDIT-B170-20261228.md`
- `CLICK-AUDIT-B171-20261228.md`
- `CLICK-AUDIT-B172-20261228.md`
- `CLICK-AUDIT-B173-20261228.md`
- `CLICK-AUDIT-B174-20261228.md`
- `CLICK-AUDIT-B175-20261228.md`
- `CLICK-AUDIT-B176-20261228.md`
- `CLICK-AUDIT-B177-20261228.md`
- `CLICK-AUDIT-B178-20261228.md`
- `CLICK-AUDIT-B179-20261228.md`
- `CLICK-AUDIT-B180-20261228.md`
- `CLICK-AUDIT-B181-20261228.md`
- `CLICK-AUDIT-B182-20261228.md`
- `CLICK-AUDIT-B183-20261228.md`
- `CLICK-AUDIT-B184-20261228.md`
- `CLICK-AUDIT-B185-20261228.md`
- `CLICK-AUDIT-B186-20261228.md`
- `CLICK-AUDIT-B187-20261228.md`
- `CLICK-AUDIT-B188-20261228.md`
- `CLICK-AUDIT-B189-20261228.md`
- `CLICK-AUDIT-B190-20261228.md`
- `CLICK-AUDIT-B191-20261228.md`
- `CLICK-AUDIT-B192-20261228.md`
- `CLICK-AUDIT-B193-20261228.md`
- `CLICK-AUDIT-B194-20261228.md`
- `CLICK-AUDIT-B195-20261228.md`
- `CLICK-AUDIT-B196-20261228.md`
- `CLICK-AUDIT-B197-20261228.md`
- `CLICK-AUDIT-B198-20261228.md`
- `CLICK-AUDIT-B199-20261228.md`
- `CLICK-AUDIT-B200-20261228.md`
- `CLICK-AUDIT-B201-20261228.md`
- `CLICK-AUDIT-B202-20261228.md`
- `CLICK-AUDIT-B203-20261228.md`
- `CLICKUP-CHECK-B-20261228.md`
- `CODE-CHECK-20261228.md`
- `COMMAND-CHECK-20261228.md`
- `COMPAT-CHECK-B-20261228.md`
- `CONCEPT-CHECK-20261228.md`
- `CONCEPT-CHECK-B-20261228.md`
- `CONFIG-CHECK-F-20261228.md`
- `CONSENT-CHECK-K-20261228.md`
- `CONTEXT-CHECK-F-20261228.md`
- `CONTRACT-CHECK-E-20261228.md`
- `CORS-CHECK-D-20261228.md`
- `CORS-CHECK-E-20261228.md`
- `CORS-CHECK-F-20261228.md`
- `COST-CHECK-I-20261228.md`
- `CRITIQUE-CHECK-20261228.md`
- `CRON-CHECK-H-20261228.md`
- `CRON-CHECK-I-20261228.md`
- `CSRF-CHECK-B-20261228.md`
- `CURRENCY-CHECK-C-20261228.md`
- `DAG-CHECK-20261228.md`
- `DAG-CHECK-B-20261228.md`
- `DATASET-CHECK-B-20261228.md`
- `DEADLINE-CHECK-D-20261228.md`
- `DELEGATE-CHECK-E-20261228.md`
- `DELEGATE-CHECK-F-20261228.md`
- `DICTIONARY-CHECK-B-20261228.md`
- `DIGEST-CHECK-C-20261228.md`
- `DISCORD-CHECK-20261228.md`
- `DISCOVERY-CHECK-G-20261228.md`
- `DISK-CHECK-B-20261228.md`
- `DISTILL-CHECK-B-20261228.md`
- `DOWNLOAD-CHECK-C-20261228.md`
- `DRILL-CHECK-D-20261228.md`
- `DURATION-CHECK-20261228.md`
- `EMOTION-CHECK-20261228.md`
- `ENDPOINT-CHECK-C-20261228.md`
- `ENV-CHECK-20261228.md`
- `ENVELOPE-CHECK-B-20261228.md`
- `ENVELOPE-CHECK-C-20261228.md`
- `ETCD-CHECK-B-20261228.md`
- `EXAM-CHECK-B-20261228.md`
- `EXAM-CHECK-C-20261228.md`
- `EXECUTION-CHECK-B-20261228.md`
- `EXECUTOR-CHECK-D-20261228.md`
- `EXPENSE-CHECK-F-20261228.md`
- `EXPIRY-CHECK-G-20261228.md`
- `FAILURE-CHECK-D-20261228.md`
- `FEED-CHECK-B-20261228.md`
- `FIGMA-CHECK-B-20261228.md`
- `FILE-CHECK-C-20261228.md`
- `FILESYSTEM-CHECK-B-20261228.md`
- `FLEET-CHECK-20261228.md`
- `GDPR-CHECK-G-20261228.md`
- `GITLAB-CHECK-20261228.md`
- `GOAL-CHECK-G-20261228.md`
- `GRANT-CHECK-L-20261228.md`
- `GRANT-CHECK-M-20261228.md`
- `GRAPH-CHECK-D-20261228.md`
- `GUARD-CHECK-B-20261228.md`
- `GUARD-CHECK-C-20261228.md`
- `HEADER-CHECK-C-20261228.md`
- `HEALTH-CHECK-H-20261228.md`
- `HISTORY-CHECK-B-20261228.md`
- `ICON-CHECK-C-20261228.md`
- `INBOX-CHECK-B-20261228.md`
- `INPUT-CHECK-20261228.md`
- `INTERFACE-CHECK-20261228.md`
- `INVITE-CHECK-E-20261228.md`
- `INVOICE-CHECK-D-20261228.md`
- `JOB-CHECK-C-20261228.md`
- `JOB-CHECK-D-20261228.md`
- `JOB-CHECK-E-20261228.md`
- `KEY-CHECK-G-20261228.md`
- `KNOWLEDGE-CHECK-J-20261228.md`
- `KPI-CHECK-B-20261228.md`
- `KPI-CHECK-C-20261228.md`
- `KPI-CHECK-D-20261228.md`
- `LABEL-CHECK-E-20261228.md`
- `LABEL-CHECK-F-20261228.md`
- `LANGUAGE-CHECK-C-20261228.md`
- `LEAK-CHECK-F-20261228.md`
- `LEASE-CHECK-E-20261228.md`
- `LEGALHOLD-CHECK-B-20261228.md`
- `LIMIT-CHECK-E-20261228.md`
- `LOG-CHECK-C-20261228.md`
- `MASCOT-CHECK-F-20261228.md`
- `MATCH-CHECK-20261228.md`
- `MCP-CHECK-E-20261228.md`
- `MEDIUM-CHECK-B-20261228.md`
- `MFA-CHECK-20261228.md`
- `MIGRATION-CHECK-D-20261228.md`
- `MODEL-CHECK-H-20261228.md`
- `MODEL-CHECK-I-20261228.md`
- `MUTEX-CHECK-C-20261228.md`
- `NETWORK-CHECK-F-20261228.md`
- `OAUTH-CHECK-H-20261228.md`
- `OPENAPI-CHECK-20261228.md`
- `OPENAPI-CHECK-B-20261228.md`
- `OPINION-CHECK-20261228.md`
- `ORIGIN-CHECK-C-20261228.md`
- `ORIGIN-CHECK-E-20261228.md`
- `OWNER-CHECK-M-20261228.md`
- `PAGERDUTY-CHECK-20261228.md`
- `PARSE-CHECK-B-20261228.md`
- `PARSE-CHECK-C-20261228.md`
- `PAYLOAD-CHECK-B-20261228.md`
- `PAYLOAD-CHECK-C-20261228.md`
- `PERMISSION-CHECK-I-20261228.md`
- `PII-CHECK-F-20261228.md`
- `PII-CHECK-G-20261228.md`
- `PIPELINE-CHECK-D-20261228.md`
- `PIPELINE-CHECK-E-20261228.md`
- `PIPELINE-CHECK-F-20261228.md`
- `POOL-CHECK-C-20261228.md`
- `PRESET-CHECK-D-20261228.md`
- `PRESET-CHECK-E-20261228.md`
- `PRESSURE-CHECK-C-20261228.md`
- `PRINCIPAL-CHECK-M-20261228.md`
- `PRIVACY-CHECK-J-20261228.md`
- `PRIVACY-CHECK-K-20261228.md`
- `PROBATION-CHECK-E-20261228.md`
- `PROTOCOL-CHECK-E-20261228.md`
- `PROTOCOL-CHECK-F-20261228.md`
- `PROVIDER-CHECK-J-20261228.md`
- `PROXY-CHECK-D-20261228.md`
- `PUBLISH-CHECK-B-20261228.md`
- `PUSH-CHECK-D-20261228.md`
- `QUEUE-CHECK-E-20261228.md`
- `QUOTA-CHECK-D-20261228.md`
- `RECALL-CHECK-20261228.md`
- `RECALL-CHECK-B-20261228.md`
- `RECOVERY-CHECK-B-20261228.md`
- `REDACTION-CHECK-G-20261228.md`
- `REDIRECT-CHECK-D-20261228.md`
- `REDIS-CHECK-B-20261228.md`
- `REFLECT-CHECK-20261228.md`
- `REGISTRY-CHECK-K-20261228.md`
- `REMINDER-CHECK-H-20261228.md`
- `REPORT-CHECK-H-20261228.md`
- `REPORT-CHECK-I-20261228.md`
- `RISK-CHECK-D-20261228.md`
- `ROUTE-CHECK-20261228.md`
- `ROUTINE-CHECK-C-20261228.md`
- `SAMPLE-CHECK-B-20261228.md`
- `SCHEDULE-CHECK-I-20261228.md`
- `SCHEMA-CHECK-D-20261228.md`
- `SCOPE-CHECK-C-20261228.md`
- `SENSITIVITY-CHECK-D-20261228.md`
- `SENTIMENT-CHECK-B-20261228.md`
- `SERVER-CHECK-20261228.md`
- `SIGNAL-CHECK-D-20261228.md`
- `SIMULATION-CHECK-D-20261228.md`
- `SLACK-CHECK-B-20261228.md`
- `SOURCE-CHECK-D-20261228.md`
- `SPEND-CHECK-C-20261228.md`
- `STAGE-CHECK-20261228.md`
- `STARTUP-CHECK-B-20261228.md`
- `STATE-CHECK-20261228.md`
- `STEWARD-CHECK-20261228.md`
- `STORAGE-CHECK-B-20261228.md`
- `SUBSCRIPTION-CHECK-B-20261228.md`
- `SUMMARY-CHECK-E-20261228.md`
- `TAG-CHECK-C-20261228.md`
- `TASK-CHECK-F-20261228.md`
- `TASK-CHECK-H-20261228.md`
- `TIMEOUT-CHECK-C-20261228.md`
- `TOTP-CHECK-B-20261228.md`
- `TRAINING-CHECK-20261228.md`
- `TRANSFORM-CHECK-C-20261228.md`
- `TRANSFORM-CHECK-D-20261228.md`
- `TRANSLATE-CHECK-E-20261228.md`
- `TRAY-CHECK-B-20261228.md`
- `TRELLO-CHECK-20261228.md`
- `TRIAGE-CHECK-B-20261228.md`
- `TRIAL-CHECK-B-20261228.md`
- `TTL-CHECK-D-20261228.md`
- `TTL-CHECK-E-20261228.md`
- `UPGRADE-CHECK-F-20261228.md`
- `USAGE-CHECK-F-20261228.md`
- `VALIDATOR-CHECK-B-20261228.md`
- `VALIDATOR-CHECK-C-20261228.md`
- `VAPID-CHECK-B-20261228.md`
- `VERDICT-CHECK-D-20261228.md`
- `VERIFIER-CHECK-20261228.md`
- `VIEWER-CHECK-20261228.md`
- `VOICE-CHECK-H-20261228.md`
- `VOLATILITY-CHECK-20261228.md`
- `WATCHDOG-CHECK-E-20261228.md`
- `WEBPUSH-CHECK-B-20261228.md`
- `visual-baseline-beauty6-b142-20261228.md`
- `visual-baseline-beauty6-b143-20261228.md`
- `visual-baseline-beauty6-b144-20261228.md`
- `visual-baseline-beauty6-b145-20261228.md`
- `visual-baseline-beauty6-b146-20261228.md`
- `NETWORK-CHECK-H-20261228.md`
- `EXAM-CHECK-D-20261228.md`
- `ACTOR-CHECK-C-20261228.md`
- `ACTOR-CHECK-D-20261228.md`
- `API-CHECK-C-20261228.md`
- `APPROVAL-CHECK-M-20261228.md`
- `APPROVAL-CHECK-N-20261228.md`
- `APPROVAL-CHECK-O-20261228.md`
- `APPROVAL-CHECK-P-20261228.md`
- `ARCHIVE-CHECK-F-20261228.md`
- `AUTH-CHECK-H-20261228.md`
- `AUTH-CHECK-I-20261228.md`
- `AUTH-CHECK-J-20261228.md`
- `AUTH-CHECK-K-20261228.md`
- `AVATAR-CHECK-H-20261228.md`
- `AVATAR-CHECK-I-20261228.md`
- `BACKUP-CHECK-H-20261228.md`
- `BACKUP-CHECK-I-20261228.md`
- `BACKUP-CHECK-J-20261228.md`
- `BEARER-CHECK-G-20261228.md`
- `BEARER-CHECK-H-20261228.md`
- `BILLING-CHECK-F-20261228.md`
- `BINDING-CHECK-E-20261228.md`
- `BUDGET-CHECK-L-20261228.md`
- `CATALOG-CHECK-I-20261228.md`
- `CHAOS-CHECK-E-20261228.md`
- `CI44-BACKEND-20261226.md`
- `CLASSIFICATION-CHECK-B-20261228.md`
- `CLICK-AUDIT-B204-20261228.md`
- `CLICK-AUDIT-B205-20261228.md`
- `CLICK-AUDIT-B206-20261228.md`
- `CLICK-AUDIT-B207-20261228.md`
- `CLICK-AUDIT-B208-20261228.md`
- `CLICK-AUDIT-B209-20261228.md`
- `CLICK-AUDIT-B210-20261228.md`
- `CLICK-AUDIT-B211-20261228.md`
- `CLICK-AUDIT-B212-20261228.md`
- `CLICK-AUDIT-B213-20261228.md`
- `CLICK-AUDIT-B214-20261228.md`
- `CLICK-AUDIT-B215-20261228.md`
- `CLICK-AUDIT-B216-20261228.md`
- `CLICK-AUDIT-B217-20261228.md`
- `CLICK-AUDIT-B218-20261228.md`
- `CLICK-AUDIT-B219-20261228.md`
- `CLICK-AUDIT-B220-20261228.md`
- `CLICK-AUDIT-B221-20261228.md`
- `CLICK-AUDIT-B222-20261228.md`
- `CLICK-AUDIT-B223-20261228.md`
- `CLICK-AUDIT-B224-20261228.md`
- `CLICK-AUDIT-B225-20261228.md`
- `CLICK-AUDIT-B226-20261228.md`
- `CLICK-AUDIT-B227-20261228.md`
- `CLICK-AUDIT-B228-20261228.md`
- `CLICK-AUDIT-B229-20261228.md`
- `CLICK-AUDIT-B230-20261228.md`
- `CLICK-AUDIT-B231-20261228.md`
- `CLICK-AUDIT-B232-20261228.md`
- `CLICK-AUDIT-B233-20261228.md`
- `CLICK-AUDIT-B234-20261228.md`
- `CLICK-AUDIT-B235-20261228.md`
- `CLICK-AUDIT-B236-20261228.md`
- `CLICK-AUDIT-B237-20261228.md`
- `CODE-CHECK-B-20261228.md`
- `COMPANY-CHECK-E-20261228.md`
- `COMPANY-CHECK-F-20261228.md`
- `COMPLIANCE-CHECK-G-20261228.md`
- `CONSENT-CHECK-L-20261228.md`
- `CONTEXT-CHECK-G-20261228.md`
- `COST-CHECK-J-20261228.md`
- `CREDENTIAL-CHECK-I-20261228.md`
- `CREDENTIAL-CHECK-J-20261228.md`
- `CRITIQUE-CHECK-B-20261228.md`
- `DATA-CHECK-B-20261228.md`
- `DATASET-CHECK-C-20261228.md`
- `DATASET-CHECK-D-20261228.md`
- `DEFINITION-CHECK-B-20261228.md`
- `DELEGATE-CHECK-G-20261228.md`
- `DEPARTMENT-CHECK-B-20261228.md`
- `DEPARTMENT-CHECK-C-20261228.md`
- `DEPARTMENT-CHECK-D-20261228.md`
- `DISTILL-CHECK-D-20261228.md`
- `DISTILL-CHECK-E-20261228.md`
- `DRILL-CHECK-E-20261228.md`
- `DRILL-CHECK-F-20261228.md`
- `ETCD-CHECK-C-20261228.md`
- `EXAM-CHECK-E-20261228.md`
- `EXAM-CHECK-F-20261228.md`
- `EXECUTOR-CHECK-E-20261228.md`
- `EXPENSE-CHECK-G-20261228.md`
- `GATEWAY-CHECK-G-20261228.md`
- `GDPR-CHECK-I-20261228.md`
- `GDPR-CHECK-J-20261228.md`
- `GOAL-CHECK-H-20261228.md`
- `GRANT-CHECK-N-20261228.md`
- `GRANT-CHECK-O-20261228.md`
- `GRANT-CHECK-P-20261228.md`
- `GUARD-CHECK-D-20261228.md`
- `IDENTITY-CHECK-I-20261228.md`
- `IDENTITY-CHECK-J-20261228.md`
- `INPUT-CHECK-B-20261228.md`
- `INVITE-CHECK-F-20261228.md`
- `INVITE-CHECK-G-20261228.md`
- `INVOICE-CHECK-E-20261228.md`
- `ISOLATION-CHECK-B-20261228.md`
- `ISOLATION-CHECK-C-20261228.md`
- `JOB-CHECK-F-20261228.md`
- `JOB-CHECK-G-20261228.md`
- `KEY-CHECK-J-20261228.md`
- `KNOWLEDGE-CHECK-L-20261228.md`
- `LABEL-CHECK-G-20261228.md`
- `LABEL-CHECK-H-20261228.md`
- `LEAK-CHECK-G-20261228.md`
- `LEASE-CHECK-F-20261228.md`
- `LEGALHOLD-CHECK-C-20261228.md`
- `MASCOT-CHECK-G-20261228.md`
- `MASCOT-CHECK-H-20261228.md`
- `MEMBER-CHECK-K-20261228.md`
- `MODEL-CHECK-J-20261228.md`
- `MODEL-CHECK-K-20261228.md`
- `MODEL-CHECK-L-20261228.md`
- `MUTEX-CHECK-D-20261228.md`
- `NO-VISUAL-CHANGE-ci41-ui2-20261226.md`
- `NO-VISUAL-CHANGE-ci44-frontend-20261226.md`
- `OAUTH-CHECK-I-20261228.md`
- `OPENAPI-CHECK-C-20261228.md`
- `OWNER-CHECK-N-20261228.md`
- `OWNER-CHECK-O-20261228.md`
- `OWNER-CHECK-P-20261228.md`
- `PAYLOAD-CHECK-D-20261228.md`
- `PERMISSION-CHECK-J-20261228.md`
- `PERMISSION-CHECK-K-20261228.md`
- `PII-CHECK-H-20261228.md`
- `PII-CHECK-I-20261228.md`
- `POLICY-CHECK-J-20261228.md`
- `POLICY-CHECK-K-20261228.md`
- `POOL-CHECK-D-20261228.md`
- `PRESET-CHECK-F-20261228.md`
- `PRINCIPAL-CHECK-N-20261228.md`
- `PRINCIPAL-CHECK-O-20261228.md`
- `PRIVACY-CHECK-L-20261228.md`
- `PRIVACY-CHECK-M-20261228.md`
- `PROVIDER-CHECK-L-20261228.md`
- `PROXY-CHECK-F-20261228.md`
- `REASONING-CHECK-20261228.md`
- `RECALL-CHECK-C-20261228.md`
- `REDACTION-CHECK-I-20261228.md`
- `REDACTION-CHECK-J-20261228.md`
- `REFLECT-CHECK-B-20261228.md`
- `REGISTRY-CHECK-L-20261228.md`
- `ROLE-CHECK-E-20261228.md`
- `ROUTER-CHECK-G-20261228.md`
- `ROUTINE-CHECK-D-20261228.md`
- `SAMPLE-CHECK-C-20261228.md`
- `SCAN-CHECK-F-20261228.md`
- `SCHEMA-CHECK-E-20261228.md`
- `SCOPE-CHECK-D-20261228.md`
- `SCORE-CHECK-C-20261228.md`
- `SECRET-CHECK-G-20261228.md`
- `SECRET-CHECK-I-20261228.md`
- `SENSITIVITY-CHECK-E-20261228.md`
- `SERVER-CHECK-B-20261228.md`
- `SIMULATION-CHECK-E-20261228.md`
- `SIMULATION-CHECK-F-20261228.md`
- `SPACE-CHECK-E-20261228.md`
- `SPACE-CHECK-F-20261228.md`
- `SPEND-CHECK-D-20261228.md`
- `TAG-CHECK-D-20261228.md`
- `TASK-CHECK-I-20261228.md`
- `TASK-CHECK-J-20261228.md`
- `TASK-CHECK-K-20261228.md`
- `THREAT-CHECK-D-20261227.md`
- `THREAT-CHECK-E-20261228.md`
- `THREAT-CHECK-F-20261228.md`
- `TOKEN-CHECK-L-20261228.md`
- `TOKEN-CHECK-M-20261228.md`
- `TRACE-CHECK-D-20261228.md`
- `TRAINING-CHECK-C-20261228.md`
- `TRAINING-CHECK-E-20261228.md`
- `VAULT-CHECK-H-20261228.md`
- `VAULT-CHECK-I-20261228.md`
- `VAULT-CHECK-J-20261228.md`
- `VERIFIER-CHECK-B-20261228.md`
- `CLICK-AUDIT-B238-20261228.md`
- `CONSENT-CHECK-M-20261228.md`
- `COST-CHECK-K-20261228.md`
- `OAUTH-CHECK-J-20261228.md`
- `SCORE-CHECK-D-20261228.md`
- `CI45-BACKEND-20261226.md`
- `CI46-BACKEND-20261226.md`
- `CI47-BACKEND-20261226.md`
- `ACTOR-CHECK-F-20261228.md`
- `AGREEMENT-CHECK-A-20261228.md`
- `APPROVAL-CHECK-Q-20261228.md`
- `ARCHIVE-CHECK-G-20261228.md`
- `ARCHIVE-CHECK-H-20261228.md`
- `AUDIT-CHECK-K-20261228.md`
- `AVATAR-CHECK-K-20261228.md`
- `BACKUP-CHECK-K-20261228.md`
- `BACKUP-CHECK-L-20261228.md`
- `BADGE-CHECK-C-20261228.md`
- `CALLBACK-CHECK-F-20261228.md`
- `CHANNEL-CHECK-E-20261228.md`
- `CHAT-CHECK-G-20261228.md`
- `CLASSIFICATION-CHECK-C-20261228.md`
- `CLICK-AUDIT-B239-20261228.md`
- `CLICK-AUDIT-B240-20261228.md`
- `CLICK-AUDIT-B241-20261228.md`
- `CLICK-AUDIT-B242-20261228.md`
- `CLICK-AUDIT-B243-20261228.md`
- `CLICK-AUDIT-B244-20261228.md`
- `CLICK-AUDIT-B245-20261228.md`
- `CLICK-AUDIT-B246-20261228.md`
- `CLICK-AUDIT-B247-20261228.md`
- `CLICK-AUDIT-B248-20261228.md`
- `CLICK-AUDIT-B249-20261228.md`
- `CLICK-AUDIT-B250-20261228.md`
- `CLICK-AUDIT-B251-20261228.md`
- `CLICK-AUDIT-B252-20261228.md`
- `CLICK-AUDIT-B253-20261228.md`
- `CLICK-AUDIT-B254-20261228.md`
- `CLICK-AUDIT-B255-20261228.md`
- `CLICK-AUDIT-B256-20261228.md`
- `CLICK-AUDIT-B257-20261228.md`
- `CLICK-AUDIT-B258-20261228.md`
- `CLICK-AUDIT-B259-20261228.md`
- `CLICK-AUDIT-B260-20261228.md`
- `CLICK-AUDIT-B261-20261228.md`
- `CLICK-AUDIT-B262-20261228.md`
- `CLICK-AUDIT-B263-20261228.md`
- `CLICK-AUDIT-B264-20261228.md`
- `CLICK-AUDIT-B265-20261228.md`
- `CLICK-AUDIT-B266-20261228.md`
- `CLICK-AUDIT-B267-20261228.md`
- `CLICK-AUDIT-B268-20261228.md`
- `CLICK-AUDIT-B269-20261228.md`
- `CLICK-AUDIT-B270-20261228.md`
- `CLICK-AUDIT-B271-20261228.md`
- `CLICK-AUDIT-B272-20261228.md`
- `CLICK-AUDIT-B273-20261228.md`
- `CLICK-AUDIT-B274-20261228.md`
- `CODE-CHECK-C-20261228.md`
- `CODE-CHECK-D-20261228.md`
- `COMPANY-CHECK-H-20261228.md`
- `CRITIQUE-CHECK-C-20261228.md`
- `CRITIQUE-CHECK-D-20261228.md`
- `CRON-CHECK-J-20261228.md`
- `CRON-CHECK-K-20261228.md`
- `DEFINITION-CHECK-C-20261228.md`
- `DETAIL-CHECK-20261228.md`
- `DEVICE-CHECK-E-20261228.md`
- `DEVICE-CHECK-F-20261228.md`
- `DISCORD-CHECK-B-20261228.md`
- `DISTILL-CHECK-F-20261228.md`
- `DISTILL-CHECK-G-20261228.md`
- `DRILL-CHECK-G-20261228.md`
- `DRILL-CHECK-H-20261228.md`
- `ERROR-CHECK-C-20261228.md`
- `ERRORCODE-CHECK-B-20261228.md`
- `EVALUATOR-CHECK-B-20261228.md`
- `EXAM-CHECK-G-20261228.md`
- `EXAM-CHECK-H-20261228.md`
- `EXECUTION-CHECK-C-20261228.md`
- `EXECUTOR-CHECK-F-20261228.md`
- `EXPENSE-CHECK-H-20261228.md`
- `FORECAST-CHECK-E-20261228.md`
- `GDPR-CHECK-K-20261228.md`
- `GRANT-CHECK-Q-20261228.md`
- `HUMAN-CHECK-E-20261228.md`
- `INTENT-CHECK-20261228.md`
- `INVITE-CHECK-I-20261228.md`
- `INVOICE-CHECK-F-20261228.md`
- `LEDGER-CHECK-L-20261228.md`
- `LEGALHOLD-CHECK-E-20261228.md`
- `MASCOT-CHECK-I-20261228.md`
- `MEMBER-CHECK-L-20261228.md`
- `MEMBER-CHECK-M-20261228.md`
- `NO-VISUAL-CHANGE-ci45-frontend-20261226.md`
- `NO-VISUAL-CHANGE-ci46-frontend-20261226.md`
- `OAUTH-CHECK-K-20261228.md`
- `ORG-CHECK-C-20261228.md`
- `ORG-CHECK-D-20261228.md`
- `PACKAGE-CHECK-20261228.md`
- `PARTICIPANT-CHECK-D-20261228.md`
- `PERMISSION-CHECK-L-20261228.md`
- `PKCE-CHECK-H-20261228.md`
- `PKCE-CHECK-I-20261228.md`
- `PRESENTATION-CHECK-D-20261228.md`
- `PRIVACY-CHECK-N-20261228.md`
- `REASONING-CHECK-B-20261228.md`
- `REFLECT-CHECK-C-20261228.md`
- `REFLECT-CHECK-D-20261228.md`
- `REGISTRY-CHECK-M-20261228.md`
- `RELEASE-CHECK-B-20261228.md`
- `REPORT-CHECK-K-20261228.md`
- `REPORT-CHECK-L-20261228.md`
- `ROLE-CHECK-H-20261228.md`
- `ROUTER-CHECK-H-20261228.md`
- `ROUTINE-CHECK-E-20261228.md`
- `SAMPLE-CHECK-D-20261228.md`
- `SCHEDULE-CHECK-K-20261228.md`
- `SCORE-CHECK-E-20261228.md`
- `SECRET-CHECK-J-20261228.md`
- `SIMULATION-CHECK-H-20261228.md`
- `SLACK-CHECK-C-20261228.md`
- `SPACE-CHECK-G-20261228.md`
- `SPEND-CHECK-E-20261228.md`
- `SUMMARY-CHECK-F-20261228.md`
- `TELEGRAM-CHECK-B-20261228.md`
- `TENANT-CHECK-D-20261228.md`
- `TENANT-CHECK-E-20261228.md`
- `TRAINING-CHECK-F-20261228.md`
- `TRAINING-CHECK-G-20261228.md`
- `USAGE-CHECK-G-20261228.md`
- `VERIFIER-CHECK-C-20261228.md`
- `WEBHOOK-CHECK-F-20261228.md`
- `WHATSAPP-CHECK-20261228.md`
- `ZIP-CHECK-D-20261228.md`
- `CLICK-AUDIT-B275-20261228.md`
- `DIAGNOSTICS-CHECK-B-20261228.md`
- `HEADER-CHECK-D-20261228.md`
