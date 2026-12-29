# Grant check q (2026-12-28)

Scope: grant residual new shapes; grant a-p / consent a-m
already-judged faces not redone. Probe in temp dir only,
all shapes proven riding before the fix. Judgement stays
with the sole authority `src/common/grant_value.py`
(labelled text delegates to the mascot wrapper, which
delegates to the profile authority; leet shadow delegates
to retention `shadow_word`; no second copy).

## Defects fixed

1. Synonym namespace identity: `account:`/`person:`/
   `identity:`/`contact:`/`operator:`/`sender:`/`author:`/
   `creator:`/`approver:`/`reviewer:`/`manager:`/`leader:`/
   `staff:`/`worker:alice` and non-ASCII-separator forms
   rode grant identity beside the bare name (mascot/owner
   already refused). Now refused; `read:docs`/`llama3:8b`/
   bare email/café keep.
2. Bank/pin/ssh labelled values: `bank_account-<digits>`/
   `account_number-`/`national_id-`/`ssh_key-<value>` rode
   identity, `my pin is <digits>`/`bank_account: <digits>`/
   `account number <digits>` rode reason/evidence. Grant
   labelled judgement now delegates to the mascot wrapper;
   the profile labelled authority gained the
   bank/pin/ssh label prefixes. `pin count is 3`/
   `bank account explained`/prose/bare topic words keep.
3. Leet shadow collection duplicates: `4lice` beside
   `alice` rode grant lists, consent maps and stored lists
   as two grants. Case/leet spellings are now one
   collection identity, first spelling wins; separator
   spellings without leet (mary-ann/maryann) stay distinct.
4. Garbage prefix: 10001 synonym-namespace / bank-labelled
   rows no longer mask the real grant after them.

## Verification

Guard `tests/test_grant_check_q_20261228.py` red 4, then
green 4. Narrow regression and ruff recorded in the
journal. `--noconftest` under load; terminal state is CI.

Residual: stock bad rows are not rewritten or deleted
(Hughes-approved deletion needs backup + list + CI-green
round). Deployment: the spellings above now refuse/dedupe.
Unverified: CI terminal state, full conftest, resident
old tree, Windows real machine, real accounts.
