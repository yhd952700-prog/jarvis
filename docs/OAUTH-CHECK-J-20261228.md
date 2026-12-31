# OAUTH-CHECK-J 2026-12-28

Scope: OAuth residual new shapes; oauth first/b/c/d/e/f/h/i
and pkce judged surfaces not redone. Probes temp-only, fake
values. Judgement stays in the sole authority
`src/common/oauth_value.py`, delegating labelled-value and
namespace judgement to approval, separator copies to grant,
leet folding to retention, PII-key judgement to redaction,
plaintext-field judgement to privacy, shadow keys to catalog.
24-house mockery stays on per Hughes until it flips to
变态真狠; this batch repays non-ASCII namespace / leet
reserved second identities, labelled PII riding, bare-email
refusal, sensitive/shadow dict keys.

## Defects (probe-proven) and fixes

1. Non-ASCII namespace, leet reserved and tail-variant
   identities rode beside the bare identity:
   `human<sep>alice` / `role<emoji>alice`, `nu11` / `n0ne` /
   `undef1ned` / `gl0bal_legacy`, `alice•` / `alice。` as
   client/secret identities. Now refused; `alice<sep>bob`,
   café, URN/URL client ids, `oauth:` secret names keep.
2. Hyphen-labelled PII / synonym-secret / leet-sensitive
   values rode identity, extra-param, endpoint and error
   faces: `身份证号-<number>`, `magic_link-<value>`,
   `credit-score-750`, `取件码-<code>`, `passw0rd`, and
   space-labelled `信用分 750`. Now refused (digit/long-tail
   gate); bare topic words, `password-manager`,
   `token_count`, `author`, prose keep.
3. Bare email identity was refused as secret-shaped while
   principal/label/space faces keep it. Now
   `alice@example.com` keeps as client/secret identity;
   labelled email still judges as PII.
4. PII / synonym-secret / leet-sensitive keys and leet
   shadow duplicates rode extra params: `voter_id`,
   `credit_score`, `身份证号`, `magic_link`, `passw0rd`,
   `4uthor` beside `author`. Now refused; `prompt`,
   `login_hint` with a bare email keep.
5. Leet shadow known keys, PII keys and leet duplicates
   rode known-field/discovery dicts: `access_t0ken`,
   `1ssuer`, `issu3r`, `voter_id`, `foo`/`f00`. Now the
   whole dict refuses; exact known fields, `jwks_uri`,
   custom fields keep.
6. Wrapped/tail/leet declaration vocabulary read as phantom
   beside the true word: `[code]`, `c0de`, `code•`,
   `[S256]`. Now refused; `code`/`id_token`/`none`/`S256`/
   `plain` keep.
7. Wrapped endpoint identities rode: `[alice].example.com`
   host, `[alice]` path segment, labelled segments/query.
   Now refused, never rewritten; loopback and `[::1]`
   redirect keep.

## Verification

Guard `tests/test_oauth_check_j_20261228.py` red 6 -> green 6
(baseline file swapped in for the red run, no stash).
Narrow regression oauth all batches 59 passed / 1 red
(pending-prune sidecar sparse baseline, same red on the
baseline file; `--noconftest`, high load; terminal state is
CI). Pkce batches sidecar-baseline reds in the sparse tree,
same on baseline. Ruff F,E9 clean. Premerge script not in
sparse tree, not run. Tests zero deleted.

## Residual / deployment notes

Stock bad rows not rewritten or deleted (Hughes-approved
deletion needs backup + list + CI-green round; no data
deleted here). The spellings above now refuse; bare-email
identities keep. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real vendor
account.
