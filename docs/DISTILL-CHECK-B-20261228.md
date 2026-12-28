# DISTILL-CHECK-B 20261228

Scope: distill residual new shapes. distill-check 20261227,
exam a/b/c, job a-d and training judged faces were not redone;
probe temp-only, first proven all-hit. Sole authority
`src/common/distill_value.py`; split-secret judgement delegates
to the grant authority, shadow fold to principal, shadow
setting key to catalog. 24 opponents mockery stays on until
变态真狠.

## True defects fixed
1. Giant int crashed judgement: epoch/cost/scores converted
   `10**400` with float() (ingest created_at, evaluator cost,
   few-shot max_chars and slice inf all crashed). Bound before
   converting; slice judged finite and capped to the part.
2. Separator/entity/percent-split secret (`s,k-...`,
   `&#115;k-...`, `%73k-...`) rode sanitize, teacher meta,
   stored examples and served rows in plaintext, then into
   few-shot prompts and dataset export rescan. Now
   `distill_value.secret_shaped` (grant split authority +
   decoded copies) whole-holds sanitize, rejects meta, and
   read-cleans rows; ordinary prose keeps. Bidi controls in
   meta/example_id refused.
3. Shadow category/level second identities: fullwidth
   `sensitive` read unknown instead of the sensitive gate;
   shadow category listed/counted/retrieved as zero while the
   canonical category held the rows, and tampered shadow rows
   served the shadow spelling. Both fold to the one canonical
   value; fullwidth query tokens fold too.
4. Garbage-prefix hiding: tampered/sensitive rows consumed
   the SQL LIMIT so list(limit=3) returned empty beside a
   valid example, and count() counted rows list never
   serves. Bounded scan collects judged rows; count is the
   judged count.
5. Harvest lost pairs: shadow/case/padded role spelling
   never matched, and 10001 garbage turns consumed the cap
   hiding real pairs. Roles fold; bounded scan collects up
   to 10000 judged pairs.
6. Few-shot shadow setting key (`distillFewshotEnabled` /
   fullwidth spelling set False) read default-on; a tampered
   verdict including parts past a finite max_chars rode into
   the prompt. Shadow key non-True reads off; verdict
   backfill over max_chars fails closed.

## Verification
Guard `tests/test_distill_check_b_20261228.py` red 6 -> green 6.
Narrow regression distill a/b + fewshot 28 passed,
finetune + training + exam-c 26 passed (`--noconftest`, high
load labelled; terminal state per CI). Ruff F,E9 and premerge
recorded in journal. Tests zero deleted.

Residual: stock bad rows read-cleaned, not rewritten/deleted
(Hughes-approved deletion needs backup+list+CI-green round).
Deployment: split/entity/percent secret text now whole-held
on ingest and dirty-skipped on export; shadow category/level/
role spellings fold canonical; count() is judged rows only.

Unverified: CI terminal, full conftest, resident old tree,
Windows, real model/account.
