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

## 去重与分工（唯一权威）

- TDD 只取 mattpocock `tdd`（ECC tdd-workflow / AAS test-driven-development 不取）；
  与自有 `systematic-code-development` 分工：后者管阶段流程，本件管 red-green 循环本身。
- Review 三件分工防遮蔽：`code-review` = Standards+Spec 双轴对固定点；
  `ponytail-review` = 单次变更质量/精简；`ponytail-audit` = 全仓审计。
- `verification-loop` 管变更后验证门；`skill-security-audit` 管技能/MCP 安装前安审，
  与 Jarvis 既有 inspect→权限预览→安装通道配合，不替代它。

## MIT License（ponytail / mattpocock / ECC 件适用）

Copyright (c) 2026 DietrichGebert; Copyright (c) 2026 Matt Pocock;
Copyright (c) 2026 Affaan Mustafa. Each work is licensed under the MIT License:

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
