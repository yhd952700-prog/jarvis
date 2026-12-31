# Retention check 2026-12-26

Baseline integration efa347917. Policy-check-b covered retention
verdict shapes (TS policy/planning verdicts); this batch covers the
remaining Python retention surfaces. New sole shape authority
`src/common/retention_value.py` (generic text/number/bounded-JSON
delegates to `policy_value`; verdict judgement stays TS cores).
Probes first; guard tests `tests/test_retention_check_20261226.py`
red 8 -> green 8.

## True defects fixed
1. Identity reclassification: `register_derivative` overwrote an
   existing original and made it purgeable; `get()` returned the
   live metadata so callers could reclassify an original or clear
   hold ids. Any re-registration of an existing id is refused;
   `get`/register return copies; `created_at` is a judged
   registration parameter instead of alias mutation.
2. Hold guard at the enforcement point: a custom policy could
   purge a derivative carrying metadata legal-hold ids; archive /
   purge backend failures reported fake success. Held derivatives
   block as `blocked_by_hold`; failed cold writes/removals keep
   the record and rewrite the decision.
3. Legal holds: list scope never matched any record (protection
   that silently never existed), negative/NaN/string TTL made an
   already-inactive hold, snapshot/returned holds were live
   aliases that could lift the registry's hold. All judged;
   copies returned; garbage clock keeps the hold; registry capped.
4. Lifecycle/migration: string class/state crashed `to_dict`,
   bare-string hold ids read as characters, `extra` aliased,
   deserialize crashed on garbage envelopes, `migrate` downgraded
   a v99 envelope to v1. Judged/coerced, deep copies, garbage
   raises ValueError, version never downgrades.
5. Archival/capacity/observability: cold put/get key+payload
   shapes, fixed tmp name race, object-storage prefix/record
   traversal segments, bucket/config garbage; capacity negative
   counts / NaN headroom / bare-string warnings read as chars,
   estimate/threshold inputs and verdicts judged before use;
   metrics snapshot cleans garbage counters, audit sink judges
   outcome/principal/details.
6. Data-retention prune shapes: `max_delete=-1` reached SQLite
   as `LIMIT -1` (unlimited), infinite cutoff deleted future
   rows, string cap crashed, directory db path crashed, orphan
   knowledge-hash cleanup ignored the per-round cap, briefs
   verdict index `-1` deleted the last (future) file and `99`
   crashed mid-deletion, settings/plan verdicts were bool()/int()
   coerced. All judged before any deletion; invalid shapes raise
   ValueError and delete nothing.

## Residuals
- Legal-hold registry remains volatile in-process (documented
  latent defect in legal_hold.py; durability is the retention
  owner's wiring decision, not changed here).
- Stored bad rows are not rewritten (deletion needs Hughes
  approval).
- TS-core verdict judgement unchanged; CI terminal is proof for
  full-conftest runs (host load, `--noconftest` labelled).

## Retention-check-b residual faces

First batch covered kernels/retention + data_retention prune. This
batch covers the remaining retention surfaces: the audit
retention-floor external anchor, the permission claim/audit
retention sweeper, and the dated-archive retention store. Probes
first; guard `tests/test_retention_check_b_20261226.py` red 7 ->
green 7. Shape judgement extends the sole authority
`src/common/retention_value.py` (seq/hash/anchor-record/archive
segment).

True defects fixed:

1. Anchor append had no judgement: a bool/negative seq, floor past
   tail, NaN ts, empty/giant hash, container kind or an extra
   secret field was written into the witness file, after which
   every read was corrupt-forever (or the secret rode in the
   file). Append/guarded now judge the whole record and write
   nothing on garbage; unknown keys are rejected.
2. Anchor read accepted NaN/inf ts, empty/CRLF/giant hashes,
   container kind and extra secret fields as a valid witness, and
   corrupt-line errors echoed the offending value. Read now
   fail-closed on shape, bounded file/records, no value echo.
3. `assess_anchor` crashed on container floor/tail, read bool
   floor as seq 1, let a raising hash callback propagate, and
   rode container shapes into the status. Garbage live shapes and
   callback failures now report `corrupt`, never fake-green.
   Guarded duplicate previously matched a subset record; float
   seq truncated and appended. Both judged before append.
4. Sweeper env horizons were unbounded above: `1e308` days made
   every store purge raise (retention silently never ran) and
   max_rows could be astronomic. Env days clamp to the store's
   36500-day bound, max_rows to 10,000,000. Batch/rounds: a
   container crashed construction, bool/float became 1/truncated,
   astronomic max_rounds looped the destructive purge unbounded;
   strict ints clamped, garbage reads defaults.
5. Sweep counts char-counted bare-string rows as purged/released
   and rode a container finalized count. Rows/outcome/over_cap/
   finalized are judged; garbage purge outcomes surface as
   purge_error, reconcile garbage keeps the existing raise
   contract (thread retries next round).
6. Dated archive: `../escape` date wrote and read outside the
   archive root, a container date became a repr filename,
   container text crashed mid-save, a bare-string run record was
   stored as a JSON string row. Date is one judged segment, text
   must be str, run records must be finite-JSON dicts (bounded),
   all judged before any write.

Residuals: stored bad anchor lines remain corrupt by design
(fail-closed witness; deletion/repair needs Hughes approval);
legal-hold durability residual from the first batch unchanged;
CI terminal / full conftest / resident old tree unverified
(`--noconftest`, host load).

## Retention-check-c residual faces

First batch covered kernels/retention + data_retention prune, b the
anchor witness / claim sweeper / dated archive, policy-check-d the
dual retention-policy contract. This batch covers the two remaining
hand-rolled dual-engine retention contracts: retention planning
(`retention.planning`) and backup retention (`backup.retention`).
Probes first; guard `tests/test_retention_check_c_20261227.py`
red 5 -> green 5. Shape judgement extends the sole authority
`src/common/retention_value.py` (judged space/method/params, error
parts), delegating to `failure_value`; no second copy, TS judgement
unchanged.

True defects fixed (both contracts):

1. Envelope: a container space id was stringified (secret fields
   included) into the IPC envelope and astronomic space accepted.
   Only a bounded single token crosses; garbage reads
   `global_legacy`.
2. Build: unhashable method crashed, bare-string/container params
   crashed, secret-named params rode into the request, unknown
   method echoed. Judged fail-closed, no echo, secret keys dropped.
3. Unwrap: non-mapping response/error crashed, container error
   name/message reprs rode into the raised error. Neutral judged
   parts; a real TS refusal stays typed with its reason.
4. Client/sidecar: transport and sidecar exception text (secrets
   included) echoed, non-callable transport echoed, a non-mapping
   sidecar outcome crashed, and container space/method/params rode
   into the sidecar call. Only the exception type name surfaces,
   malformed outcome fails closed, garbage envelope never reaches
   the sidecar.

Residuals: stored bad rows not rewritten/deleted (Hughes approved
deletion; backup + list + CI-green round, not done here);
legal-hold durability residual unchanged; CI terminal / full
conftest / resident old tree / Windows unverified (`--noconftest`,
host load; one TS-core regression test timed out on the disk-full
sidecar deadline under load and passed on rerun).

## Retention-check-d residual faces

First batch covered kernels/retention + data_retention prune, b the
anchor witness / claim sweeper / dated archive, c the planning /
backup-retention contracts, settings-check-d log retention
settings/report. This batch covers the data-retention adapter
residual faces: prune_all/settings/briefs verdict backfill and
settings input shapes. Probes first (temp dirs only); guard
`tests/test_retention_check_d_20261227.py` red 8 -> green 9.
Shape judgement extends the sole authority
`src/common/retention_value.py`; TS judgement unchanged.

True defects fixed:

1. **Disabled retention still deleted**: only the daily caller
   checked `enabled`; `prune_all(enabled=False)` deleted anyway.
   Disabled now deletes nothing and does not need the core.
2. **Tampered plan verdict widened deletion**: future cutoff,
   inflated cap, flipped enabled and extra secret keys all passed
   bounds-only judgement and deleted current rows. The plan
   verdict is now reconciled exactly with the judged settings +
   moment facts; anything else deletes nothing.
3. **Settings input shapes**: `enabled="false"` read truthy in
   the core, secret/unknown keys rode into core params, string/
   float/bool day and cap values coerced. Only exact known keys
   with exact bool/int shapes cross; the judged copy is sent.
4. **Briefs verdict pointed at the future**: index bounds alone
   let a tampered verdict delete future briefs and future run
   rows. The verdict is reconciled exactly with expiry facts.
5. **runs.jsonl**: a symlinked file was read through then
   replaced by the atomic rewrite (link destroyed, target
   diverged), a duplicate `date` key last-won into expiry,
   invalid UTF-8 crashed the prune, and the file was read
   unbounded. Symlink/oversize/undecodable runs are kept whole
   (dates still extracted for verdict reconciliation, never
   rewritten), duplicate-key rows are kept, reads are bounded.
6. **Settings verdict strings**: `int()` accepted `1_0`/`+10`/
   surrounding space/unicode digits and extra secret keys rode
   unchecked. Only exact keys with canonical decimal strings.
7. **Refusal echo / evil shapes**: refusal text echoed verbatim;
   evil datetime subclass hooks crashed with secret text; garbage
   path shapes reached deletion. Known reasons map to fixed
   neutral text, exact datetime/path shapes judged first.

Residuals: stored bad rows not rewritten/deleted (Hughes approved
deletion; backup + list + CI-green round, not done here);
legal-hold durability residual unchanged; CI terminal / full
conftest / resident old tree / Windows unverified (`--noconftest`,
host load).

## Retention-check-e residual faces

First batch covered kernels/retention + data_retention prune, b the
anchor witness / claim sweeper / dated archive, c the planning /
backup-retention contracts, d the data-retention adapter verdict
backfill. This batch covers the retention authority's own
shadow/second-identity and split-secret faces. Probes first (temp
dirs only); guard `tests/test_retention_check_e_20261228.py`
red 6 -> green 6. Judgement stays in the sole authority
`src/common/retention_value.py`, delegating shadow/split-secret to
grant, sensitive keys to auth, Windows stems to path.

True defects fixed:

1. **Global legal hold fail-open**: a fullwidth `global` scope
   stored as a record scope and protected nothing else. Record
   identity now delegates to the grant authority (fullwidth folds
   to the one identity), so shadow `global` is the global hold.
2. **Record second identities**: namespace/ADS/encoded/Windows/
   edge-punctuation/double-dot ids posed beside the bare record;
   fullwidth hold ids duplicated the bare hold. Refused/folded;
   cafe/Chinese/email/model-colon ids keep.
3. **Split-secret/shadow text**: separator-split secret and
   PUA/leading-mark/CGJ/bidi text rode reason/warnings/anchor
   kind, PUA stripped into a clean-looking identity. Refused,
   never stripped; empty description stays a shape.
4. **Archive segment**: percent-encoded traversal, Windows
   device stems and ADS colon segments rode the dated archive.
   Refused; date/cafe segments keep.
5. **Hash/extra secret faces**: a secret/split-secret hash rode
   the anchor witness, fullwidth hash was a second identity
   (now folds), sensitive-synonym (`csrf`/nested `jwt`) and
   shadow-duplicate extra keys plus split-secret values rode
   lifecycle metadata. Refused; `author` keeps.
6. **Evil hooks**: evil str/list/dict subclasses crashed segment/
   hash/index/hold/warning/anchor judgement with secret text.
   Exact types only; briefs verdict lists exact.

Residuals: stored bad rows not rewritten/deleted (Hughes approved
deletion; backup + list + CI-green round, not done here);
legal-hold durability residual unchanged; CI terminal / full
conftest / resident old tree / Windows unverified (`--noconftest`,
host load). Deployment: namespace/ADS/encoded/Windows record ids,
split-secret/shadow text, encoded/Windows archive segments and
sensitive extra keys are refused from now on; fullwidth record/
hash spellings fold to the one identity.

## retention-check-f (2026-12-28)

Probe-proven residual shapes (temp-dir probes, fake values;
a-e / legalhold a-c judged faces not redone). Judgement stays
with the sole authority `src/common/retention_value.py` (PII
delegates redaction `pii_violations`, extra key identity
delegates catalog `decoded_squashed_key`, variant/homoglyph
delegate catalog/path; no second copy). Guard
`tests/test_retention_check_f_20261228.py` red 5 -> green 5.

1. **Labelled PII text**: ID/phone/bank/pickup-code/email/
   passport labelled values rode hold reason/warnings/extra/
   origin_hash while dataset/job faces already refused them.
   Refused; litigation/prose/cafe/Chinese keep. Space-form
   pickup code stays the pii-h residual (colon/is only).
2. **Extra shadow-duplicate keys**: `author。` / QP
   `=61uthor` beside `author` was a second key identity in
   lifecycle metadata. Refused; distinct keys keep.
3. **Fullwidth cutoff**: `\d`/strptime accepted
   `２０２６-01-01` verbatim, so string comparison read a
   2027 row as before the cutoff. Folds to canonical ASCII;
   variant hyphen still refused.
4. **Archive segment variant**: `2026•01` / trailing
   `2026。` / QP `2026=2d01` / homoglyph `аrchive` were
   second archive identities. Refused; date/cafe/Chinese keep.
5. **Hash secret/variant**: a secret-shaped token rode the
   anchor witness; variant/QP/homoglyph spellings were second
   hash identities. Refused; plain hex keeps.

Residuals: stored bad rows not rewritten/deleted (Hughes
approved deletion; backup + list + CI-green round, not done
here); legal-hold durability residual unchanged; CI terminal /
full conftest / resident old tree / Windows / real account
unverified (`--noconftest`, host load; narrow regression
retention a-f + legalhold a-c + data_retention 65 passed /
6 sidecar-sparse baseline reds). Deployment: labelled PII
retention text, shadow-duplicate extra keys, variant archive
segments and secret/variant hashes are refused from now on;
fullwidth cutoffs fold canonical.

## retention-check-h (20261228, takes over stopped g)

Space-token second identities (`teacher account:alice` /
`team nu11` / `lead human密alice`) rode hold reason/warnings/
extra/anchor kind and posed as record/hold-scope identities
beside the bare one; leet shadow extra keys (`4uthor` beside
`author`) were a second key; bank/pin keys, shadow duplicates
and space-token values rode retention IPC params; spaced/
glued-labelled archive segments (`team nu11.txt` /
`magiclink<value>.txt`) were second archive identities.
Refused/dropped via the mascot space-token/labelled and report
params authorities (report params also drop space-token values
now); prose (`token count 5` / `bank account explained` /
`password manager notes`), `author`/`token_count`/
`country_code` (token_count was falsely refused in extra) and
`guide.txt`/`password-manager.txt` keep. Guard red 5 -> green
5; narrow regression retention a-f+h + data_retention 57
passed (`--noconftest`, host load; CI terminal / full
conftest / resident old tree / Windows / real account
unverified). Stored bad rows not rewritten/deleted.
Deployment: the above spellings are refused/dropped from now
on.
