# RESEARCH-CHECK 20261226

Scope: web/deep research query, toggle, provider selection and
payload, source/report shapes. Evidence-chain shapes stay in
`evidence_value` (text/bounds delegated); orchestration judgement
stays in the TS deep-research core.

New sole shape authority: `src/common/research_value.py`.
Also restores evidence-check `f7ea6ae61`, which a later CAS had
overwritten out of integration ancestry (cherry-picked `85f8bcb02`).

Defects fixed (probe-proven):
1. Non-string query crashed `is_time_sensitive`/`decompose`, and
   list query/phrase was str()-ified into an outbound search
   phrase. Now string-only judged, garbage reads empty.
2. Stored toggle `"false"` read as enabled and
   `set_research_enabled("false")` turned research ON. Now only
   explicit true/false shapes count. Timeout env inf/1e9 rode
   unbounded; now finite clamped 2..60s.
3. Bare-string providers split per character (`github` -> g,i,t…),
   disclosure listed single letters, list entry crashed, garbage
   provider registration crashed or stored non-callables. Now bare
   string is one provider, deduped/capped at 8, callable-only.
4. HN/GitHub non-dict payload or row crashed; repr title/url/stars
   rode into sources. Now shape-guarded, http(s)-host URLs only,
   honest empty on garbage.
5. `search` violated never-raises: garbage provider items crashed
   dedupe, limit/timeout garbage rode to providers, provider list
   unbounded. Now limit/timeout judged, items judged/capped,
   dict rows judged like SourceItems.
6. Deep research: bare-string sub_questions split per character,
   list items repr'd, repr/`javascript:` source URLs accepted,
   `live="false"` read live, injected sources unbounded (500),
   garbage report crashed `format_report`. Now judged/capped
   (50 sources), live only true True, report shapes cleaned.

Residuals: stored bad settings rows are read-judged, not rewritten;
provider response bodies still read whole in `http_get` (existing
shape, separate batch). Unverified: CI terminal, full conftest,
resident old tree, real provider network.
