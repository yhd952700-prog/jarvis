# IMAGE-CHECK-B 2026-12-28

Residual shadow/invisible image identity; image 20261226/27,
image-ref, image_batch, vision a-d judged surfaces not redone.
Probe temp-only first, all hit. Sole authority
`src/common/image_value.py`; path segments delegate
`path_value.alias_component_or_none`.

## True defects fixed
1. Evil str/int subclass hooks crashed kind/token/prompt/int
   judgement -> exact types only, hooks never run.
2. Fullwidth kind/token (`ｐｎｇ`/`ａｕｔｏ`) read garbage while
   fullwidth digits/params already canonical -> NFKC one spelling.
3. Bidi/zero-width prompt rode into generation -> Cc/Cf/Zl/Zp
   stripped (newline/tab/ZWNJ/ZWJ keep); surrogates refuse.
4. `CON.png`/ADS/fullwidth-separator/trailing-space paths accepted
   (Windows opens a different file) -> per-segment alias judgement,
   drive letter kept, Chinese names keep.

## Verification
Guard `tests/test_image_check_b_20261228.py` red 4 -> green 4.
Narrow regression image x3 + image-ref + vision-d 22 passed
(`--noconftest` high-load labelled, CI terminal authoritative);
old guard caught surrogate-strip, fixed in-batch. Ruff F,E9 clean.
Premerge script not in tree, honestly not run. Tests zero deletion.

## Residual / unverified
Stock bad rows not rewritten/deleted (Hughes approved delete,
backup+list+CI-green round). Deployment: fullwidth kind/token now
canonical; CON/ADS image paths refuse. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine, real engine.
