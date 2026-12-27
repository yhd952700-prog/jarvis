---
name: algolia-discovery-planning
description: "START HERE for any non-trivial Algolia work — building, adding, migrating, redesigning, auditing, or configuring search, browse, autocomplete, indexing, relevance, recommendations, personalization, merchandising, events, or analytics. Invoke this FIRST even when the task already seems scoped or the user names one specific feature: its job is to map the request to the full Algolia implementation lifecycle and load every companion skill each in-scope phase needs (algolia-search-implementation, algolia-data-modeling, algolia-index-configuration, algolia-ui-libraries, algolia-instantsearch-ui, algolia-autocomplete, algolia-events-insights, algolia-neuralsearch, algolia-agent-studio, algolia-release-qa). This skill plans and orchestrates; the focused companion skills and the official Algolia skills execute. EXCEPTION: to audit, review, or health-check an EXISTING implementation, start with algolia-audit instead. Do NOT use for live account inspection or write actions; use algolia-mcp or algolia-cli for those."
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
  upstream_path: skills/algolia-discovery-planning/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Discovery/planning only; no live account changes, spending or external outreach without Hughes approval; do not invent customer data.

# Algolia Discovery Planning

Use this skill before implementation work when the business goal, data shape, UX, event strategy, or success criteria are unclear. The job is to slow down just enough to avoid encoding the wrong search strategy.

## Orchestrate The Whole Library (do this first)

These skills are a **suite that spans the Algolia implementation lifecycle**, not a set of independent tools where one match wins. A request that looks like a single-skill task ("build search", "add autocomplete", "index my data") almost always spans several phases. Before writing code or changing settings:

1. **Map the request to the lifecycle** and mark every phase that is in scope:

   | Phase | Load this skill | Typical trigger |
   | --- | --- | --- |
   | Run a net-new build end to end | `algolia-search-implementation` | greenfield search/browse/ecommerce build; keeps checkpoints, signposts, and deferrals explicit |
   | Shape the data / records | `algolia-data-modeling` | new index, catalog, variants, objectID, ETL |
   | Configure relevance | `algolia-index-configuration` | searchable attrs, ranking, facets, synonyms, rules, replicas, sort |
   | Choose the UI library | `algolia-ui-libraries` | framework fit, InstantSearch vs Autocomplete, SSR/routing, mobile SDKs, upgrades |
   | Build the results/browse UI | `algolia-instantsearch-ui` | search results page, filters, category/browse |
   | Build typeahead | `algolia-autocomplete` | query suggestions, autocomplete panel |
   | Instrument behavior | `algolia-events-insights` | click/view/add-to-cart/conversion, personalization, Recommend, A/B |
   | Pre-launch check | `algolia-release-qa` | before shipping or after a risky change |
   | AI / conversational | `algolia-agent-studio`, `algolia-neuralsearch` | agents, RAG, semantic/neural retrieval |

2. **State the phase plan** to the user: which phases apply, which skill owns each, and the order (a greenfield build usually runs data-modeling → index-configuration → instantsearch-ui / autocomplete → events-insights → release-qa).

3. **Load each in-scope skill via the Skill tool for its phase, and actually apply its guidance.** Do not skip a phase silently, and do not substitute your own knowledge for a skill that applies. If you deliberately skip a phase, say so and why.

4. **Never claim a skill informed the work unless it was opened.** Report which skills ran and what each changed.

This is the default behavior for any multi-phase task. Only collapse to a single focused skill for a genuinely narrow, single-phase ask (e.g. "rename one facet label").

## Customer-Facing Standard

- Ask only the questions needed to choose a responsible next step.
- State assumptions plainly when proceeding with incomplete context.
- Use public `academy.algolia.com` for learning alignment and public `algolia.com/doc` for current implementation guidance when source-backed context is needed.
- When an Academy metadata reference pack is available, use only its `title`, `url`, `course`, `module`, `learning_objectives`, and `updated_at` fields for structure. If it is stale or no match exists, fall back to live Academy/docs lookup. Do not treat cached metadata as course content or implementation authority.
- Do not require custom Academy/docs access; use customer-provided sources only as optional context.
- When live Algolia data, analytics, index inspection, settings changes, or account actions are needed, use Algolia MCP, the Algolia CLI, or official Algolia skills for the live operation, then apply this skill to interpret results and validate the customer-ready implementation path.
- Produce a concrete next step, owner handoff, and validation artifact.

## Official Companion Skills

- Use official `algolia-mcp` when discovery needs live search, analytics, recommendations, or index discovery.
- Use official `algolia-cli` when discovery identifies records, settings, rules, synonyms, keys, backups, or index operations.
- Use official `algobot-cli` for Agent Studio, RAG, conversational AI, and agent configuration paths.
- Use official `instantsearch` for production InstantSearch or Autocomplete implementation paths.

## Source-Of-Truth Rules

- Do not answer account-specific questions from memory. Use MCP, CLI, dashboard exports, customer-provided screenshots, or sample files when live evidence is needed.
- Do not recommend a product capability, package, command, or API shape without checking the official skill or current public docs when it affects implementation.
- If evidence is unavailable, label the recommendation as provisional and name the exact artifact needed to confirm it.

## Workflow

Continued in [references/overflow.md](references/overflow.md).
