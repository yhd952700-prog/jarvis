# TOOL-CHECK-D 2026-12-27

Residual exact/secret/shadow/unbounded shapes in the sole authority
`src/common/tool_value.py` (registry/base 20261226, dual adapters b
judged; c/c2 were execution-risk stops, never done). Probe first
(temp only), all confirmed:

1. Description text: str-subclass strip fabricated text, secret /
   space-split secret / bidi / noncharacter rode, garbage cap
   crashed, astronomical cap widened, megabyte padding scanned.
   Now exact str, judged cap, raw-length first, NFC, secret and
   invisible refused; emoji VS and newlines kept.
2. Risk: evil subclass refused; recognisable shadow spellings
   (ZWSP/fullwidth/NBSP) read their true risk.
3. Dependencies exact list/tuple (evil iter fabricated entries).
   Sensitive keys canonical (NFC/Zs/invisible-folded), deduplicated,
   bounded; registry scrub/summary/output-scrub match shadow input
   keys against the canonical sensitive name instead of exact lookup
   that leaked.
4. Reported failure: evil dict hooks never run (dict.items bypass),
   shadow/capital success keys report, any non-True duplicate
   fails closed.
5. Schema copy: exact types only, secret/invisible keys and values
   refused, canonical duplicate keys refused, -0.0 normalised,
   total node/char budget (shared DAG expansion was unbounded:
   20^5 leaves took 9.2s from a tiny input).
6. Top-k exact int (evil comparison hooks); error fallback judged
   (secret/container fallback read neutral "tool core refused").

Guards: tests/test_tool_check_d_20261227.py red 6 -> green 6;
narrow regression tool guards+b+d 42 passed (--noconftest, high
load labelled; CI terminal is final). Ruff F,E9 clean. Stock bad
rows read-surface only, not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts/sidecar.
