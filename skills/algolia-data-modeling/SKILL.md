---
name: algolia-data-modeling
description: "Algolia data modeling and indexing guidance. Use before or alongside indexing records or building Algolia search UI for net-new search, browse, autocomplete, ecommerce, personalization, Dynamic Re-Ranking, recommendations, or analytics-aware implementations. Also use to audit or review an EXISTING implementation's record shape and data contract. Makes record shape, objectID, display fields, facets, ranking fields, and event attribution explicit decisions. Use for records, variants, SKUs, indices, replicas, searchable and faceting attributes, denormalization, merchandising fields, timestamps, inventory, event attribution, indexing pipelines, partial updates, secured data, multi-language or multi-region strategies, and migrations. Do NOT use for live imports, exports, record mutations, settings changes, or account actions; use algolia-cli or algolia-mcp. Do NOT use for frontend UI implementation; use algolia-instantsearch-ui, algolia-autocomplete, algolia-ui-libraries, or the official instantsearch skill."
version: 1.0.0
author: Algolia
license: MIT
source_tier: third_party
category: data
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "algolia/skills"
  upstream_commit: 476d5c32dd249940ab7a7ded3330d9cfb0199ac3
  upstream_path: skills/algolia-data-modeling/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Planning/modeling only by default; live index writes, account/API-key use via connect-apps/vault authority, Hughes-approved; only Hughes-authorized data, Space isolation explicit.

# Algolia Data Modeling

Use this skill to shape the data before code writes records to Algolia. Good relevance usually starts with records that match the user journey, not the source database schema.

## Customer-Facing Standard

- Ask for sample records and edge cases before making record-shape claims.
- State assumptions plainly when source data is missing.
- Use public `academy.algolia.com` for learning alignment and public `algolia.com/doc` for current implementation guidance when source-backed context is needed.
- When an Academy metadata reference pack is available, use only its `title`, `url`, `course`, `module`, `learning_objectives`, and `updated_at` fields for structure. If it is stale or no match exists, fall back to live Academy/docs lookup. Do not treat cached metadata as course content or implementation authority.
- Do not require custom Academy/docs access; use customer-provided sources only as optional context.
- When live Algolia data, analytics, index inspection, settings changes, or account actions are needed, use Algolia MCP, the Algolia CLI, or official Algolia skills for the live operation, then apply this skill to interpret results and validate the customer-ready implementation path.
- Produce an indexing contract, validation queries, owner handoff, and reindex/update path.
- For ecommerce catalogs, explicitly choose between variant-level, variation-group-level, and product-level record models before discussing merchandising or UI behavior.

## Official Companion Skills

- Use official `algolia-mcp` or `algolia-cli` when live sample records, existing index shape, object counts, imports, or exports need to be inspected.
- Use this skill after the official tool call to turn findings into a customer-facing indexing contract, variant strategy, and validation plan.

## Source-Of-Truth Rules

- Do not infer a final record model from database tables alone. Require sample records, UI expectations, event needs, and update ownership.
- Do not prescribe exact Algolia settings, API commands, or migration steps without routing live operations through official `algolia-cli`, `algolia-mcp`, or current docs.
- Treat any schema without stable IDs, variant ownership, timestamp ownership, inventory strategy, and event identifiers as provisional.
- Before indexing records or starting UI implementation, create or update an index contract when practical. If the user needs a quick prototype, proceed with a minimal provisional contract and list the assumptions to revisit.
- Do not treat merchandising rules as a substitute for missing merchandising data. Newness, sale status, brand ownership, inventory, best-seller status, margin, and popularity must be explicit fields or documented upstream computations.

## Index Contract Decision Point

Before indexing or UI work, create `algolia/index-contract.md` or an equivalent artifact when practical. If you proceed without a complete contract, call out which decisions are provisional:

- Index names.
- Record model: variant-level, variation-group-level, product-level, or non-commerce equivalent.
- Record granularity.
- `objectID` strategy.
- Searchable attributes.
- Displayed attributes.
- Faceting attributes.
- Ranking signals.
- Ranking metric grain, order, direction, precision, and bucket logic.
- Merchandising fields.
- Inventory fields.
- Event attribution fields.
- Update owner and cadence.
- Validation queries.

For demos and prototypes, produce a one-paragraph data contract, three validation queries, and explicit deferred production concerns.

## Workflow

1. Read `references/data-modeling-guide.md` before making data-shape decisions.
2. Read `references/example-output.md` when producing a customer-facing indexing contract or showing what good output looks like.
3. Ask for context if record granularity, business goal, or filtering requirements are unknown.
4. Design the index contract first: index names, environments, objectID strategy, record shape, searchable attributes, faceting attributes, ranking signals, and update ownership.
5. Choose the variant strategy before writing code: product record, variant record, grouped variants, or separate records by locale, region, tenant, channel, price list, or permission set.
6. Run a merchandising data-gap check before indexing: schema clarity, timestamps/newness, promo attributes, inventory buckets, best-seller buckets, margin/popularity metrics, metric precision, and upstream ownership.
7. Prefer denormalized, search-ready records. Avoid forcing the UI to join or infer critical ranking/filtering fields at query time.
8. Design custom ranking inputs as business tie-breakers, not raw database dumps. Decide which metrics matter first, whether higher or lower is better, and whether values should be rounded or bucketed so later ranking attributes can still influence ties.
9. Include a migration and reindexing plan when changing objectIDs, record granularity, or settings that affect relevance.
10. Teach business users that many merchandising issues are data readiness issues first. Rules and boosts cannot reliably promote new, sale, own-brand, high-inventory, high-margin, popular, or best-selling products if those concepts are not represented in the indexed records.

## Questions To Ask

Ask the smallest useful subset:

Continued in [references/overflow.md](references/overflow.md).
