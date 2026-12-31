# Dashboard check 2026-12-27

Scope: cockpit presentation residual faces —
`src/gateway/dashboard.py` (provider info, read scope, recent
activity, session detail, timeseries facts) and verdict
refill in `src/dual_engine/dashboard_analytics.py`.
Aggregation judgement stays in the TS core
(`dashboard-analytics.ts`); audit-stats presentation stays in
`audit_value`; duckdb analytics was judged by
analytics-check. Those were not redone. Probes ran in temp
dirs only and proved every defect below before the fix.

## Defects probe-proven and fixed

Judgement sole authority `src/common/dashboard_value.py`
(scope principals delegate to `audit_value.stats_principals`,
epochs to `retention_value`, secret text to `redaction`):

1. Provider containers/secrets rode into the summary:
   container type/model/name, extra secret keys verbatim,
   `simulated="false"` read simulated. Now allowlisted judged
   presentation only (type/mode/simulated/source/real/model/
   name/error), simulated only on exact True, real only on
   judged mode "real".
2. Fake root view + scope widening: `is_root="false"` read
   `root_view=True`; bare-string principals split into
   characters in activity/sessions (member view widened to
   single-letter accounts, session owner misattributed);
   container mode/principals rode raw. Now exact-True root,
   bare string is ONE principal, garbage scope reads
   self/empty fail-closed (never "all").
3. Activity garbage: string limit crashed, negative limit
   returned rows, huge limit requested a 50-billion-row
   window, non-dict rows crashed, unhashable event_type
   crashed, container outcome/principal and 5000-char
   correlation rode raw. Now judged limit 1..100, rows
   skipped/cleaned, fields token/epoch or None.
4. Session detail garbage: bare-string ids split into
   one-letter sessions, container id crashed unhashable.
   Now one id, container ids dropped, owners/turns judged,
   candidate keys bounded exact text.
5. Timeseries garbage: container/NaN/inf timestamps crashed
   `float()`/`localtime`, container outcome str()-ified
   toward IPC, garbage actual count trusted. Now garbage
   reads bucket -1, outcome token or empty, actual judged
   or honestly the sample; empty scope queries nothing.
6. Tampered TS verdicts trusted verbatim: days 99999/-3,
   garbage buckets, `truncated="false"`, bucket
   allowed>total / negative / secret keys, sampled/actual
   mismatch, breakdown container item type, negative
   excluded noise, astronomical totals, items as string
   crashed. Now exact shapes + staged-fact reconciliation
   (bucket count, allowed+denied<=total, sums<=sampled,
   sampled/actual/truncated exact, breakdown descending,
   counts decimal 0..1e12), garbage refuses neutrally —
   no chart fabricated.
7. Envelope/unwrap/fact/transport echo: container space
   repr became the envelope Space, non-dict response
   crashed, container error name/message echoed, evil
   `__bool__`/`__str__` hooks ran in typed facts, 200k-char
   fact payload crossed IPC, transport exception text
   (secret) rode the unavailable error, malformed sidecar
   outcome crashed KeyError. Now exact judged shapes,
   bounded facts, type-name-only errors, malformed outcome
   fails closed typed. Dashboard logs likewise carry
   exception type names only. Tampered start epoch reads
   uptime 0 instead of crashing the summary.

## Verification

Guard `tests/test_dashboard_check_guard.py` red 7 -> green 7.
Narrow regression guard + dashboard api/analytics/dual +
stats/analytics guards: 29 passed / 17 errors, the errors
being the `auth_headers` conftest fixture under
`--noconftest` (high load labelled; CI terminal is the
arbiter). Ruff F,E9 clean.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion; needs backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/provider.
