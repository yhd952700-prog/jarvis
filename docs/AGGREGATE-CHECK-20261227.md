# AGGREGATE-CHECK 2026-12-27

Scope: dual-engine evaluation-aggregate contract residual
(envelope/build/unwrap/client/sidecar + judge input/verdict
shapes); outcome aggregate-result, metrics_registry and eval
MetricAggregator already judged, not redone; TS core untouched.

Defects (probe-proven): container space repr (secret included)
and 100k space rode envelope; unhashable method TypeError,
unknown method echoed, bare-string params ValueError, secret
params rode, huge space rode; unwrap non-mapping/container
error AttributeError or repr echoed; transport/sidecar
exceptions echoed raw; garbage envelope rode IPC (sidecar
touched), non-mapping outcome/request crashed; judge bare-string
values/tokens char-split, container token/name crashed or rode;
non-mapping/container verdict crashed decode or echoed.

Fix: judged helpers in src/common/aggregate_value.py delegating
failure_value (sole authority, no copy); evaluation_aggregate
envelope/build/unwrap/client/sidecar and judge inputs/verdicts
fail-closed neutral, secret params dropped, garbage envelope
zero sidecar touch, typed TS refusal still mapped, known typed
verdict error still surfaces its class.

Guard: tests/test_aggregate_check_20261227.py red 5 -> green 5;
regression aggregate+patrol+content guards 20 passed
(--noconftest, sparse/high-load labelled; terminal by CI).
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, real sidecar, Windows.

## Continuation b (aggregate-check-b)
Scope: Employee.aggregate_results + AgentPool.aggregate_pool_kpi
residual; evaluation-aggregate / outcome aggregate-result /
aggregation pipelines / result verdict refill not redone.
Probe-proven: non-dict results/rows crashed, container
result/error/employee name rode (secret included), string
latency crashed, NaN/bool/negative latency poisoned average,
bare-string agents counted characters, 100k result rode;
pool KPI crashed on tampered counts/bare-string employees,
container pool name rode.
Fix: judged helpers in src/common/aggregate_value.py
(aggregate_result_rows/text/latency/name/registry/kpi_row,
delegating report_value/log_value, sole authority).
Guard tests/test_aggregate_check_b_20261227.py red 5 -> green 5;
regression aggregate a/b + ai_employee 13 passed
(--noconftest, high-load labelled; terminal by CI).
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real account.

## Continuation c (aggregate-check-c)
Scope: aggregate residual shadow/invisible/consistency shapes;
a (envelope/judge container shapes), b (employee/pool
exact/secret/unbounded) and kpi (shadow fields/derived rate)
already judged, not redone. Probe-proven: shadow duplicate
task ids double-counted, garbage/secret/reserved task keys
counted, the row scan materialised the whole registry,
multiline result text read blank while a secret straddling
the truncation cut rode in part, pool employee_count
disagreed with the KPI rows beside it, judged
values/tokens/groups were unbounded with evil subclass hooks
and shadow token/metric identities, a giant int crashed the
numeric fact and evil int/float hooks fabricated operands,
shadow verdict error hid a typed refusal, -0.0 rode
verdicts, fabricated summary/CI/cost verdicts rode unchecked,
and a fullwidth space/method was a second identity.
Fix: judgement stays in src/common/aggregate_value.py
(canonical task/token/metric identity, bounded exact
containers, body text, num-fact/envelope/outcome/verdict
whitelists delegating report/audit/principal authorities);
evaluation_aggregate delegates and refuses inconsistent
summary/CI/cost/std-dev verdicts; pool count matches its
KPI rows. Guard tests/test_aggregate_check_c_20261227.py
red 7 -> green 7; narrow regression aggregate a/b/c + kpi +
dual-engine evaluation-aggregate 27 passed (--noconftest,
high-load labelled; terminal by CI); test_ai_employee 3 red
are sparse-tree missing error_types, stash baseline same
red. Ruff F,E9 clean. Stock bad rows not rewritten/deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows, real account/sidecar.

## Continuation d (aggregate-check-d 2026-12-28)
Scope: aggregate residual identity/overflow/tamper shapes;
a-c (envelope/judge, employee/pool, shadow/consistency),
aggregation-check (pipeline garbage shapes) and kpi a/b not
redone. Probe-proven: edge/encoded/traversal task, group,
Space and pipeline field identities (`.alice` / `alice//bob`
/ `&#97;lice` / `conin$` / `(null)`) counted beside the bare
identity, 100k garbage task keys hid every real task past
the scan cap, entity/percent-encoded secret rode result
text, shadow group spellings double-counted while True/1/1.0
merged into one group, secret group keys and callable
aggregation results rode output records, evil container/int
subclasses ran hooks through isinstance gates, finite inputs
summed/averaged to inf (true mean finite), the moving-
average stage copied whole records credential fields
included, and tampered field/window/percentile/aggregation
state rode or crashed the run.
Fix: identity shape delegates to the principal authority
(edge rule extracted to `identity_edge_refused`, one home),
secret shape to discovery, sensitive keys to audit; typed
group identity, exact config containers, finite sum/mean
judgement (overflow sum reads None), judged callable
results, cleaned record copy, run-time re-judgement of
tampered aggregator state, wider judged-row scan.
Guard tests/test_aggregate_check_d_20261228.py red 6 ->
green 6; narrow regression aggregate a/b/c + aggregation +
kpi-b 36 passed (kpi sparse-tree error_types baseline,
green after sparse补齐), pipelines Aggregat 12 passed,
principal-m 6 passed (--noconftest, high-load labelled;
terminal by CI). Ruff F,E9 clean; premerge script not in
sparse tree, not run honestly. Stock bad rows not
rewritten/deleted. Deployment: edge/encoded task/group/
field identities refuse, shadow group text is one group,
True/1/1.0 are distinct groups, overflow sum reads None,
moving-average output drops credential/secret/container
fields. Unverified: CI terminal, full conftest, resident
old tree, Windows, real account/sidecar.
