# LOCALE-CHECK-B 2026-12-28

Residual locale shapes; locale-sweep/locale-check/language/
currency judged surfaces not redone. Probe temp-only first.
Judgement stays sole authority `src/common/locale_value.py`.

## True defects fixed
1. Duplicate/disordered tag subtags: `zh-CN-CN`,
   `zh-Hans-Hans`, `zh-CN-Hans` (script after region),
   `zh-Hant-Hans`, repeated variants rode as a second
   identity beside the well-formed tag. Now refused; one
   script, one region, script before region, no subtag
   twice. `zh-Hans-CN`/`de-CH-1901`/`es-419`/
   `zh-cmn-Hans-CN`/`en-US-posix` kept.
2. OCR language second judgement: `oss_tools` local regex
   read fullwidth/upper/padded spellings as garbage while
   `eng+eng` duplicates and reserved `nul` passed to the
   engine. Now delegates `ocr_language_or_none` (exact str,
   NFKC one identity, bounded, no duplicate/reserved);
   local regex deleted.
3. Dropbox locale/country raw text: junk locale and
   fullwidth second identity presented as judged codes.
   Now `language_tag_or_none` / new `country_code_or_none`,
   unknown reads "".
4. Zendesk locale raw text: secret/bidi/junk rode verbatim.
   Now delegates `language_tag_or_none`, unknown reads "".

## Verification
Guard `tests/test_locale_check_b_20261228.py` red 4 -> green 4.
Narrow regression locale/language/currency/dropbox/zendesk/
ocr/translate guards 63 passed (`--noconftest`, high load
labelled; terminal state is CI). Ruff F,E9 clean. Premerge
script not in sparse tree, not run honestly. Tests zero
deleted.

Stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup + list + CI-green round; no data
deleted here). Deployment: duplicate/disordered tags,
duplicate/reserved OCR languages now refuse; shadow OCR
spellings canonicalize; Dropbox/Zendesk junk locale reads
unknown "". Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real
Dropbox/Zendesk/Tesseract accounts.
