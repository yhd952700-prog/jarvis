# CLAIM-CHECK 20261227

Scope: claim residual surface — stored run/claim/source/conflict
read shapes, normalize_source file/screenshot validity,
evaluate_claims caller-reported valid flag, research caller
source attachment. Evidence a/b/c shapes and dual adapter
envelope/verdict backfill (evidence-check 20261227) not redone.
Probe temp only, fake secrets.

Judgement extends sole authority `src/common/evidence_value.py`;
URL judgement delegates to `url_parse`, no second copy. TS
trust-tier/guard/conflict core unchanged.

Defects fixed (probe-proven):
1. Tampered stored row rode through the read surface: run+claim
   `supported` with no valid source and value absent from the
   excerpt, extra api_key/token/password keys at run/claim/
   source/conflict level, counts supported=999. Now whitelist
   rows only, extra keys dropped, source validity recomputed,
   claim/run status and counts tally with judged facts or
   downgrade fail-closed (garbage stored status reads
   unverified, never a fabricated tally status).
2. normalize_source: kind=file with `../../etc/passwd` or
   `/etc/shadow` and kind=screenshot with
   `javascript:alert(1)` read valid=True. Now safe relative
   file path / http(s) screenshot URL only; unsafe fields
   cleared, never ride.
3. Evil str/dict subclasses crashed text/id/dict_rows/
   normalize/run-row judgement and threw secrets. Now exact
   types only, hooks never run.
4. evaluate_claims trusted caller source `valid` flag without
   recomputing url/excerpt/stamp shape; extra claim keys rode
   in returned claims. Now claims rebuilt whitelist in place,
   sources normalized like record_run.
5. research() attached caller-supplied sources whose URL
   matched a fetched URL as-is: fabricated excerpt riding a
   real link entered the ledger. Now caller sources only name
   a fetched URL; the fetched source itself attaches.
6. ResearchCreate include_scholarly pydantic-coerced
   1/"yes" into enabling scholarly search. Now StrictBool.

Verification: guard red 5 -> green 5; narrow regression guard +
evidence chain + dual evidence + evidence a/b/c/20261227 +
count sweep 46 passed (`--noconftest`, high load labelled, CI
terminal authoritative); ruff F,E9 clean. One legacy assertion
encoding garbage counts passthrough updated to exact tally
shape (strengthened, not weakened).

Residuals: stock bad rows read-cleaned/skipped, not rewritten
or deleted (Hughes approved deletion, needs backup + list +
CI-green round; this line deleted no data).
Unverified: CI terminal, full conftest, resident old tree,
Windows, real account/network.
