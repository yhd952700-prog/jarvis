# Dashboard check B 2026-12-27

Scope: dashboard residual exact/secret/unbounded shapes.
The first batch (gateway/dashboard presentation,
dual_engine/dashboard_analytics verdict refill,
`dashboard_value` sole authority) was not redone. Probes
ran in temp dirs only and proved every defect below before
the fix. Judgement stays in `src/common/dashboard_value.py`
(secret shapes delegate to `redaction`).

## Defects probe-proven and fixed

1. Secret-shaped tokens rode verbatim: provider type/source,
   activity principal/correlation, session ids, owners,
   envelope Space and unwrap error name/reason all passed
   `token_or_none` unchecked; surrogate (Cs) text rode in
   tokens/text/breakdown items and would crash strict JSON.
   Now tokens refuse secret shapes, `_unsafe` covers
   Cc/Cf/Cs/Zl/Zp, and exception class names are judged
   dotted identifiers with a segment cap (an
   underscore-mangled secret evades the shape scan).
2. Activity limit garbage crashed (`">=" int vs str/None`),
   astronomical limits read unbounded, and an evil
   event_type subclass `__eq__` hid real rows as
   state_change noise. Now the limit is judged inside
   `activity_rows` and noise matching is exact-str only.
3. Event facts: out-of-axis bucket 9999 and an evil
   bucket_index `get()` fabricated buckets toward IPC. Now
   only an exact dict index is read and only in-axis
   buckets ride, else -1.
4. Verdict reconciliation: breakdown items carried
   secret/surrogate type/outcome and totals smaller than
   items+excluded; timeseries accepted actual<sampled.
   Now secret type/outcome refuses, total must cover
   items+excluded, actual must cover sampled.
5. Adapter inputs rode unjudged: secret string/bytes facts
   crossed IPC, judge_timeseries events/counts and
   judge_breakdown keys crossed raw, build_request
   shallow-copied nested secret/unbounded params. Now
   secret facts read "other", judge inputs are judged
   before IPC (sampled == row count), and params are a
   bounded judged copy (`params_or_none`, node/depth
   budgets, secret/unsafe strings refuse).
6. Sidecar transport ran `exc.message` property hooks
   (exploding with secret text), crashed on a missing
   method, and echoed secret-shaped exception class names.
   Now only the stored message field is read, method must
   be a known exact method, params are judged, and class
   names are judged identifiers.
7. Gateway: summary `failures` rode unjudged and its own
   failure crashed the summary; per-principal audit counts
   summed unjudged (evil-int hooks, astronomical totals);
   garbage mode/principal shapes compared as identity.
   Now failures/counts are judged counts with sampled
   fallback, mode is a judged vocabulary word, and
   principals are judged tokens.

## Verification

Guard `tests/test_dashboard_check_b_guard.py` red 7 ->
green 7. Narrow regression guard + dashboard first batch +
dashboard api/analytics + dual-engine dashboard analytics +
stats guard: 29 passed / 17 errors, the errors being the
`auth_headers` conftest fixture under `--noconftest`
(high-load label; terminal state is CI's). Ruff F,E9 clean.

Residual: stock bad rows are cleaned on read, never
rewritten or deleted here (Hughes approved deletion; needs
backup + list + CI-green round). Unverified: CI terminal
state, full conftest suite, resident old tree, Windows
real machine, real account.
