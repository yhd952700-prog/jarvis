# Legal-hold check-b 2026-12-28

Baseline integration 0b43869cf. Legalhold first batch (20261226)
and retention a-e judged surfaces not redone; this batch is the
shadow/corrupt residual. Probes in temp dir first, all hit.
Guards `tests/test_legalhold_check_b_20261228.py` red 6 -> green 6.
24-house mockery stays on until it flips to awe (Hughes order).

## True defects fixed
1. Export shadow event id read unheld: fullwidth/padded
   `event_id` judged to the held id but compared raw, so
   `legal_hold=false`; shadow duplicates rode as two events.
   Export now canonicalizes the id for hold/dup and output.
2. Deserialize shadow hold key dropped the hold:
   `legal_hold_ids ` / fullwidth / case / hyphen spellings were
   absorbed into `extra` while the canonical key defaulted
   empty -- record read deletable. Shadow known keys refuse.
   Shadow HELD state (`held`/padded/fullwidth) read ACTIVE;
   now reads HELD (other shadow states stay ACTIVE, safe).
3. Metadata hold ids bypassed at evaluate: a delete verdict
   purged despite metadata ids / garbage ids (`0`). Manager
   enforcement now blocks on judged-or-garbage ids whatever
   the policy says. HELD state alone is not the hold source
   (release -> re-evaluate -> purge contract kept).
4. Evil registry subclass lifted every hold: manager accepted
   a `LegalHoldRegistry` subclass overriding `is_held`.
   Exact type required.
5. Corrupt registry rows crashed/lifted/echoed: garbage row
   crashed `is_held`/`snapshot`, evil-subclass row with lying
   `is_active` lifted a global hold, mutated past expiry
   lifted, mutated secret reason echoed in snapshot,
   duplicate rows double-counted. Rows re-judged on read;
   unjudgeable row fails closed as a synthetic global marker
   (no stored text echoed), releasable by its marker id
   (drops only corrupt rows).
6. Tampered metadata deletable/fabricated: string state
   `"EXPIRED"` compared equal to the str-Enum and read
   deletable, `to_dict` crashed AttributeError, evil subclass
   `to_dict` fabricated an envelope with hold ids dropped.
   Exact enum types, re-judged `to_dict`, exact-type
   serialize from judged fields.

## Verification
Guard 6 passed; narrow regression legalhold-20261226 +
retention-e + retention-manager 21 passed and volatility +
audit-export 14 passed (`--noconftest`, high load labelled;
terminal state is CI). Ruff F,E9 clean. Premerge script not
in sparse tree, not run, stated honestly. Tests zero deleted.

## Residuals / deployment
- Registry remains volatile in-process (documented latent;
  durability is owner/Hughes policy, unchanged).
- Corrupt registry row now holds everything until the marker
  is released; shadow envelope keys / evil registry or meta
  subclasses now refuse; export event ids canonicalize.
- Stored bad rows not rewritten/deleted (Hughes approved
  deletion needs backup+list+CI-green round; none deleted).
- Unverified: CI terminal, full conftest, resident old tree,
  Windows real machine, real accounts.
