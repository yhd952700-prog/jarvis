# Audit check B 2026-12-26

Baseline integration af32d89e8. Prior audit-check was blocked
before any audit; record/journal/legalhold/retention/policy/
redaction batches covered their surfaces and were not redone.
This batch covers the remaining audit surfaces: legacy
`src.audit` models/store/export, security audit trail,
policy kernel, and crypto audit logger. The authoritative
evidence chain remains `src.kernels.audit`. Shape judgement
is the new sole authority `src/common/audit_value.py`
(delegating epoch/JSON judgement to retention/policy values
and credential redaction to `redaction`). Probes first;
guard tests `tests/test_audit_check_b_20261226.py` red 7 ->
green 7.

## True defects fixed

1. Legacy event/store history rewrite: a duplicate event id
   silently overwrote the stored event; a corrupt existing
   store file read as empty and the next emit overwrote the
   prior audit file. Duplicates now refuse with the original
   retained; corrupt/unreadable files fail closed and are
   never overwritten. Garbage event shapes (list id, newline
   type, NaN/string timestamp, bogus severity/status, list
   details) refuse instead of crashing or riding along;
   `auth_event(success="false")` recorded a successful
   low-severity event, now success must be a real bool.
2. Legacy query filters: documented `start_time`/`end_time`
   range filters were equality-compared against a missing
   attribute (matched nothing), and an unknown key with value
   None matched every event. Ranges now work inclusively,
   unknown keys/garbage shapes raise, garbage ids read None.
3. Export credential leak: the local substring key list
   leaked cookie/otp/pin/dsn/x-api-key/authorization values
   and quoted secrets in string values. Export redaction now
   delegates to the shared redaction key vocabulary plus
   `redact_text` for string values, without truncating
   non-secret evidence.
4. Trail hash excluded fields: the canonical form omitted
   actor_type/resource/ip_address/user_agent, so tampering
   those fields still verified; details were hashed via
   `default=str` repr. The canonical form now covers every
   field with judged JSON details. Empty HMAC secret silently
   downgraded to plain SHA-256 and a string secret crashed
   mid-record; both refuse at construction. Note: trail
   hashes change versus the old canonical form (in-memory
   store; no persisted trail chain to migrate).
5. Trail store/query/cleanup: duplicate ids overwrote the
   dict entry while both rows stayed listed; falsy filters
   (empty actor/status, start_time=0) matched everything;
   `cleanup(NaN)` deleted every event. Duplicates refuse,
   present filters are honoured, garbage time/capacity/
   cleanup shapes raise and delete nothing. Detector
   thresholds/hours and manager `log_login` success flag
   are judged (`success="false"` no longer logs a login).
6. Policy kernel: list principal/scope/metadata and unknown
   string event types rode into the chain (stats then
   crashed on `.value`); empty principal/scope/type-list
   filters matched everything. Log shapes are judged before
   append (refused logs append nothing), exact value strings
   normalize to the enum, present filters are honoured,
   garbage query shapes raise, stats read stored garbage as
   `unknown` instead of crashing.
7. Crypto logger: `success="false"` logged truthy, string
   operation crashed, list details silently read `{}`,
   `get_events(limit=0)` returned everything and garbage
   limits int()-coerced. All refuse with ValueError; limit
   0 means none.

## Residuals

- Legacy `src.audit` and the policy/crypto loggers remain
  deprecated/non-authoritative duplicates of
  `src.kernels.audit`; deleting them is a separate
  replacement batch, not done here.
- Stored legacy rows with garbage shapes now fail closed on
  load instead of reading empty; they are not rewritten
  (deletion/repair needs Hughes approval).
- Trail verify over a time range still anchors on the first
  in-range event's previous_hash (segment semantics);
  head-truncation of the full store is not detectable from
  a range alone.
- CI terminal is proof for full-conftest runs (host load,
  `--noconftest` labelled).
