# OAUTH-CHECK-H 2026-12-28

OAuth residual h: encoded/entity/edge identities,
punctuation/encoded split secrets, discovery reserved query,
giant-int expiry crash, encoded traversal endpoint, scope
empty segments. OAuth first/b/c/d/e/f and pkce judged
surfaces not redone; probes temp-only with fake values.
Judgement stays with the sole authority
`src/common/oauth_value.py` (label shape delegates to
catalog, split secret delegates to grant, clock bound in
hub authority). 24-house mockery stays on until it flips to
变态真狠; this batch repays: encoded second identities,
split secrets in extra params, discovery evil PKCE pair,
expiry crash.

## Defects fixed
1. Identity second spellings: `%61lice`, `alice%2fbob`,
   `&#97;lice`, `alice:ads.txt`, `conin$`, `.alice`,
   `-alice`, `(alice)`, `_alice`, `a..b`, `alice//bob`
   rode as client_id/secret_ref/secret_name beside the bare
   identities. Now refused; URN, dotted Google-style,
   café and namespaced secret names keep passing.
2. Split/encoded secrets: `%73k-…`, `&#115;k-…`, `s,k-…`,
   `ghp,…` rode extra_authorize_params and pending custom.
   Now refused via grant split-secret + decoded copies;
   audience URLs and ordinary prose keep passing.
3. Discovery: an authorization_endpoint pre-loaded with
   evil `code_challenge`/`state` was returned clean (custom
   config already refused it), and an issuer with a query
   string built the well-known URL inside the query. Both
   now refuse before use/request.
4. `bundle_expired` crashed OverflowError on giant-int
   expires_at/now/skew instead of failing closed. Ints are
   bounded before float conversion (hub clock authority).
5. Endpoint encoded dot-segment traversal
   (`%2e%2e`, `..%2f`, double-encoded) addressed a
   different path than spelled. Now refused, never
   rewritten; `100%25` keeps passing.
6. Scopes `a//b` / `a..b` empty segments were second
   spellings. Now refused; URI scopes keep passing.

Stale hub guard updated to the oauth-check-b contract
(garbage extra params refuse, never silently dropped).

## Verification
Guards `tests/test_oauth_check_h_20261228.py` red 6 ->
green 6. Narrow regression oauth first/b/c/d/e/f/h +
pkce guards/b/c/d/e 71 passed; preset guards/e + hub
guards 18 passed then hub 8 passed after stale-guard fix
(`--noconftest`, high load; terminal state is CI).
`test_model_hub_oauth_discovery.py` collection needs
conftest sys.path under `--noconftest` (environment, not
this batch). Ruff F,E9 clean. Premerge script not in
sparse tree. No tests deleted.

## Residual / deployment
Stock bad rows are not rewritten or deleted (Hughes
approved deletion with backup + list + CI-green round;
this line deleted no data). Deployment: encoded/entity/
edge-punctuation client/secret identities, split/encoded
secrets in extra params, discovery endpoints pre-loaded
with reserved params, issuers with query strings, encoded
traversal endpoints and empty-segment scopes now refuse.
Unverified: CI terminal state, full conftest, resident
old tree, Windows real machine, real vendor account.
