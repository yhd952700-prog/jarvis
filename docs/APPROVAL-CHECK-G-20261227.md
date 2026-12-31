# APPROVAL-CHECK-G 2026-12-27

Scope: approval residual exact/secret/unbounded + consistency shapes
in the sole authority `src/common/approval_value.py`. Prior batches
(center/gate/b2/c/d/e/f, decision/host/principal) not redone. Probe
temp-only first, all defects reproduced before fixing. Stock bad
rows read-cleaned/skipped, never rewritten or deleted (Hughes
approved deletion needs backup + list + CI-green round).

## True defects fixed
1. Invisible identity suffixes: Zl/Zp line/paragraph separators,
   CGJ, variation selectors (FE00-FE0F, E0100-E01EF) and tag
   characters split one visual identity into shadow spellings on
   subject/space/identity/approval-id/target/binding/token faces
   (draft_value refuses Cc/Cf only; strip() also ate edge Zl/Zp,
   so raw spelling is judged too). ZWNJ/ZWJ names and emoji
   variation selectors in body/presentation stay legitimate.
2. Binding time consistency: future created_at, expires before
   created, consumed_at without consumed flag / before creation /
   in the future all read as tampered stock (None), never a live
   binding.
3. Targets deduplicated (normalized duplicates no longer double
   count); rule amount_cap bounded to 1e18 (1e308 read invalid
   sentinel); future rule created_at dropped on read.
4. Decision extra_inputs: secret-shaped keys refused (previously
   silently renamed to "<redacted>", colliding payloads), nested
   secret scan no longer sliced at 64 items (secret hid behind
   64 ok entries), node-budgeted full scan, redacted nested keys
   refused.
5. Host summary source canonicalised to the judged token (padded
   " owner_direct " no longer rides verbatim); scope agent_id
   present-but-garbage (0/False/[]) no longer falls through to a
   proposer claim.

## Verification
- Guard `tests/test_approval_check_g_20261227.py`: red 5 -> green
  5 passed.
- Narrow regression guard + approval a/b2/c/d/e/f + binding sweep
  + reversibility: 53 passed (`--noconftest`, high load labelled;
  terminal state is CI).
- ruff F,E9 clean; tests zero deletions.
- CAS merged to local integration only; no public push, no tags.

## Unverified
CI terminal, full conftest suite, resident old tree, Windows real
machine, real account approval.
