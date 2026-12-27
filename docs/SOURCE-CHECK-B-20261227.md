# SOURCE-CHECK-B 20261227 — RSS source residual shapes

Scope: dual-engine RSS status + subscription judgement
adapters (envelope/build/unwrap/client/sidecar/judge) and
rss_monitor caller verdict backfill. Data-source pipelines
(source-check) and evidence sources (claim-check) not redone.
Probes fake transport/judge, temp dirs only; both adapters
hit, list indices [-1] returned another Space's subscription.

Fixes (sole authority `src/common/rss_value.py`, envelope/
params/error delegate `failure_value`, TS cores unchanged):
1. Container space repr (secret included) into IPC envelope,
   100k space accepted. Now bounded single token, garbage
   reads `global_legacy`, garbage build Space refused.
2. Unhashable method crashed, unknown method echoed, bare
   params crashed, secret params rode into request. Now all
   judged fail-closed, secret keys dropped, over-bound fact
   containers refuse instead of silent truncation.
3. Non-mapping response/error crashed unwrap, container
   error repr echoed. Now neutral judged parts, true TS
   refusal still typed with reason, params cleaned.
4. Transport/sidecar exception raw text echoed, garbage
   envelope reached sidecar, non-mapping outcome crashed.
   Now type name only, garbage zero-reach, malformed
   fail-closed.
5. Subscription verdict backfill unjudged: list/delete
   indices -1 wrap (cross-Space read/delete keep), extra
   secret keys, enabled="false", fake ok past refusal.
   Now every phase exact TS shape consistent with staged
   facts, garbage neutral RssError zero-write.
6. Status verdict backfill unjudged: kept -1/other-Space,
   fake counts, latest_index -1, garbage latest_at_from.
   Now kept in-bounds in-Space distinct, counts/latest
   reconciled with facts, error only known view errors.

Verification: guard 6 passed; narrow regression guard +
dual rss status/subscription 15 passed (`--noconftest`
high-load label, CI terminal authoritative); rss_monitor
suite 14 reds are missing feedparser + conftest audit env
in this venv (pre-existing environment, not this change);
legit true TS oneshot space/add_gate/list/delete/entries/
status all pass verdict judgement; ruff F,E9 clean.

Residual: stock bad rows read-cleaned/skipped, not rewritten
or deleted (Hughes approved deletion; backup + list + CI
green round, this line deleted no data). Unverified: CI
terminal, full conftest, resident old tree, Windows real
machine, true feed fetch.
