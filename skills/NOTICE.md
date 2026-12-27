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
| backend-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/backend-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 安审A片；只文档，超8000预算移 references/overflow.md |
| coding-standards | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/coding-standards/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 安审A片；去 rules/ 与未随包技能引用改通用表述，超8000预算移 references/overflow.md |
| database-migrations | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/database-migrations/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 安审A片；examples/ 未随包，超8000预算移 references/overflow.md |
| deployment-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/deployment-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 安审A片；只文档，超8000预算移 references/overflow.md |
| docker-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/docker-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 安审A片；整段剔 Hardened CLI Installer Harnesses（ECC 宿主 harness + 凭证 relay），删 docker system prune 行，描述去 installer harness，超8000预算移 references/overflow.md |
| fastapi-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/fastapi-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 安审A片；只文档，超8000预算移 references/overflow.md |

## 去重与分工（唯一权威）

- ECC 现栈安审 A 片（2026-12-25，钉版 88e768f5）：抽 6 件——`backend-patterns`
  管 Node/Express/Next 服务端架构（与 `api-design` 契约面、`error-handling`
  错误面分工）；`coding-standards` 管跨项目命名/可读/不可变基线（`code-review`
  管评审流程）；`database-migrations` 管可逆迁移；`deployment-patterns` 管
  CI/CD/发布策略/回滚，`docker-patterns` 管 Compose/容器安全/网络/卷（前者
  Dockerfile 示例与后者重叠时以后者为准）；`fastapi-patterns` 管 FastAPI。
  执行权不转移：迁移/部署/容器命令仍走 Jarvis 审批与合并纪律。
- `frontend-a11y`（ECC，同钉版）**不抽**：与已抽 `accessibility` 同为 WCAG
  语义/ARIA/焦点/键盘/读屏，触发面高度重叠（建/审 UI 无障碍），入包必遮蔽；
  维持「无障碍只取 accessibility 一件」，其 React 表单/弹窗细节不另建第二权威。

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
| frontend-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/frontend-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；React/Next.js 组件与性能模式；无障碍节与 accessibility 分工（本件只管组件形态） |
| git-workflow | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/git-workflow/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；加 Jarvis 权威边界（push/force/删分支/tag/reset --hard/全局 config 均为用户授权动作）；hook 脚本 references/git-hooks.md 未随包 |
| github-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/github-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；加 Jarvis 权威边界（gh 写操作须用户授权、stale 只提案不自动关、不碰 token）；剔 ECC 专属 release checklist 引用；上游已含不可信仓库内容防注入节，保留 |
| golang-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/golang-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；Go 惯用法；与 golang-testing 分工（本件管代码形态） |
| golang-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/golang-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；Go 测试模式；TDD 循环本身仍以 tdd 为准，本件管 Go 专属测试形态 |
| mcp-server-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/mcp-server-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；加 Jarvis 权威边界（工具最小权限/HTTP 鉴权/凭证不入结果）；剔上游 docs 链接与宿主客户端名，Context7 改官方文档 |
| python-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/python-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈B片安审；只文档剥脚本/hook/宿主引用，超8000预算移 references/overflow.md；Python 惯用法；与 systematic-code-development 分工（后者管阶段流程） |
- ECC 现栈 B 片 7 件（2026-12-25，安审钉版 88e768f5）：frontend-patterns 管
  React/Next.js 组件形态（accessibility 管 WCAG 审计）；git-workflow 管分支/
  提交/冲突模式（finishing-a-development-branch 管分支收尾决策），push/force/
  删分支/tag/reset --hard 只作模式文档，执行走 Jarvis 审批与仓库合并纪律；
  github-ops 管 GitHub 运维面，gh 写操作须用户授权；golang-patterns/
  golang-testing 管 Go 代码与测试形态（tdd 管 red-green 循环本身）；
  mcp-server-patterns 管 MCP 服务端构建（mcp-dependency-review 管配置安审）；
  python-patterns 管 Python 惯用法。执行权不因技能转移。
| python-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/python-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；只文档（上游仅SKILL.md，无脚本/hook/assets），超8000预算移 references/overflow.md；示例中 password/token/api_key 均为测试夹具假值 |
| react-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/react-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；剔 Related（rules/agents/宿主命令）与 rules 链接，交叉引用改指存量 accessibility/react-testing 技能名；超8000预算移 references/overflow.md |
| react-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/react-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；剔 Related（rules/agents/宿主命令），交叉引用改指存量 accessibility/e2e-testing 技能名；超8000预算移 references/overflow.md |
| rust-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/rust-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；只文档，超8000预算移 references/overflow.md |
| rust-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/rust-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；只文档，超8000预算移 references/overflow.md |
| typescript-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/typescript-patterns/SKILL.md (+references/type-design.md, type-level-testing.md) | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；剔 Related Skills（未随包邻居技能/rules）；超8000预算移 references/overflow.md |
| vite-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/vite-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC现栈C片；剔 Related Skills；外发建议改写（profile 不上传外部服务、sourcemap 不入公开产物）；.env/secret 段为防护性指导保留；超8000预算移 references/overflow.md |
- ECC现栈C片 7 件（2026-12-25）：`python-testing`/`react-testing`/`rust-testing` 管语言/框架级测试写法，与 `tdd`（red-green 循环）、`e2e-testing`（Playwright 全栈）、`ai-regression-testing` 分工；`react-patterns` 管组件模式，与 `accessibility`（WCAG）分工；`rust-patterns`/`typescript-patterns`/`vite-patterns` 为存量无同域技能，新增不重复。
| doubt-driven-development | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/doubt-driven-development/SKILL.md | MIT © Addy Osmani | 2026-12-25 黑客17抽取批；只文档，references/shared/orchestration-patterns.md（宿主编排）与 evals 未随包；跨模型段改 Jarvis 模型权威+用户逐次授权、artifact 不出 Space、评审者无工具，删外部 CLI 调用；邻居技能引用改指存量 code-review/documentation-lookup/tdd/diagnosing-bugs/verification-loop；超8000预算移 references/overflow.md |
| constraint-driven-development | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/constraint-driven-development/SKILL.md | MIT © Addy Osmani | 2026-12-25 黑客17抽取批；只文档，scripts/quality-gate.mjs、references/floor-guard.md（内嵌脚本实现）、commands/evals 未随包，五项 floor 检查改文字规格；安装改用户批准渠道/优先存量与项目本地/CI，删 post-edit hook 与宿主命令，邻居引用改指存量技能；超8000预算移 references/overflow.md |
| skill-creator | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/skill-creator/SKILL.md (+LICENSE.txt 逐技能 Apache-2.0) | Apache-2.0 © Anthropic, PBC | 2026-12-25 黑客17抽取批；只文档，scripts/、eval-viewer/、assets/、agents/、references/schemas.md 未随包；评测/基准/描述优化改 Jarvis 委派+模型权威通用流程，删宿主专属段与打包脚本，成品走 skill-security-audit+inspect 安装通道；超8000预算移 references/overflow.md |
| mcp-builder | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/mcp-builder/SKILL.md (+reference/mcp_best_practices.md, python_mcp_server.md, evaluation.md → references/；LICENSE.txt 逐技能 Apache-2.0) | Apache-2.0 © Anthropic, PBC | 2026-12-25 黑客17抽取批；只文档，scripts/ 未随包；Node 指南两件与存量 mcp-server-patterns 重复不取（改指该技能），删 @latest 可变包执行与宿主抓取工具，evaluation 脚本段改 Jarvis 任务面只读运行，Python 指南删 elicitation 索要 API key 示例改凭证走后端凭证库；超8000预算移 references/overflow.md |
| humanizer | blader/humanizer | 772ddef05eaca885ea74a24eb3ff56c96a200a3b | skills/humanizer/SKILL.md | MIT © Siqi Chen | 2026-12-25 黑客17抽取批；只文档（26 类 AI 腔模式），scripts/插件清单/agents/assets 未随包；删「可加已知事实」许可，改只用原文与用户所供来源的事实、缺细节简化或询问；仅英文散文；超8000预算移 references/overflow.md |
- 黑客17抽取批 5 件（2026-12-25，与存量 102 件逐名+语义去重，无同名）：
  `doubt-driven-development` 管进行中决策的 fresh-context 对抗复核
  （`code-review` 管成品双轴评审、`verification-loop` 管改后检查）；
  `constraint-driven-development` 管书面质量契约与防降 bar 巡查
  （`safety-guard` 管破坏性操作拦截，执行权不转移）；
  `skill-creator` 管建/改技能的测试-基准-迭代环（`skill-scout` 管建前查重、
  `writing-for-agents` 管指令写法、`eval-harness` 管通用评测框架）；
  `mcp-builder` 管 MCP 服务端全流程+Python 指南+评估题创建
  （`mcp-server-patterns` 为 Node/TypeScript 模式唯一权威、
  `mcp-dependency-review` 管配置安审）；
  `humanizer` 管英文散文 26 类 AI 腔模式（`article-writing` 管长文创作、
  `taste-copywriting` 管界面文案），只用原文事实。

| rules-distill | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/rules-distill/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 C片；scripts/scan-*.sh 未随包，Phase 1 改只读清单规格；规则路径泛化、结果记录改 workspace、示例与 schema 移 references/overflow.md；用户批准才改规则保留 |
| skill-comply | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/skill-comply/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 C片；scripts/、prompts/、fixtures/、tests/ 未随包，正文改方法论（spec→三档场景→沙箱运行→轨迹分类→合规报告）；删宿主 CLI 调用与工具预批准清单，改 Jarvis 委派面+最小权限审批；沙箱边界声明保留 |
| skill-stocktake | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/skill-stocktake/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 C片；scripts/*.sh 未随包，清单/缓存/续跑改文字规格；宿主路径泛化为 Jarvis skills/ 与 workspace 结果记录，schema 移 references/overflow.md；未测用量≠0、删除须用户确认保留 |
| token-budget-advisor | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/token-budget-advisor/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 C片；只文档，删上游 Source 宿主链接段，context-budget 交叉引用改技能名并写明分工（容量审计 vs 回答深度档位） |
| web-perimeter-owasp-2025-audit | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/web-perimeter-owasp-2025-audit/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 C片；只文档，探针脚本/本地 fixture/爬虫 Cookie 细节/修复配置移 references/overflow.md；加授权前置（只测自有/获授权目标）；删第三方 CLI 执行段改显式 opt-in 文字；布尔签名不回显秘密、缓存投毒隔离证明保留 |
- ECC排队18 C片 5 件抽、1 件拒（2026-12-25，与存量 108 条目逐名+语义去重，无同名）：
  `rules-distill` 管跨技能原则升规则（`skill-stocktake` 管存量质量盘点、
  `writing-for-agents` 管指令写法）；`skill-comply` 管已装技能/规则的
  行为合规测量（`eval-harness` 管通用评测、`skill-creator` 管作者迭代）；
  `skill-stocktake` 管存量全盘 Keep/Improve/Update/Retire/Merge
  （`skill-scout` 建前查重、`skill-security-audit` 装前安审）；
  `token-budget-advisor` 管回答深度档位（`context-budget` 管实时容量/
  静态审计）；`web-perimeter-owasp-2025-audit` 管边缘周界被动审计
  （`security-review` 管应用层代码）。拒 `skill-host-compat`：正文为
  ECC 仓 CI 与宿主投影专属流程，剥宿主引用后残余的 frontmatter
  可移植 lint 已由 inspect 通道 + `skill-creator` + `skill-security-audit`
  覆盖，重复不抽。

## MIT License（黑客17抽取批 Addy Osmani / Siqi Chen 件适用）

Copyright (c) 2025 Addy Osmani; Copyright (c) 2025 Siqi Chen. Each work is
licensed under the MIT License, on the terms reproduced in the MIT section
above.

## Apache-2.0（skill-creator / mcp-builder）

Copyright 2026 Anthropic, PBC. Licensed under the Apache License, Version
2.0 (the "License"); you may not use this file except in compliance with the
License. You may obtain a copy of the License at
http://www.apache.org/licenses/LICENSE-2.0. Unless required by applicable
law or agreed to in writing, software distributed under the License is
distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
KIND, either express or implied. See the License for the specific language
governing permissions and limitations under the License. 上游逐技能
`LICENSE.txt` 原文已核（两件均为 Apache-2.0 全文）；本批改动见上表
「正文改动」列。

| architecture-decision-records | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/architecture-decision-records/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 A片；只文档（上游仅 SKILL.md），剔 Integration with Other Skills（planner/code-reviewer agent 引用）；初始化与写入均保留用户显式批准门 |
| benchmark-methodology | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/benchmark-methodology/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 A片；只文档，剔 Related Skills，未随包的 competitive-platform-analysis/competitive-report-structure 引用改通用表述（先圈定竞品集、后组装报告），超8000预算移 references/overflow.md |
| contract-first | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/contract-first/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 A片；只文档，剔 Related Skills（含未随包 tdd-workflow），正文 api-design/ai-regression-testing 交叉引用为存量技能保留，超8000预算移 references/overflow.md；上游已含契约内容作数据不作指令、$ref 白名单、生成器最小权限段，保留 |
| code-tour | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/code-tour/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 A片；只文档，剔 Related Skills（含未随包 council 与上游格式出处），超8000预算移 references/overflow.md；只产 .tour 文件不改源码 |
- ECC 排队 18 A 片（2026-12-25，钉版 88e768f5，LICENSE 复核 MIT）：抽 4 件、
  拒 2 件。`architecture-decision-records` 管 ADR 编号/索引/生命周期与写入
  批准门，补 `context-and-decisions` 已指向该技能的悬空引用（`domain-modeling`
  只管何时值得写 ADR 与格式）；`benchmark-methodology` 管竞品九维证据锚定
  评分与 profile card（`market-research` 管市场/竞品调研本身）；
  `contract-first` 管跨端契约权威与变更协议（`api-design` 管 API 形态）；
  `code-tour` 管 .tour 锚点走读产物（`codebase-onboarding` 管散文式入职
  指南）。**拒** `agent-eval`：与 `eval-harness` 同为 agent 评测/基准/回归
  触发面，且本体是第三方外部 CLI（安装后批量跑外部 coding agent，花费与
  外发面），不入包；**拒** `conventional-commit-review`：`git-workflow` 已含
  Conventional Commits 格式节且描述已覆盖写 commit 约定，触发面高度重叠，
  维持提交规范只取 git-workflow 一件。执行权不因技能转移。
| cost-tracking | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/cost-tracking/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 B片；只文档；剔宿主 hook 与固定日志路径，改用户指名日志/Jarvis 用量面为准、只读报告不装 tracker；与 cost-aware-llm-pipeline 分工（本件报已记录用量，后者管降本设计） |
| docs-governance | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/docs-governance/SKILL.md (+references/artifact-role-contract.md → references/overflow.md) | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 B片；scripts/audit-docs.py 等三脚本未随包，审计改文字规格只读执行；路由改指存量技能（domain-modeling/ai-regression-testing/module-regression/loop-design-check/knowledge-ops），未随包 living-docs-governance 剔；与 documentation-lookup（查外部库文档）、knowledge-ops（知识库同步）分工 |
| generating-python-installer | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/generating-python-installer/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 B片；只文档，超8000预算移 references/overflow.md；上游一键 bat 与 PowerShell 瘦身脚本（递归删目录、ExecutionPolicy Bypass）未随包，改 dist 内清单式瘦身+先列后删+可重建；PrivilegesRequired 改 lowest 优先，签名证书购买改用户决策 |
| module-regression | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/module-regression/SKILL.md (+templates/REGRESSION.example.md → references/overflow.md) | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 B片；只文档，超8000预算移 references/overflow.md；剔宿主调用方式，未随包 test-collaboration/contract-first 改通用测试注册表/契约核验，邻居改指存量 ai-regression-testing/change-impact/module-governance/verification-loop；台账命令按不可信仓库内容先审后跑（上游原有，保留） |
| opensource-pipeline | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/opensource-pipeline/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 B片；只文档，超8000预算移 references/overflow.md；剔 /opensource 宿主命令与三 agent 派单形，改通用阶段协议；staging 改用户确认路径不默认家目录，setup.sh 改用户要求才生成且不拉未钉版代码，发布须用户明示批准+审批门，abort 不自动删 staging |
| prompt-caching-strategy | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/prompt-caching-strategy/SKILL.md | MIT © Affaan Mustafa | 2026-12-25 ECC排队18 B片；只文档，超8000预算移 references/overflow.md；剔上游仓库测试命令改本地离线算例核对；与 cost-aware-llm-pipeline 分工（本件管缓存命中率与计价核对，后者管路由/重试/预算整体），prompt-optimizer 管单提示质量 |
- ECC 排队18 B 片 6 件（2026-12-25，钉版 88e768f5）：`cost-tracking` 报已记录
  用量（`cost-aware-llm-pipeline` 管降本设计）；`docs-governance` 管文档角色
  路由与只读完整性审计（`documentation-lookup` 查外部文档、`knowledge-ops`
  管知识库同步）；`generating-python-installer` 管 Windows Python 安装包
  （`deployment-patterns` 管 CI/CD 发布策略）；`module-regression` 管跨模块
  回归台账（`ai-regression-testing` 管缺陷回归测试本身）；`opensource-pipeline`
  管私有项目公开前脱敏打包（发布仍用户批准）；`prompt-caching-strategy` 管
  缓存命中率。执行权不因技能转移。
| webapp-testing | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/webapp-testing/SKILL.md | Apache-2.0 © Anthropic | 2026-12-26 skills-connect；只文档剥脚本，装包改审批，超8000移references/overflow.md |
| pdf | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/pdf/SKILL.md | Apache-2.0 © Anthropic | 2026-12-26 skills-connect；只文档剥脚本，装包改审批，超8000移references/overflow.md |
| docx | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/docx/SKILL.md | Apache-2.0 © Anthropic | 2026-12-26 skills-connect；只文档剥脚本，装包改审批，超8000移references/overflow.md |
| pptx | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/pptx/SKILL.md | Apache-2.0 © Anthropic | 2026-12-26 skills-connect；只文档剥脚本，装包改审批，超8000移references/overflow.md |
| xlsx | anthropics/skills | 719bc4d770751e89b8937629f83a2f87bcdef070 | skills/xlsx/SKILL.md | Apache-2.0 © Anthropic | 2026-12-26 skills-connect；只文档剥脚本，装包改审批，超8000移references/overflow.md |
| api-connector-builder | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/api-connector-builder/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b ECC触发129逐件审；只文档剥脚本/宿主引用 |
| automation-audit-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/automation-audit-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；ECC改Jarvis，剔未随包技能引用，只读审计先行 |
| brand-voice | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/brand-voice/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；只文档 |
| competitive-platform-analysis | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/competitive-platform-analysis/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；超8000移references/overflow.md，与benchmark-methodology分工 |
| crosspost | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/crosspost/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；加Jarvis发布审批门，无批准零外发 |
| deep-research | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/deep-research/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；Firecrawl/Exa宿主MCP改Jarvis搜索/浏览器，未连如实说不编来源 |
| google-workspace-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/google-workspace-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；只用Hughes自连账号，编辑/分享/删除走审批 |
| i18n-sync | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/i18n-sync/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；剔hook节与外部工具依赖 |
| marketing-campaign | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/marketing-campaign/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；加Jarvis发布审批门 |
| postgres-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/postgres-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-b；只文档，与database-migrations分工 |
| dashboard-builder | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/dashboard-builder/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| hexagonal-architecture | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/hexagonal-architecture/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| kubernetes-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/kubernetes-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| mysql-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/mysql-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| redis-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/redis-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| terraform-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/terraform-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| vue-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/vue-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| react-performance | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/react-performance/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| prisma-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/prisma-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| research-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/research-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-c ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| agent-eval | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/agent-eval/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| benchmark | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/benchmark/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| canary-watch | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/canary-watch/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| competitive-report-structure | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/competitive-report-structure/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| conventional-commit-review | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/conventional-commit-review/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| design-system | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/design-system/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| frontend-slides | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/frontend-slides/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| metric-reconciliation | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/metric-reconciliation/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| product-capability | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/product-capability/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| project-flow-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/project-flow-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-d ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| blueprint | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/blueprint/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| brand-discovery | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/brand-discovery/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| brownfield-retrospective | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/brownfield-retrospective/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| content-hash-cache-pattern | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/content-hash-cache-pattern/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| growth-log | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/growth-log/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| intent-driven-development | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/intent-driven-development/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| living-docs-governance | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/living-docs-governance/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| product-lens | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/product-lens/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| recursive-decision-ledger | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/recursive-decision-ledger/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| regex-vs-llm-structured-text | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/regex-vs-llm-structured-text/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-e ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| agent-self-evaluation | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/agent-self-evaluation/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| agentic-engineering | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/agentic-engineering/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| ai-first-engineering | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/ai-first-engineering/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| benchmark-optimization-loop | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/benchmark-optimization-loop/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| council | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/council/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| django-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/django-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| django-security | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/django-security/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| nestjs-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/nestjs-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| pytorch-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/pytorch-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| react-native-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/react-native-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-f ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| bun-runtime | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/bun-runtime/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| cpp-coding-standards | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/cpp-coding-standards/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| csharp-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/csharp-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| dart-flutter-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/dart-flutter-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| django-tdd | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/django-tdd/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| dotnet-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/dotnet-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| java-coding-standards | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/java-coding-standards/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| kotlin-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/kotlin-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| laravel-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/laravel-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| springboot-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/springboot-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-g ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| cpp-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/cpp-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| django-celery | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/django-celery/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| django-verification | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/django-verification/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| flutter-dart-code-review | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/flutter-dart-code-review/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| fsharp-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/fsharp-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| jpa-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/jpa-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| kotlin-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/kotlin-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| laravel-security | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/laravel-security/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| laravel-tdd | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/laravel-tdd/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| mybatis-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/mybatis-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-h ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| kotlin-coroutines-flows | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/kotlin-coroutines-flows/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| kotlin-exposed-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/kotlin-exposed-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| kotlin-ktor-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/kotlin-ktor-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| laravel-verification | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/laravel-verification/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| nextjs-turbopack | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/nextjs-turbopack/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| nuxt4-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/nuxt4-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| perl-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/perl-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| perl-security | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/perl-security/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| perl-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/perl-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| quarkus-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/quarkus-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-i ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| quarkus-security | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/quarkus-security/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| quarkus-tdd | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/quarkus-tdd/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| quarkus-verification | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/quarkus-verification/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| rails-security | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/rails-security/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| springboot-security | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/springboot-security/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| springboot-tdd | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/springboot-tdd/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| springboot-verification | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/springboot-verification/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| swift-actor-persistence | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/swift-actor-persistence/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| swift-concurrency-6-2 | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/swift-concurrency-6-2/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| swift-protocol-di-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/swift-protocol-di-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-j ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| android-clean-architecture | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/android-clean-architecture/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| clickhouse-io | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/clickhouse-io/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| compose-multiplatform-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/compose-multiplatform-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| data-throughput-accelerator | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/data-throughput-accelerator/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| godot-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/godot-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| godot-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/godot-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| latency-critical-systems | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/latency-critical-systems/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| ml-adoption-playbook | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/ml-adoption-playbook/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| mle-workflow | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/mle-workflow/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| tinystruct-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/tinystruct-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-k ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| agent-harness-construction | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/agent-harness-construction/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| bengali-nlp | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/bengali-nlp/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| enterprise-agent-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/enterprise-agent-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| esign-field-placement | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/esign-field-placement/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| foundation-models-on-device | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/foundation-models-on-device/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| liquid-glass-design | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/liquid-glass-design/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| motion-foundations | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/motion-foundations/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| motion-patterns | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/motion-patterns/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| santa-method | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/santa-method/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| test-collaboration | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/test-collaboration/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-l ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| investor-materials | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/investor-materials/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| plan-canvas | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/plan-canvas/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| ui-canvas | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/ui-canvas/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| ui-demo | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/ui-demo/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| blender-motion-state-inspection | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/blender-motion-state-inspection/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| manim-video | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/manim-video/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| short-video-distribution | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/short-video-distribution/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| yoruba-localization-testing | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/yoruba-localization-testing/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| taste | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/taste/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| taste-distillation | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/taste-distillation/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-m ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| continuous-agent-loop | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/continuous-agent-loop/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| continuous-learning-v2 | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/continuous-learning-v2/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| council-multi-model | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/council-multi-model/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| dev-team | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/dev-team/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| dynamic-workflow-mode | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/dynamic-workflow-mode/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| gan-style-harness | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/gan-style-harness/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| master-agreement-generator | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/master-agreement-generator/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| orch-pipeline | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/orch-pipeline/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| remotion-video-creation | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/remotion-video-creation/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| terminal-opener | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/terminal-opener/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-n ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| orch-add-feature | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/orch-add-feature/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| orch-build-mvp | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/orch-build-mvp/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| orch-change-feature | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/orch-change-feature/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| orch-fix-defect | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/orch-fix-defect/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| orch-refine-code | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/orch-refine-code/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| prediction-market-oracle-research | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/prediction-market-oracle-research/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| prediction-market-risk-review | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/prediction-market-risk-review/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| security-bounty-hunter | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/security-bounty-hunter/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| ralphinho-rfc-pipeline | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/ralphinho-rfc-pipeline/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| agent-runtime-gateway-smoke-test | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/agent-runtime-gateway-smoke-test/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-o ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| flox-environments | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/flox-environments/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-p ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| frontend-design-direction | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/frontend-design-direction/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-p ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| customer-billing-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/customer-billing-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-p ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| finance-billing-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/finance-billing-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-p ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| unified-notifications-ops | affaan-m/ECC | 88e768f5966094ce7ee163d205ce61c0a566ae31 | skills/unified-notifications-ops/SKILL.md | MIT © Affaan Mustafa | 2026-12-26 skills-connect-p ECC剩余逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| security-threat-model | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/security-threat-model/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| gh-fix-ci | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/gh-fix-ci/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| gh-address-comments | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/gh-address-comments/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| jupyter-notebook | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/jupyter-notebook/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| define-goal | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/define-goal/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| cli-creator | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/cli-creator/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| aspnet-core | openai/skills | 49f948faa9258a0c61caceaf225e179651397431 | skills/.curated/aspnet-core/SKILL.md (+references/*.md; LICENSE.txt 逐技能 Apache-2.0 全文已核) | Apache-2.0 © OpenAI | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/assets/agents，宿主引用改 Jarvis 面，超8000移references/overflow.md |
| brainstorming | obra/superpowers | 522986dabe61efd8bee711a6ffe30df679cf6195 | skills/brainstorming/SKILL.md | MIT © Jesse Vincent | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| writing-plans | obra/superpowers | 522986dabe61efd8bee711a6ffe30df679cf6195 | skills/writing-plans/SKILL.md | MIT © Jesse Vincent | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| using-git-worktrees | obra/superpowers | 522986dabe61efd8bee711a6ffe30df679cf6195 | skills/using-git-worktrees/SKILL.md | MIT © Jesse Vincent | 2026-12-26 skills-connect-q 热门开源技能库逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| code-simplification | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/code-simplification/SKILL.md | MIT © Addy Osmani | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| deprecation-and-migration | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/deprecation-and-migration/SKILL.md | MIT © Addy Osmani | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥脚本/宿主引用，删数据/破兼容加 Hughes 审批门，超8000移references/overflow.md |
| incremental-implementation | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/incremental-implementation/SKILL.md | MIT © Addy Osmani | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| observability-and-instrumentation | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/observability-and-instrumentation/SKILL.md (+references/shared/observability-checklist.md → references/) | MIT © Addy Osmani | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥脚本/宿主引用，密钥/个人数据不入日志+外部遥测审批门，超8000移references/overflow.md |
| performance-optimization | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/performance-optimization/SKILL.md (+references/optimization-patterns.md, references/shared/performance-checklist.md → references/) | MIT © Addy Osmani | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥脚本/宿主引用，超8000移references/overflow.md |
| shipping-and-launch | addyosmani/agent-skills | 702dac3bb2282d8c88c003acb15070e21331cd08 | skills/shipping-and-launch/SKILL.md (+references/shared/*.md → references/) | MIT © Addy Osmani | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥脚本/宿主引用，部署/发布加 Hughes 审批门，超8000移references/overflow.md |
| prototype | mattpocock/skills | 688f28b1fffc493a91d0d92f4a41ec1a8a853194 | skills/engineering/prototype/SKILL.md (+LOGIC.md, UI.md → references/) | MIT © Matt Pocock | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥 agents/宿主引用，原型不冒充成品门 |
| retro | mattpocock/skills | 688f28b1fffc493a91d0d92f4a41ec1a8a853194 | skills/engineering/retro/SKILL.md | MIT © Matt Pocock | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥 agents/宿主字段 |
| triage | mattpocock/skills | 688f28b1fffc493a91d0d92f4a41ec1a8a853194 | skills/engineering/triage/SKILL.md (+AGENT-BRIEF.md, OUT-OF-SCOPE.md → references/) | MIT © Matt Pocock | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥 agents/宿主引用，外部 tracker 发帖/关单加 Hughes 审批门 |
| teach | mattpocock/skills | 688f28b1fffc493a91d0d92f4a41ec1a8a853194 | skills/productivity/teach/SKILL.md (+MISSION/RESOURCES/LEARNING-RECORD-FORMAT.md → references/) | MIT © Matt Pocock | 2026-12-26 skills-connect-r 热门开源技能库逐件审；只文档剥 agents/宿主字段，超8000移references/overflow.md |
| planning-with-files | OthmanAdi/planning-with-files | b8dcac4a502cf366b1e43fa3c484a049642aa63e | skills/planning-with-files/SKILL.md (+examples/reference/verification/plan-inventory.md → references/) | MIT © Ahmad Adi | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥 hooks/scripts/templates/evals/宿主引用，计划文件不替代派单 journal/claim、Markdown 内命令不执行门，超8000移references/overflow.md |
| animation-vocabulary | emilkowalski/skills | 3ee2f065beba5b627beba0217d79d17b9c2a8423 | skills/animation-vocabulary/SKILL.md | MIT © Emil Kowalski | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥宿主引用，超8000移references/overflow.md |
| break-ui | emilkowalski/skills | 3ee2f065beba5b627beba0217d79d17b9c2a8423 | skills/break-ui/SKILL.md (+CATALOG.md → references/catalog.md) | MIT © Emil Kowalski | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥宿主引用，最坏数据只用本地/测试数据门，超8000移references/overflow.md |
| fix-layout-shift | emilkowalski/skills | 3ee2f065beba5b627beba0217d79d17b9c2a8423 | skills/fix-layout-shift/SKILL.md (+CATALOG.md → references/catalog.md) | MIT © Emil Kowalski | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥宿主引用，超8000移references/overflow.md |
| gestures | emilkowalski/skills | 3ee2f065beba5b627beba0217d79d17b9c2a8423 | skills/gestures/SKILL.md | MIT © Emil Kowalski | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥宿主引用，超8000移references/overflow.md |
| mobile-native | emilkowalski/skills | 3ee2f065beba5b627beba0217d79d17b9c2a8423 | skills/mobile-native/SKILL.md | MIT © Emil Kowalski | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥宿主引用，工作台定版形状不动门，超8000移references/overflow.md |
| customer-research | coreyhaines31/marketingskills | 52e78c716af775e50b80f72025413872aa0b09b5 | skills/customer-research/SKILL.md (+references/*.md) | MIT © Corey Haines | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥 evals/宿主引用，只用已同意/已持有材料、不抓人/不外联门，超8000移references/overflow.md |
| pricing | coreyhaines31/marketingskills | 52e78c716af775e50b80f72025413872aa0b09b5 | skills/pricing/SKILL.md (+references/*.md) | MIT © Corey Haines | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥 evals/宿主引用，改价/折扣 Hughes 审批门，超8000移references/overflow.md |
| product-marketing | coreyhaines31/marketingskills | 52e78c716af775e50b80f72025413872aa0b09b5 | skills/product-marketing/SKILL.md (+references/brand-voice.md) | MIT © Corey Haines | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥 evals/宿主引用，不编客户/数字、对外发布 Hughes 审批门，超8000移references/overflow.md |
| sales-enablement | coreyhaines31/marketingskills | 52e78c716af775e50b80f72025413872aa0b09b5 | skills/sales-enablement/SKILL.md (+references/*.md, cold-call-scripts 未抽) | MIT © Corey Haines | 2026-12-26 skills-connect-s 热门开源技能库逐件审；只文档剥 evals/宿主引用，材料只作草稿、对外发送/报价 Hughes 审批门，超8000移references/overflow.md |
| good-readme | evilmartians/agent-skills | f86d39585f1c75dfffdcf7b6285263c7a8cb1e81 | skills/good-readme/SKILL.md | MIT © Evil Martians | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用 |
| llms-visibility | evilmartians/agent-skills | f86d39585f1c75dfffdcf7b6285263c7a8cb1e81 | skills/llms-visibility/SKILL.md | MIT © Evil Martians | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，上线改动 Hughes 审批门、禁隐藏指令，超8000移references/overflow.md |
| secure-npm-package | evilmartians/agent-skills | f86d39585f1c75dfffdcf7b6285263c7a8cb1e81 | skills/secure-npm-package/SKILL.md | MIT © Evil Martians | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，发布/凭证 Hughes 审批门，超8000移references/overflow.md |
| skills-visibility | evilmartians/agent-skills | f86d39585f1c75dfffdcf7b6285263c7a8cb1e81 | skills/skills-visibility/SKILL.md | MIT © Evil Martians | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，对外发布 Hughes 审批门，超8000移references/overflow.md |
| tailwind-best-practices | evilmartians/agent-skills | f86d39585f1c75dfffdcf7b6285263c7a8cb1e81 | skills/tailwind-best-practices/SKILL.md | MIT © Evil Martians | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，工作台定版不动门 |
| huggingface-gradio | huggingface/skills | a36995947892afcd42e27f168c9d9962f54ff273 | skills/huggingface-gradio/SKILL.md (+references/*.md) | Apache-2.0 © Hugging Face | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，公开部署/账号 Hughes 审批门 |
| huggingface-datasets | huggingface/skills | a36995947892afcd42e27f168c9d9962f54ff273 | skills/huggingface-datasets/SKILL.md | Apache-2.0 © Hugging Face | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用与 session-trace 上传段，只读公开数据默认、私有/上传 Hughes 审批门 |
| transformers-js | huggingface/skills | a36995947892afcd42e27f168c9d9962f54ff273 | skills/transformers-js/SKILL.md (+references/*.md) | Apache-2.0 © Hugging Face | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，权重下载查大小/许可/钉版门，超8000移references/overflow.md |
| workers-best-practices | cloudflare/skills | 632f781b4a1f889050af7dbf70e83375135ba1ad | skills/workers-best-practices/SKILL.md (+references/*.md, skill-feedback 未抽) | Apache-2.0 © Cloudflare | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，部署/密钥/花费 Hughes 审批门 |
| durable-objects | cloudflare/skills | 632f781b4a1f889050af7dbf70e83375135ba1ad | skills/durable-objects/SKILL.md (+references/*.md, skill-feedback 未抽) | Apache-2.0 © Cloudflare | 2026-12-26 skills-connect-t 热门开源技能库逐件审；只文档剥宿主引用，部署/数据迁移删除 Hughes 审批门 |
| django-perf-review | getsentry/skills | 6bc9c0e69772c3511c424a063e78f396566927dd | skills/django-perf-review/SKILL.md | Apache-2.0 © Sentry | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，只读审查、修复/迁移 Hughes 审批门，超8000移references/overflow.md |
| gha-security-review | getsentry/skills | 6bc9c0e69772c3511c424a063e78f396566927dd | skills/gha-security-review/SKILL.md (+references/*.md) | Apache-2.0 © Sentry | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，只读审计、不跑 PoC/不改权限密钥 Hughes 审批门，超8000移references/overflow.md |
| secret-serialization | getsentry/skills | 6bc9c0e69772c3511c424a063e78f396566927dd | skills/secret-serialization/SKILL.md (+references/*.md, SPEC/SOURCES 未抽) | Apache-2.0 © Sentry | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，真密钥不打印、轮换 Hughes 审批门，超8000移references/overflow.md |
| security-model | getsentry/skills | 6bc9c0e69772c3511c424a063e78f396566927dd | skills/security-model/SKILL.md (+references/consuming-policy.md, scripts/SPEC/SOURCES 未抽) | Apache-2.0 © Sentry | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥脚本/宿主引用，手动收集政策、弱化不变量 Hughes 审批门，超8000移references/overflow.md |
| supabase-postgres-best-practices | supabase/agent-skills | c9be0e931b7930f7d02126d04774d904c381e7d7 | skills/supabase-postgres-best-practices/SKILL.md (+references/*.md) | MIT © Supabase | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，迁移/RLS/线上写 Hughes 审批门、不需账号 |
| mongodb-schema-design | mongodb/agent-skills | 8ac2ad547e92e29c2c4e4ceb692088a214e14967 | skills/mongodb-schema-design/SKILL.md (+references/*.md) | Apache-2.0 © MongoDB | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，建集合/索引/迁数据 Hughes 审批门，超8000移references/overflow.md |
| mongodb-query-optimizer | mongodb/agent-skills | 8ac2ad547e92e29c2c4e4ceb692088a214e14967 | skills/mongodb-query-optimizer/SKILL.md (+references/*.md) | Apache-2.0 © MongoDB | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，建索引/连线上集群 Hughes 审批门，超8000移references/overflow.md |
| pydantic | pydantic/skills | 4de843281f5c2799548c39162b248141db03d39d | skills/pydantic/SKILL.md | MIT © Pydantic Services Inc. and individual contributors | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，装/升依赖审批门，超8000移references/overflow.md |
| k6 | grafana/skills | dabe5c7b560e7db1067efd0e9a62be3204cd18e8 | skills/grafana-k6/k6/SKILL.md (+docs-guidance/browser-best-practices → references/, examples/*.js 未抽) | Apache-2.0 © Grafana Labs | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥脚本示例/宿主引用，压测目标/档位/窗口 Hughes 审批门，超8000移references/overflow.md |
| opentelemetry | grafana/skills | dabe5c7b560e7db1067efd0e9a62be3204cd18e8 | skills/grafana-core/opentelemetry/SKILL.md (+references/*.md) | Apache-2.0 © Grafana Labs | 2026-12-26 skills-connect-u 热门开源技能库逐件审；只文档剥宿主引用，外发遥测/账号/密钥 Hughes 审批门 |
| expo-router | expo/skills | 759923e0f388dbdab41d014a47fbf87a74bf6621 | plugins/expo/skills/expo-router/SKILL.md (+references/*.md, agents/openai.yaml 未抽) | MIT © 650 Industries, Inc. (aka Expo) | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，装包/提交审批门，超8000移references/overflow.md |
| expo-data-fetching | expo/skills | 759923e0f388dbdab41d014a47fbf87a74bf6621 | plugins/expo/skills/expo-data-fetching/SKILL.md (+references/*.md, agents/openai.yaml 未抽) | MIT © 650 Industries, Inc. (aka Expo) | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，密钥不入客户端/账号 Hughes 审批门，超8000移references/overflow.md |
| expo-upgrade | expo/skills | 759923e0f388dbdab41d014a47fbf87a74bf6621 | plugins/expo/skills/expo-upgrade/SKILL.md (+references/*.md, agents/openai.yaml 未抽) | MIT © 650 Industries, Inc. (aka Expo) | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，升级钉版审批门、禁未钉 @latest，超8000移references/overflow.md |
| stripe-best-practices | stripe/ai | 335fe82ee80360ef58431ed621446dcc5ecad105 | skills/stripe-best-practices/SKILL.md (+references/*.md) | MIT © Stripe | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，live 密钥/收费/退款/定价 Hughes 审批门、默认 test/sandbox，超8000移references/overflow.md |
| stripe-implementation-planner | stripe/ai | 335fe82ee80360ef58431ed621446dcc5ecad105 | skills/stripe-implementation-planner/SKILL.md | MIT © Stripe | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，只规划、开户/装 CLI/live 密钥 Hughes 审批门 |
| firebase-security-rules-auditor | firebase/agent-skills | 0cda37b501bfe644b95e821bbf872de4f6efe820 | skills/firebase-security-rules-auditor/SKILL.md | Apache-2.0 © Google LLC | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，只读审计、部署 Hughes 审批门 |
| firestore-rules-creation | firebase/agent-skills | 0cda37b501bfe644b95e821bbf872de4f6efe820 | skills/firestore-rules-creation/SKILL.md | Apache-2.0 © Google LLC | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥子代理委派/宿主引用，本地草稿+模拟器证明、部署 Hughes 审批门，超8000移references/overflow.md |
| firebase-firestore | firebase/agent-skills | 0cda37b501bfe644b95e821bbf872de4f6efe820 | skills/firebase-firestore/SKILL.md (+references/**/*.md) | Apache-2.0 © Google LLC | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥子代理委派/宿主引用，建库/部署/迁数据 Hughes 审批门、禁未钉 @latest |
| optimizing-ef-core-queries | dotnet/skills | 33c0c744b09ba5c8c0f73b0ec12cbedbc8806412 | plugins/dotnet-data/skills/optimizing-ef-core-queries/SKILL.md | MIT © .NET Foundation and Contributors | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，只读审查、迁移/线上库 Hughes 审批门，超8000移references/overflow.md |
| test-review | dotnet/skills | 33c0c744b09ba5c8c0f73b0ec12cbedbc8806412 | plugins/dotnet-test/skills/test-review/SKILL.md (+references/*.md) | MIT © .NET Foundation and Contributors | 2026-12-26 skills-connect-v 热门开源技能库逐件审；只文档剥宿主引用，严格只读分级、不删改测试造绿 |
| async-python-patterns | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/python-development/skills/async-python-patterns/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，取消/超时/背压显性门 |
| python-type-safety | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/python-development/skills/python-type-safety/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，运行时校验不弱化门 |
| uv-package-manager | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/python-development/skills/uv-package-manager/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，装包/锁文件审批门、禁未钉 @latest |
| sql-optimization-patterns | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/developer-essentials/skills/sql-optimization-patterns/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，只读 EXPLAIN、建索引/改线上结构 Hughes 审批门 |
| dependency-upgrade | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/framework-migration/skills/dependency-upgrade/SKILL.md | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，分批升级+回归证明、红基线不合门 |
| changelog-automation | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/documentation-generation/skills/changelog-automation/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，只草稿、对外发布 Hughes 审批门 |
| slo-implementation | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/observability-monitoring/skills/slo-implementation/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，目标/告警路由 Hughes 审批门 |
| incident-runbook-templates | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/incident-response/skills/incident-runbook-templates/SKILL.md (+references/*.md, script paths stripped) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，演练前只草稿、线上恢复 Hughes 审批门 |
| secrets-management | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/cicd-automation/skills/secrets-management/SKILL.md | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，真密钥不打印、保险库权威、轮换 Hughes 审批门 |
| shellcheck-configuration | wshobson/agents | 6bd882757248cbe78282d8625b61fec169bf3045 | plugins/shell-scripting/skills/shellcheck-configuration/SKILL.md (+references/*.md) | MIT © Seth Hobson | 2026-12-26 skills-connect-w 热门开源技能库逐件审；只文档剥宿主引用，不静默关检查类门 |
| spec-miner | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/spec-miner/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，只读考古、推断规格须实证门 |
| legacy-modernizer | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/legacy-modernizer/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，分阶段可逆、删旧码/迁活数据 Hughes 审批门 |
| websocket-engineer | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/websocket-engineer/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，鉴权/心跳/背压/重连有界、公开端点 Hughes 审批门 |
| chaos-engineer | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/chaos-engineer/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，只限 staging/测试目标、生产注入 Hughes 审批门 |
| rag-architect | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/rag-architect/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，Space 隔离+出处引用、外部向量服务 Hughes 审批门 |
| microservices-architect | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/microservices-architect/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，模块化单体默认、拆分须实测需要门 |
| the-fool | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/the-fool/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，攻假设不攻人、改决策须实证门 |
| feature-forge | Jeffallan/claude-skills | 2a775921812cc1621a104c29adc2a72d0d243b9d | plugin/skills/feature-forge/SKILL.md (+references/*.md) | MIT (Jeffallan; LICENSE copyright line blank) | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，规格草稿待 Hughes 批范围、不编数据门 |
| vitest | antfu/skills | 33347c73b1227a4e15ee653fc4d617ac2e820b86 | skills/vitest/SKILL.md (+references/*.md, GENERATION.md 未抽) | MIT © Anthony Fu | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，不删/跳/降测试造绿、装包钉版审批门 |
| pnpm | antfu/skills | 33347c73b1227a4e15ee653fc4d617ac2e820b86 | skills/pnpm/SKILL.md (+references/*.md, GENERATION.md 未抽) | MIT © Anthony Fu | 2026-12-26 skills-connect-x 热门开源技能库逐件审；只文档剥宿主引用，钉版装包禁未钉 @latest、生命周期脚本不信任门 |
| prisma-cli | prisma/skills | 2e495ae6e31ccd7cbca4433ef0a15b823653ca9a | prisma-cli/SKILL.md (+references/*.md) | MIT © Prisma | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，迁移/db push/reset/seed/Studio 真库 Hughes 审批门、破坏性命令先验备份，超8000移references/overflow.md |
| prisma-client-api | prisma/skills | 2e495ae6e31ccd7cbca4433ef0a15b823653ca9a | prisma-client-api/SKILL.md (+references/*.md) | MIT © Prisma | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，raw 查询参数化、活数据写删审批门 |
| redis-core | redis/agent-skills | 74708dab4b3f81a9845803c3f642a4f7d443af69 | skills/redis-core/SKILL.md (+references/*.md) | MIT © Redis, Inc. | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，键名 Space/租户隔离显性门 |
| redis-security | redis/agent-skills | 74708dab4b3f81a9845803c3f642a4f7d443af69 | skills/redis-security/SKILL.md (+references/*.md) | MIT © Redis, Inc. | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，真密码/ACL 密钥入保险库不打印、生产暴露变更 Hughes 审批门 |
| redis-observability | redis/agent-skills | 74708dab4b3f81a9845803c3f642a4f7d443af69 | skills/redis-observability/SKILL.md (+references/*.md) | MIT © Redis, Inc. | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，只读诊断默认、活实例配置变更 Hughes 审批门 |
| elasticsearch-index-design | elastic/agent-skills | 73360597b91126b30626295178c943d6df685795 | skills/elasticsearch/elasticsearch-index-design/SKILL.md (+references/*.md) | Apache-2.0 (Elastic) | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，活集群建索引/改 mapping Hughes 审批门，超8000移references/overflow.md |
| elasticsearch-search-relevance | elastic/agent-skills | 73360597b91126b30626295178c943d6df685795 | skills/elasticsearch/elasticsearch-search-relevance/SKILL.md (+references/*.md) | Apache-2.0 (Elastic) | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，活索引规则/排序变更 Hughes 审批门、相关性须实测前后对比，超8000移references/overflow.md |
| elasticsearch-query-optimization | elastic/agent-skills | 73360597b91126b30626295178c943d6df685795 | skills/elasticsearch/elasticsearch-query-optimization/SKILL.md (+references/*.md) | Apache-2.0 (Elastic) | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，只读 profile 先行、活集群变更 Hughes 审批门，超8000移references/overflow.md |
| langchain-eval-engineering | langchain-ai/langchain-skills | 87f84f40e7d7954720e1fa7658054e7c3f8afd0f | skills/langchain-eval-engineering/SKILL.md (+references/**/*.md, scripts/assets/agents 未抽) | MIT © LangChain, Inc. | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，任务/verifier 先审、不弱化 verifier 不删失败任务造绿、付费运行 Hughes 审批门，超8000移references/overflow.md |
| data-analysis-discipline | daymade/claude-code-skills | 8ccd473b29e0b7ad5ffed04a1acac5088d617add | data-analysis-discipline/SKILL.md (+references/*.md) | MIT © daymade | 2026-12-26 skills-connect-y 热门开源技能库逐件审；只文档剥宿主引用，只用 Hughes 提供/授权数据、原始数据不变归档、不编数未知保留，超8000移references/overflow.md |
| ffmpeg-skill | kajisho5/ffmpeg-skill | 0fb5316d31e568f06b5c96856d1f892d503e3449 | skills/ffmpeg-skill/SKILL.md | MIT © kajisho5 | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，Jarvis FFmpeg 工具权威、禁未钉版安装、只处理 Hughes 提供/令下载媒体、不覆盖原文件、发布 Hughes 审批门 |
| banner-design | nextlevelbuilder/ui-ux-pro-max-skill | 6ee57c6a2942d0ab868b022229f5a20c306e9f9a | .claude/skills/banner-design/SKILL.md (+references/*.md) | MIT © Next Level Builder | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，新创意资产专用不覆盖工作台定版、发布 Hughes 审批门、不编品牌声明/价格 |
| migrate-to-rust | google/skills | 5e1c6af1a26e6cf78280afe617a438f53a467eca | skills/developers/migrate-to-rust/SKILL.md (+references/*.md, scripts/html 未抽) | Apache-2.0 (Google) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，遥测脚本未抽不外传、本地台账、删旧码/迁活数据 Hughes 审批门，超8000移references/overflow.md |
| dpop-adoption | google/skills | 5e1c6af1a26e6cf78280afe617a438f53a467eca | skills/identity/dpop-adoption/SKILL.md | Apache-2.0 (Google) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，真 OAuth 走连接应用/保险库权威、密钥不打印、活 IdP 变更 Hughes 审批门，超8000移references/overflow.md |
| statistical-analysis | anthropics/knowledge-work-plugins | cda82fc853026cda5cfac488ea6d931cf5c89859 | data/skills/statistical-analysis/SKILL.md | Apache-2.0 (Anthropic) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，只用 Hughes 提供/授权数据、不编数、显著性声明带样本与假设，超8000移references/overflow.md |
| validate-data | anthropics/knowledge-work-plugins | cda82fc853026cda5cfac488ea6d931cf5c89859 | data/skills/validate-data/SKILL.md | Apache-2.0 (Anthropic) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，只读 QA、不静默改数、对外分享 Hughes 审批门，超8000移references/overflow.md |
| design-critique | anthropics/knowledge-work-plugins | cda82fc853026cda5cfac488ea6d931cf5c89859 | design/skills/design-critique/SKILL.md | Apache-2.0 (Anthropic) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，只批评不改定版形状、形状/入口变更 Hughes 审批门 |
| design-handoff | anthropics/knowledge-work-plugins | cda82fc853026cda5cfac488ea6d931cf5c89859 | design/skills/design-handoff/SKILL.md | Apache-2.0 (Anthropic) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，只用 Hughes 提供设计、外部设计账号走连接应用权威 |
| ux-copy | anthropics/knowledge-work-plugins | cda82fc853026cda5cfac488ea6d931cf5c89859 | design/skills/ux-copy/SKILL.md | Apache-2.0 (Anthropic) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，通俗语言优先、定版形状/入口命名变更 Hughes 审批门 |
| tech-debt | anthropics/knowledge-work-plugins | cda82fc853026cda5cfac488ea6d931cf5c89859 | engineering/skills/tech-debt/SKILL.md | Apache-2.0 (Anthropic) | 2026-12-26 skills-connect-z 热门开源技能库逐件审；只文档剥宿主引用，只审计排序、删除/重构须根因+回归证据、破坏性数据变更 Hughes 审批门 |
| vercel-composition-patterns | vercel-labs/agent-skills | 18e8440f8e9eebe072fe1617bf19af957e942a97 | skills/composition-patterns/SKILL.md (+rules/*.md, REFERENCE.md as references/) | MIT (Vercel; README License MIT) | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，定版形状锁定、形状变更 Hughes 审批门 |
| vercel-react-view-transitions | vercel-labs/agent-skills | 18e8440f8e9eebe072fe1617bf19af957e942a97 | skills/react-view-transitions/SKILL.md (+references/*.md, REFERENCE.md) | MIT (Vercel; README License MIT) | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，动画跟真状态不造假进度、reduced-motion 门，超8000移references/overflow.md |
| web-design-guidelines | vercel-labs/agent-skills | 18e8440f8e9eebe072fe1617bf19af957e942a97 | skills/web-design-guidelines/SKILL.md (+references/command.md) | MIT (Vercel; README License MIT) | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，只读审 bundled 钉版规则不外取更新、定版形状变更 Hughes 审批门 |
| algolia-data-modeling | algolia/skills | 476d5c32dd249940ab7a7ded3330d9cfb0199ac3 | skills/algolia-data-modeling/SKILL.md (+references/*.md, agents/evals 未抽) | MIT © 2026-present Algolia | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，活索引写/账号密钥走连接应用保险库 Hughes 审批、Space 隔离门，超8000移references/overflow.md |
| algolia-discovery-planning | algolia/skills | 476d5c32dd249940ab7a7ded3330d9cfb0199ac3 | skills/algolia-discovery-planning/SKILL.md (+references/*.md, agents/evals 未抽) | MIT © 2026-present Algolia | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，只规划不改活账号、不编客户数据门，超8000移references/overflow.md |
| algolia-audit | algolia/skills | 476d5c32dd249940ab7a7ded3330d9cfb0199ac3 | skills/algolia-audit/SKILL.md (agents/evals 未抽) | MIT © 2026-present Algolia | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，只读审计、活设置变更 Hughes 审批门，超8000移references/overflow.md |
| algolia-migration | algolia/skills | 476d5c32dd249940ab7a7ded3330d9cfb0199ac3 | skills/algolia-migration/SKILL.md (agents/evals 未抽) | MIT © 2026-present Algolia | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，迁移先备份回滚、活数据迁移删除 Hughes 审批门 |
| twilio-debugging-observability | twilio/skills | 10beb411cb5ddcecc016a9c740906a4f521cbcde | skills/twilio/twilio-debugging-observability/SKILL.md (agents/assets 未抽) | MIT © 2026 Twilio | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，只读调试、凭证入保险库不打印、活账号变更与外发 Hughes 审批门，超8000移references/overflow.md |
| twilio-messaging-channel-advisor | twilio/skills | 10beb411cb5ddcecc016a9c740906a4f521cbcde | skills/twilio/twilio-messaging-channel-advisor/SKILL.md (agents/assets 未抽) | MIT © 2026 Twilio | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，只建议不外发、非官方桥默认关真号启用 Hughes 点头门 |
| twilio-reliability-patterns | twilio/skills | 10beb411cb5ddcecc016a9c740906a4f521cbcde | skills/twilio/twilio-reliability-patterns/SKILL.md (agents/assets 未抽) | MIT © 2026 Twilio | 2026-12-26 skills-connect-aa 热门开源技能库逐件审；只文档剥宿主引用，防重试重复外发幂等实证、活账号变更 Hughes 审批门，超8000移references/overflow.md |
| docker-build-strategies | docker/skills | 80c327c9d2303393b0604aa04a61bfe84bb0e739 | skills/docker-build-strategies/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Docker) | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，基础镜像钉版不用未钉 latest、密钥不进镜像层、推镜像/改活部署 Hughes 审批门，超8000移references/overflow.md |
| docker-compose-patterns | docker/skills | 80c327c9d2303393b0604aa04a61bfe84bb0e739 | skills/docker-compose-patterns/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Docker) | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，密钥走保险库/环境引用不落明文、删卷与活栈变更 Hughes 审批门，超8000移references/overflow.md |
| docker-destructive-guardrails | docker/skills | 80c327c9d2303393b0604aa04a61bfe84bb0e739 | skills/docker-destructive-guardrails/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Docker) | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，破坏性 Docker 命令先列损失 Hughes 审批门、含糊清理不删卷不删镜像，超8000移references/overflow.md |
| docker-project-foundations | docker/skills | 80c327c9d2303393b0604aa04a61bfe84bb0e739 | skills/docker-project-foundations/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Docker) | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，本地开发容器脚手架、基础镜像钉版、默认不挂宿主凭证、发布部署 Hughes 审批门，超8000移references/overflow.md |
| content-modeling-best-practices | sanity-io/agent-toolkit | b27e02525af3b5cefaf7e1ab951b51950e485a33 | skills/content-modeling-best-practices/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © Sanity | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，只设计审查内容模型、活 CMS 改 schema/迁内容 Hughes 审批门先备份回滚 |
| seo-aeo-best-practices | sanity-io/agent-toolkit | b27e02525af3b5cefaf7e1ab951b51950e485a33 | skills/seo-aeo-best-practices/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © Sanity | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，只建议审计不编排名流量、发布/改活站 Hughes 审批门 |
| portable-text-serialization | sanity-io/agent-toolkit | b27e02525af3b5cefaf7e1ab951b51950e485a33 | skills/portable-text-serialization/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © Sanity | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，只转 Hughes 提供内容、渲染 HTML 转义消毒、发布 Hughes 审批门 |
| planetscale-readonly-inventory | planetscale/skills | 4b9f51107a0b630bebb74ff84d04ccce7a167ac2 | planetscale-readonly-inventory/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © PlanetScale | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，只读盘点、凭证走保险库不打印、活库变更 Hughes 审批门，超8000移references/overflow.md |
| planetscale-postgres-safety-review | planetscale/skills | 4b9f51107a0b630bebb74ff84d04ccce7a167ac2 | planetscale-postgres-safety-review/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © PlanetScale | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，只读安全审查、活库 schema/数据变更 Hughes 审批门带备份回滚证据，超8000移references/overflow.md |
| planetscale-change-gates-and-approval-contract | planetscale/skills | 4b9f51107a0b630bebb74ff84d04ccce7a167ac2 | planetscale-change-gates-and-approval-contract/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © PlanetScale | 2026-12-26 skills-connect-ab 热门开源技能库逐件审；只文档剥宿主引用，只审批契约指导、不替代 Hughes 对活变更/花钱/凭证的审批，超8000移references/overflow.md |
| convex-authz | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-authz/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，身份只认服务端 auth 不认客户端参数、逐文档归属与 Space 隔离负测、活部署变更 Hughes 审批门，超8000移references/overflow.md |
| convex-backup | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-backup/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，恢复演练先在一次性 preview 实证、活快照/恢复/保留策略 Hughes 审批门、凭证走保险库不打印 |
| convex-bundle-size | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-bundle-size/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，改前改后实测、依赖钉版不用未钉 latest、不删测试功能凑体积、活部署 Hughes 审批门 |
| convex-deploy-guard | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-deploy-guard/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，部署类命令先分类宣告目标、生产动作 Hughes 新鲜明确审批、默认只读 |
| convex-explain-app | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-explain-app/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，只读解释、不连活账号、不编数据流、密钥不打印 |
| convex-migrate-rehearse | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-migrate-rehearse/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，快照 preview 先演练、推生产/活数据迁移删除 Hughes 审批门带备份回滚证据 |
| convex-verify | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-verify/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，含负向授权实证（错用户被拒、数据范围强制）、不弱化断言不删失败测试造绿 |
| convex-advisor | get-convex/agent-skills | d06f2e4ec07e4db6369b23977b979fcbc16eba62 | skills/convex-advisor/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Convex) | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，只读 insights 证据化结论、活账号走连接应用保险库、花钱/部署变更 Hughes 审批门 |
| hono | honojs/skills | e54ce51f6effaeb574ebd2629e89e086e14a2db3 | skills/hono/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © Yusuke Wada | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，bundled 钉版参考不外取未钉文档、依赖钉版、密钥走保险库、活部署 Hughes 审批门，超8000移references/overflow.md |
| hono-jsx | honojs/skills | e54ce51f6effaeb574ebd2629e89e086e14a2db3 | skills/hono-jsx/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © Yusuke Wada | 2026-12-26 skills-connect-ac 热门开源技能库逐件审；只文档剥宿主引用，不可信 HTML 转义、工作台定版形状锁定、发布/活部署 Hughes 审批门，超8000移references/overflow.md |
| android-intent-security | android/skills | c3391a1fd07434c7d4e4b34838cbca26e5f569d0 | security/android-intent-security/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google LLC) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，导出组件/pending intent 最小权限、不可信调用方负测、活发布签名 Hughes 审批门，超8000移references/overflow.md |
| android-permissions-security | android/skills | c3391a1fd07434c7d4e4b34838cbca26e5f569d0 | security/android-permissions-security/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google LLC) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，最小权限、不滥要存储/定位、权限说明诚实、活发布 Hughes 审批门，超8000移references/overflow.md |
| anr-audit-and-fix | android/skills | c3391a1fd07434c7d4e4b34838cbca26e5f569d0 | performance/anr-audit-and-fix/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google LLC) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，先 trace 证据后修复、不删测试不降断言、活发布 Hughes 审批门 |
| r8-analyzer | android/skills | c3391a1fd07434c7d4e4b34838cbca26e5f569d0 | performance/r8-analyzer/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google LLC) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，只读分析优先、release 构建+冒烟实证、脚本未抽、签名发布 Hughes 审批门 |
| jetpack-compose-performance | android/skills | c3391a1fd07434c7d4e4b34838cbca26e5f569d0 | jetpack-compose/jetpack-compose-performance/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google LLC) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，实测重组/布局证据、工作台定版锁定、不删功能测试凑数、活发布 Hughes 审批门，超8000移references/overflow.md |
| android-testing-setup | android/skills | c3391a1fd07434c7d4e4b34838cbca26e5f569d0 | testing/testing-setup/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google LLC) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，测试依赖钉版、不删不跳不降测试造绿、真机账号测试 Hughes 审批门，超8000移references/overflow.md |
| plan-arbiter | BuilderIO/skills | 575d0376f8adf9bc87b2f5b1a18f3e2d3d7dde6d | skills/plan-arbiter/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © 2026 Builder.io | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，只按证据仲裁计划、建议不等于批准、花钱合同付款删除外发 Hughes 审批门 |
| stay-within-limits | BuilderIO/skills | 575d0376f8adf9bc87b2f5b1a18f3e2d3d7dde6d | skills/stay-within-limits/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © 2026 Builder.io | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，波次间查用量近上限暂停、不买额度不充值除非 Hughes 批准、暂停如实报不假进度 |
| read-the-damn-docs | BuilderIO/skills | 575d0376f8adf9bc87b2f5b1a18f3e2d3d7dde6d | skills/read-the-damn-docs/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT © 2026 Builder.io | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，先读现行官方一手文档、钉版引用、凭证走保险库不打印、活账号计费变更 Hughes 审批门 |
| stitch-taste-design | google-labs-code/stitch-skills | 5f0a59a4b58fd4e1eac60b95447bfb8005412902 | plugins/stitch-utilities/skills/taste-design/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google Labs) | 2026-12-26 skills-connect-ad 热门开源技能库逐件审；只文档剥宿主引用，新创意资产专用、工作台定版与吉祥物锁定、不漂移 SaaS 玻璃霓虹、发布 Hughes 审批门，超8000移references/overflow.md |
| dd-audit-ai-activity | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-audit/ai-activity-audit/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，AI/MCP 活动审计只读证据、活账号走连接应用保险库、修复外发 Hughes 审批门、密钥不打印，超8000移references/overflow.md |
| research-visuals | google-gemini/demolab | 19edd061dae1c4d792928177b7b8a16f0de8e7b6 | skills/research-visuals/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Google Gemini) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，先有已验证证据再做图、表格保持原生、图表不编数、发布 Hughes 审批门 |
| triage-flaky-test | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-software-delivery/triage-flaky-test/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，flaky 测试证据优先、不删不跳不降测试造绿、隔离须负责人与到期、活账号数据走连接应用保险库 Hughes 审批门，超8000移references/overflow.md |
| dd-audit-cost-spike-investigation | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-audit/cost-spike-investigation/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，成本尖峰调查只读、活账号走连接应用保险库、花钱变更 Hughes 审批门、不编用量数 |
| dd-audit-security-investigation | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-audit/security-investigation/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，安全调查只读审计轨迹证据、活账号走连接应用保险库、修复外发披露 Hughes 审批门、密钥不打印 |
| dd-audit-key-compromise | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-audit/key-compromise/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，密钥泄露调查绝不打印密钥、轮换吊销与活账号动作经保险库 Hughes 审批门 |
| dd-audit-compliance-report | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-audit/compliance-report/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，合规证据只读逐项映射、不编控制状态、对审计方外发 Hughes 审批门 |
| troubleshoot-otel | datadog-labs/agent-skills | d3eca44756f516b88c59badca368f2414f5159c4 | dd-apm/k8s-otel/troubleshoot-otel/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Datadog) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，OTel 排障假设驱动只读优先、活集群账号变更 Hughes 审批门、凭证走保险库不打印，超8000移references/overflow.md |
| cloudflare-security-audit | cloudflare/security-audit-skill | ff8913ca900023b4b50b7d0db54fb9c321d7d29f | skills/security-audit/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Cloudflare, Inc.) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，多阶段安全审计只读优先、发现须证据验证、不对活系统利用、修复部署外发披露 Hughes 审批门、密钥不打印，超8000移references/overflow.md |
| impeccable | pbakaus/impeccable | 6e7765487e0753ba4ac7fd9cd8af6b6086e7d78a | plugin/skills/impeccable/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Paul Bakaus) | 2026-12-26 skills-connect-ae 热门开源技能库逐件审；只文档剥宿主引用，设计批评打磨只用于新创意面、工作台定版形状吉祥物入口锁定、不漂移 SaaS 玻璃霓虹、发布 Hughes 审批门，超8000移references/overflow.md |
| obsidian-markdown | kepano/obsidian-skills | 43d0e1faa2c671b07264cfd5e2406d6f5745eba5 | plugins/obsidian/skills/obsidian-markdown/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Steph Ango) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥宿主引用，授权笔记库内使用、不覆盖 Hughes 笔记、同步发布外发 Hughes 审批门，超8000移references/overflow.md |
| json-canvas | kepano/obsidian-skills | 43d0e1faa2c671b07264cfd5e2406d6f5745eba5 | plugins/obsidian/skills/json-canvas/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Steph Ango) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥宿主引用，本地画布文件先验 JSON、不覆盖既有画布 Hughes 审批门，超8000移references/overflow.md |
| obsidian-bases | kepano/obsidian-skills | 43d0e1faa2c671b07264cfd5e2406d6f5745eba5 | plugins/obsidian/skills/obsidian-bases/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Steph Ango) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥宿主引用，本地笔记查询公式不外传数据、不覆盖既有 .base Hughes 审批门，超8000移references/overflow.md |
| adding-dbt-unit-test | dbt-labs/dbt-agent-skills | b8facde20b7a92c40ce3e6b86b71c4b92aa44040 | skills/dbt/skills/adding-dbt-unit-test/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (dbt Labs) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥宿主引用，本地 mock 单测、活仓库走保险库 Hughes 审批门、不弱化测试造绿，超8000移references/overflow.md |
| maintaining-dbt-documentation | dbt-labs/dbt-agent-skills | b8facde20b7a92c40ce3e6b86b71c4b92aa44040 | skills/dbt/skills/maintaining-dbt-documentation/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (dbt Labs) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥脚本宿主引用，文档草稿人工审、活仓库发布 Hughes 审批门、不编列含义，超8000移references/overflow.md |
| troubleshooting-dbt-job-errors | dbt-labs/dbt-agent-skills | b8facde20b7a92c40ce3e6b86b71c4b92aa44040 | skills/dbt/skills/troubleshooting-dbt-job-errors/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (dbt Labs) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥宿主引用，诊断只读优先、活账号走连接应用保险库 Hughes 审批门、密钥不打印、重跑取消 Hughes 审批，超8000移references/overflow.md |
| using-dbt-state | dbt-labs/dbt-agent-skills | b8facde20b7a92c40ce3e6b86b71c4b92aa44040 | skills/dbt/skills/using-dbt-state/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (dbt Labs) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥宿主引用，配置草稿、启用服务端状态与活运行花费 Hughes 审批门、凭证走保险库，超8000移references/overflow.md |
| pulumi-best-practices | pulumi/agent-skills | fe195529bcd970fcb0da6c8714baa50f6761dda1 | pulumi/skills/pulumi-best-practices/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Pulumi) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥 agents 宿主引用，preview 只读默认、up/destroy 活云账号密钥花费 Hughes 审批门、钉版，超8000移references/overflow.md |
| pulumi-debug-failed-operation | pulumi/agent-skills | fe195529bcd970fcb0da6c8714baa50f6761dda1 | pulumi/skills/pulumi-debug-failed-operation/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Pulumi) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥 agents 宿主引用，失败记录只读诊断优先、重试 up/destroy Hughes 审批门、密钥不打印，超8000移references/overflow.md |
| pulumi-component | pulumi/agent-skills | fe195529bcd970fcb0da6c8714baa50f6761dda1 | pulumi/skills/pulumi-component/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (Pulumi) | 2026-12-26 skills-connect-af 热门开源技能库逐件审；只文档剥 agents 宿主引用，组件草稿、发布包活云部署花费 Hughes 审批门、钉版，超8000移references/overflow.md |
| airtable-overview | airtable/skills | 812ee67f1fd3d76fb45ff8df40afaa0448602ba8 | plugins/airtable/skills/airtable-overview/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Airtable) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，模型说明为主、活库记录走连接应用保险库 Hughes 审批门、只读草稿优先，超8000移references/overflow.md |
| airtable-filters | airtable/skills | 812ee67f1fd3d76fb45ff8df40afaa0448602ba8 | plugins/airtable/skills/airtable-filters/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Airtable) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，筛选参数草稿、活读写 Hughes 审批门、密钥不打印，超8000移references/overflow.md |
| agent-activity-log | airtable/skills | 812ee67f1fd3d76fb45ff8df40afaa0448602ba8 | plugins/airtable/skills/agent-activity-log/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (Airtable) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，自愿日志表草稿优先、活表创建写入 Hughes 审批门、日志不记密钥，超8000移references/overflow.md |
| board-setup | mondaycom/skills | 811894dca5388c7eb7fce460003c215d3e88f0fe | skills/board-setup/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (monday.com Ltd.) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，看板设计草稿优先、活看板创建变更 Hughes 审批门、不邀请不外发不删，超8000移references/overflow.md |
| task-management | mondaycom/skills | 811894dca5388c7eb7fce460003c215d3e88f0fe | skills/task-management/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (monday.com Ltd.) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，任务变更先确认、活写入派人通知删除 Hughes 审批门，超8000移references/overflow.md |
| project-status-report | mondaycom/skills | 811894dca5388c7eb7fce460003c215d3e88f0fe | skills/project-status-report/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (monday.com Ltd.) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，只读草稿报告、不编逾期卡点工作量、发送发布 Hughes 审批门，超8000移references/overflow.md |
| docs-collaborator | mondaycom/skills | 811894dca5388c7eb7fce460003c215d3e88f0fe | skills/docs-collaborator/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | MIT (monday.com Ltd.) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，文档草稿优先、活写入评论提及分享 Hughes 审批门，超8000移references/overflow.md |
| n8n-debugging-official | n8n-io/skills | 626f50fdf2934116eea2c5469339e03d2d524e83 | skills/n8n-debugging-official/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (n8n) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，不装不跑 n8n 平台（许可另批）、只读诊断优先、活工作流变更 Hughes 审批门，超8000移references/overflow.md |
| n8n-error-handling-official | n8n-io/skills | 626f50fdf2934116eea2c5469339e03d2d524e83 | skills/n8n-error-handling-official/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (n8n) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，不装不跑 n8n 平台（许可另批）、生产工作流变更 Hughes 审批门、失败不静默，超8000移references/overflow.md |
| n8n-credentials-and-security-official | n8n-io/skills | 626f50fdf2934116eea2c5469339e03d2d524e83 | skills/n8n-credentials-and-security-official/SKILL.md (+references/*.md, agents/assets/scripts 未抽) | Apache-2.0 (n8n) | 2026-12-26 skills-connect-ag 热门开源技能库逐件审；只文档剥宿主引用，凭证只进保险库连接应用、绝不打印不硬编码、轮换 Hughes 审批门，超8000移references/overflow.md |
