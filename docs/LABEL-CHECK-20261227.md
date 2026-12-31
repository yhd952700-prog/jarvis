# Label check 20261227

Scope: residual shadow/invisible/consistency shapes of the one
label authority `src/common/catalog_value.label_or_none`
(catalog a-f judged surfaces not redone; probe temp-dir only).

Fixes:
1. Fullwidth spelling is the same label (NFKC), not a shadow
   identity beside ASCII; capabilities dedupe across spellings.
2. Homoglyph (Cyrillic/Greek lookalike) and invisible-filler
   (braille blank, Hangul filler, object replacement) spellings
   refused via the one shadow-fold authority; ZWNJ/ZWJ and
   accented names keep.
3. Pure punctuation ("!!!", "---") has no substance and is
   refused; exact "*" wildcard and symbol labels (★) keep.
4. Separator-split secret (`sk-|<token>`) judged secret compacted.

Guard `tests/test_label_check_20261227.py` red 4 -> green 4.
Narrow regression catalog a-f + label 30 passed (--noconftest,
high load labelled; CI is terminal). Stored bad rows read-cleaned,
not rewritten/deleted (Hughes-approved deletion needs backup +
list + CI-green round). Unverified: CI terminal, full conftest,
resident old tree, Windows, real accounts.
