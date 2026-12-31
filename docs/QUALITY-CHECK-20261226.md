# QUALITY-CHECK 20261226

Scope: quality residual faces around TS cores — employee-quality /
eval-report contract envelopes, takeover identity facts, evaluation
adapter inputs/metrics/markdown, employee-quality ledger ids/verdict
decode. routing_quality already covered (router-check c); TS cores keep
all quality judgement. New sole authority `src/common/quality_value.py`.

Defects fixed (probe-proved, guard red 6 -> green 6):
1. Container space_id str()-ified, repr (sensitive fields) became
   envelope space; garbage space now fail-closed, blank still global.
2. Unhashable method crashed raw; container method/params repr-rode
   errors. Now judged, generic refusal.
3. unwrap_response non-mapping / error-string crashed; container
   error name/message repr-rode; refusal params list crashed.
   Now judged error parts, garbage params read {}.
4. Sidecar outcome missing/non-mapping crashed KeyError; now typed
   unavailable. Request space garbage no longer repr.
5. Takeover container previous-assignee name matched its own repr;
   non-mapping detail crashed into error fact. Now identity text only.
6. Eval adapter: results string crashed raw, top_n huge/negative
   reached core, score bool/string accepted, unhashable goal/feedback
   crashed encode, container outcome/feedback_type repr-encoded,
   "false" flags read true. Now judged/bounded/identity-encoded.
7. Falsy injected evaluator silently widened to global evaluator;
   limit garbage passed through. Now identity check + bounded limit.
8. Metrics NaN/inf/bool rode gauges; markdown newline feedback
   injected lines. Now finite metrics, single-line markdown.
9. Bare-string agent_ids widened ledger match to single characters;
   container ids repr-matched; unbounded IN clause. Now one id,
   judged/deduped/capped 100.
10. Tampered verdict (missing keys, string counts, notes string,
    present="false", inf last_task) crashed raw / char-split notes.
    Now judged decode; TS decimal-string rates/attempts accepted.

Validation: guard 6 passed; regression employee-quality + eval-report
+ ai eval-report 24 passed total (--noconftest high-load labelled,
CI terminal authoritative); ruff F,E9 clean.
Residual: stored bad rows not rewritten (deletion needs Hughes);
attempt/stamp typed-fact conversion replay semantics unchanged.
