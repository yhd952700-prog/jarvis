# Legal-hold check-e 2026-12-28

Baseline integration 61be7c672 (took over stopped d batch).
Legalhold first batch + b/c and retention a-h judged surfaces
not redone; this batch is the garbage-identity / namespace
vocabulary / variant-identity / evil-envelope / enforcement
recheck residual. Probes in temp dir first, all hit. Guards
`tests/test_legalhold_check_e_20261228.py` red 6 -> green 6, plus a generated-id
flake found on rebase (guard 7).
24-house mockery stays on until it flips to awe (Hughes order).

## True defects fixed
1. Garbage record identity read not-held: under a global hold
   `is_held("【rec-1】")` / `account:rec-1` / `""` / a list all
   read False, and a shadow spelling of a scoped record read
   False. Unjudgeable identity now fails closed with every
   active hold; no holds still reads False and a judged other
   record still reads False. (Retention first-batch assertion
   updated to the fail-closed contract.)
2. Namespace/space reserved vocabulary read phantom:
   `account:held` / `team held` / `global:held` / `held•x`
   state read ACTIVE in deserialize and `is_under_hold`, and
   `account:global` / `team global` scope narrowed/refused.
   One `reserved_word_is` judgement in retention_value reads
   any segment as the reserved word; HELD/global fail closed.
3. Variant/wrapped identity rode hold faces: `alice•bob` /
   `【alice】` / `[alice]` rode placed_by, origin_hash, extra
   keys, anchor kind and the retention Space beside the bare
   identity. Whole-text variant/wrapped judgement in the
   retention authority refuses them; bracketed prose
   (`【litigation】 hold`), `Alice Smith`, `read:docs` keep.
4. Evil envelope dict dropped the hold: a dict subclass whose
   `get()` lied about `legal_hold_ids`/`state` deserialized
   EXPIRED with no holds; `migrate` accepted evil dicts and a
   wrapped `_retention_meta_version` second identity. Exact
   dict only; shadow version keys refuse.
5. Manager enforcement point did not recheck holds: a policy
   that placed a hold during `decide` still purged the
   derivative (the evaluate gate ran before the policy).
   Archive/delete now recheck registry + metadata holds at
   apply time. Tampered `_records`/rows no longer crash
   summary/get/register.
6. Corrupt-marker release deleted valid holds: releasing
   `hold-corrupt-registry` on an evil-subclass registry or an
   over-cap registry deleted real holds beyond the scan.
   Marker release now refuses there; the global marker stays.

7. Generated hold id flake: `hold-<hex>` with a long digit
   run reads as a phone/secret identity and the registry's
   own judgement refused it, so `place()` failed at random
   (~1 in 60, hit on rebase guard rerun). Place regenerates
   until the id judges clean and is unused.

## Verification
Guard 7 passed; narrow regression legalhold b/c + retention
first 14 passed / no red before a high-load timeout, plus
manager-hold/migration/retention-h 7 passed (`--noconftest`,
high load labelled; terminal state is CI). Ruff F,E9 clean. Premerge script not
in sparse tree, not run, stated honestly. Tests zero deleted
(one assertion updated to the fail-closed contract above).

## Residuals / deployment
- Registry remains volatile in-process (documented latent;
  durability is owner/Hughes policy, unchanged).
- Garbage record identity now reads held whenever any hold
  is active; namespace HELD/global spellings read their true
  word; variant/wrapped placed_by/origin/extra identities
  refuse; evil envelope dicts refuse.
- Stored bad rows not rewritten/deleted (Hughes approved
  deletion needs backup+list+CI-green round; none deleted).
- Unverified: CI terminal, full conftest, resident old tree,
  Windows real machine, real accounts.
