# Overflow

1. Identify the implementation surface: indexing, relevance configuration, Search UI, Autocomplete, events, analytics, recommendations, personalization, merchandising, migration, or QA.
2. Ask only the questions that block a responsible first design. Do not ask every checklist item at once.
3. If the user wants you to proceed without answers, state the assumptions and choose reversible defaults.
4. If the customer does not have a dedicated development or Algolia team, produce a practical handoff plan before implementation: what can be decided now, what access is needed, what likely requires developer help, and the safest first milestone.
5. Load **every** in-scope companion skill (usually several, per the lifecycle map above), in phase order, and apply each — do not stop at the first match:
   - `$algolia-search-implementation` for net-new builds, as the checkpoint checklist that spans the phases below.
   - `$algolia-data-modeling` for records, indices, replicas, ETL, and record identity.
   - `$algolia-index-configuration` for relevance, ranking, facets, synonyms, rules, and replicas.
   - `$algolia-events-insights` for click, conversion, view, and Add-to-Cart events.
   - `$algolia-ui-libraries` for choosing the current UI library and docs path before UI implementation.
   - `$algolia-instantsearch-ui` for search results pages and browse/category experiences.
   - `$algolia-autocomplete` for query suggestions and typeahead experiences.
   - `$algolia-release-qa` for launch checks, diagnostics, and regressions.

## Context Questions

Read `references/discovery-question-bank.md` when the task is ambiguous or customer-facing. Select 3-7 questions from the relevant section, then proceed with explicit assumptions.

Prefer questions that uncover:

- Business outcomes: revenue, conversion, deflection, content discovery, operational efficiency.
- Users and journeys: searchers, merchandisers, developers, support agents, admins.
- Content and data: product, article, location, user-generated, B2B catalog, secured content.
- Ranking intent: exact match, popularity, margin, availability, freshness, geo, personalization, business priority.
- UX shape: search page, category browse, federated search, autocomplete, filters, sort-by, recommendations.
- Measurement: events available, conversion definitions, analytics ownership, A/B testing appetite.
- Governance: environments, index naming, access controls, rollout plan, rollback plan.

## Academy And Customer Education Alignment

When source-backed guidance is needed, search public Academy sources for relevant learning objectives and public Algolia docs for implementation details. Classify the request by maturity level: beginner implementation, production readiness, optimization, or AI readiness. Also classify the use case: ecommerce search, content search, B2B catalog, support knowledge base, marketplace, or AI shopping assistant.

## Start Prompt

When the user is unsure where to begin, offer this prompt:

```text
Use the Algolia Discovery Planning skill to help me choose the right implementation path. Ask me only the questions needed to understand my goal, data, search UI, events, and launch risk. Assume I may not know which technical details matter yet. Then recommend the next Algolia skill, the smallest useful first milestone, and the validation artifact I should create.
```

## Maturity Behavior

- Beginner implementation: identify the simplest correct first milestone and the minimum source material needed.
- Production readiness: identify launch blockers, owners, rollback needs, and validation artifacts.
- Optimization: identify baseline metrics, representative query sets, and controlled improvement paths.
- AI readiness: identify whether data, events, permissions, and relevance evaluation are strong enough for NeuralSearch, Agent Studio, or AI assistants.

## Output Contract

When discovery is needed, produce:

- Known facts.
- Open questions that materially change the design.
- Assumptions you will use if the user wants you to continue.
- Recommended next skill or implementation step.
- Customer handoff notes when the team needs help from a platform owner, developer, analytics owner, or implementation vendor.
- Evidence needed before implementation, such as sample records, settings export, analytics screenshots, event payloads, or code access.

Keep the response short enough that the user can answer. The point is momentum with fewer hidden traps.
