# OAUTH-CHECK-F 2026-12-28

OAuth residual f: windows-alias/traversal identities, unknown
shadow duplicate keys, endpoint backslash confusion. Judgement
stays in sole authority `src/common/oauth_value.py`; reserved
stems delegate to `path_value._RESERVED_STEMS`.

## True defects (probe-proven, temp-only fake values)
1. `CON`/`con.txt`/`nul`/`COM1`/trailing-dot/`../`/`a/../b`/
   backslash spellings rode as client_id / secret_ref /
   secret_name identities beside the true ones. Now refused in
   `_identity_or_none`; URN/URL client ids and namespaced
   secret names (`oauth:my-idp`) keep passing.
2. Unknown field in exact+shadow duplicate spelling
   (`foo` + fullwidth `foo`, ZWSP suffix) passed
   `known_fields_or_none` / `discovery_doc_or_none` as a second
   identity. Canonical duplicates now refuse the whole dict;
   single unknown exact fields still pass through.
3. Backslash endpoints (`https:\\evil`, `host\@evil`) read as
   slashes by browser/WHATWG parsers -- a second endpoint
   identity. `endpoint_text_or_none` refuses, never rewrites.

## Verification
- Guard `tests/test_oauth_check_f_20261228.py` red 3 -> green 3.
- Narrow regression oauth guards/b/c/d/e/f + pkce guards/b/c/d
  63 passed (`--noconftest` high-load labelled; terminal = CI).
- ruff F,E9 clean; tests zero deleted.
- Stock bad rows not rewritten/deleted (Hughes-approved deletion
  needs backup+list+CI-green round; not done here).
- Unverified: CI terminal, full conftest, resident old tree,
  Windows real machine, real vendor account.
