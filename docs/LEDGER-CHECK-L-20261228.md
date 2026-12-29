# Ledger check L (2026-12-28)

Residual shapes after ledger a-h / expense a-h judged faces
(i/j/k stopped, no code). Probe in temp dir first, all hit.
Judgement stays in the sole authority
`src/common/ledger_value.py` (shadow vocab delegates
retention, labelled text and secret keys delegate mascot,
no second copy). 24-house mockery stays on per Hughes
order until they mock us as 变态真狠.

## True defects fixed

1. **Wrapped/leet vocab read unknown**: `[asset]` / `4sset`
   / `asset。` / `[manual]` / `m4nual` / `0cr` / `[priced]`
   / `pr1ced` read None and the legacy row was silently
   dropped beside case/space spellings that already read
   the true word. Now shadow judgement delegates retention
   and reads the true word; garbage still refuses.
2. **Path segments wrapped/variant/labelled rode**:
   `docs/[alice].txt` / `docs/alice•bob.txt` /
   `docs/身份证号-<number>.txt` / `docs/magic_link-<v>.txt`
   rode while company/key faces already refused them. Now
   segment judgement delegates clean-text + mascot labelled
   authorities; café / password-manager / prose filenames
   keep.
3. **Labelled PII/bank/pin text rode reason/stored/detail
   values**: `信用分 750` / `magic_link-<v>` /
   `pin code 1234` / `my pin is 1234` rode the diagnostic
   and stored faces, labelled values rode detail. Now
   mascot labelled judgement refuses; prose (token count 5,
   pin count) keeps.
4. **Detail bank/pin/ssh keys rode**: `pin_code` /
   `bank_account` / `ssh_key` / `access_key_id` rode the
   detail while mascot payload already dropped them. Now
   mascot secret-key judgement refuses; name/author/
   token_count/country_code keep.
5. **Bare email refused (baseline regression)**:
   detail `author=alice@example.com` refused the whole
   detail and export dropped the bare-email account name
   while the account face keeps bare email. Now kept.

## Verification

Guard `tests/test_ledger_check_l_20261228.py` red 5 then
green 5. Narrow regression ledger a-e+g+h+l 97 passed,
expense b/d/e/f/g/h 28 passed (`--noconftest`, high load
labelled; final state per CI). Ruff F,E9 clean. Premerge
script not in sparse tree, not run, stated honestly.
Tests zero deleted.

Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion; needs backup + list + CI-green round,
this line deleted no data). Deployment: wrapped/leet
vocab now reads the true word, labelled path/reason/
stored/detail shapes now refuse, bare-email detail/export
kept. Unverified: CI final state, full conftest, resident
old tree, Windows real machine, true ledger/accounts.
