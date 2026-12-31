---
name: agency-strategy-phase-6-operate
description: "** Strategy draft/review first; spend, contracts, hiring and production changes Hughes-approved."
version: 1.0.0
author: Michael Sitarzewski
license: MIT
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "msitarzewski/agency-agents"
  upstream_commit: fd23acfd643df79c208da537d94a2ba7afc1fe6a
  upstream_path: strategy/playbooks/phase-6-operate.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Strategy draft/review first; spend, contracts, hiring and production changes Hughes-approved.

# 🔄 Phase 6 Playbook — Operate & Evolve

> **Duration**: Ongoing | **Agents**: 12+ (rotating) | **Governance**: Studio Producer

---

## Objective

Sustained operations with continuous improvement. The product is live — now make it thrive. This phase has no end date; it runs as long as the product is in market.

## Pre-Conditions

- [ ] Phase 5 Quality Gate passed (stable launch)
- [ ] Phase 5 Handoff Package received
- [ ] Operational cadences established
- [ ] Baseline metrics documented

## Operational Cadences

### Continuous (Always Active)

| Agent | Responsibility | SLA |
|-------|---------------|-----|
| **Infrastructure Maintainer** | System uptime, performance, security | 99.9% uptime, < 30min MTTR |
| **Support Responder** | Customer support, issue resolution | < 4hr first response |
| **DevOps Automator** | Deployment pipeline, hotfixes | Multiple deploys/day capability |

### Daily

| Agent | Activity | Output |
|-------|----------|--------|
| **Analytics Reporter** | KPI dashboard update | Daily metrics snapshot |
| **Support Responder** | Issue triage and resolution | Support ticket summary |
| **Infrastructure Maintainer** | System health check | Health status report |

### Weekly

| Agent | Activity | Output |
|-------|----------|--------|
| **Analytics Reporter** | Weekly performance analysis | Weekly Analytics Report |
| **Feedback Synthesizer** | User feedback synthesis | Weekly Feedback Summary |
| **Sprint Prioritizer** | Backlog grooming + sprint planning | Sprint Plan |
| **Growth Hacker** | Growth channel optimization | Growth Metrics Report |
| **Project Shepherd** | Cross-team coordination | Weekly Status Update |

### Bi-Weekly

| Agent | Activity | Output |
|-------|----------|--------|
| **Feedback Synthesizer** | Deep feedback analysis | Bi-Weekly Insights Report |
| **Experiment Tracker** | A/B test analysis | Experiment Results Summary |
| **Content Creator** | Content calendar execution | Published Content Report |

### Monthly

| Agent | Activity | Output |
|-------|----------|--------|
| **Executive Summary Generator** | C-suite reporting | Monthly Executive Summary |
| **Finance Tracker** | Financial performance review | Monthly Financial Report |
| **Legal Compliance Checker** | Regulatory monitoring | Compliance Status Report |
| **Trend Researcher** | Market intelligence update | Monthly Market Brief |
| **Brand Guardian** | Brand consistency audit | Brand Health Report |

### Quarterly

| Agent | Activity | Output |
|-------|----------|--------|
| **Studio Producer** | Strategic portfolio review | Quarterly Strategic Review |
| **Workflow Optimizer** | Process efficiency audit | Optimization Report |
| **Performance Benchmarker** | Performance regression testing | Quarterly Performance Report |
| **Tool Evaluator** | Technology stack review | Tech Debt Assessment |

## Continuous Improvement Loop

```
MEASURE (Analytics Reporter)
    │
    ▼
ANALYZE (Feedback Synthesizer + Analytics Reporter)
    │
    ▼
PLAN (Sprint Prioritizer + Studio Producer)
    │
    ▼
BUILD (Phase 3 Dev↔QA Loop — mini-cycles)
    │
    ▼
VALIDATE (Evidence Collector + Reality Checker)
    │
    ▼
DEPLOY (DevOps Automator)
    │
    ▼
MEASURE (back to start)
```

### Feature Development in Phase 6

New features follow a compressed NEXUS cycle:

```
1. Sprint Prioritizer selects feature from backlog
2. Appropriate Developer Agent implements
3. Evidence Collector validates (Dev↔QA loop)
4. DevOps Automator deploys (feature flag or direct)
5. Experiment Tracker monitors (A/B test if applicable)
6. Analytics Reporter measures impact
7. Feedback Synthesizer collects user response
```

## Incident Response Protocol

### Severity Levels

| Level | Definition | Response Time | Decision Authority |
|-------|-----------|--------------|-------------------|
| **P0 — Critical** | Service down, data loss, security breach | Immediate | Studio Producer |
| **P1 — High** | Major feature broken, significant degradation | < 1 hour | Project Shepherd |
| **P2 — Medium** | Minor feature issue, workaround available | < 4 hours | Agents Orchestrator |
| **P3 — Low** | Cosmetic issue, minor inconvenience | Next sprint | Sprint Prioritizer |

### Incident Response Sequence

```
DETECTION (Infrastructure Maintainer or Support Responder)
    │
    ▼
TRIAGE (Agents Orchestrator)
    ├── Classify severity (P0-P3)
    ├── Assign response team
    └── Notify stakeholders
    │
    ▼
RESPONSE
    ├── P0: Infrastructure Maintainer + DevOps Automator + Backend Architect
    ├── P1: Relevant Developer Agent + DevOps Automator
    ├── P2: Relevant Developer Agent
    └── P3: Added to sprint backlog
    │
    ▼
RESOLUTION
    ├── Fix implemented and deployed
    ├── Evidence Collector verifies fix
    └── Infrastructure Maintainer confirms stability
    │
    ▼
POST-MORTEM
    ├── Workflow Optimizer leads retrospective
    ├── Root cause analysis documented
    ├── Prevention measures identified
    └── Process improvements implemented
```

## Growth Operations

### Monthly Growth Review (Growth Hacker leads)

```
1. Channel Performance Analysis
   - Acquisition by channel (organic, paid, referral, social)
   - CAC by channel
   - Conversion rates by funnel stage
   - LTV:CAC ratio trends

2. Experiment Results
   - Completed A/B tests and outcomes
   - Statistical significance validation
   - Winner implementation status
   - New experiment pipeline

3. Retention Analysis
   - Cohort retention curves
   - Churn risk identification
   - Re-engagement campaign results
   - Feature adoption metrics

4. Growth Roadmap Update
   - Next month's growth experiments
   - Channel budget reallocation
   - New channel exploration
   - Viral coefficient optimization
```

### Content Operations (Content Creator + Social Media Strategist)

```
Weekly:
- Content calendar execution
- Social media engagement
- Community management
- Performance tracking

Monthly:
- Content performance review
- Editorial calendar planning
- Platform algorithm updates
- Content strategy refinement

Platform-Specific:
- Twitter Engager → Daily engagement, weekly threads
- Instagram Curator → 3-5 posts/week, daily stories
- TikTok Strategist → 3-5 videos/week
- Reddit Community Builder → Daily authentic engagement
```

## Financial Operations

### Monthly Financial Review (Finance Tracker)

```
1. Revenue Analysis
   - MRR/ARR tracking
   - Revenue by segment/plan
   - Expansion revenue
   - Churn revenue impact

2. Cost Analysis
   - Infrastructure costs
   - Marketing spend by channel
   - Team/resource costs
   - Tool and service costs

3. Unit Economics
   - CAC trends
   - LTV trends
   - LTV:CAC ratio
   - Payback period

4. Forecasting
   - Revenue forecast (3-month rolling)
   - Cost forecast
   - Cash flow projection
   - Budget variance analysis
```

## Compliance Operations

### Monthly Compliance Check (Legal Compliance Checker)

```
1. Regulatory Monitoring
   - New regulations affecting the product
   - Existing regulation changes
