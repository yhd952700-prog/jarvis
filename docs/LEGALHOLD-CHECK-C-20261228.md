# Legal-hold check-c 2026-12-28

Baseline integration 03a82af60. Legalhold first batch + b and
retention a-e judged surfaces not redone; this batch is the
synonym-secret / encoded-vocabulary / tampered-row residual.
Probes in temp dir first, all hit. Guards
`tests/test_legalhold_check_c_20261228.py` red 6 -> green 6.
24-house mockery stays on until it flips to awe (Hughes order).

## True defects fixed
1. Synonym secret rode hold text: `magic_link <v>` /
   `invite_code <v>` / `reset_code <v>` rode hold reason into
   snapshots and lifecycle extra values. Retention text/extra
   judgement now delegates the compliance joined-secret
   authority; `password manager` / `token count is 3` keep.
2. Deserialize shadow envelope keys absorbed: QP/variant/
   wrapped/camel spellings (`legal_hold=5fids`,
   `[legal_hold_ids]`, `legal•hold•ids`, `legalHoldIds`) were
   absorbed into extra while the canonical key defaulted
   empty -- record read deletable. Judgement delegates to the
   catalog shadow-known-key authority; ordinary future keys
   still absorb.
3. Encoded HELD/class vocabulary read phantom: `h=65ld` /
   `h%65ld` / `h&#101;ld` / `h31d` / `[held]` / `held。`
   state read ACTIVE in deserialize, and tampered fullwidth/
   QP state read not-held in `is_under_hold`. One
   `shadow_word` judgement in retention_value (catalog
   decoding/squashing + leet respelling) now reads HELD;
   encoded `deriv=61tive` reads its true class, garbage
   class still reads IMMUTABLE_ORIGINAL.
4. Leet/wrapped global scope narrowed: `g1obal` stored as a
   record scope and protected nothing else; `glob=61l` /
   `[global]` refused. Shadow-global spellings now hold
   everything (a record named `g1obal` cannot be singled
   out; fails closed, same as the `Global` precedent).
5. Manager tampered row purged: an original whose stored
   class was tampered to `"DERIVATIVE"` string / None /
   garbage fell past the original-only guard and purged
   under a delete policy; a garbage stored row crashed
   evaluation/get. Only an exact DERIVATIVE may purge;
   corrupt rows fail closed as keep / None.
6. Garbage-key flood: 20k unknown envelope keys were
   absorbed one by one (~8s) before the extra cap refused.
   Envelope key count is bounded (known + extra cap 256)
   before scanning.

## Verification
Guard 6 passed; narrow regression legalhold first/b/c +
retention-e + manager + volatility 41 passed / 3 red and
retention a-e + capacity-migration + erasure 42 passed /
3 red -- all 6 reds are the sparse tree missing
`sidecar/src/server.ts` (TS core unavailable, fail-closed
keep), not this batch (`--noconftest`, high load labelled;
terminal state is CI). Ruff F,E9 clean. Premerge script not
in sparse tree, not run, stated honestly. Tests zero deleted.

## Residuals / deployment
- Registry remains volatile in-process (documented latent;
  durability is owner/Hughes policy, unchanged).
- Synonym-secret hold reason/extra now refuses; shadow
  envelope keys refuse; encoded HELD/global spellings read
  their true word; tampered manager rows never purge.
- Stored bad rows not rewritten/deleted (Hughes approved
  deletion needs backup+list+CI-green round; none deleted).
- Unverified: CI terminal, full conftest, resident old tree,
  Windows real machine, real accounts.
