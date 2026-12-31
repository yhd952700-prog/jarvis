# LOCALE-CHECK 2026-12-28

Residual shadow/invisible shapes in the locale authority
(`src/common/locale_value.py`); locale-sweep/language-sweep/
currency surfaces not redone. Probe temp-only first.

- Evil str subclass strip/lower hooks forged ui-language and
  language-tag judgements -> exact str only, bounded input.
- Fullwidth spellings (ｅｎ, ｚｈ－ＣＮ) read garbage while
  currency in the same authority already canonicalized ->
  NFKC one identity for ui language, tag, STT.
- Invisible/bidi/homoglyph forms refuse (already, now guarded).

Guard `tests/test_locale_check_20261228.py` red 2 -> green 4;
narrow regression locale/language/currency 16 passed
(--noconftest labelled, CI terminal decides); ruff F,E9 clean.
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real accounts.
