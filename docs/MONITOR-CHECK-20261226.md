# MONITOR-CHECK 20261226

Scope: monitor residual surfaces not covered by observability /
metrics / tracing / latency / sla checks: `src/ai/opinion_monitor.py`
+ `src/mlops/monitoring.py`. Probe first, defects reproduced
before fixing. New sole shape authority
`src/common/monitor_value.py` (text/finite/count delegate
`latency_value`, details/metadata delegate
`tracing_value.attributes`). TS opinion judgement untouched.

## True defects fixed

1. **Container space identity**: `add_rule(space_id={"token":...})`
   stored the dict repr as the Space id and listed it back.
   Only real text reaches the TS space gate now; container
   store path is a human OpinionError.
2. **Stored bad rules crashed/ride**: non-dict rule rows crashed
   list/delete with AttributeError, container name / bare-string
   keywords rode. Judged rows only on read; bad rows skipped,
   preserved untouched in the file (deletion needs Hughes).
3. **Surge/analyze garbage**: container/string/bool counts and
   NaN factor rode or crashed in the TS fact layer; container
   link/fetched_at rode into hits; surrogate sentiment text
   passed; keyword length unbounded (100k stored). All judged
   fail-closed/bounded (keyword <=200).
4. **Drift statistics garbage**: KS/Wasserstein crashed on
   string/None samples and char-split bare strings, PSI returned
   NaN on NaN/negative counts, chi-square returned NaN.
   Finite-sample judging; count inputs all-or-neutral.
5. **Baseline poisoning**: `set_baseline` stored container
   feature names, string/NaN values, char-split bare-string
   outputs, string/inf metrics; prediction drift then crashed.
   Baseline judged like record_prediction.
6. **Result/alert shapes ride**: DriftResult/MonitoringAlert
   accepted string severity "false", container feature/title
   (token fields), NaN metric, sensitive details/metadata,
   acknowledged="false". `__post_init__` judging, enum-or-value
   only, sensitive maps redacted, acknowledged only real True.
7. **Tampered monitor state crashed reads**: performance drift
   unhashable metric name, anomaly NaN value / string threshold,
   get_alerts garbage filters, ack container acknowledged_by,
   get_stats on tampered alerts/inputs. All judged fail-closed.

## Verification

Guard `tests/test_monitor_check_20261226.py` red 8 -> green 8.
Regression opinion/latency/sla 16 passed, mlops monitor subset
10 passed (`--noconftest` under load; sentiment-sweep 8 reds are
pre-existing `--noconftest` missing `solutions` path, not this
surface). CI terminal is the final word.

Residual: stored bad rows skipped not rewritten (deletion needs
Hughes approval); CI terminal / full conftest / resident old
tree / real accounts (Hughes connects after installing)
unverified.

## 续批 b (20261227): health_check monitoring residual

Scope: `src/health/health_check.py` (opinion/mlops first batch,
rss/poll, connectivity/fallback, watchdog/watch, observability
already covered, not redone). Probe first. Judgement extended in
the same sole authority `src/common/monitor_value.py`
(health_name/message, judged_bool, health_timeout, nonneg_finite,
history_size, limit_or).

True defects fixed:

1. **Result/aggregate garbage crashed/ rode**: container
   name/message/details (token fields), string status/check_type,
   NaN/inf duration/timestamp crashed `to_dict` or rode; tampered
   fields after construction crashed reads. `__post_init__` +
   `to_dict` re-judging; exact enum value text accepted, garbage
   status reads UNKNOWN, details redacted via `details()`.
2. **`is_worse_than` garbage** raised KeyError; garbage other
   reads False.
3. **Aggregate counts caller garbage** ("3"/-1/True) and non-dict
   checks crashed/rode. Counts are derived from judged checks.
4. **Check ctor garbage**: container name crashed register
   (unhashable), NaN timeout, `critical="false"` truthy made
   non-critical failures overall UNHEALTHY. Name/type/timeout
   judged (timeout default 5s, cap 3600), critical real bool
   only, garbage reads default True (fail-closed).
5. **Function check returns**: container message str()-ified
   (token repr), exact "HEALTHY" text read UNKNOWN, bare string
   return posed as HEALTHY, non-callable posed as unhealthy
   result. Message judged, exact status text accepted, bare
   string reads UNKNOWN, non-callable is TypeError at wiring.
6. **Execute tampered/exception**: dict result crashed
   AttributeError, exception text (secrets) rode message/details.
   Non-result reads UNKNOWN, exception surface is type name only.
7. **Registry garbage**: history_size str/-1 crashed register,
   1e9 unbounded; get_history limit 0 returned all, negative/
   string crashed or mis-sliced; container names crashed
   unregister/get_check; garbage check_type silently matched
   nothing; tampered history rows crashed trend. All judged:
   history cap 10000, limit 0 = empty, garbage limit/type reads
   default, tampered rows skipped.

Verification: guard `tests/test_monitor_check_20261227.py` red 8
-> green 8; regression health comprehensive + monitor guards
54 passed (`--noconftest` under load; CI terminal is final).
Residual: stored bad rows skipped not rewritten (Hughes approval
to delete); CI terminal / full conftest / resident old tree /
Windows real machine unverified.

## 续批 c (20261227): bot-patrol monitoring residual

Scope: `src/ai/bot_patrol.py` assess/goal/counts/state/run
(opinion/mlops/health/rss/poll/watch already covered, not
redone). Probe first. Judgement extended in the same sole
authority `src/common/monitor_value.py` (patrol id/reason/
verdict whitelist/epoch/stall/snapshot/goals/state; restart
times/escalated window delegate `restart_value`). TS patrol
judgement untouched.

True defects fixed:

1. **Verdict/snapshot secret riding**: container bot_id/verdict/
   reason `str()`-ified with secret into the report; container
   snapshot/snapshot_since written into persisted bot_state.
   Whitelist verdicts only, judged id/reason/snapshot/epoch.
2. **Clock/stall garbage**: `now="x"` crashed, NaN/inf clock and
   inf stall rode to the core, `estop_active="false"` read True,
   non-dict bot_state crashed. Judged epoch/stall, real-True
   estop only, neutral refusal.
3. **Goal watch garbage**: container state/id repr, bool due_at
   read 1.0, inf created_at rode, non-dict goal crashed;
   bare-string goals char-split into 3 error goals, dict ledger
   keys counted as goals. Judged rows/epochs only.
4. **Tampered patrol state**: `bots` list made every bot error
   (never restarted), junk rows/extra secret fields rode into
   `patrol_state()` and back to disk. Read-cleaned judged rows
   only; stock file not rewritten/deleted.
5. **Core/report secret riding**: core exception text and
   unknown guard action repr rode into errors; container
   owner/probation/tried_reports rode into notifier/audit.
   Type/neutral errors only, judged account/probation/notes.

Verification: guard `tests/test_monitor_check_c_20261227.py`
red 6 -> green 6; regression monitor a/b/c + dual bot-patrol +
poll + restart guards 42 passed (`--noconftest`, high load; CI
terminal authoritative). Residual: stock bad rows read-cleaned
only, not rewritten/deleted (Hughes approved deletion, needs
backup+list+CI-green round). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, live TS
patrol core.
