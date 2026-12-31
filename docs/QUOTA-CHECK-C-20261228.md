# QUOTA-CHECK-C 20261228

Scope: quota residual namespace/alias owner, reserved allocation
id, giant cost, aware expiry, metadata shadow keys. Prior
quota-check-b / limit a-d judged surfaces not redone. Judgement
stays in sole authority `src/common/limit_value.py`; reserved
identity delegates to approval authority, component judgement
to path authority. 24-house mockery stays on until they mock us
as 变态真狠; this batch repays "quota owner has a second bucket".

## Defects fixed (probe-proven, temp only)
1. Namespace/alias second owner: `agent:alice`/`space:ops`/
   `human/alice`, Windows `CON`/`con.txt`/`nul`/`COM1`, trailing
   dot, ADS, slash/traversal and reserved placeholders rode as
   quota owners beside the bare name. Now refused; `system`,
   café, Chinese, `con artist` keep.
2. Reserved/pure-punctuation allocation ids (`null`,
   `undefined`, `global_legacy`, `..`, `---`, `CON`) rode.
   Now refused.
3. Giant-int cost quota crashed `float()` OverflowError.
   Now reads None (fail closed).
4. Aware `now` crashed expiry comparison TypeError; tzinfo
   subclass hooks. Both sides normalize naive UTC, exact
   timezone/ZoneInfo only.
5. Metadata shadow duplicate keys (`Name`+`name`, fullwidth
   twins) rode as two fields. Whole metadata reads empty.

## Verification
Guard `tests/test_quota_check_c_20261228.py` red 5 -> green 5.
Narrow regression quota-b + limit-d + resource-check + c
20 passed (`--noconftest`, high load labelled; CI is terminal).
Ruff F,E9 clean. Premerge script not in sparse tree, not run.
Tests zero deleted. Stock bad rows not rewritten/deleted
(Hughes approved deletion needs backup+list+CI-green round).
Deployment: namespace/alias/reserved quota owners and
allocation ids refused henceforth; stock such rows skipped on
read faces. Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real accounts.
