---
name: algolia-index-configuration
description: "Configure or audit Algolia index settings and relevance: searchable attributes, faceting, ranking, replicas, rules, synonyms, and typo tolerance."
license: MIT
source_tier: third_party
category: data
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "algolia/skills"
  upstream_commit: 476d5c32dd249940ab7a7ded3330d9cfb0199ac3
  upstream_path: skills/algolia-index-configuration/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Review/design first; live settings writes, A/B launches, account changes, and spend Hughes-approved via connect-apps/vault; no invented relevance results.

# Algolia Index Configuration

Use this skill when changing how Algolia ranks, filters, facets, merchandises, or sorts results. Relevance configuration should reflect the business outcome and the user's decision path.

## Customer-Facing Standard

- Capture the current settings or assumptions before recommending changes.
- Tie every setting change to a business goal and representative query set.
- Use public `academy.algolia.com` for learning alignment and public `algolia.com/doc` for current implementation guidance when source-backed context is needed.
- When an Academy metadata reference pack is available, use only its `title`, `url`, `course`, `module`, `learning_objectives`, and `updated_at` fields for structure. If it is stale or no match exists, fall back to live Academy/docs lookup. Do not treat cached metadata as course content or implementation authority.
- Do not require custom Academy/docs access; use customer-provided sources only as optional context.
- When live Algolia data, analytics, index inspection, settings changes, or account actions are needed, use Algolia MCP, the Algolia CLI, or official Algolia skills for the live operation, then apply this skill to interpret results and validate the customer-ready implementation path.
- Produce settings, expected tradeoffs, rollback notes, and validation queries.
- Produce a settings decision record that distinguishes deterministic constraints, ranking preferences, and query-specific merchandising.

## Official Companion Skills

- Use official `algolia-cli` for live settings, rules, synonyms, replicas, backups, or configuration changes.
- Use official `algolia-mcp` for live search behavior, analytics, top searches, no-result queries, click positions, and recommendation evidence.
- Use official A/B testing guidance or tools when an experiment is in scope; keep this skill focused on hypothesis, evidence, decision criteria, and rollback.
- Use this skill after the official tool call to explain tradeoffs, test queries, rollback expectations, and customer-facing validation criteria.

## Source-Of-Truth Rules

- Do not change or recommend live settings without first capturing the current settings or stating that the plan is provisional.
- Use official `algolia-cli` for settings, rules, synonyms, replicas, and backups; use this skill to design and explain the change.
- Verify current docs or official skill guidance before relying on feature behavior such as replicas, virtual replicas, rules, optional filters, or A/B testing.

## Workflow

1. Read `references/configuration-guide.md` before editing settings.
2. Capture current settings before modifying an existing index.
3. Ask what good results mean for the use case: exactness, availability, popularity, margin, recency, location, personalization, editorial priority, or diversity.
4. Classify each relevance lever: deterministic filter, textual match priority, tie-breaker, optional preference, query-specific rule, or explicit sort.
5. Make the smallest coherent settings change and describe expected tradeoffs.
6. Validate with representative queries, facet/filter combinations, query rules, sorts, and no-result cases.
7. For material changes, write the hypothesis, baseline, success metric, experiment decision rule, and rollback trigger before launch.

## Questions To Ask

- Which queries or browse pages are most valuable or currently broken?
- Which attributes should match first, and which should only help recall?
- Which business metrics should break textual ties?
- Which filters must be available to users, and which filters are applied silently?
- Do sort orders need replicas, and are those sort orders allowed to weaken relevance?
- Are synonyms and rules global, seasonal, category-specific, or campaign-specific?
- Which constraints are non-negotiable filters, and which are preferences that can rank lower but still return results?
- Which terms need typo protection or exact treatment, such as SKUs, part numbers, acronyms, postal codes, or regulated names?

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
