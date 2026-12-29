# METRICS-CHECK 20261227 (residual b)

Scope: metrics residual surfaces not covered by metrics-check
20261226 (observability/metrics + reliability/metrics),
provider-check c (providers_metrics), observability_value
(models/store/http_latency/api_usage), TS-judged system_metrics /
usage_spend / task_dimensions / agreement / evaluation numeric
cores: `src/common/metrics_registry.py` assignee/row shapes,
`src/gateway/metrics_counters.py` snapshot state,
`src/evaluation/metrics.py` text-metric inputs + MetricResult.
Probe first, defects reproduced before fixing.

## Defects (probe-verified)

1. Assignee container id rode into output: `_assignee_id` str()-ified
   `{"token": ...}` / list ids into employee-load and dimension
   results (secret riding + unbounded cardinality). Judged label,
   garbage folds to `unassigned`; non-dict task likewise.
2. `compute_metrics` garbage containers crashed or iterated wrong:
   bare-string/dict/None tasks/events raised AttributeError deep in
   TS fact extraction (or char/key iteration). List/tuple of dict
   rows only now, neutral ValueError before any judgement;
   non-dict rows drop. Same gate on `scenario_defaults` /
   `task_dimension_aggregate`.
3. Tampered process counters crashed the snapshot: string/dict/NaN
   counter state raised TypeError in `approval_decision_counts`
   (the /v1/metrics surface). Counter state judged real
   non-negative int, garbage reads 0, increments recover.
4. Text metrics crashed on garbage input: container/None reference,
   hypothesis or text raised AttributeError in BLEU/ROUGE/METEOR/
   toxicity/bias/harmful; bias `groups="men"` char-split into
   single-letter groups, container group items / non-iterable
   groups raised TypeError. Real text only (garbage reads empty,
   score 0.0), bare-string group is one group, garbage group items
   drop. BLEU weights must be list/tuple.
5. `MetricResult` garbage fields: container name rode into repr,
   string value crashed repr formatting, NaN confidence/sample
   shapes stored raw. Fields judged in `__post_init__` (label,
   finite value, clamped confidence, counter sample size, dict-only
   details/metadata, real category), repr always safe.

Judgement extended in the existing sole authority
`src/common/metrics_value.py` (text/groups/rows/counter/mapping/
finite); no second metrics store, TS judgement cores untouched.

Residual: stored bad rows not rewritten (Hughes deletion approval);
CI terminal / full conftest / resident old tree / Windows real
machine unverified. Local tools venv lacks sacrebleu/rouge-score,
so 4 text-metric OSS tests fail on dependency absence (pre-existing
environment, CI terminal decides).

## Residual c (metric-check-c, same day)

Scope: dual-engine metric contracts (`agreement_metrics`,
`evaluation_metrics`, `system_metrics_judgement`)
envelope/build/unwrap/transport/sidecar shapes + metrics_value
huge-int/groups; prior batches not redone. Probe first.

1. Container space id str()-ified (`{'token': ...}` secret) into
   the IPC envelope, astronomical length accepted. Judged
   single-token space, garbage reads `global_legacy`.
2. Unhashable method crashed `build_request`, bare-string params
   crashed, secret-named params rode into the request. Judged
   method/params fail-closed, secret keys dropped, no echo.
3. Non-mapping response/error crashed `unwrap_response`;
   container error name/message rode repr into the raised error;
   refusal params stored raw. Judged error parts, refusal params
   cleaned.
4. Transport/sidecar exception raw text echoed (secrets
   included); non-mapping sidecar outcome crashed; container
   space/method/params rode the sidecar call. Type name only,
   malformed outcome fail-closed.
5. `metrics_value._finite` OverflowError on astronomical int
   (duration/count/gauge/rate/audit-health all crashed);
   `groups_or_empty` accepted 100k-char / newline group names.
   Huge int reads garbage; groups judged bounded labels.

Judgement extended in sole authority `src/common/metrics_value.py`
(judged_metric_space/method/params, metric_error_parts),
delegating to `failure_value`; no second copy.

Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion, backup+list+CI-green round); CI terminal / full
conftest / resident old tree / Windows real machine unverified.

## Residual b (metrics-check-b, same day)

Scope: `src/common/system_metrics.py` error-echo faces +
`src/reliability/audit_metrics.py` count bounds; prior batches
(observability/reliability, registry, gateway counters, evaluation
text, dual-engine contracts, providers) not redone. Probe first
(sidecar absent in sparse tree, verdict stubbed for probe/guard).

1. Container interval/pid secret repr echoed in ValueError;
   percent/rss/rss-total garbage repr echoed in
   SystemMetricsUnavailable. Neutral messages, no echo.
2. Sampling exception raw text echoed (secrets included).
   Type name only, chained as cause.
3. Tampered verdict container action repr echoed in
   `_unexpected`. Judged label via metrics_value.
4. Astronomical audit failure/total counts (10**400) crashed
   delta float conversion with OverflowError, reading false
   evidence-missing. Judged bound [0, 10**15] via
   `metrics_value.audit_count_or_none`; garbage reads
   store_error:ValueError, stored rows untouched.

Judgement extended in sole authority `src/common/metrics_value.py`
(audit_count_or_none, verdict_action_label); TS cores untouched.

Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion, backup+list+CI-green round); CI terminal / full
conftest / resident old tree / real sidecar / Windows unverified.

## Residual d (metrics-check-d, same day)

Scope: verdict backfill faces of the three metric contracts
(agreement/evaluation/system consumers); envelope a/b/c,
registry, counters, text, system error-echo and audit counts
not redone. Probe first (fake client, temp only).

1. Agreement value verdict float()-ed raw: "0.5"/999/NaN/True
   accepted as kappa, container/non-dict crashed raw, extra
   secret keys rode. Judged exact {value} finite, kappa
   [-1, 1], alpha <= 1.
2. Majority vote code 999 IndexError, code -5 fake None,
   True/"0" code and confidence 2/inf/"0.5" accepted.
   Judged code -1 (confidence 0) or a real label index,
   confidence finite [0, 1].
3. Evaluation value 999/"0.5"/NaN accepted as pass@k;
   precision/recall/f1 out-of-range or string crashed raw.
   Judged exact shapes, each finite [0, 1].
4. System clamped="false"/1 read clamped (50% became 100),
   clamped inconsistent with the number accepted, raise
   source container secret echoed, non-dict verdict
   AttributeError. Judged per-phase exact action/keys,
   clamped exact bool consistent with >100, rss_total
   value_text bounded percent consistent with rss>=total,
   raise source bounded label never echoed.

Judgement extended in sole authority
`src/common/metrics_value.py`
(metric_value/majority/prf/system verdict_or_none);
TS cores untouched.

Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion, backup+list+CI-green round); CI terminal /
full conftest / resident old tree / Windows unverified.

## Residual e (2026-12-27): core exact/secret/bounded

Prior batches (observability/reliability, registry/counters/text,
system error-echo/audit counts, verdict backfill, bearer) not
redone. Probe first (temp only), all hit:

1. Evil str `strip()` forged a secret-shaped label into the
   exposition; plain secret-shaped and bidi/format labels rode.
   `label` now exact str, length-first, Cc/Cf/Cs rejected,
   secret shape (redaction authority) folds to default;
   evil max_len/default judged.
2. Evil float `__float__` forged 999 duration/count; evil int
   comparisons forged status 9999 and counter 10**20. All
   numeric judgement exact int/float.
3. Evil dict `get` forged audit health; evil list iteration
   forged groups; groups/rows unbounded (100k). Exact
   containers, groups scan capped 1000, rows capped 100000
   (over reads ValueError), secret group items drop.
4. `text_or_empty` accepted evil str and unbounded text;
   `mapping_or_empty` returned a live alias with secret
   values/sensitive keys riding. Exact bounded text (1M);
   mapping is a bounded cleaned copy via experiment
   `bounded_clean`.
5. Evaluation confidence evil float multiplied through hooks;
   both MetricResult shapes now judge via `finite_or_none`
   first. Presentation verdict text exact + bidi/secret reject.

Guard `tests/test_metrics_check_e_20261227.py` red 5 -> green 5;
regression metrics 20261226/20261227/b/c/d + presentation + e
36 passed (`--noconftest`, high load; CI terminal decides);
phase4/fence gateway tests sparse-env `error_types` missing
(pre-existing, not this line); ruff F,E9 clean; tests zero
deletion. Stored bad rows not rewritten/deleted (Hughes
approved deletion, backup+list+CI-green round). Unverified:
CI terminal, full conftest, resident old tree, Windows.

## residual f (metrics-check-f 20261227)

Scope: metrics_value residual exact/secret/consistency shapes
not judged by a-e/presentation-c; probe temp-only first, all hit.
Judgement stays sole authority `src/common/metrics_value.py`.

1. `metric_error_parts` secret/bidi name/message/reason rode
   verbatim (presentation-check-b fixed only presentation), and a
   garbage/secret/container `refused` rode as the message. Every
   text face screened; garbage refused reads neutral bucket.
2. `metric_value_verdict_or_none` garbage bounds crashed
   (`low="x"`), NaN bounds silently widened, evil-float bound
   hooks forged acceptance. Bounds judged exact finite (None
   stays open, krippendorff shape preserved), low>high refused.
3. `majority_verdict_or_none` garbage `label_count` crashed/
   widened (bool/float/10**18); judged exact count <= 1000000;
   empty confidence -0.0 normalized to 0.0.
4. `prf_verdict_or_none` fabricated f1 accepted (p=r=0, f1=1).
   Producer consistency: f1 <= (precision+recall)/2 (binary
   harmonic and macro mean both satisfy), zero p/r forces f1=0.
   Old d fixture synced to true shape (f1=1/3), assertion kept.
5. `system_verdict_or_none` evil-subclass sample label ran
   hash/eq hooks in set membership; rss_total `value_text`
   non-canonical spellings float() accepts ("050", "5_0",
   unicode digits, "-0") rode. Exact str label; canonical
   producer form only (JS String(percent) or "100.0" clamp).
6. Presentation verdict fabricated trend text accepted; core
   emits exactly increasing/decreasing/stable (injected reads
   null). Interval invariants: low=max(0,projected-half) never
   negative/NaN, high never below finite projected, NaN/-inf
   projected clamps low to 0 (2e-6 rounding slack). Old
   presentation fixtures synced trend "up" -> "increasing".
7. `rows_or_raise` returned live caller row aliases (refill
   after judgement); rows are copies. `_presentation_decimal`
   garbage `digits` crashed/widened; judged 1..15.

Guard `tests/test_metrics_check_f_20261227.py` red 7 -> green 7;
regression metrics 20261226/20261227/b/d/e + presentation
a/b/c + f 46 passed (`--noconftest`, high load; CI terminal
decides); ruff F,E9 clean; tests zero deletion (fixtures synced
to producer-true shapes). Stored bad rows not rewritten/deleted
(Hughes approved deletion, backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real sidecar/accounts.

## metric-check residual 2026-12-28

Residual new shapes (metrics a-f + metric-c judged faces not
redone; probe temp-only first, all hit). Judgement stays in
the sole authority `src/common/metrics_value.py`, delegating
principal/path/grant/org authorities, no second copy.
24-house mockery stays on until they mock us as perversely
ruthless; this batch repays: metric label had a second
spelling, split secret rode exposition text.

1. Label shadow identity: namespace/reserved
   (`agent:alice`, `null`, `global_legacy`), Windows device
   stems (`CON`, `con.txt`), ADS (`alice:ads`), encoded
   separator (`alice%3aads`), PUA/unassigned/leading-mark
   glyphs and separator-split secret rode as second label
   series. Now refused; fullwidth folds NFKC to the bare
   identity (identity face only, prose NFC unchanged);
   `llama3:8b`, `/api/users`, `console`, café keep.
2. Text/presentation split secret + shadow glyphs rode
   `text_or_empty`/`presentation_refill_text`; now refused
   (megabyte prose split scan gated on secret-prefix hint);
   `docs/guide: intro` keeps.
3. `-0.0` non-canonical zero preserved on finite/duration/
   count/gauge/rate/verdict faces and presentation decimal
   `"-0"` accepted; now normalized/refused.
4. Groups case/fullwidth shadow duplicates each carried a
   share; shadow-fold dedup keeps first form.
5. `rows_or_raise` shallow copy still aliased nested
   dict/list cells (refill after judgement); exact
   containers copy recursively, bounded, cyclic rows read
   neutral ValueError, never RecursionError.

Guard `tests/test_metric_check_20261228.py` red 5 -> green 5;
narrow regression metric/metrics all batches + dual-engine
three contracts 57 passed (`--noconftest`, high load; CI
terminal decides; evaluation-text rouge 4 red = missing
rouge_score dependency baseline, not this batch); ruff F,E9
clean; premerge script absent from sparse tree, not run;
tests zero deletion. Stored bad rows not rewritten/deleted
(Hughes approved deletion, backup+list+CI-green round).
Deploy note: namespace/reserved/device/encoded metric
labels now fold to the unknown bucket. Unverified: CI
terminal, full conftest, resident old tree, Windows real
machine, real sidecar/accounts.

## metric-check-d residual 2026-12-28

Residual new shapes (metrics a-f + metric-c + metric
20261228 + presentation a-d judged faces not redone; probe
temp-only first, all hit). Judgement stays sole authority
`src/common/metrics_value.py`, namespace stems in the mascot
authority, params cleaning in the report authority, shadow
keys in the retention authority, no second copy. 24-house
mockery stays on until they mock us as perversely ruthless;
this batch repays: tenant namespace label second identity,
labelled value past a long prose prefix, shadow audit key
read healthy, mapping shadow keys rode.

1. Tenant/org/workspace/CJK namespace labels
   (`tenant:alice`, `org:alice`, `租户:alice`,
   `tenant/alice`, `tenant.alice`) rode as second label
   series beside account:/actor: already refused. Stems
   added to the mascot synonym authority; slash/dot
   spellings judge in metrics; `read/docs`, `docs/guide`,
   bare `tenant`/`租户`, prose keep.
2. Labelled/namespace text past 20000 chars rode
   `text_or_empty`/presentation refill verbatim (the full
   judgement is superlinear on megabyte prose, so it was
   gated off). Hint tokens now judge in a local window;
   clean long prose (`bank account explained`,
   `token count 5`) keeps.
3. `audit_health` shadow keys (`【failing】`, `f4iling`,
   `account:failing`, shadow lag key) read healthy/no-lag
   beside the exact key. Shadow key judges as the same
   field, conflict fails closed.
4. `mapping_or_empty` shadow/sensitive keys and labelled
   values (`4uthor`, `bank_account`, nested `ssh_key`,
   `credit score 750` note) rode details/metadata beside
   the params face that already dropped them; cleaned via
   the report params authority, first spelling wins.
5. `presentation_name_or` glued labelled/leet-reserved
   identifiers (`magiclink<value>`, `taxid<digits>`,
   `nu11`, `global_legacy`, dotted segment spellings)
   rode IPC facts as type/module names; now refused.
6. `groups_or_empty` exact-repeat/wrapped garbage prefix
   ate the 1000 scan budget and hid the true group;
   cheap garbage never eats the budget, scan to 1000
   distinct judged groups (bounded examined/judged).
7. Presentation verdict confidence `999`/`nan`/`inf`/
   `-0.1` fabricated scores rode beside the range-checked
   forecast face; confidence is finite 0..1 only.

Guard `tests/test_metric_check_d_20261228.py` red 7 ->
green 7; narrow regression metric/metrics/presentation
all batches + dual-engine contracts 71 passed / 17 red
(sparse sidecar missing + upstream Space-required +
collector/text/transport baseline reds, same class as
presentation-check-d; `--noconftest`, high load; CI
terminal decides), mascot i/h + member m/l 14 passed /
1 red (password-manager upstream secret baseline); ruff
F,E9 clean; premerge script absent from sparse tree, not
run; tests zero deletion. Stored bad rows not
rewritten/deleted (Hughes approved deletion, backup+list+
CI-green round). Deploy note: tenant/org/CJK namespace
metric labels now fold to the unknown bucket, long
labelled text reads empty, mapping sensitive keys drop.
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real sidecar/accounts.
