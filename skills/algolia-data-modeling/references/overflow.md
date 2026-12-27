# Overflow

- Can you share 5 normal records and 5 edge cases, including variants, unavailable items, restricted content, regional differences, or records that often search poorly?
- What entity should a search result represent: product, variant, SKU, article, location, account, or another unit?
- Should variants appear as separate hits, one hit per product, one hit per shared variation such as color, grouped choices inside one hit, or filtered silently by availability, channel, region, account, or permissions?
- What attributes must users search, filter, sort, display, or use for ranking?
- Which attributes must merchandising use to promote or suppress products: new, rating, sales, popularity, margin, on sale, own brand, high inventory, best seller, seasonal, campaign, or editorial priority?
- How does the business define "new", "high inventory", and "best selling" per category, and where are those buckets calculated before indexing?
- Which custom ranking metrics should act first, second, and third when text relevance ties: sales, margin, rating, popularity, freshness, inventory, or editorial priority?
- Are ranking metrics too precise for useful tie-breaking, and should they be rounded or bucketed such as `sales_30d_bucket`, `margin_band`, or `freshness_bucket`?
- Which attributes are stable identifiers versus volatile display or ranking fields?
- What records should be hidden, delayed, or secured by user/account/region/channel?
- How often do records change, and which system owns those changes?
- Does the same content need separate indices for locales, regions, tenants, environments, or user segments?

## Implementation Standards

- Treat `objectID` as a stable contract. Do not derive it from mutable display fields.
- Make variant modeling explicit. Do not accidentally index one source row per SKU if users expect one product result, and do not collapse variants if color, size, availability, price, region, or permissions materially change search behavior.
- Keep record size intentional: include fields needed for retrieval, ranking, faceting, display, analytics context, and event attribution.
- Separate production, staging, and development indices. Do not test destructive indexing against production.
- Use replicas for alternate sort orders and virtual replicas for relevant sorting when appropriate.
- Preserve queryID/objectID/position compatibility for events when shaping UI responses.
- Define a public-response allowlist as part of the record contract: internal ranking inputs (raw or bucketed popularity, sales velocity, margin) exist to rank, not to ship — plan `attributesToRetrieve` (and `unretrievableAttributes` where appropriate) so public responses carry only display and event-attribution fields, and validate with a live query using the public search key.
- Pick ONE effective price attribute and use it consistently for display, sorting, filtering, range facets, and replica settings. Displaying a sale price while sorting or filtering on the base price is a defect users can see (items appear out of order or outside their filter), not a stylistic choice.
- Do not require exact stock counts in Algolia for merchandising unless there is a clear operational reason. Prefer stable buckets or booleans such as `in_stock`, `stock_bucket`, or `high_inventory` so every sale does not force unnecessary reindexing.
- Calculate category-specific freshness, high-inventory, sale, own-brand, and best-seller flags upstream before indexing. Do not expect Algolia rules to infer missing business definitions from incomplete records.
- Explain continuous values versus buckets. Exact sales, margin, inventory, or timestamp values can be useful, but buckets often make merchandising and custom ranking easier to reason about and less noisy.
- Treat custom ranking as ordered tie-breaking after textual relevance. If the first ranking metric is highly precise, later metrics may rarely matter; reduce precision or bucket values when the business expects a second or third metric to participate.
- For ecommerce, preserve the difference between product identity, variation identity, and SKU identity. Use parent IDs and selected-variant fields when the UI must show one family result while events or filters still need variant-level truth.

## Anti-Patterns

- Indexing one row per SKU by default when the shopper expects one product family.
- Collapsing variants when availability, price, permissions, color, size, or event attribution must differ by variant.
- Using exact inventory counts as a merchandising input when buckets would satisfy the business need with fewer updates.
- Promoting "new" products without a reliable timestamp or explicit newness attribute.
- Promoting "best sellers" without a defined time window, category scope, and refresh owner.
- Ranking by raw sales, margin, rating, or popularity without deciding the business order, direction, time window, category scope, and precision.
- Using a highly precise first custom ranking metric that prevents later business metrics from resolving ties.
- Adding display-only or internal fields to searchable text because they are convenient in the source system.
- Designing events after the record contract, causing `objectID`, `index`, `queryID`, or variant aggregation problems later.
- Shipping internal ranking inputs (raw popularity, sales velocity, margin, or their buckets) in public search responses because nothing errored — competitors and scrapers read hit payloads.
- Sorting or filtering on base price while the UI displays sale price (or the reverse) — one effective-price contract, everywhere.

## Pre-Indexing Checkpoints

Before indexing records, state whether these items are ready, provisional, or deferred:

- `objectID` stability.
- Facets used by the UI and their normalization.
- Ranking fields and why they matter.
- Ranking metric precision: raw, rounded, bucketed, or curated.
- Retrievable display fields.
- Public-response allowlist: internal ranking fields excluded from retrievable payloads.
- One effective-price attribute chosen for display, sort, filter, and range facets.
- Image, URL, title, price, availability, or other UI-required fields.
- Event attribution fields.
- Inventory, availability, or permissions fields needed by the UI.
- Update owner and cadence for volatile fields.

## Ecommerce Record Model Strategy

Choose one of these patterns and state the tradeoff:

- Variant-level records: one record represents a specific sellable variation such as a color/size SKU. Use when users search, filter, compare, price, or convert at the variant level; when color/size/availability/image must be exact; or when granular updates matter. Plan grouping or distinct behavior if the UI should show product families.
- Variation-group-level records: one record groups variants that share a key attribute such as color. Use when the UI and merchandising usually operate at a product/color level, but filters and images still need more precision than a master product record.
- Product-level or master-product records: one record represents the base product and contains all variants. Use when merchandising, analytics, and AI behavior should operate at product level and users expect one product result. Document any frontend work needed to show the right variant after filters.
- Locale, region, channel, or account variants: split into separate records or indices when text, price, availability, permissions, or events differ enough to change search behavior.
- Secured variants: never rely on UI hiding alone. Permission-sensitive variants need secured filters, separate indices, or record-level access strategy.

For each model, state the impact on textual relevance, faceting accuracy, merchandising control, AI/personalization behavior, analytics aggregation, update cost, record count, and UI complexity.

## Academy And Customer Education Alignment

When source-backed guidance is needed, search public Academy sources for indexing and data-readiness learning objectives and public Algolia docs for records, objectID, facets, replicas, and current implementation details. Map the customer to beginner implementation, production readiness, optimization, or AI readiness. Use source context to guide decisions and questions; do not paste long course or docs excerpts.

## Maturity Behavior

- Beginner implementation: produce the simplest correct record contract and ask only for sample records, source owner, objectID candidates, required filters, and primary ranking goals.
- Production readiness: add environment naming, update ownership, secured fields, rollback/reindex plan, and validation queries.
- Optimization: add ranking signals, query analytics, replica strategy, and controlled relevance tests.
- AI readiness: validate semantic fields, event attribution fields, permissions, noisy attributes, and whether NeuralSearch or Agent Studio prerequisites are met.

## Deliverables

For design work, return a concise index contract with sample records, record model strategy, merchandising data-gap report, custom ranking metric map, and validation queries. For code work, implement the contract and include the reindex/update path plus validation commands or tests.
