# GOOGLE-CHECK-B 20261227

Scope: Google residual — Sheets adapter token/gate/response surface,
google_value count/cell shapes, Workspace error/import/configured
surface. google-check 20261226 and gmail-check 20261227 judged
surfaces not redone. Probe temp-only first, all confirmed.

True defects fixed (sole authority `src/common/google_value.py`,
strict JSON delegated to `atomic_value.strict_json_loads`):
1. Sheets bearer token sent to any supplied/tampered `base_url`
   (probe: evil host received Authorization). Base pinned to
   `https://sheets.googleapis.com/v4` at init and request time.
2. Fake/tampered approval gate approved writes with no approval.
   Gate read from instance dict, exact `WriteApprovalGate` only,
   otherwise channel-less fail-closed gate; status likewise.
3. Sheets env-token fallback ignored E11 revocation; now checked.
   Config fields read from instance dict (property hooks never run).
4. `gw_count_value("²")` crashed (unicode isdigit); ASCII only.
5. Secret-shaped/bidi sheet cells rode read projection and write
   surface; now stripped on read, rejected on write.
6. `_human_error` evil dict crashed/echoed, evil status formatted
   secret; `_value_input_option` evil-eq returned itself. Exact
   shapes, canonical literals.
7. Duplicate-key upstream JSON last-wins swapped payload
   (`values` probe). `gw_response_json` strict-parses bounded
   exact content bytes in Workspace (6 sites) and Sheets.
8. `update_event` unknown-field error echoed caller key (secret
   shape); neutral message. `import_to_local` empty-id dedup
   collision, unbounded store scan, uid property hooks; bounded
   one-pass exact uid set, empty id skipped.
9. `is_google_configured` any non-empty env garbage read
   configured; judged token only. Calendar id env garbage/secret
   rode; judged or `primary`. Revoked flag exact True only.

Verify: guard `tests/test_google_check_b_residual.py` red 5 ->
green 5 (`--noconftest`, high load labelled, CI terminal pending);
ruff F,E9 clean; tests zero deletions.

Residual/unverified: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round); CI terminal,
full conftest, resident old tree, Windows real machine, real
Google account/token not verified.
