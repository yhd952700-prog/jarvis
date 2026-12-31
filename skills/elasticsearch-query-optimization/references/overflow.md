# Overflow

When exact-match `term`/`terms`/`range`/`match` on a keyword (or other non-scoring intent) clauses sit in `must`
   alongside a full-text `match` that should drive relevance:
   - Move exact-match clauses into `bool.filter` (or a `filter` array entry).
   - Keep only clauses that must affect `_score` in `bool.must` (typically the full-text `match`).

   **Why:** filter context skips scoring and participates in the filter/bitset cache on repeated queries. **Semantics:**
   the same documents match; only scoring and performance change — state this explicitly.

   Example rewrite pattern:

   ```json
   {
     "query": {
       "bool": {
         "filter": [{ "term": { "status": "active" } }, { "term": { "tenant_id": "acme" } }],
         "must": [{ "match": { "description": "wireless keyboard" } }]
       }
     }
   }
   ```

   ### 4b. Eliminate leading wildcards

   When the profile shows `WildcardQuery` with `description` like `message:*timeout*` and high `next_doc` time, the
   leading `*` prevents index lookup. Choose a fix based on mapping and user intent (substring vs prefix vs exact):

   | Intent                       | Preferred rewrite                                                |
   | ---------------------------- | ---------------------------------------------------------------- |
   | Full-text substring in logs  | `match` or `match_phrase` on the analyzed `message` `text` field |
   | Literal substring on keyword | `wildcard`-typed field, or reindex with ngram analyzer           |
   | Prefix only (`timeout*`)     | `prefix` query on `keyword`, or edge ngram at index time         |

   Also move any non-scoring exact match (for example `{ "match": { "service": "checkout" } }` on a keyword) into
   `filter` — use `term` on the keyword field when the mapping confirms it.

   Example rewrite pattern:

   ```json
   {
     "query": {
       "bool": {
         "filter": [{ "term": { "service.keyword": "checkout" } }],
         "must": [{ "match": { "message": "timeout" } }]
       }
     }
   }
   ```

   Adjust field names (`service` vs `service.keyword`) to match the mapping from step 3.

   ### 4c. Optional — validate rewrite before profiling

   When semantics are uncertain (for example changing `wildcard` to `match` may include analyzed tokens the wildcard
   excluded), call `POST /{index}/_validate/query?explain=true` with the rewritten query and read the explanation for
   obvious mismatches.

   **Decision:** pick the smallest rewrite that addresses the profiled cost. **Data needed:** rewritten Query DSL body.

5. **Re-profile the rewritten query and compare.** Call `POST /{index}/_search` again with `"profile": true` and the
   rewritten query. Compare `took` and the top profile collector to the baseline from step 2.

   **Decision:** report success only when the dominant collector changed or `time_in_nanos` dropped materially. If the
   profile still shows a leading wildcard or scored filters, iterate — do not declare victory from `took` alone without
   profile confirmation.

   **Data needed:** before/after profile summaries (top collector `type`, `description`, `time_in_nanos`).

6. **Report findings in this order.**
   1. **Root cause** — quote the profile (for example "`WildcardQuery` `message:*timeout*` ≈ 3.8s, mostly `next_doc`").
   2. **Rewrite** — show the optimized bool structure with filter vs must separation.
   3. **Mapping notes** — keyword vs text confirmations from `GET /{index}/_mapping`.
   4. **Measured improvement** — before/after profile or `took` from step 5.
   5. **Semantic caveat** — only if the rewrite could change which documents match (for example `match` vs substring
      `wildcard`).

## Guidelines

- **Profile first.** If the user supplies a profile summary, use it — but still recommend re-profiling after changes.
- **Filter is for equality, must is for relevance.** Status, tenant ID, service name, and time ranges rarely belong in
  `must` when a text query drives ranking.
- **Leading wildcards are almost never the right fix for log search.** Prefer analyzed `match`/`match_phrase`; reserve
  `wildcard` for suffix patterns (`timeout*`) on keyword or `wildcard`-typed fields.
- **Do not conflate slow with wrong.** A slow query can return correct results; optimization preserves the result set
  unless you explicitly warn about a semantic trade-off.
- **Deep reference:** profile collector types, filter-cache behavior, and wildcard alternatives —
  [references/query-optimization-reference.md](references/query-optimization-reference.md).

## Examples

### Unscored terms in `must`

**Input:** `bool.must` contains `term` on `status`, `term` on `tenant_id`, and `match` on `description`.

**Diagnosis:** profile shows scored `TermQuery` collectors alongside `MatchQuery`; exact filters do not need scoring.

**Fix:** move both `term` clauses to `filter`; keep `match` in `must`. Confirm `status` and `tenant_id` are `keyword`.

### Leading wildcard dominates latency

**Input:** `wildcard` `message:*timeout*` plus `match` on `service` in `must`. Profile: `WildcardQuery` ~3.8s.

**Diagnosis:** leading `*` forces term enumeration; not an index/shard problem.

**Fix:** `match` on analyzed `message`; move service to `filter` as `term` on keyword. Re-profile — expect
`WildcardQuery` to disappear or shrink to negligible time.
