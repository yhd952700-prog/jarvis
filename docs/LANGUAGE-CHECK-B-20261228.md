# LANGUAGE-CHECK-B 2026-12-28

Residual language surfaces beside the locale authority
(`src/common/locale_value.py`); language-check /
language-sweep / locale-sweep / locale-check /
locale-check-b / currency judged surfaces not redone.
Probe temp-only first, all hit.

## True defects fixed

1. **Box user language raw text**: `EN`, fullwidth `ｅｎ`,
   `zh_CN`, `not a language!!`, `null`, 40-char strings
   presented as the user's language beside the one tag
   judgement Dropbox/Zendesk already delegate. Now
   `language_tag_or_none(...) or "en"`.
2. **Stripe preferred_locales raw list**: junk/`null`/
   100-char entries presented as locales; `en`/`EN`
   shadow duplicates coexisted. New sole-authority
   `language_tags_or_empty` (exact list, bounded scan
   1000, each entry judged, dedupe by normalized
   identity); Stripe delegates it.

## Verification

Guard `tests/test_language_check_b_20261228.py` red
(collection: authority helper absent; probe showed raw
riding) -> green 3 passed. Narrow regression
language/locale/box/stripe guards 42 passed / 1 red
(`--noconftest` labelled): the red is local
`requests_toolbelt` missing in the tools venv (stub
MultipartEncoder), not this batch; CI installs deps.
Ruff F,E9 clean. Premerge script not in sparse tree,
honestly not run. Tests zero deletion.

Stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round). Unverified:
CI terminal, full conftest, resident old tree, Windows
real machine, real Box/Stripe accounts.
