# Dedupe check 20261227 — code-graph dedupe residual

Scope: code-graph nodes_dedupe / match / link / callers
verdict backfill plus the dual-engine code_graph adapter
envelope/build/unwrap/client/sidecar/judge. ttl-c chat/inbox
TTL, class-name dedup (q, zero groups), and channel-envelope
route judgement already judged, not redone. Probe first
(temp dir only), all true defects hit.

Judgement sole authority `src/common/graph_value.py`
(envelope delegates `failure_value`, no second copy; TS
core unchanged):

1. Container space `str()` repr (secret included) into the
   IPC envelope and sidecar, 100k space accepted. Now only
   a bounded single token; garbage envelope reads
   `global_legacy`, garbage build Space still refused.
2. Unhashable method crashed, unknown method echoed,
   bare-string params crashed, secret-key params rode into
   the request. Now all judged fail-closed, secret keys
   dropped, evil dict subclass hooks never run.
3. Non-mapping response/error crashed unwrap, container
   error name/message repr echoed, refusal params secret
   rode. Now neutral judgement; true TS refusal still
   typed with reason, params cleaned.
4. Transport/sidecar exception text echoed, garbage
   envelope touched the sidecar, non-mapping outcome
   crashed. Now type name only, garbage zero-touch,
   malformed fail-closed.
5. Tampered verdict backfilled raw: non-mapping crashed,
   unknown error KeyError, container code crashed,
   dedupe indices -1 wrapped to the last node, bool /
   duplicate / out-of-range / bare-string indices, extra
   secret-named keys, `include_counts` as "false", fake node/link
   counts, unknown build outcome. Now
   `graph_verdict_or_none` only accepts the TS core's
   emitted shape consistent with probe facts (error must
   be a sent fact error, code must agree with facts,
   indices exact int in bounds unique — ordered except
   dedupe winner order, counts equal facts), garbage
   neutral `CodeGraphError` fail-closed.

Guard first red 5, then green 5. Narrow regression guard +
code_graph + dual code_graph 15 passed (`--noconftest`
high-load label; terminal state is CI). Ruff F,E9 clean.

Residual: stock bad rows not rewritten or deleted (Hughes
approved deletion; needs backup + list + CI-green round,
this line deleted no data). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, true
sidecar/graphify build, real account.
