# Retry check 2026-12-27

Residual retry surface; resilience/provider/adapter/a2b covered by
retry-sweep 2026-12-26, not redone. Probe first.

## Defects (new sole authority `src/common/retry_value.py`)
1. `Task.max_retries/retry_count/attempt_count/timeout_seconds` garbage
   (`"false"`/True/NaN/containers/`10**9`/negative) stored untouched and
   compared in the retry loop / shown to frontend. Now judged in
   `Task.__post_init__`: max_retries true int clamped [0,10] (explicit 0
   kept), counters [0,10000], timeout [1,86400], garbage reads defaults.
2. Pinned-spec snapshot rebuild `int(spec or 3)` crashed on container /
   string / NaN, read True as 1, `10**9` unbounded. Now delegated.
3. Gateway task read `int(t.max_retries or 0)` crashed the whole list on
   a container row. Now `count_or_zero`.
4. `EvaluationCriteria.max_retries` container stored untouched. Judged.

## Verification
Guards red 4 -> green 4 (`--noconftest`, high load; CI terminal decides).
Retry-sweep regression 7 passed, 2 failed pre-existing env (missing
tenacity in local venv); dispatch-retry collection error pre-existing
(missing error_types, sparse tree). Stock bad rows read-cleaned, not
rewritten (deletion awaits Hughes). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine.

## 续批 b (2026-12-27, retry-check-b)
Residual: retryable flags / retry-after / retry delay / read attempts /
retry notice / login-throttle retry-after. First batch + retry-sweep
not redone. Probe first; judgement expanded in the same sole authority
`src/common/retry_value.py` (flag delegates `restart_value.judged_flag`).

### Defects
1. `ModelUnavailable(retryable="false")` read True via `bool()` — a
   not-configured model would retry forever; container message repr
   (secret) rode into the error text. Now only real True, bounded text.
2. `tools_local._model_failure` tampered `retryable="false"`/`code`
   container rode into the tool output. Now judged, code token only.
3. `OpsLockRateLimited` `int()` crashed on container/None/NaN/inf,
   negative and `10**18` advertised as-is to the gateway 429. Now
   finite clamped [1,3600], garbage reads cooldown default.
4. Tray `_retry_delay_ms` tampered (`"false"`/container/None/NaN/
   negative/0/huge) rode into `SetTimer` and crashed the doubling.
   Now judged [1,30000] before use.
5. `JsonDocumentStoreMixin._document_read_attempts` tampered crashed
   `range()`; 0/negative skipped the read and faked a failure for a
   readable document. Now true int clamped [1,10].
6. Chat `_on_retry_notice` container notice repr rode into turn state
   and logs, unbounded. Now bounded true text or None, log judged.
7. Login `_throttled_error` stock garbage timestamps (inf/NaN/text)
   crashed `int(wait)` on the 429 path. Now finite stamps only,
   bounded retry-after.

### Verification
Guards red 6 -> green 6; regression retry-check + atomic-write
14 passed (`--noconftest`, high load; CI terminal decides).
Retry-sweep 2 red pre-existing env (missing tenacity); dispatch-retry
collection error pre-existing (missing error_types). Ruff F,E9 clean.
Stock bad rows read-cleaned, not rewritten (Hughes approved deletion
2026-12-27 but backup + list + CI-green round first; not done here).
Unverified: CI terminal, full conftest, resident old tree, Windows
real machine tray timer.

## 续批 c (2026-12-27, retry-check-c)
Residual: gateway single-task retry scope / pinned snapshot /
orchestration substitute-retry attempt rows. First batch + b +
retry-sweep not redone. Judgement extended in sole authority
`src/common/retry_value.py` (`id_list_clean`/`attempt_rows_clean`).

1. `_retry_scope_names` container dependency crashed unhashable,
   non-dict stock row crashed whole scope, container name repr
   (secret) rode to frontend, bare-string deps split per char.
   Now judged rows/ids/names only.
2. `_pinned_tasks_snapshot` bare-string deps split, container
   capability_id/max_retries/timeout rode into rebuild snapshot.
   Now capability judged text (else legacy fallback), deps one-id
   bare string, retries/timeout judged ints.
3. Orchestration `attempts` stock garbage (non-list / non-dict
   rows / container fields) crashed substitute retry and rode
   repr into handover; aggregate refill same. Now judged rows.
4. Retry-not-allowed error echoed container status repr; now
   judged status text or 未知.

Guards red 5 -> green 5; regression retry-check+b+c 15 passed,
dispatch-retry 9 passed (`--noconftest`, load-labelled, CI final);
ruff F,E9 clean. Stock bad rows cleaned/skipped, not rewritten
or deleted (Hughes approved deletion, backup+list+CI-green first).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine.
