# Expense check H (2026-12-28)

Residual shapes only; a/b/d/e/f/g judged faces not redone.
Probe temp-only first, all hit. Judgement stays in sole
authority `src/common/ledger_value.py` (variant delegates
catalog, non-ASCII namespace delegates grant/principal,
leet reserved delegates retention, labelled delegates
profile, detail keys delegate privacy/redaction) + parse
marker scan in `src/calendar_ledger/ledger.py`.
24-house mockery stays on per Hughes until it flips to
变态真狠; this batch repays second-identity spellings,
bare-email refusal, labelled PII riding, foreign
currency drafted as yuan.

True defects fixed:
1. Variant/non-ASCII namespace/leet reserved/wrapped
   identity second ledger: `alice•bob`/`alice⁄bob`/
   `human密alice`/`role😀alice`/`nu11`/`n0ne`/
   `undef1ned`/`gl0bal_legacy`/`[alice]`/`alice•`/
   `alice。` rode expense id/account/category/merchant
   beside the bare name. Now refused; `AT&T`, café, CJK
   labels, `CON` category, merchant paren branch keep.
2. Bare email refused (baseline regression):
   `alice@example.com` read empty as id/account/note
   against the principal keep ruling. Now kept.
3. Labelled PII / synonym-secret / leet-sensitive rode:
   `身份证号-<number>`/`magic_link-<v>`/`invite_code-<v>`/
   `credit-score-750`/`取件码-<code>`/`passw0rd`/`s3cret`/
   `t0ken` as id/category/merchant/note/OCR, `信用分 750`
   as note. Now refused; bare topic/prose
   (`magic_link`, `password-manager`) keeps.
4. Detail synonym/PII/shadow keys rode:
   `magic_link`/`invite_code`/`passw0rd`/`voter_id`/
   `credit_score`/`身份证号` (incl. nested) and `4uthor`
   beside `author`. Now refused whole; `name`/`author`/
   `token_count` keep.
5. Foreign currency drafted as yuan: NZD/CZK/PLN/HUF/
   ILS/ZAR/SEK/NOK/DKK, ₪/zł/₩, 新西兰元/台币/新台币/
   瑞典克朗/南非兰特 beside judged USD/INR. Now refused.
6. Operator truncation drafted the prefix:
   `123.45-2`/`+2`/`×2`/`*2`/`÷2`/`~2` beside judged
   `/2` / `:00`. Now refused; `123.45元` keeps.

Guard `tests/test_expense_check_h_20261228.py` red 5 ->
green 5; narrow regression expense b/d/e/f/g/h +
calendar ledger round2 38 passed, ledger g/h + guard
13 passed (`--noconftest`, high load, terminal state by
CI); ruff F,E9 clean; premerge script not in tree, not
run, honest. Tests zero deleted.
Stock bad rows not rewritten/deleted (Hughes approved
delete: backup + list + CI-green round, not here).
Deployment: above spellings refuse henceforth, bare
email identity/note keeps.
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real OCR/account.
