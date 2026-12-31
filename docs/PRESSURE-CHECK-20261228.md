# Pressure check 2026-12-28
Residual disk-pressure/watch judgement in sole authority src/common/watch_value.py.
- evil int/float/str subclass hooks changed count/confirm/min-free/ts/dir/error verdicts -> exact types only.
- probe ts year-33658 rode status -> cap 2100-01-01.
- bidi/secret error text and probe dir rode status/logs -> Cf/Cs + split-secret/contains_secret delegation, reject.
Guard tests/test_pressure_check_20261228.py red4 green4; watch regression 32 passed (--noconftest labelled); disk-pressure 16 passed 1 baseline red (missing pyrage, stash same). Unverified: CI, full conftest, resident old tree, Windows, real quota.
