"""A-grade extracted skills: inspect channel + extraction discipline.

Each skill under skills/ with source_tier=third_party (2026-12-20 audit
batch plus the 2026-12-21 obra/superpowers batch) must parse through
the existing inspect channel, carry no scripts
or host references, stay inside the 8000-char injection budget, and be
registered in skills/NOTICE.md with a pinned upstream commit.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

EXTRACTED = {
    "ponytail": "MIT",
    "ponytail-review": "MIT",
    "ponytail-audit": "MIT",
    "grilling": "MIT",
    "tdd": "MIT",
    "code-review": "MIT",
    "diagnosing-bugs": "MIT",
    "codebase-design": "MIT",
    "verification-loop": "MIT",
    "skill-security-audit": "CC0-1.0",
    "ponytail-debt": "MIT",
    "domain-modeling": "MIT",
    "writing-for-agents": "MIT",
    "handoff": "MIT",
    "improve-codebase-architecture": "MIT",
    "research": "MIT",
    "taste-copywriting": "MIT",
    "accessibility": "MIT",
    "agent-security-hardening": "MIT",
    "change-impact": "MIT",
    "dispatching-parallel-agents": "MIT",
    "receiving-code-review": "MIT",
    "finishing-a-development-branch": "MIT",
    "eval-harness": "MIT",
    "agent-introspection-debugging": "MIT",
    "agent-architecture-audit": "MIT",
    "ai-regression-testing": "MIT",
    "e2e-testing": "MIT",
    "browser-qa": "MIT",
    "click-path-audit": "MIT",
    "windows-desktop-e2e": "MIT",
    "workspace-surface-audit": "MIT",
    "delivery-gate": "MIT",
    "production-audit": "MIT",
    "repo-scan": "MIT",
    "module-governance": "MIT",
    "api-design": "MIT",
    "security-review": "MIT",
    "error-handling": "MIT",
    "codebase-onboarding": "MIT",
    "config-health": "MIT",
    "loop-design-check": "MIT",
    "mcp-dependency-review": "MIT",
    "skill-scout": "MIT",
    "team-agent-orchestration": "MIT",
    "parallel-execution-optimizer": "MIT",
    "operator-approval-loop": "MIT",
    "safety-guard": "MIT",
    "strategic-compact": "MIT",
    "context-budget": "MIT",
    "context-and-decisions": "MIT",
    "cost-aware-llm-pipeline": "MIT",
    "prompt-optimizer": "MIT",
    "documentation-lookup": "MIT",
    "iterative-retrieval": "MIT",
    "search-first": "MIT",
    "knowledge-ops": "MIT",
    "customs-trade-compliance": "MIT",
    "inventory-demand-planning": "MIT",
    "logistics-exception-management": "MIT",
    "carrier-relationship-management": "MIT",
    "returns-reverse-logistics": "MIT",
    "quality-nonconformance": "MIT",
    "email-ops": "MIT",
    "market-research": "MIT",
    "seo": "MIT",
    "article-writing": "MIT",
    "content-engine": "MIT",
    "nemotron-customize": "Apache-2.0",
    "nemotron-retrieval-recipes": "Apache-2.0",
    "nemotron-policy-generator": "Apache-2.0",
    "backend-patterns": "MIT",
    "coding-standards": "MIT",
    "database-migrations": "MIT",
    "deployment-patterns": "MIT",
    "docker-patterns": "MIT",
    "fastapi-patterns": "MIT",
    # 2026-12-25 hacker-17 extraction batch.
    "doubt-driven-development": "MIT",
    "constraint-driven-development": "MIT",
    "skill-creator": "Apache-2.0",
    "mcp-builder": "Apache-2.0",
    "humanizer": "MIT",
    # 2026-12-25 ECC queue-18 extraction batch A (agent-eval and
    # conventional-commit-review rejected as duplicates; see NOTICE.md).
    "architecture-decision-records": "MIT",
    "benchmark-methodology": "MIT",
    "contract-first": "MIT",
    "code-tour": "MIT",
    # 2026-12-25 ECC queue-18 batch B.
    "cost-tracking": "MIT",
    "docs-governance": "MIT",
    "generating-python-installer": "MIT",
    "module-regression": "MIT",
    "opensource-pipeline": "MIT",
    "prompt-caching-strategy": "MIT",
    # 2026-12-25 ECC queue-18 batch C (skill-host-compat rejected: host-specific
    # duplicate of inspect + skill-creator + skill-security-audit).
    "rules-distill": "MIT",
    "skill-comply": "MIT",
    "skill-stocktake": "MIT",
    "token-budget-advisor": "MIT",
    "web-perimeter-owasp-2025-audit": "MIT",
    # 2026-12-26 skills-connect: anthropics document/testing skills.
    "webapp-testing": "Apache-2.0",
    "pdf": "Apache-2.0",
    "docx": "Apache-2.0",
    "pptx": "Apache-2.0",
    "xlsx": "Apache-2.0",
    # 2026-12-26 skills-connect-b: ECC trigger-129 suitable batch.
    "api-connector-builder": "MIT",
    "automation-audit-ops": "MIT",
    "brand-voice": "MIT",
    "competitive-platform-analysis": "MIT",
    "crosspost": "MIT",
    "deep-research": "MIT",
    "google-workspace-ops": "MIT",
    "i18n-sync": "MIT",
    "marketing-campaign": "MIT",
    "postgres-patterns": "MIT",
    # 2026-12-26 skills-connect-c: ECC remaining suitable batch.
    "dashboard-builder": "MIT",
    "hexagonal-architecture": "MIT",
    "kubernetes-patterns": "MIT",
    "mysql-patterns": "MIT",
    "redis-patterns": "MIT",
    "terraform-patterns": "MIT",
    "vue-patterns": "MIT",
    "react-performance": "MIT",
    "prisma-patterns": "MIT",
    "research-ops": "MIT",
    # 2026-12-26 skills-connect-d: ECC remaining suitable batch.
    "agent-eval": "MIT",
    "benchmark": "MIT",
    "canary-watch": "MIT",
    "competitive-report-structure": "MIT",
    "conventional-commit-review": "MIT",
    "design-system": "MIT",
    "frontend-slides": "MIT",
    "metric-reconciliation": "MIT",
    "product-capability": "MIT",
    "project-flow-ops": "MIT",
    # 2026-12-26 skills-connect-e: ECC remaining suitable batch.
    "blueprint": "MIT",
    "brand-discovery": "MIT",
    "brownfield-retrospective": "MIT",
    "content-hash-cache-pattern": "MIT",
    "growth-log": "MIT",
    "intent-driven-development": "MIT",
    "living-docs-governance": "MIT",
    "product-lens": "MIT",
    "recursive-decision-ledger": "MIT",
    "regex-vs-llm-structured-text": "MIT",
    # 2026-12-26 skills-connect-f: ECC remaining suitable batch.
    "agent-self-evaluation": "MIT",
    "agentic-engineering": "MIT",
    "ai-first-engineering": "MIT",
    "benchmark-optimization-loop": "MIT",
    "council": "MIT",
    "django-patterns": "MIT",
    "django-security": "MIT",
    "nestjs-patterns": "MIT",
    "pytorch-patterns": "MIT",
    "react-native-patterns": "MIT",
    # 2026-12-26 skills-connect-g: ECC remaining suitable batch.
    "bun-runtime": "MIT",
    "cpp-coding-standards": "MIT",
    "csharp-testing": "MIT",
    "dart-flutter-patterns": "MIT",
    "django-tdd": "MIT",
    "dotnet-patterns": "MIT",
    "java-coding-standards": "MIT",
    "kotlin-patterns": "MIT",
    "laravel-patterns": "MIT",
    "springboot-patterns": "MIT",
    # 2026-12-26 skills-connect-h: ECC remaining suitable batch.
    "cpp-testing": "MIT",
    "django-celery": "MIT",
    "django-verification": "MIT",
    "flutter-dart-code-review": "MIT",
    "fsharp-testing": "MIT",
    "jpa-patterns": "MIT",
    "kotlin-testing": "MIT",
    "laravel-security": "MIT",
    "laravel-tdd": "MIT",
    "mybatis-patterns": "MIT",
    # 2026-12-26 skills-connect-i: ECC remaining suitable batch.
    "kotlin-coroutines-flows": "MIT",
    "kotlin-exposed-patterns": "MIT",
    "kotlin-ktor-patterns": "MIT",
    "laravel-verification": "MIT",
    "nextjs-turbopack": "MIT",
    "nuxt4-patterns": "MIT",
    "perl-patterns": "MIT",
    "perl-security": "MIT",
    "perl-testing": "MIT",
    "quarkus-patterns": "MIT",
    "quarkus-security": "MIT",
    "quarkus-tdd": "MIT",
    "quarkus-verification": "MIT",
    "rails-security": "MIT",
    "springboot-security": "MIT",
    "springboot-tdd": "MIT",
    "springboot-verification": "MIT",
    "swift-actor-persistence": "MIT",
    "swift-concurrency-6-2": "MIT",
    "swift-protocol-di-testing": "MIT",
    # 2026-12-26 skills-connect-k: ECC remaining suitable batch.
    "android-clean-architecture": "MIT",
    "clickhouse-io": "MIT",
    "compose-multiplatform-patterns": "MIT",
    "data-throughput-accelerator": "MIT",
    "godot-patterns": "MIT",
    "godot-testing": "MIT",
    "latency-critical-systems": "MIT",
    "ml-adoption-playbook": "MIT",
    "mle-workflow": "MIT",
    "tinystruct-patterns": "MIT",
    "agent-harness-construction": "MIT",
    "bengali-nlp": "MIT",
    "enterprise-agent-ops": "MIT",
    "esign-field-placement": "MIT",
    "foundation-models-on-device": "MIT",
    "liquid-glass-design": "MIT",
    "motion-foundations": "MIT",
    "motion-patterns": "MIT",
    "santa-method": "MIT",
    "test-collaboration": "MIT",
    "investor-materials": "MIT",
    "plan-canvas": "MIT",
    "ui-canvas": "MIT",
    "ui-demo": "MIT",
    "blender-motion-state-inspection": "MIT",
    "manim-video": "MIT",
    "short-video-distribution": "MIT",
    "yoruba-localization-testing": "MIT",
    "taste": "MIT",
    "taste-distillation": "MIT",
    "continuous-agent-loop": "MIT",
    "continuous-learning-v2": "MIT",
    "council-multi-model": "MIT",
    "dev-team": "MIT",
    "dynamic-workflow-mode": "MIT",
    "gan-style-harness": "MIT",
    "master-agreement-generator": "MIT",
    "orch-pipeline": "MIT",
    "remotion-video-creation": "MIT",
    "terminal-opener": "MIT",
    "orch-add-feature": "MIT",
    "orch-build-mvp": "MIT",
    "orch-change-feature": "MIT",
    "orch-fix-defect": "MIT",
    "orch-refine-code": "MIT",
    "prediction-market-oracle-research": "MIT",
    "prediction-market-risk-review": "MIT",
    "security-bounty-hunter": "MIT",
    "ralphinho-rfc-pipeline": "MIT",
    "agent-runtime-gateway-smoke-test": "MIT",
    "flox-environments": "MIT",
    "frontend-design-direction": "MIT",
    "customer-billing-ops": "MIT",
    "finance-billing-ops": "MIT",
    "unified-notifications-ops": "MIT",
    "security-threat-model": "Apache-2.0",
    "gh-fix-ci": "Apache-2.0",
    "gh-address-comments": "Apache-2.0",
    "jupyter-notebook": "Apache-2.0",
    "define-goal": "Apache-2.0",
    "cli-creator": "Apache-2.0",
    "aspnet-core": "Apache-2.0",
    "brainstorming": "MIT",
    "writing-plans": "MIT",
    "using-git-worktrees": "MIT",
    # 2026-12-26 skills-connect-r: addyosmani + mattpocock suitable batch.
    "code-simplification": "MIT",
    "deprecation-and-migration": "MIT",
    "incremental-implementation": "MIT",
    "observability-and-instrumentation": "MIT",
    "performance-optimization": "MIT",
    "shipping-and-launch": "MIT",
    "prototype": "MIT",
    "retro": "MIT",
    "triage": "MIT",
    "teach": "MIT",
    # 2026-12-26 skills-connect-s: planning-with-files + emilkowalski + coreyhaines31 suitable batch.
    "planning-with-files": "MIT",
    "animation-vocabulary": "MIT",
    "break-ui": "MIT",
    "fix-layout-shift": "MIT",
    "gestures": "MIT",
    "mobile-native": "MIT",
    "customer-research": "MIT",
    "pricing": "MIT",
    "product-marketing": "MIT",
    "sales-enablement": "MIT",
    # 2026-12-26 skills-connect-t: evilmartians + huggingface + cloudflare suitable batch.
    "good-readme": "MIT",
    "llms-visibility": "MIT",
    "secure-npm-package": "MIT",
    "skills-visibility": "MIT",
    "tailwind-best-practices": "MIT",
    "huggingface-gradio": "Apache-2.0",
    "huggingface-datasets": "Apache-2.0",
    "transformers-js": "Apache-2.0",
    "workers-best-practices": "Apache-2.0",
    "durable-objects": "Apache-2.0",
    # 2026-12-26 skills-connect-u: sentry + supabase + mongodb + pydantic + grafana suitable batch.
    "django-perf-review": "Apache-2.0",
    "gha-security-review": "Apache-2.0",
    "secret-serialization": "Apache-2.0",
    "security-model": "Apache-2.0",
    "supabase-postgres-best-practices": "MIT",
    "mongodb-schema-design": "Apache-2.0",
    "mongodb-query-optimizer": "Apache-2.0",
    "pydantic": "MIT",
    "k6": "Apache-2.0",
    "opentelemetry": "Apache-2.0",
    # 2026-12-26 skills-connect-v: expo + stripe + firebase + dotnet suitable batch.
    "expo-router": "MIT",
    "expo-data-fetching": "MIT",
    "expo-upgrade": "MIT",
    "stripe-best-practices": "MIT",
    "stripe-implementation-planner": "MIT",
    "firebase-security-rules-auditor": "Apache-2.0",
    "firestore-rules-creation": "Apache-2.0",
    "firebase-firestore": "Apache-2.0",
    "optimizing-ef-core-queries": "MIT",
    "test-review": "MIT",
    # 2026-12-26 skills-connect-w: wshobson suitable batch.
    "async-python-patterns": "MIT",
    "python-type-safety": "MIT",
    "uv-package-manager": "MIT",
    "sql-optimization-patterns": "MIT",
    "dependency-upgrade": "MIT",
    "changelog-automation": "MIT",
    "slo-implementation": "MIT",
    "incident-runbook-templates": "MIT",
    "secrets-management": "MIT",
    "shellcheck-configuration": "MIT",
    # 2026-12-26 skills-connect-x: Jeffallan + antfu suitable batch.
    "spec-miner": "MIT",
    "legacy-modernizer": "MIT",
    "websocket-engineer": "MIT",
    "chaos-engineer": "MIT",
    "rag-architect": "MIT",
    "microservices-architect": "MIT",
    "the-fool": "MIT",
    "feature-forge": "MIT",
    "vitest": "MIT",
    "pnpm": "MIT",
    # 2026-12-26 skills-connect-y: prisma/redis/elastic/langchain/daymade suitable batch.
    "prisma-cli": "MIT",
    "prisma-client-api": "MIT",
    "redis-core": "MIT",
    "redis-security": "MIT",
    "redis-observability": "MIT",
    "elasticsearch-index-design": "Apache-2.0",
    "elasticsearch-search-relevance": "Apache-2.0",
    "elasticsearch-query-optimization": "Apache-2.0",
    "langchain-eval-engineering": "MIT",
    "data-analysis-discipline": "MIT",
    # 2026-12-26 skills-connect-z: ffmpeg/banner/google/knowledge-work suitable batch.
    "ffmpeg-skill": "MIT",
    "banner-design": "MIT",
    "migrate-to-rust": "Apache-2.0",
    "dpop-adoption": "Apache-2.0",
    "statistical-analysis": "Apache-2.0",
    "validate-data": "Apache-2.0",
    "design-critique": "Apache-2.0",
    "design-handoff": "Apache-2.0",
    "ux-copy": "Apache-2.0",
    "tech-debt": "Apache-2.0",
    # 2026-12-26 skills-connect-aa: vercel/algolia/twilio suitable batch.
    "vercel-composition-patterns": "MIT",
    "vercel-react-view-transitions": "MIT",
    "web-design-guidelines": "MIT",
    "algolia-data-modeling": "MIT",
    "algolia-discovery-planning": "MIT",
    "algolia-audit": "MIT",
    "algolia-migration": "MIT",
    "twilio-debugging-observability": "MIT",
    "twilio-messaging-channel-advisor": "MIT",
    "twilio-reliability-patterns": "MIT",
    # 2026-12-26 skills-connect-ab: docker/sanity/planetscale suitable batch.
    "docker-build-strategies": "Apache-2.0",
    "docker-compose-patterns": "Apache-2.0",
    "docker-destructive-guardrails": "Apache-2.0",
    "docker-project-foundations": "Apache-2.0",
    "content-modeling-best-practices": "MIT",
    "seo-aeo-best-practices": "MIT",
    "portable-text-serialization": "MIT",
    "planetscale-readonly-inventory": "MIT",
    "planetscale-postgres-safety-review": "MIT",
    "planetscale-change-gates-and-approval-contract": "MIT",
    # 2026-12-26 skills-connect-ac: convex/hono suitable batch.
    "convex-authz": "Apache-2.0",
    "convex-backup": "Apache-2.0",
    "convex-bundle-size": "Apache-2.0",
    "convex-deploy-guard": "Apache-2.0",
    "convex-explain-app": "Apache-2.0",
    "convex-migrate-rehearse": "Apache-2.0",
    "convex-verify": "Apache-2.0",
    "convex-advisor": "Apache-2.0",
    "hono": "MIT",
    "hono-jsx": "MIT",
    # 2026-12-26 skills-connect-ad: android/BuilderIO/stitch suitable batch.
    "android-intent-security": "Apache-2.0",
    "android-permissions-security": "Apache-2.0",
    "anr-audit-and-fix": "Apache-2.0",
    "r8-analyzer": "Apache-2.0",
    "jetpack-compose-performance": "Apache-2.0",
    "android-testing-setup": "Apache-2.0",
    "plan-arbiter": "MIT",
    "stay-within-limits": "MIT",
    "read-the-damn-docs": "MIT",
    "stitch-taste-design": "Apache-2.0",
    # 2026-12-26 skills-connect-ae: cloudflare/impeccable/demolab/datadog suitable batch.
    "cloudflare-security-audit": "MIT",
    "impeccable": "Apache-2.0",
    "research-visuals": "Apache-2.0",
    "triage-flaky-test": "MIT",
    "dd-audit-cost-spike-investigation": "MIT",
    "dd-audit-security-investigation": "MIT",
    "dd-audit-key-compromise": "MIT",
    "dd-audit-compliance-report": "MIT",
    "dd-audit-ai-activity": "MIT",
    "troubleshoot-otel": "MIT",
    # 2026-12-26 skills-connect-af: kepano/dbt/pulumi suitable batch.
    "obsidian-markdown": "MIT",
    "json-canvas": "MIT",
    "obsidian-bases": "MIT",
    "adding-dbt-unit-test": "Apache-2.0",
    "maintaining-dbt-documentation": "Apache-2.0",
    "troubleshooting-dbt-job-errors": "Apache-2.0",
    "using-dbt-state": "Apache-2.0",
    "pulumi-best-practices": "Apache-2.0",
    "pulumi-debug-failed-operation": "Apache-2.0",
    "pulumi-component": "Apache-2.0",
    # 2026-12-26 skills-connect-ag: airtable/mondaycom/n8n suitable batch.
    "airtable-overview": "MIT",
    "airtable-filters": "MIT",
    "agent-activity-log": "MIT",
    "board-setup": "MIT",
    "task-management": "MIT",
    "project-status-report": "MIT",
    "docs-collaborator": "MIT",
    "n8n-debugging-official": "Apache-2.0",
    "n8n-error-handling-official": "Apache-2.0",
    "n8n-credentials-and-security-official": "Apache-2.0",
    # 2026-12-26 skills-connect-ah: archify/taste/hyperframes/contentful suitable batch.
    "archify": "Apache-2.0",
    "simplify-codebase": "Apache-2.0",
    "test-value": "Apache-2.0",
    "design-taste-frontend": "MIT",
    "taste-data-picture": "MIT",
    "taste-image-direction": "MIT",
    "captions-overlay": "Apache-2.0",
    "motion-doctrine": "Apache-2.0",
    "contentful-guide": "MIT",
    "contentful-env-analysis": "MIT",
    # 2026-12-26 skills-connect-ai: aws/confluent/upstash suitable batch.
    "aws-well-architected-review": "Apache-2.0",
    "aws-observability": "Apache-2.0",
    "aws-security": "Apache-2.0",
    "aws-billing-and-cost-management": "Apache-2.0",
    "kafka-schema-registry": "Apache-2.0",
    "developing-kafka-python-client": "Apache-2.0",
    "confluent-tuning-advisor": "Apache-2.0",
    "upstash-qstash-js": "MIT",
    "upstash-ratelimit-js": "MIT",
    "upstash-workflow-js": "MIT",
    # 2026-12-26 skills-connect-aj: context-engineering/janestreet/gamedev suitable batch.
    "context-fundamentals": "MIT",
    "context-compression": "MIT",
    "context-degradation": "MIT",
    "memory-systems": "MIT",
    "tool-design": "MIT",
    "evidence-reconciliation": "MIT",
    "socratic-tutor": "MIT",
    "game-feel": "Apache-2.0",
    "level-design": "Apache-2.0",
    "save-systems": "Apache-2.0",
    # 2026-12-26 skills-connect-ak: context-engineering/gamedev/render suitable batch.
    "advanced-evaluation": "MIT",
    "context-optimization": "MIT",
    "filesystem-context": "MIT",
    "retrieval-diagnostics": "MIT",
    "game-ui-ux": "Apache-2.0",
    "camera-systems": "Apache-2.0",
    "dialogue-systems": "Apache-2.0",
    "render-debug": "MIT",
    "render-monitor": "MIT",
    "render-scaling": "MIT",
}

SUPERPOWERS = {
    "dispatching-parallel-agents",
    "receiving-code-review",
    "finishing-a-development-branch",
    "brainstorming",
    "writing-plans",
    "using-git-worktrees",
}

# 2026-12-25 ECC current-stack batch B: references scanned too.
ECC_20261225_B = {
    "frontend-patterns",
    "git-workflow",
    "github-ops",
    "golang-patterns",
    "golang-testing",
    "mcp-server-patterns",
    "python-patterns",
}

# 2026-12-25 hacker-17 batch: references scanned too.
HACKER_20261225 = {
    "doubt-driven-development",
    "constraint-driven-development",
    "skill-creator",
    "mcp-builder",
    "humanizer",
}

# 2026-12-25 ECC queue-18 batch A: references scanned too.
ECC_QUEUE18_A = {
    "architecture-decision-records",
    "benchmark-methodology",
    "contract-first",
    "code-tour",
}

# 2026-12-25 ECC queue-18 batch B: references scanned too.
ECC_QUEUE18_B = {
    "cost-tracking",
    "docs-governance",
    "generating-python-installer",
    "module-regression",
    "opensource-pipeline",
    "prompt-caching-strategy",
}

# 2026-12-25 ECC queue-18 batch C: references scanned too.
ECC_QUEUE18_C = {
    "rules-distill",
    "skill-comply",
    "skill-stocktake",
    "token-budget-advisor",
    "web-perimeter-owasp-2025-audit",
}

HOST_REFS = re.compile(
    r"/setup-matt-pocock|scripts/[\w.-]+\.sh|PostToolUse|argument-hint|"
    r"disable-model-invocation|~/\.claude|throng|mise --|cdn\.|Mermaid|"
    r"human partner|using-superpowers|\.superpowers/|Claude Code|Codex"
)


@pytest.mark.parametrize("name,license_", sorted(EXTRACTED.items()))
def test_extracted_skill_inspects_clean(name, license_):
    from src.gateway.skill_packages import inspect_path

    summary = inspect_path(str(SKILLS_DIR / name))
    assert summary["name"] == name
    assert summary["license"] == license_
    assert summary["source_tier"] == "third_party"
    assert summary["entrypoints"] == []
    assert summary["permissions"]["allowed_tools"] == []
    assert summary["permissions"]["capabilities"] == []


@pytest.mark.parametrize("name", sorted(EXTRACTED))
def test_extracted_skill_md_only_within_budget(name):
    pkg = SKILLS_DIR / name
    files = [p for p in pkg.rglob("*") if p.is_file()]
    assert files, name
    assert all(p.suffix == ".md" for p in files), files
    text = (pkg / "SKILL.md").read_text(encoding="utf-8")
    assert len(text) <= 8000, (name, len(text))
    assert not HOST_REFS.search(text), name
    if name in SUPERPOWERS or name in ECC_20261225_B or name in HACKER_20261225 or name in ECC_QUEUE18_A or name in ECC_QUEUE18_B or name in ECC_QUEUE18_C:  # references scanned too
        for ref in files:
            assert not HOST_REFS.search(ref.read_text(encoding="utf-8")), ref
    # Pinned provenance in frontmatter.
    assert re.search(r"upstream_commit: [0-9a-f]{40}", text), name


def test_notice_registers_every_extracted_skill():
    notice = (SKILLS_DIR / "NOTICE.md").read_text(encoding="utf-8")
    for name in EXTRACTED:
        assert f"| {name} |" in notice, name
    assert notice.count("MIT ©") >= 115
    assert "CC0-1.0" in notice
