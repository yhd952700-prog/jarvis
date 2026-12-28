# JWT check c — 2026-12-27

Residual exact/secret/unbounded shapes; jwt first batch/b,
token b–h, bearer and auth a–d judged faces not redone.
Probe first (temp dirs only), all defects reproduced before
fixing. Judgement stays with the sole authority
`src/common/token_value.py`; the handler only consumes it.

## True defects fixed
1. **Shadow identities**: CGJ / variation-selector / tag /
   noncharacter suffixes and NBSP spellings split the same
   visual subject/scope/audience into shadow identities;
   pure combining marks / joiners read as a subject.
   `_single_line` now NFC+Zs-canonicalises, refuses invisibles
   (ZWNJ/ZWJ names and display-face emoji selectors survive)
   and requires visible substance.
2. **Placeholder HS secrets**: `0123456789abcdef` twice,
   `password-password-…` and keyboard runs met the byte
   floor. HS secrets now share the shared-secret placeholder
   judgement (sole authority): period ≤32 exact tilings,
   weak words, keyboard/alphabet runs refused loudly.
   Deploy note: rotate any such configured secret; one test
   fixture rotated to a strong value.
3. **Metadata sensitive/canonical/DAG**: cookie/bearer/otp/
   auth/x-api-key keys rode verbatim, normalised duplicate
   keys (`"a "`/`"a"`, NFD/NFC) both rode, invisible text
   rode, and a shared DAG expanded exponentially (~1.8s)
   before the size check. Segment-exact sensitive keys
   (`author` survives), canonical first-wins keys, invisible
   text refused, shared node+char budget.
4. **Shadow reserved payload keys**: `"sub "` / NBSP
   `token_type` / normalised duplicates rode beside the
   judged claims. `judged_jwt_payload` refuses them.
5. **Payload type/time consistency**: `" ACCESS "` read
   access, missing `iat` invented "now", `exp<=iat` and
   `nbf>=exp` read judged. Exact type spelling, required
   iat, consistent times.
6. **HS save_keys disclosure**: the HS secret was written
   to `public.pem` as well as `private.pem`. HS now writes
   only the owner-only private file; RS pairs unchanged.
7. **Store path / tracking bounds**: an int revocation-store
   path crashed bare, a bidi path created a shadow store;
   subject tracking grew without global bound and a tampered
   huge tracked set pruned in O(n²). Path judged by
   token_value; tracking globally capped, huge index resets.

## Verification
- Guard `tests/test_jwt_check_c_20261227.py`: red 7 → green 7.
- Narrow regression (guard + jwt first batch/b + auth-c/d +
  token-h + revoke-all + jwt kernel): 67 passed / 1 fixture
  secret rotation, then token-h + guard 12 passed
  (`--noconftest`, high load; CI is terminal).
  `test_jwt_revocation_and_rate_limit` rate-limit pair red
  on the clean baseline too (stash-verified).
- ruff F,E9 clean on touched files; premerge script not in
  sparse tree, not run (honest); tests zero deletions.

## Residual / unverified
Stock bad rows are read-cleaned, never rewritten/deleted here
(Hughes-approved deletion needs backup + list + CI-green
round). Unverified: CI terminal state, full conftest suite,
resident old tree, Windows real machine, real accounts/IdP.
