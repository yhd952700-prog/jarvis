# Third-party skill notices（A 级技能提取登记）

本目录下 `source_tier: third_party` 的技能提取自下列上游仓库（2026-12-20 安审，
见 programme JOURNAL-skill-extract-audit-20261220）。只入 `SKILL.md` 与必要的
`references/*.md`；脚本、hook、assets、宿主引用一律未随包。逐件改动：frontmatter
收敛为 Jarvis 格式（去 `allowed-tools`/`argument-hint`/宿主字段，加
`source_tier: third_party` 与 upstream 钉版元数据），正文仅做下表注明的剥离/改写。
`oss-registry.yaml` 只登记 Python 分发，技能文档以本文件为单一登记权威。

| 技能 | 上游仓 | commit | 源路径 | 许可 | 正文改动 |
|---|---|---|---|---|---|
| ponytail | DietrichGebert/ponytail | c01848810e995f356b91dfcf5d1d24fa8c5dda67 | skills/ponytail/SKILL.md | MIT © DietrichGebert | `/ponytail lite\|full\|ultra` 改自然语言触发 |
| ponytail-review | DietrichGebert/ponytail | c01848810e995f356b91dfcf5d1d24fa8c5dda67 | skills/ponytail-review/SKILL.md | MIT © DietrichGebert | 描述去 `/ponytail-review` |
| ponytail-audit | DietrichGebert/ponytail | c01848810e995f356b91dfcf5d1d24fa8c5dda67 | skills/ponytail-audit/SKILL.md | MIT © DietrichGebert | 描述去 `/ponytail-audit` |
| grilling | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/productivity/grilling/SKILL.md | MIT © Matt Pocock | 无（grill-me 合并为本件，不另取） |
| tdd | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/tdd/SKILL.md (+tests.md, mocking.md → references/) | MIT © Matt Pocock | 链接改 references/ |
| code-review | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/code-review/SKILL.md | MIT © Matt Pocock | `/setup-matt-pocock-skills` 改 Jarvis 任务面；sub-agent 加无子代理时顺序双遍兜底 |
| diagnosing-bugs | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/diagnosing-bugs/SKILL.md | MIT © Matt Pocock | 剔 `scripts/hitl-loop.template.sh`（改结构化人工回路）；Phase 1 目录移 references/feedback-loops.md |
| codebase-design | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/codebase-design/SKILL.md (+DEEPENING.md, DESIGN-IT-TWICE.md → references/) | MIT © Matt Pocock | 链接改 references/ |
| verification-loop | affaan-m/ECC | 58749dcbb288910eafe63fe521fe4180beb05596 | skills/verification-loop/SKILL.md | MIT © Affaan Mustafa | Phase 5 内联扫描脚本移 references/security-scan.md；剔 Throng/mise 外部工具下载段、PostToolUse hooks 段、`/verify` 宿主命令 |
| skill-security-audit | sickn33/agentic-awesome-skills（source_repo: sandbaseai/awesome-workbuddy） | b73b14ee447e54fc4f8d65cd9319157aa8fa3a28 | skills/skill-security-audit/SKILL.md | CC0-1.0（frontmatter 声明，license_source 指向 sandbaseai/awesome-workbuddy LICENSE） | 去 risk/tools/tags 等宿主字段 |
| ponytail-debt | DietrichGebert/ponytail | c01848810e995f356b91dfcf5d1d24fa8c5dda67 | skills/ponytail-debt/SKILL.md | MIT © DietrichGebert | 描述与标记词示例去 `/ponytail-debt` 宿主命令 |
| domain-modeling | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/domain-modeling/SKILL.md (+ADR-FORMAT.md, GLOSSARY-FORMAT.md → references/) | MIT © Matt Pocock | 链接改 references/；agents/openai.yaml 未随包 |
| writing-for-agents | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/productivity/writing-for-agents/SKILL.md (+SKILL-MECHANICS.md → references/) | MIT © Matt Pocock | Leading words + Pruning 两节移 references/leading-words-and-pruning.md（8000 字符预算）；宿主字段名改通用表述 |
| handoff | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/productivity/handoff/SKILL.md | MIT © Matt Pocock | argument-hint/disable-model-invocation 语义映射为显式调用；Skill tool 改通用 invoke |
| improve-codebase-architecture | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/improve-codebase-architecture/SKILL.md (+HTML-REPORT.md → references/) | MIT © Matt Pocock | 显式调用映射；Skill tool 改 invoke 技能名；HTML 报告去 Tailwind/Mermaid CDN，改纯内联 CSS/SVG 离线自包含 |
| research | mattpocock/skills | 6634aff3416b6cd9cc6ac825ab68349096ff35eb | skills/engineering/research/SKILL.md | MIT © Matt Pocock | 加无后台代理时内联兜底 |
| taste-copywriting | Leonxlnx/taste-skill | bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb | skills/taste-copywriting/SKILL.md | MIT © Leonxlnx | 无（正文逐字） |
| accessibility | affaan-m/ECC | 58749dcbb288910eafe63fe521fe4180beb05596 | skills/accessibility/SKILL.md | MIT © Affaan Mustafa | 剔 Related Skills（ECC 邻居技能未随包） |
| agent-security-hardening | affaan-m/ECC | 58749dcbb288910eafe63fe521fe4180beb05596 | skills/agent-security-hardening/SKILL.md | MIT © Affaan Mustafa | 三段校验器代码移 references/validators.md、步骤 4/5 与 Common Issues 移 references/temp-and-tool-output.md（预算）；剔 Related Skills |
| change-impact | affaan-m/ECC | 58749dcbb288910eafe63fe521fe4180beb05596 | skills/change-impact/SKILL.md | MIT © Affaan Mustafa | Routing Rules 改指现有技能面（domain-modeling/verification-loop）；剔 Related Skills |
| dispatching-parallel-agents | obra/superpowers | 522986dabe61efd8bee711a6ffe30df679cf6195 | skills/dispatching-parallel-agents/SKILL.md | MIT © Jesse Vincent | dot 决策图改文字决策；派单示例改 Jarvis 任务/委派面；加无并行代理时顺序隔离兜底 |
| receiving-code-review | obra/superpowers | 522986dabe61efd8bee711a6ffe30df679cf6195 | skills/receiving-code-review/SKILL.md | MIT © Jesse Vincent | human partner 改 the user；GitHub 线程回复改通用 forge/Jarvis 审查面；加与 code-review/verification-loop 分工 |
| finishing-a-development-branch | obra/superpowers | 522986dabe61efd8bee711a6ffe30df679cf6195 | skills/finishing-a-development-branch/SKILL.md | MIT © Jesse Vincent | Common Rationalizations 与 discard/清理细节移 references/cleanup-and-rationalizations.md 守 8000 预算；剔上游 scratch 目录检查与宿主 workspace-exit 工具；加合并纪律优先边界 |

| eval-harness | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/eval-harness/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| agent-introspection-debugging | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/agent-introspection-debugging/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| agent-architecture-audit | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/agent-architecture-audit/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| ai-regression-testing | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/ai-regression-testing/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| e2e-testing | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/e2e-testing/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| browser-qa | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/browser-qa/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| click-path-audit | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/click-path-audit/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| windows-desktop-e2e | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/windows-desktop-e2e/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| workspace-surface-audit | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/workspace-surface-audit/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| delivery-gate | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/delivery-gate/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| production-audit | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/production-audit/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| repo-scan | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/repo-scan/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| module-governance | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/module-governance/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| api-design | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/api-design/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| security-review | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/security-review/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| error-handling | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/error-handling/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| codebase-onboarding | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/codebase-onboarding/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| config-health | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/config-health/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| loop-design-check | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/loop-design-check/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| mcp-dependency-review | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/mcp-dependency-review/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| skill-scout | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/skill-scout/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| team-agent-orchestration | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/team-agent-orchestration/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| parallel-execution-optimizer | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/parallel-execution-optimizer/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| operator-approval-loop | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/operator-approval-loop/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| safety-guard | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/safety-guard/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| strategic-compact | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/strategic-compact/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| context-budget | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/context-budget/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| context-and-decisions | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/context-and-decisions/SKILL.md (+references/*.md) | MIT © Matt Pocock | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| cost-aware-llm-pipeline | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/cost-aware-llm-pipeline/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| prompt-optimizer | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/prompt-optimizer/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| documentation-lookup | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/documentation-lookup/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| iterative-retrieval | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/iterative-retrieval/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| search-first | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/search-first/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| knowledge-ops | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/knowledge-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| customs-trade-compliance | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/customs-trade-compliance/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| inventory-demand-planning | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/inventory-demand-planning/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| logistics-exception-management | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/logistics-exception-management/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| carrier-relationship-management | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/carrier-relationship-management/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| returns-reverse-logistics | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/returns-reverse-logistics/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| quality-nonconformance | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/quality-nonconformance/SKILL.md (+references/*.md) | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| email-ops | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/email-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| market-research | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/market-research/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| seo | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/seo/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| article-writing | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/article-writing/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |
| content-engine | affaan-m/ECC | e742e243f7cd73ce93a1132b435853f3d35e076c | skills/content-engine/SKILL.md | MIT © Affaan Mustafa | 2026-12-23 下一批45件；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md |

## 去重与分工（唯一权威）

- ECC 下一批 45 件（2026-12-23，Hughes 批准大胆干）：按 JOURNAL-ecc-all-skills-20261223 逐件裁定抽取，只文档剥脚本，执行权不转移——operator-approval-loop/safety-guard 只取清单，审批仍 Jarvis 唯一权威；seo/content-engine 发布仍审批门；documentation-lookup 改指 Jarvis 检索面。

- TDD 只取 mattpocock `tdd`（ECC tdd-workflow / AAS test-driven-development 不取）；
  与自有 `systematic-code-development` 分工：后者管阶段流程，本件管 red-green 循环本身。
- Review 三件分工防遮蔽：`code-review` = Standards+Spec 双轴对固定点；
  `ponytail-review` = 单次变更质量/精简；`ponytail-audit` = 全仓审计。
- `verification-loop` 管变更后验证门；`skill-security-audit` 管技能/MCP 安装前安审，
  与 Jarvis 既有 inspect→权限预览→安装通道配合，不替代它。

- `ponytail-debt` 只读盘点 `shortcut:` 标记，与 ponytail-review（单变更）/ponytail-audit（全仓）分工，不改代码。
- 无障碍只取 ECC `accessibility` 一件（AAS wcag-audit-patterns/accesslint-audit 不取，防重复）。
- `agent-security-hardening` 管 agent 运行时信任边界，`skill-security-audit` 管技能/MCP 安装前安审，不重叠。
- `change-impact` 管变更前影响面与变更后对齐，`code-review` 管双轴评审，`verification-loop` 管验证门。
- `research` 管一手源调研落盘，与自有 `general-search`（日常检索）分工；`taste-copywriting` 管界面文案，与 trade-* 贸易文案分工。

- Superpowers 三件（2026-12-21 提取，v7.1.0 钉版）：`dispatching-parallel-agents`
  只决定是否/如何拆分并行域，实际派单、权限与审批走 Jarvis 既有任务/委派面，
  不建第二路由（上游 using-superpowers 元路由不取）；`receiving-code-review`
  管作者接收评审反馈，`code-review` 管产出双轴评审，`verification-loop`
  管改后验证门，三者不重叠；`finishing-a-development-branch` 管分支完成
  决策与工作区清理，实际合并服从仓库合并纪律（串行集成、integration CAS、
  合并结果重跑测试、禁 force），冲突时合并纪律优先，审批门不因本技能绕过。

## MIT License（ponytail / mattpocock / ECC / taste-skill / superpowers 件适用）

Copyright (c) 2026 DietrichGebert; Copyright (c) 2026 Matt Pocock;
Copyright (c) 2026 Affaan Mustafa; Copyright (c) 2026 Leonxlnx; Copyright (c) 2025 Jesse Vincent. Each work is licensed under the MIT License:

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions: The above copyright notice and this
permission notice shall be included in all copies or substantial portions of the
Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## CC0-1.0（skill-security-audit）

该件 frontmatter 声明 CC0-1.0；CC0 为公有领域贡献，无署名义务，此处保留来源
登记以备追溯。
| nemotron-customize | NVIDIA/skills | 6082b69f5fc93f713e7a5a59f6a54708e34bb82d | skills/nemotron-customize/SKILL.md | Apache-2.0 © NVIDIA | 2026-12-23 Hughes 批准英伟达三类；Jarvis 自有表述适配，只文档剥脚本/hook/assets，加 Space 隔离与证据门 |
| nemotron-retrieval-recipes | NVIDIA/skills | 6082b69f5fc93f713e7a5a59f6a54708e34bb82d | skills/nemotron-retrieval-recipes/SKILL.md | Apache-2.0 © NVIDIA | 2026-12-23 Hughes 批准英伟达三类；Jarvis 自有表述适配，只文档剥脚本/hook/assets，加 Space 隔离与引用门 |
| nemotron-policy-generator | NVIDIA/skills | 6082b69f5fc93f713e7a5a59f6a54708e34bb82d | skills/nemotron-policy-generator/SKILL.md | Apache-2.0 © NVIDIA | 2026-12-23 Hughes 批准英伟达三类；Jarvis 自有表述适配，只文档剥脚本/hook/assets，审批门不转移 |
