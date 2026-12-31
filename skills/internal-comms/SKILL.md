---
name: internal-comms
description: "Write internal communications: status reports, leadership updates, 3P updates, newsletters, FAQs and incident reports in the formats in references/."
version: 1.0.0
author: Anthropic
license: Apache-2.0
source_tier: third_party
category: communication
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "anthropics/skills"
  upstream_snapshot: "2026-12-30 local snapshot (no .git, commit not recorded)"
  upstream_path: skills/internal-comms/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

## When to use this skill
To write internal communications, use this skill for:
- 3P updates (Progress, Plans, Problems)
- Company newsletters
- FAQ responses
- Status reports
- Leadership updates
- Project updates
- Incident reports

## How to use this skill

To write any internal communication:

1. **Identify the communication type** from the request
2. **Load the appropriate guideline file** from the `references/` directory:
    - `references/3p-updates.md` - For Progress/Plans/Problems team updates
    - `references/company-newsletter.md` - For company-wide newsletters
    - `references/faq-answers.md` - For answering frequently asked questions
    - `references/general-comms.md` - For anything else that doesn't explicitly match one of the above
3. **Follow the specific instructions** in that file for formatting, tone, and content gathering

If the communication type doesn't match any existing guideline, ask for clarification or more context about the desired format.

## Keywords
3P updates, company newsletter, company comms, weekly update, faqs, common questions, updates, internal comms
