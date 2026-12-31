# DISTILL-CHECK 20261227

Scope: distill example store / ingest / harvest / retrieve / few-shot /
evaluator residual shapes. job-check finetune job/channel/register and
the TS retrieval judgement core were not redone; verdict backfill is
judged in Python. Probe temp-only. Sole authority
`src/common/distill_value.py`; secret-shape judgement delegates to
`redaction.contains_secret`.

## True defects fixed
1. Container/unknown classification read assumed-internal and stored
   (a `["sensitive"]` mark bypassed the sensitive gate). Provided-but-
   unrecognized classification now rejects; only absent reads assumed.
2. Container question/answer/teacher stringified into the store,
   unbounded source_id, inf/NaN/negative created_at stored. Exact
   bounded shapes, secret-bearing metadata rejected, zero writes.
3. sanitize_text stringified containers and missed zero-width secret
   evasion. Exact text only; still-secret after patterns holds whole.
4. harvest crashed on bare-string turns and stored container content.
   Exact list/dict/content shapes, capped.
5. Store db_path container/empty, unhashable category crash, tampered
   sensitive/secret/inf rows served by list/get. Judged entry shapes;
   tampered rows read-cleaned (never served, still true-deletable,
   not rewritten/deleted here).
6. `distill_fewshot_enabled="false"` and `enabled="false"` read true;
   verdict order index -1 wrapped, scores/category/reason/included
   unjudged. Only exact True enables; verdict indices/scores/flags
   judged, positive-score only.
7. Evaluator: bare-string keywords split into chars, negative/NaN/inf
   costs could pass, garbage limit crashed, container answers/items
   rode results. Exact keywords/costs/limit/items/answers; garbage
   never passes.

## Verification
Guard red 6 -> green 6; narrow regression guard + dual distill
retrieval + job-check 20 passed (`--noconftest`, high load labelled;
terminal state per CI). Ruff F,E9 clean; premerge recorded in journal.

Unverified: CI terminal, full conftest, resident old tree, Windows,
real model/account. Stock bad rows read-cleaned, not deleted
(Hughes-approved deletion needs backup+list+CI-green round).
